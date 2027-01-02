"""
Instant-Launch Dual-Process GPU Standalone Desktop Launcher for Matrix Core (`V1.3.0`):
  - Windows (`Matrix-Core-Windows-x64-V1.3.0.exe` Dual-Process Edge/Chromium DirectX 12 GPU App + Setup)
  - macOS (`Matrix Core.app` inside `Matrix-Core-macOS-V1.3.0.dmg` Dual-Process Metal GPU App)
  - Linux (`Matrix-Core-Linux-x64-V1.3.0`)

Eliminates Windows High-DPI / multi-thousand-block GUI lag permanently by:
  1. Running the Python Blockchain + Post-Neural Mother Mind engine in a dedicated background process
     while rendering the UI in an isolated OS-native Chromium/Edge `--app` GPU-accelerated desktop window
     (zero single-process Python `GIL` contention, 144Hz–240Hz DirectX 12 / Metal smooth scrolling).
  2. Tracking window lifecycle via `/api/ui/heartbeat` & `/api/ui/window_closed` (with F5-reload grace
     period and safe ledger checkpoint flush on `[X]` window close), falling back automatically to
     High-DPI `Tkinter` if no Chromium/Edge engine is present or `--tk-gui` is passed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback
import urllib.request


def _get_data_dir() -> Path:
    d = Path(os.environ.get("MATRIX_DATA_DIR") or (Path.home() / ".matrix"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _ensure_safe_stdio() -> Path:
    log_path = _get_data_dir() / "matrix-core.log"
    if sys.stdout is None or sys.stderr is None:
        log_file = open(log_path, "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = log_file
        if sys.stderr is None:
            sys.stderr = log_file
    for stream_name in ("stdout", "stderr"):
        st = getattr(sys, stream_name, None)
        if st is not None and hasattr(st, "reconfigure"):
            try:
                st.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    return log_path


def _is_local_port_listening_fast(port: int, timeout_sec: float = 0.06) -> bool:
    """Fast 60ms TCP check that avoids 1.5s-per-port Winsock timeout loops when no server is running."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout_sec)
            return sock.connect_ex(("127.0.0.1", int(port))) == 0
    except Exception:
        return False


def write_active_port_marker(port: int, data_dir: Path | None = None) -> None:
    try:
        d = data_dir or _get_data_dir()
        marker = d / "active_node_port.json"
        marker.write_text(
            json.dumps({"port": int(port), "pid": os.getpid(), "ts": int(time.time())}),
            encoding="utf-8",
        )
    except Exception:
        pass


def clear_active_port_marker(data_dir: Path | None = None) -> None:
    try:
        d = data_dir or _get_data_dir()
        marker = d / "active_node_port.json"
        if marker.exists():
            marker.unlink()
    except Exception:
        pass


