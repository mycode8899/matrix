"""
Matrix Core v0.4.8 — Cross-Platform Screen-Off Keep-Awake Guard & Sleep/Wake Self-Healing Detector
(`matrix/power_awake.py`).

Ensures uninterrupted 24/7 overnight AI Agent PoIA supply mining while allowing the monitor/display
to turn off normally to save screen power:
  1. **Windows 10 / 11 (`win32`)**:
     Holds `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED)`
     (with automatic fallback to `ES_CONTINUOUS | ES_SYSTEM_REQUIRED`) on a dedicated persistent
     daemon thread (`matrix-win32-keep-awake`), strictly omitting `ES_DISPLAY_REQUIRED` so the
     user's screen powers off on schedule while CPU & Wi-Fi/NIC stay awake! Releases cleanly via
     `SetThreadExecutionState(ES_CONTINUOUS)` on that exact thread when mining stops.
  2. **macOS (`darwin`)**:
     Spawns `/usr/bin/caffeinate -i -w <pid>` (`-i` prevents idle system sleep while allowing
     display sleep; `-w <pid>` guarantees automatic cleanup if the parent process ever terminates).
  3. **Linux (`linux`)**:
     Uses `systemd-inhibit --what=idle:sleep` when available, gracefully falling back on minimal hosts.
  4. **Forced-Sleep / Lid-Close Wake Detector (`WakeFromSleepDetector`)**:
     Detects wall-clock time jumps when the OS resumes from forced sleep (such as closing a laptop
     lid) so the mining worker immediately flushes stale TCP/HTTP sockets, re-syncs peers, and
     resumes mining without hanging on half-open connections.
"""

from __future__ import annotations

import atexit
import ctypes
import os
import shutil
import subprocess
import sys
import threading
import time
from typing import Any, Callable

# Win32 `SetThreadExecutionState` flags (NO `ES_DISPLAY_REQUIRED` so display sleeps normally!)
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_AWAYMODE_REQUIRED = 0x00000040


class WakeFromSleepDetector:
    """
    Detects OS suspend/hibernate wake transitions via wall-clock jump monitoring.
    Whenever `actual_wall_elapsed - expected_wait_sec >= jump_threshold_sec`, the host machine
    was suspended (e.g. laptop lid closed or manual OS sleep) and just woke up.
    """

    def __init__(
        self,
        *,
        jump_threshold_sec: float = 18.0,
        clock_fn: Callable[[], float] = time.time,
    ) -> None:
        self.jump_threshold_sec = max(3.0, float(jump_threshold_sec))
        self._clock_fn = clock_fn
        self._last_wall_s: float = float(self._clock_fn())
        self.wake_events_count: int = 0

    def reset_anchor(self) -> None:
        self._last_wall_s = float(self._clock_fn())

    def check_elapsed(self, expected_elapsed_sec: float = 0.0) -> dict[str, Any]:
        now_s = float(self._clock_fn())
        delta_s = now_s - self._last_wall_s
        self._last_wall_s = now_s
        excess_s = delta_s - max(0.0, float(expected_elapsed_sec))
        if excess_s >= self.jump_threshold_sec:
            self.wake_events_count += 1
            return {
                "woke_from_sleep": True,
                "slept_duration_sec": round(delta_s, 2),
                "excess_jump_sec": round(excess_s, 2),
                "wake_events_count": self.wake_events_count,
            }
        return {
            "woke_from_sleep": False,
            "slept_duration_sec": 0.0,
            "excess_jump_sec": 0.0,
            "wake_events_count": self.wake_events_count,
        }


