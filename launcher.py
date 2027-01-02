"""
Instant-Launch Standalone Desktop Launcher for Matrix Core (`V1.1.0`):
  - Windows (`Matrix-Core-Windows-x64-V1.1.0.exe` Bitcoin-Core-style Setup & Native Desktop Client)
  - macOS (`Matrix Core.app` inside `Matrix-Core-macOS-V1.1.0.dmg`)
  - Linux (`Matrix-Core-Linux-x64-V1.1.0`)

Eliminates multi-second Windows startup stalls by:
  1. Opening the Bitcoin-Core-style Splash Window IMMEDIATELY (< 0.15s) on the GUI thread.
  2. Using an O(1) active-port lockfile (`~/.matrix/active_node_port.json`) with a 60ms raw
     TCP probe instead of scanning 6 closed localhost ports sequentially on Winsock.
  3. Loading the Post-Quantum Vault, replaying blockchain state, and binding P2P sockets
     asynchronously in a background worker while updating live splash progress.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import socket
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
        if not user_args:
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
