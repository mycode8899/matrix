"""
Build Official Matrix Core Release Artifacts (`Matrix-Core-V{version}.pyz` + `SHA256SUMS-V{version}.txt`).
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import sys
import tempfile
import zipapp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from matrix import __version__


def build_release(out_dir: Path | None = None, ver_override: str | None = None) -> tuple[Path, Path]:
    repo_root = Path(__file__).resolve().parent.parent
    dist = out_dir or (repo_root / "dist")
    dist.mkdir(parents=True, exist_ok=True)

    ver_clean = (ver_override or __version__).lstrip("vV")
    pyz_name = f"Matrix-Core-V{ver_clean}.pyz"
    pyz_path = dist / pyz_name

    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()
        shutil.copytree(
            repo_root / "matrix",
            stage / "matrix",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        zipapp.create_archive(
            stage,
            target=pyz_path,
            interpreter="/usr/bin/env python3",
            main="matrix.cli:main",
        )

    pyz_path.chmod(0o755)
    sha256_hex = hashlib.sha256(pyz_path.read_bytes()).hexdigest()
    sums_path = dist / f"SHA256SUMS-V{ver_clean}.txt"
    sums_path.write_text(f"{sha256_hex}  {pyz_name}\n", encoding="utf-8")
    return pyz_path, sums_path


if __name__ == "__main__":
    arg_ver = sys.argv[1] if len(sys.argv) > 1 else None
    pyz, sums = build_release(ver_override=arg_ver)
    print(f"Built {pyz} ({pyz.stat().st_size} bytes)")
    print(sums.read_text(encoding="utf-8").strip())