def shutdown_stale_local_instances_fast(data_dir: Path | None = None) -> bool:
    """
    Shut down any previously running local Matrix Core instance in <80ms when idle
    (compared to 6-10s previously on Windows!).
    """
    d = data_dir or _get_data_dir()
    candidate_ports: list[int] = [8765]
    marker = d / "active_node_port.json"
    if marker.exists():
        try:
            recorded = int(json.loads(marker.read_text(encoding="utf-8")).get("port", 0))
            if 1024 <= recorded <= 65535 and recorded not in candidate_ports:
                candidate_ports.insert(0, recorded)
        except Exception:
            pass

    live_ports = [p for p in candidate_ports if _is_local_port_listening_fast(p)]
    if not live_ports:
        return False

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    closed_any = False
    for port in live_ports:
        try:
            with opener.open(f"http://127.0.0.1:{port}/health", timeout=0.35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if "wallet" in data and data.get("currency") in ("MTX", "ANR"):
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/system/shutdown",
                    data=b"{}",
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                opener.open(req, timeout=0.45).read()
                closed_any = True
        except Exception:
            continue

    if closed_any:
        deadline = time.time() + 0.6
        while time.time() < deadline and any(
            _is_local_port_listening_fast(p, 0.04) for p in live_ports
        ):
            time.sleep(0.05)
    return closed_any


def _boot_matrix_server(progress_cb=None):
    if callable(progress_cb):
        progress_cb(18, "Checking local node socket / 检查本地节点端口...")
    shutdown_stale_local_instances_fast()

    if callable(progress_cb):
        progress_cb(48, "Loading Post-Quantum Wallet & Blockchain / 加载抗量子钱包与区块账本...")
    from matrix.core_ui import MatrixCoreServer

    try:
        srv = MatrixCoreServer(host="0.0.0.0", port=8765)
    except Exception:
        srv = MatrixCoreServer(host="127.0.0.1", port=8765)

    write_active_port_marker(srv.port, srv.engine.data_dir)
    if callable(progress_cb):
        progress_cb(88, "Starting P2P Auto-Mesh & GNW Mother Mind / 启动无主组网与母体内核...")
    return srv


def find_gpu_app_browser_binary(
    args: list[str] | None = None,
    *,
    platform_override: str | None = None,
    env_override: dict[str, str] | None = None,
) -> str | None:
    """
    Locate an OS-native Chromium/Edge hardware-accelerated `--app` binary for Dual-Process GPU mode.
    Returns `None` when `--tk-gui` or `MATRIX_FORCE_TK_GUI=1` is requested, or if no binary exists.
    """
    argv_list = list(args or [])
    env = env_override if env_override is not None else os.environ
    if "--tk-gui" in argv_list or str(env.get("MATRIX_FORCE_TK_GUI", "")).strip().lower() in (
        "1",
        "true",
        "yes",
    ):
        return None

    explicit_bin = str(env.get("MATRIX_GPU_BROWSER_BIN", "")).strip()
    if explicit_bin:
        if os.path.isfile(explicit_bin):
            return explicit_bin
        found_exp = shutil.which(explicit_bin)
        if found_exp:
            return found_exp

    plat = platform_override or sys.platform
    candidates: list[str] = []
    if plat == "win32":
        pf = env.get("ProgramFiles", r"C:\Program Files")
        pf86 = env.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local_app = env.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
        for root_dir in (pf86, pf, local_app):
            if not root_dir:
                continue
            candidates.extend(
                [
                    os.path.join(root_dir, "Microsoft", "Edge", "Application", "msedge.exe"),
                    os.path.join(root_dir, "Google", "Chrome", "Application", "chrome.exe"),
                    os.path.join(
                        root_dir,
                        "BraveSoftware",
                        "Brave-Browser",
                        "Application",
                        "brave.exe",
                    ),
                ]
            )
        for cmd_name in ("msedge", "chrome", "brave"):
            w = shutil.which(cmd_name)
            if w:
                candidates.append(w)
    elif plat == "darwin":
        home_apps = str(Path.home() / "Applications")
        for apps_dir in ("/Applications", home_apps):
            candidates.extend(
                [
                    os.path.join(
                        apps_dir, "Google Chrome.app", "Contents", "MacOS", "Google Chrome"
                    ),
                    os.path.join(
                        apps_dir, "Microsoft Edge.app", "Contents", "MacOS", "Microsoft Edge"
                    ),
                    os.path.join(
                        apps_dir, "Brave Browser.app", "Contents", "MacOS", "Brave Browser"
                    ),
                    os.path.join(
                        apps_dir, "Chromium.app", "Contents", "MacOS", "Chromium"
                    ),
                ]
            )
    else:
        for cmd_name in (
            "google-chrome",
            "google-chrome-stable",
            "microsoft-edge",
            "microsoft-edge-stable",
            "chromium",
            "chromium-browser",
            "brave-browser",
        ):
            w = shutil.which(cmd_name)
            if w:
                candidates.append(w)

    for cand in candidates:
        if cand and os.path.isfile(cand):
            return cand
    return None


def build_gpu_app_launch_command(
    browser_bin: str, app_url: str, profile_dir: Path
) -> list[str]:
    """Build chromeless GPU-accelerated desktop `--app` command with isolated profile directory."""
    return [
        browser_bin,
        f"--app={app_url}",
        f"--user-data-dir={profile_dir}",
        "--window-size=1260,820",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=Translate,msEdgeSidebarV2",
        "--disable-extensions",
        "--disable-sync",
    ]


def run_dual_process_gpu_app_client(browser_bin: str) -> int:
    """
    Boot MatrixCoreServer in Process 1 (Python Engine) and spawn the native chromeless GPU App
    Window in Process 2 (DirectX 12 / Metal), cleanly flushing ledger on window close.
    """
    srv = _boot_matrix_server()
    srv.start_background()
    profile_dir = srv.engine.data_dir / "gpu_app_window"
    profile_dir.mkdir(parents=True, exist_ok=True)
    app_url = f"http://127.0.0.1:{srv.port}/?desktop_app=1"
    cmd = build_gpu_app_launch_command(browser_bin, app_url, profile_dir)

    proc: subprocess.Popen[bytes] | None = None
    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        try:
            from matrix.desktop_gui import run_bitcoin_core_style_client

            return run_bitcoin_core_style_client(
                prestarted_server=srv,
                on_exit_cleanup=clear_active_port_marker,
            )
        except Exception:
            try:
                srv.serve_forever(open_browser=True)
            finally:
                clear_active_port_marker(srv.engine.data_dir)
            return 0

    launch_m = time.monotonic()
    fallback_to_tk = False
    try:
        while True:
            time.sleep(0.35)
            # 1. Server shut down intentionally (e.g. Wallet Wizard Cancel or 1-Click Auto-Update)
            if srv._thread is None or not srv._thread.is_alive():
                break

            now_m = time.monotonic()
            proc_exited = proc.poll() is not None
            close_ts = float(getattr(srv, "last_ui_close_beacon_monotonic", 0.0) or 0.0)
            close_age = (now_m - close_ts) if close_ts > 0.0 else 0.0

            # 2. Fast exit (< 1s) when user clicks `[X]` and dedicated `--user-data-dir` process exits
            if proc_exited and close_ts > 0.0 and close_age >= 0.75:
                break

            # 3. Handoff-mode exit: `pagehide` beacon fired and no F5-reload heartbeat arrived within 3.2s
            if close_ts > 0.0 and close_age >= 3.2:
                break

            # 4. Browser process exited without `pagehide` (e.g. failed launch or Task Manager kill)
            if proc_exited and (now_m - launch_m) >= 6.0:
                if not getattr(srv, "ui_ever_connected", False):
                    fallback_to_tk = True
                    break
                last_hb = float(getattr(srv, "last_ui_heartbeat_monotonic", 0.0) or 0.0)
                if last_hb > 0.0 and (now_m - last_hb) >= 75.0:
                    break
    except KeyboardInterrupt:
        pass

    if fallback_to_tk:
        try:
            from matrix.desktop_gui import run_bitcoin_core_style_client

            return run_bitcoin_core_style_client(
                prestarted_server=srv,
                on_exit_cleanup=clear_active_port_marker,
            )
        except Exception:
            pass

    try:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1.5)
            except Exception:
                pass
    except Exception:
        pass
    try:
        srv.shutdown()
    finally:
        clear_active_port_marker(srv.engine.data_dir)
    return 0


