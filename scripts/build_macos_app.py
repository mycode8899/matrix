"""
Build macOS `Matrix Core.app` bundle (staged for DMG) from the current source tree.
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from matrix import __version__  # noqa: E402
from scripts.build_release import build_release  # noqa: E402

INFO_PLIST = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key><string>en</string>
  <key>CFBundleDisplayName</key><string>Matrix Core</string>
  <key>CFBundleExecutable</key><string>Matrix-Core</string>
  <key>CFBundleIdentifier</key><string>org.matrix-mind.core</string>
  <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
  <key>CFBundleName</key><string>Matrix Core</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>{ver}</string>
  <key>CFBundleVersion</key><string>{ver}</string>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
"""

LAUNCHER_SH = r"""#!/bin/bash
mkdir -p "$HOME/.matrix"
exec >>"$HOME/.matrix/macos-launch.log" 2>&1
echo "=== Launching Matrix Core v{ver} at $(date) ==="

APP_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
RES_DIR="$APP_ROOT/Contents/Resources"
export PYTHONPATH="$RES_DIR/matrix-core.pyz"
export PYTHONDONTWRITEBYTECODE=1

find_python() {
  for CANDIDATE in \
    /usr/local/bin/python3 \
    /opt/homebrew/bin/python3 \
    /Library/Frameworks/Python.framework/Versions/Current/bin/python3 \
    /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 \
    "$HOME/.pyenv/shims/python3" \
    /usr/bin/python3; do
    if [ -x "$CANDIDATE" ] && "$CANDIDATE" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >/dev/null 2>&1; then
      echo "$CANDIDATE"; return 0
    fi
  done
  return 1
}

if PY_BIN="$(find_python)"; then
  echo "Using Python: $PY_BIN"
  exec "$PY_BIN" -B "$RES_DIR/launcher.py" "$@"
else
  osascript -e 'display alert "Matrix Core Requires Python 3.10+ / 需要 Python 3.10+" message "Please install Python 3.10 or newer from python.org, then launch Matrix Core again.\n请先前往 python.org 下载安装 macOS 版 Python 3.10 或更高版本，然后再打开 Matrix Core。"'
  open "https://www.python.org/downloads/macos/"
  exit 1
fi
"""


def build_app(stage_dir: Path) -> Path:
    pyz_path, _ = build_release()
    shutil.rmtree(stage_dir, ignore_errors=True)
    app_root = stage_dir / "Matrix Core.app"
    contents = app_root / "Contents"
    (contents / "MacOS").mkdir(parents=True)
    (contents / "Resources").mkdir(parents=True)

    shutil.copy2(pyz_path, contents / "Resources" / "matrix-core.pyz")
    shutil.copy2(REPO / "launcher.py", contents / "Resources" / "launcher.py")
    (contents / "Info.plist").write_text(
        INFO_PLIST.format(ver=__version__), encoding="utf-8"
    )

    exe = contents / "MacOS" / "Matrix-Core"
    exe.write_text(LAUNCHER_SH.replace("{ver}", __version__), encoding="utf-8")
    os.chmod(exe, 0o755)
    os.symlink("/Applications", stage_dir / "Applications")

    subprocess.run(
        ["/usr/bin/codesign", "--force", "--deep", "--sign", "-", str(app_root)],
        check=True,
    )
    return app_root


if __name__ == "__main__":
    out = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path("/tmp/matrix_dmg_build/stage")
    )
    app = build_app(out)
    print(f"Built & ad-hoc signed: {app} (v{__version__})")
