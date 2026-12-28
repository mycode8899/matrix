"""
Standalone Desktop Launcher for Matrix Core Native Packaged Installers:
  - Windows (`Matrix-Core-Windows-x64.exe`)
  - macOS (`Matrix Core.app` inside `Matrix-Core-macOS.dmg`)
  - Linux (`Matrix-Core-Linux-x64`)
"""

from __future__ import annotations

import os
from pathlib import Path
import sys
import traceback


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


def _shutdown_stale_local_instances() -> None:
    import json
    import time
    import urllib.request

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    closed_any = False
    for port in range(8765, 8771):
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
                opener.open(req, timeout=0.5).read()
                closed_any = True
        except Exception:
            continue
    if closed_any:
        time.sleep(0.55)


def launch() -> int:
    log_path = _ensure_safe_stdio()
    try:
        from matrix.cli import main as cli_main

        user_args = [a for a in sys.argv[1:] if not a.startswith("-psn_")]
        if not user_args:
            _shutdown_stale_local_instances()
            from matrix.core_ui import MatrixCoreServer

            try:
                srv = MatrixCoreServer(host="0.0.0.0", port=8765)
            except Exception:
                srv = MatrixCoreServer(host="127.0.0.1", port=8765)
            try:
                import tkinter  # noqa: F401
                from matrix.desktop_gui import run_native_desktop_window

                return run_native_desktop_window(srv)
            except Exception:
                srv.serve_forever(open_browser=True)
                return 0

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
