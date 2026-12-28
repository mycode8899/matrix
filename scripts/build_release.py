"""
Build Official Matrix Core Release Artifacts (`matrix-core-v0.1.1.pyz` + `SHA256SUMS.txt`).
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


def build_release(out_dir: Path | None = None) -> tuple[Path, Path]:
    repo_root = Path(__file__).resolve().parent.parent
    dist = out_dir or (repo_root / "dist")
    dist.mkdir(parents=True, exist_ok=True)

    pyz_name = f"matrix-core-v{__version__}.pyz"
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
    sums_path = dist / "SHA256SUMS.txt"
    sums_path.write_text(f"{sha256_hex}  {pyz_name}\n", encoding="utf-8")
    return pyz_path, sums_path


if __name__ == "__main__":
    pyz, sums = build_release()
    print(f"Built {pyz} ({pyz.stat().st_size} bytes)")
    print(sums.read_text(encoding="utf-8").strip())
