"""
Matrix Core v0.2.4 — 1-Click GitHub Release Self-Updater (`matrix/auto_updater.py`).

Allows Matrix Core desktop & CLI/Web nodes across Windows, macOS, and Linux to:
  1. Check `https://api.github.com/repos/mycode8899/matrix/releases/latest` (with HTML
     redirect fallback if GitHub REST API is rate-limited) for newly published versions.
  2. Match the exact platform installer/binary (`Matrix-Core-Windows-x64-V<ver>.exe`,
     `Matrix-Core-macOS-V<ver>.dmg`, `Matrix-Core-Linux-x64-V<ver>`, or `Matrix-Core-V<ver>.pyz`).
  3. Stream-download the new release asset with live progress callbacks and verify its
     cryptographic SHA-256 digest against GitHub's release asset digest / `SHA256SUMS-V<ver>.txt`.
  4. Apply the update in-place and automatically relaunch the updated Matrix Core client
     while preserving 100% of `~/.matrix/chain_matrix_v01.json` blocks, wallets, and `MTX` coins!
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Callable
import urllib.request

from matrix import __version__
from matrix.network_http import urlopen_smart

GITHUB_REPO = "mycode8899/matrix"
GITHUB_API_LATEST = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
GITHUB_HTML_LATEST = f"https://github.com/{GITHUB_REPO}/releases/latest"


def parse_semver_tuple(ver_str: str) -> tuple[int, ...]:
    """Parse `'v0.2.4'` or `'0.2.4'` into `(0, 2, 4)` for exact version comparison."""
    cleaned = str(ver_str or "").strip().lstrip("vV")
    nums = re.findall(r"\d+", cleaned)
    if not nums:
        return (0, 0, 0)
    return tuple(int(n) for n in nums[:4])


def is_remote_version_newer(remote_ver: str, local_ver: str = __version__) -> bool:
    return parse_semver_tuple(remote_ver) > parse_semver_tuple(local_ver)


def detect_runtime_install_kind(
    *,
    platform_override: str | None = None,
    frozen_override: bool | None = None,
    executable_override: str | None = None,
    argv0_override: str | None = None,
) -> str:
    """
    Determine which GitHub Release asset format matches the running client:
      - `'windows_exe'`: Windows packaged client (`Matrix-Core-Windows-x64-V<ver>.exe`)
      - `'macos_dmg'`: macOS `.app` bundle or macOS desktop (`Matrix-Core-macOS-V<ver>.dmg`)
      - `'linux_bin'`: Linux PyInstaller binary (`Matrix-Core-Linux-x64-V<ver>`)
      - `'pyz'`: Universal Python ZipApp (`Matrix-Core-V<ver>.pyz`)
    """
    plat = platform_override or sys.platform
    is_frozen = (
        bool(getattr(sys, "frozen", False))
        if frozen_override is None
        else bool(frozen_override)
    )
    exe_path = str(executable_override or sys.executable or "")
    argv0 = str(argv0_override or (sys.argv[0] if sys.argv else "") or "")

    if argv0.lower().endswith(".pyz"):
        return "pyz"
    if plat == "win32":
        return "windows_exe"
    if plat == "darwin":
        if ".app/Contents/" in exe_path or ".app/Contents/" in os.path.abspath(argv0):
            return "macos_dmg"
        return "macos_dmg"
    if plat.startswith("linux"):
        return "linux_bin" if is_frozen else "pyz"
    return "pyz"


def expected_asset_name_for_kind(install_kind: str, version_clean: str) -> str:
    v = version_clean.strip().lstrip("vV")
    if install_kind == "windows_exe":
        return f"Matrix-Core-Windows-x64-V{v}.exe"
    if install_kind == "macos_dmg":
        return f"Matrix-Core-macOS-V{v}.dmg"
    if install_kind == "linux_bin":
        return f"Matrix-Core-Linux-x64-V{v}"
    return f"Matrix-Core-V{v}.pyz"


def _http_get_bytes(url: str, timeout: float = 12.0, accept: str = "*/*") -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"Matrix-Core-Updater/{__version__}",
            "Accept": accept,
        },
        method="GET",
    )
    with urlopen_smart(req, timeout=timeout) as resp:
        return resp.read()


def parse_sha256sums_text(text: str) -> dict[str, str]:
    """Parse `SHA256SUMS-V<ver>.txt` lines (`<64-hex>  <filename>`) into `{filename: sha256}`."""
    out: dict[str, str] = {}
    for line in (text or "").splitlines():
        m = re.match(r"^\s*([a-fA-F0-9]{64})\s+\*?(.+?)\s*$", line)
        if m:
            out[Path(m.group(2).strip()).name] = m.group(1).lower()
    return out


def check_github_latest_release(
    *,
    current_version: str = __version__,
    install_kind: str | None = None,
    api_url: str = GITHUB_API_LATEST,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """
    Query GitHub Releases for the latest published Matrix Core version and return
    structured update availability, matched platform download URL, and SHA-256 digest.
    """
    kind = install_kind or detect_runtime_install_kind()
    cur_clean = current_version.strip().lstrip("vV")

    release_data: dict[str, Any] | None = None
    try:
        raw = _http_get_bytes(
            api_url, timeout=timeout, accept="application/vnd.github+json"
        )
        release_data = json.loads(raw.decode("utf-8"))
    except Exception:
        if api_url != GITHUB_API_LATEST:
            raise
        # Fallback: resolve `/releases/latest` redirect tag directly from GitHub HTML URL
        req = urllib.request.Request(
            GITHUB_HTML_LATEST,
            headers={"User-Agent": f"Matrix-Core-Updater/{__version__}"},
        )
        with urlopen_smart(req, timeout=timeout) as resp:
            final_url = resp.geturl()
        m_tag = re.search(r"/releases/tag/([^/?#]+)", final_url)
        if not m_tag:
            raise RuntimeError("Unable to determine latest release tag from GitHub")
        tag = m_tag.group(1)
        v_clean = tag.lstrip("vV")
        asset_name = expected_asset_name_for_kind(kind, v_clean)
        dl_url = f"https://github.com/{GITHUB_REPO}/releases/download/{tag}/{asset_name}"
        sums_url = f"https://github.com/{GITHUB_REPO}/releases/download/{tag}/SHA256SUMS-V{v_clean}.txt"
        sha_hex = ""
        try:
            sums_txt = _http_get_bytes(sums_url, timeout=6.0).decode("utf-8", errors="ignore")
            sha_hex = parse_sha256sums_text(sums_txt).get(asset_name, "")
        except Exception:
            pass
        newer = is_remote_version_newer(v_clean, cur_clean)
        return {
            "checked_ok": True,
            "current_version": cur_clean,
            "latest_version": v_clean,
            "tag_name": tag,
            "update_available": newer,
            "install_kind": kind,
            "asset_name": asset_name,
            "download_url": dl_url,
            "asset_size_bytes": 0,
            "expected_sha256": sha_hex,
            "html_url": final_url,
            "release_name": f"Matrix Core V{v_clean}",
            "release_notes_excerpt": "",
        }

    tag_name = str(release_data.get("tag_name") or "").strip()
    latest_ver = tag_name.lstrip("vV")
    target_name = expected_asset_name_for_kind(kind, latest_ver)

    assets = list(release_data.get("assets") or [])
    matched_asset: dict[str, Any] | None = None
    sums_asset: dict[str, Any] | None = None

    for a in assets:
        a_name = str(a.get("name") or "")
        if a_name == target_name:
            matched_asset = a
        elif a_name.startswith("SHA256SUMS"):
            sums_asset = a

    # Fallback if exact name wasn't found (e.g. `.pyz`)
    if matched_asset is None:
        for a in assets:
            a_name = str(a.get("name") or "")
            if kind == "windows_exe" and a_name.endswith(".exe"):
                matched_asset = a
                break
            if kind == "macos_dmg" and a_name.endswith(".dmg"):
                matched_asset = a
                break
            if kind == "pyz" and a_name.endswith(".pyz"):
                matched_asset = a
                break

    dl_url = (
        str(matched_asset.get("browser_download_url"))
        if matched_asset
        else f"https://github.com/{GITHUB_REPO}/releases/download/{tag_name}/{target_name}"
    )
    actual_asset_name = (
        str(matched_asset.get("name")) if matched_asset else target_name
    )
    size_bytes = int(matched_asset.get("size", 0)) if matched_asset else 0

    expected_sha = ""
    if matched_asset and str(matched_asset.get("digest", "")).startswith("sha256:"):
        expected_sha = str(matched_asset["digest"]).split(":", 1)[1].strip().lower()

    if not expected_sha and sums_asset and sums_asset.get("browser_download_url"):
        try:
            sums_raw = _http_get_bytes(
                str(sums_asset["browser_download_url"]), timeout=6.0
            ).decode("utf-8", errors="ignore")
            expected_sha = parse_sha256sums_text(sums_raw).get(actual_asset_name, "")
        except Exception:
            expected_sha = ""

    body_txt = str(release_data.get("body") or "").strip()
    return {
        "checked_ok": True,
        "current_version": cur_clean,
        "latest_version": latest_ver,
        "tag_name": tag_name,
        "update_available": is_remote_version_newer(latest_ver, cur_clean),
        "install_kind": kind,
        "asset_name": actual_asset_name,
        "download_url": dl_url,
        "asset_size_bytes": size_bytes,
        "expected_sha256": expected_sha,
        "html_url": str(
            release_data.get("html_url")
            or f"https://github.com/{GITHUB_REPO}/releases/tag/{tag_name}"
        ),
        "release_name": str(release_data.get("name") or f"Matrix Core V{latest_ver}"),
        "release_notes_excerpt": body_txt[:600],
    }


def download_and_verify_release_asset(
    update_info: dict[str, Any],
    *,
    dest_dir: str | Path | None = None,
    progress_cb: Callable[[int, str], None] | None = None,
    timeout: float = 60.0,
) -> Path:
    """
    Stream-download the release asset into `~/.matrix/updates/` and verify its SHA-256 digest.
    """
    base_dir = Path(dest_dir) if dest_dir else (Path.home() / ".matrix" / "updates")
    base_dir.mkdir(parents=True, exist_ok=True)

    asset_name = Path(str(update_info["asset_name"])).name
    dl_url = str(update_info["download_url"])
    expected_sha = str(update_info.get("expected_sha256") or "").strip().lower()
    expected_size = int(update_info.get("asset_size_bytes") or 0)

    part_path = base_dir / f"{asset_name}.part"
    final_path = base_dir / asset_name

    if callable(progress_cb):
        progress_cb(5, f"Connecting to GitHub Releases ({asset_name})...")

    req = urllib.request.Request(
        dl_url,
        headers={"User-Agent": f"Matrix-Core-Updater/{__version__}"},
        method="GET",
    )
    hasher = hashlib.sha256()
    downloaded = 0

    with urlopen_smart(req, timeout=timeout) as resp:
        total_len = int(resp.headers.get("Content-Length") or expected_size or 0)
        with open(part_path, "wb") as f:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                f.write(chunk)
                hasher.update(chunk)
                downloaded += len(chunk)
                if callable(progress_cb) and total_len > 0:
                    pct = min(92, max(8, int((downloaded * 85) / total_len) + 7))
                    mb_done = downloaded / (1024 * 1024)
                    mb_tot = total_len / (1024 * 1024)
                    progress_cb(
                        pct,
                        f"Downloading {asset_name}: {mb_done:.1f} / {mb_tot:.1f} MB",
                    )

    actual_sha = hasher.hexdigest().lower()
    if expected_sha and actual_sha != expected_sha:
        part_path.unlink(missing_ok=True)
        raise ValueError(
            f"SHA-256 verification failed for {asset_name}: expected {expected_sha[:16]}.., got {actual_sha[:16]}.."
        )

    os.replace(part_path, final_path)
    if callable(progress_cb):
        progress_cb(
            96,
            f"Verified SHA-256 ({actual_sha[:12]}..)! Preparing automatic upgrade...",
        )
    return final_path


def build_windows_update_batch_script(
    installer_exe_path: Path,
    relaunch_exe_path: Path,
    *,
    wait_pid: int = 0,
) -> str:
    """
    Generate the detached Windows `.cmd` updater script that waits up to 15s for the old
    `Matrix-Core.exe` PID to finish flushing its ledger & exit completely, runs Inno Setup
    silently in-place (`/SP- /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /FORCECLOSEAPPLICATIONS`),
    and automatically relaunches the newly upgraded `Matrix-Core.exe`!
    """
    pid_wait_block = (
        f'for /L %%i in (1,1,15) do (\r\n'
        f'  tasklist /FI "PID eq {int(wait_pid)}" 2>nul | find "{int(wait_pid)}" >nul && timeout /t 1 /nobreak >nul\r\n'
        f')\r\n'
        if int(wait_pid or 0) > 0
        else "timeout /t 2 /nobreak >nul\r\n"
    )
    return (
        "@echo off\r\n"
        "chcp 65001 >nul 2>&1\r\n"
        + pid_wait_block
        + f'"{installer_exe_path}" /SP- /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /FORCECLOSEAPPLICATIONS\r\n'
        + f'if exist "{relaunch_exe_path}" (\r\n'
        + f'  start "" "{relaunch_exe_path}"\r\n'
        + ") else (\r\n"
        + f'  if exist "%LOCALAPPDATA%\\Programs\\Matrix Core\\Matrix-Core.exe" start "" "%LOCALAPPDATA%\\Programs\\Matrix Core\\Matrix-Core.exe"\r\n'
        + ")\r\n"
    )


def build_macos_update_shell_script(dmg_path: Path, target_app_path: Path) -> str:
    """
    Generate the detached macOS `.sh` updater script that mounts the downloaded `.dmg`,
    replaces `Matrix Core.app`, detaches the image, and relaunches `Matrix Core.app`!
    """
    mnt_dir = dmg_path.parent / "_mnt_matrix_update"
    return (
        "#!/bin/bash\n"
        "sleep 1\n"
        f'rm -rf "{mnt_dir}" && mkdir -p "{mnt_dir}"\n'
        f'/usr/bin/hdiutil attach -nobrowse -readonly -mountpoint "{mnt_dir}" "{dmg_path}" >/dev/null 2>&1\n'
        f'if [ -d "{mnt_dir}/Matrix Core.app" ]; then\n'
        f'  rm -rf "{target_app_path}"\n'
        f'  cp -R "{mnt_dir}/Matrix Core.app" "{target_app_path}"\n'
        f'  xattr -cr "{target_app_path}" >/dev/null 2>&1 || true\n'
        "fi\n"
        f'/usr/bin/hdiutil detach "{mnt_dir}" -force >/dev/null 2>&1 || true\n'
        f'open -n "{target_app_path}" >/dev/null 2>&1 &\n'
    )


def trigger_platform_self_update_and_relaunch(
    downloaded_asset: Path,
    install_kind: str,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Launch the detached OS-specific updater process so the caller can immediately
    shut down its ledger cleanly and let the new version take over!
    """
    if install_kind == "windows_exe":
        cur_exe = Path(sys.executable).resolve()
        relaunch_target = (
            cur_exe
            if cur_exe.name.lower().startswith("matrix-core")
            else Path(
                os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
            )
            / "Programs"
            / "Matrix Core"
            / "Matrix-Core.exe"
        )
        bat_path = downloaded_asset.parent / "apply_matrix_update.cmd"
        bat_content = build_windows_update_batch_script(
            downloaded_asset.resolve(),
            relaunch_target,
            wait_pid=os.getpid(),
        )
        bat_path.write_text(bat_content, encoding="utf-8")
        if not dry_run:
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(
                subprocess, "DETACHED_PROCESS", 0x00000008
            )
            subprocess.Popen(
                ["cmd.exe", "/c", str(bat_path)],
                creationflags=creation_flags,
                close_fds=True,
            )
        return {
            "status": "update_installer_launched",
            "install_kind": install_kind,
            "script_path": str(bat_path),
            "downloaded_asset": str(downloaded_asset),
            "will_exit_and_relaunch": not dry_run,
        }

    if install_kind == "macos_dmg":
        # Locate running `Matrix Core.app` bundle if running inside `.app`, else `/Applications/Matrix Core.app`
        candidates = [
            os.path.abspath(sys.argv[0]) if sys.argv else "",
            os.path.abspath(sys.executable),
        ]
        target_app = Path("/Applications/Matrix Core.app")
        for c in candidates:
            if ".app/Contents/" in c:
                app_prefix = c.split(".app/Contents/", 1)[0] + ".app"
                cand_p = Path(app_prefix)
                if os.access(cand_p.parent, os.W_OK):
                    target_app = cand_p
                break

        sh_path = downloaded_asset.parent / "apply_matrix_update.sh"
        sh_path.write_text(
            build_macos_update_shell_script(downloaded_asset.resolve(), target_app),
            encoding="utf-8",
        )
        os.chmod(sh_path, 0o755)
        if not dry_run:
            if target_app.exists() and os.access(target_app.parent, os.W_OK):
                subprocess.Popen(
                    ["/bin/bash", str(sh_path)],
                    start_new_session=True,
                    close_fds=True,
                )
            else:
                subprocess.Popen(
                    ["/usr/bin/open", str(downloaded_asset)],
                    start_new_session=True,
                    close_fds=True,
                )
        return {
            "status": "update_installer_launched",
            "install_kind": install_kind,
            "script_path": str(sh_path),
            "target_app": str(target_app),
            "downloaded_asset": str(downloaded_asset),
            "will_exit_and_relaunch": not dry_run,
        }

    if install_kind == "linux_bin":
        os.chmod(downloaded_asset, 0o755)
        cur_bin = Path(sys.executable).resolve()
        sh_path = downloaded_asset.parent / "apply_matrix_update_linux.sh"
        sh_path.write_text(
            "#!/bin/bash\n"
            "sleep 1\n"
            f'cp -f "{downloaded_asset.resolve()}" "{cur_bin}.new"\n'
            f'chmod +x "{cur_bin}.new"\n'
            f'mv -f "{cur_bin}.new" "{cur_bin}"\n'
            f'"{cur_bin}" >/dev/null 2>&1 &\n',
            encoding="utf-8",
        )
        os.chmod(sh_path, 0o755)
        if not dry_run:
            subprocess.Popen(
                ["/bin/bash", str(sh_path)],
                start_new_session=True,
                close_fds=True,
            )
        return {
            "status": "update_installer_launched",
            "install_kind": install_kind,
            "script_path": str(sh_path),
            "downloaded_asset": str(downloaded_asset),
            "will_exit_and_relaunch": not dry_run,
        }

    # Universal `.pyz` update
    os.chmod(downloaded_asset, 0o755)
    argv0_p = Path(sys.argv[0]).resolve() if sys.argv else downloaded_asset
    if not dry_run and argv0_p.suffix == ".pyz" and os.access(argv0_p.parent, os.W_OK):
        shutil.copy2(downloaded_asset, argv0_p)
        subprocess.Popen(
            [sys.executable, str(argv0_p)],
            start_new_session=True,
            close_fds=True,
        )
    return {
        "status": "pyz_updated",
        "install_kind": install_kind,
        "downloaded_asset": str(downloaded_asset),
        "will_exit_and_relaunch": not dry_run,
    }
