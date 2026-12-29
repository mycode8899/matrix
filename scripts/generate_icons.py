"""
CLI Wrapper for Matrix Multi-Resolution `.ico` & `.png` Icon Generation.
"""

from __future__ import annotations

from pathlib import Path
import sys

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from matrix.icon_assets import build_matrix_ico as build_ico, encode_matrix_png as encode_png  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    ico_dst = Path(args[0]) if args else Path("dist/matrix.ico")
    png_dst = Path(args[1]) if len(args) > 1 else ico_dst.with_suffix(".png")
    built = build_ico(ico_dst, png_dst)
    print(f"Generated Matrix icons: {built} ({built.stat().st_size} bytes) & {png_dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