def _reconfigure_stdio_utf8_safe() -> None:
    """Force UTF-8 with replacement fallback on stdout/stderr so Emoji/Unicode never crash on GBK Windows."""
    for stream_name in ("stdout", "stderr"):
        st = getattr(sys, stream_name, None)
        if st is not None and hasattr(st, "reconfigure"):
            try:
                st.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def launch() -> int:
    raw_args = sys.argv[1:]
    if len(raw_args) >= 2 and raw_args[0] == "--agent-run-py":
        import runpy

        os.environ["PYTHONUTF8"] = "1"
        os.environ["PYTHONIOENCODING"] = "utf-8:replace"
        _reconfigure_stdio_utf8_safe()
        if sys.stdout is None or sys.stderr is None:
            _ensure_safe_stdio()

        pkg_dir = _get_data_dir() / "py_packages"
        if pkg_dir.exists() and str(pkg_dir) not in sys.path:
            sys.path.insert(0, str(pkg_dir))
        target_script = raw_args[1]
        sys.argv = [target_script, *raw_args[2:]]
        try:
            runpy.run_path(target_script, run_name="__main__")
            return 0
        except SystemExit as se:
            if se.code is None:
                return 0
            if isinstance(se.code, int):
                return se.code
            try:
                print(se.code, file=sys.stderr)
            except Exception:
                pass
            return 1
        except BaseException:
            # Always write traceback to stderr pipe and return exit code 1 cleanly so
            # PyInstaller `--windowed` bootloader NEVER pops a Windows unhandled-exception dialog!
            try:
                traceback.print_exc(file=sys.stderr)
                if sys.stderr is not None:
                    sys.stderr.flush()
            except Exception:
                pass
            return 1

    log_path = _ensure_safe_stdio()
    try:
        user_args = [a for a in sys.argv[1:] if not a.startswith("-psn_")]
        if not user_args or user_args in (["--tk-gui"], ["--gpu-gui"]):
            gpu_bin = find_gpu_app_browser_binary(user_args)
            if gpu_bin:
                return run_dual_process_gpu_app_client(gpu_bin)
            try:
                import tkinter  # noqa: F401
                from matrix.desktop_gui import run_bitcoin_core_style_client

                return run_bitcoin_core_style_client(
                    server_factory=_boot_matrix_server,
                    on_exit_cleanup=clear_active_port_marker,
                )
            except Exception:
                srv = _boot_matrix_server()
                try:
                    srv.serve_forever(open_browser=True)
                finally:
                    clear_active_port_marker(srv.engine.data_dir)
                return 0

        from matrix.cli import main as cli_main

        return cli_main(user_args)
    except Exception as exc:
        err_text = traceback.format_exc()
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"\n--- Startup Error ---\n{err_text}\n")
        except Exception:
            pass
        print(f"Matrix Core error: {exc}\nSee {log_path}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(launch())