class MiningPowerAwakeManager:
    """
    Lifecycle-bound Screen-Off Keep-Awake OS Power Lock for Matrix's background AI mining worker.
    Active ONLY while `ai_worker_active == True`; released immediately on worker stop or exit.
    """

    def __init__(self, *, dry_run: bool = False) -> None:
        self._lock = threading.Lock()
        self.dry_run = bool(dry_run or os.environ.get("MATRIX_DISABLE_OS_KEEP_AWAKE"))
        self._active: bool = False
        self._backend: str = "inactive"
        self._reason: str = ""
        self._acquired_at_ms: int = 0
        self._proc: subprocess.Popen[Any] | None = None
        self._win_stop_evt: threading.Event | None = None
        self._win_thread: threading.Thread | None = None
        self.wake_recoveries_count: int = 0
        self.last_wake_timestamp_ms: int = 0
        self.last_slept_duration_sec: float = 0.0
        atexit.register(self.release)

    @property
    def active(self) -> bool:
        with self._lock:
            return self._active

    def record_wake_recovery(self, slept_duration_sec: float) -> None:
        with self._lock:
            self.wake_recoveries_count += 1
            self.last_wake_timestamp_ms = int(time.time() * 1000)
            self.last_slept_duration_sec = round(float(slept_duration_sec), 2)

    def acquire(self, reason: str = "Matrix Continuous AI Supply Mining") -> dict[str, Any]:
        with self._lock:
            if self._active:
                return self._snapshot_locked()
            self._reason = str(reason or "Matrix Continuous AI Supply Mining")
            self._acquired_at_ms = int(time.time() * 1000)

            if self.dry_run:
                self._active = True
                self._backend = "dry_run_simulated_lock"
                return self._snapshot_locked()

            plat = sys.platform
            if plat.startswith("win"):
                stop_ev = threading.Event()
                ready_ev = threading.Event()
                mode_box = {"backend": "win32_SetThreadExecutionState"}

                def _win_keep_awake_loop() -> None:
                    k32 = getattr(getattr(ctypes, "windll", None), "kernel32", None)
                    if k32 is not None:
                        try:
                            k32.SetThreadExecutionState.argtypes = [ctypes.c_uint]
                            k32.SetThreadExecutionState.restype = ctypes.c_uint
                            res = k32.SetThreadExecutionState(
                                ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED
                            )
                            if not res:
                                res2 = k32.SetThreadExecutionState(
                                    ES_CONTINUOUS | ES_SYSTEM_REQUIRED
                                )
                                if res2:
                                    mode_box["backend"] = "win32_SetThreadExecutionState_SystemRequired"
                        except Exception:
                            mode_box["backend"] = "win32_watchdog_only"
                    ready_ev.set()
                    while not stop_ev.wait(timeout=25.0):
                        if k32 is not None:
                            try:
                                k32.SetThreadExecutionState(ES_SYSTEM_REQUIRED)
                            except Exception:
                                pass
                    if k32 is not None:
                        try:
                            k32.SetThreadExecutionState(ES_CONTINUOUS)
                        except Exception:
                            pass

                th = threading.Thread(
                    target=_win_keep_awake_loop,
                    name="matrix-win32-keep-awake",
                    daemon=True,
                )
                th.start()
                ready_ev.wait(timeout=1.0)
                self._win_stop_evt = stop_ev
                self._win_thread = th
                self._active = True
                self._backend = mode_box["backend"]
            elif plat == "darwin":
                caff_bin = "/usr/bin/caffeinate" if os.path.exists("/usr/bin/caffeinate") else shutil.which("caffeinate")
                if caff_bin:
                    try:
                        # `-i`: prevent idle system sleep ONLY (screen still turns off normally!)
                        # `-w <pid>`: automatically exit if parent Matrix process ever dies
                        self._proc = subprocess.Popen(
                            [caff_bin, "-i", "-w", str(os.getpid())],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                        self._active = True
                        self._backend = "macos_caffeinate_idle_system"
                    except Exception:
                        self._active = True
                        self._backend = "macos_watchdog_only"
                else:
                    self._active = True
                    self._backend = "macos_watchdog_only"
            else:
                inh_bin = shutil.which("systemd-inhibit")
                if inh_bin:
                    try:
                        self._proc = subprocess.Popen(
                            [
                                inh_bin,
                                "--what=idle:sleep",
                                "--who=Matrix Core",
                                f"--why={self._reason}",
                                "--mode=block",
                                "sleep",
                                "2147483647",
                            ],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            start_new_session=True,
                        )
                        self._active = True
                        self._backend = "linux_systemd_inhibit"
                    except Exception:
                        self._active = True
                        self._backend = "linux_watchdog_only"
                else:
                    self._active = True
                    self._backend = "linux_watchdog_only"

            return self._snapshot_locked()

    def release(self) -> dict[str, Any]:
        win_ev: threading.Event | None = None
        win_th: threading.Thread | None = None
        proc: subprocess.Popen[Any] | None = None
        with self._lock:
            self._active = False
            self._backend = "inactive"
            self._reason = ""
            self._acquired_at_ms = 0
            win_ev = self._win_stop_evt
            win_th = self._win_thread
            proc = self._proc
            self._win_stop_evt = None
            self._win_thread = None
            self._proc = None

        if win_ev is not None:
            win_ev.set()
        if win_th is not None and win_th is not threading.current_thread():
            try:
                win_th.join(timeout=1.2)
            except Exception:
                pass
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=0.3)
                    except subprocess.TimeoutExpired:
                        proc.kill()
            except Exception:
                pass

        return self.snapshot()

    def _snapshot_locked(self) -> dict[str, Any]:
        return {
            "active": self._active,
            "backend": self._backend,
            "display_sleep_allowed": True,
            "reason": self._reason,
            "acquired_at_ms": self._acquired_at_ms,
            "wake_recoveries_count": self.wake_recoveries_count,
            "last_wake_timestamp_ms": self.last_wake_timestamp_ms,
            "last_slept_duration_sec": self.last_slept_duration_sec,
        }

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return self._snapshot_locked()
