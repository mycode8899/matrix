"""
Pure-Python Zero-Dependency Multi-Resolution Icon Generator (`scripts/generate_icons.py`).

Generates a crisp dark-obsidian & emerald-glow Matrix icon as both `.png` and multi-size
Windows `.ico` (`16x16`, `32x32`, `48x48`, `64x64`, `256x256`) using ONLY Python's
standard library (`struct`, `zlib`, `math`).
"""

from __future__ import annotations

import math
from pathlib import Path
import struct
import sys
import zlib


def _render_rgba_icon(size: int) -> bytes:
    """Render an anti-aliased cybernetic emerald Matrix 'M' & glowing core orb into RGBA rows."""
    rows: list[bytes] = []
    cx = (size - 1) / 2.0
    cy = (size - 1) / 2.0
    half = size / 2.0
    corner_r = size * 0.22

    for y in range(size):
        row = bytearray()
        row.append(0)  # PNG filter type 0 (None)
        ny = (y - cy) / half  # [-1, 1]
        for x in range(size):
            nx = (x - cx) / half  # [-1, 1]

            # Rounded-square SDF mask
            qx = abs(x - cx) - (half - corner_r)
            qy = abs(y - cy) - (half - corner_r)
            dist_box = (
                math.hypot(max(qx, 0.0), max(qy, 0.0))
                + min(max(qx, qy), 0.0)
                - corner_r
            )
            if dist_box > 0.8:
                row.extend((0, 0, 0, 0))
                continue

            alpha = int(max(0.0, min(1.0, 0.8 - dist_box)) * 255)

            # Deep obsidian background with radial emerald core glow
            rad = math.hypot(nx, ny)
            glow = math.exp(-3.4 * rad * rad)
            r = int(5 + 14 * glow)
            g = int(14 + 62 * glow)
            b = int(10 + 44 * glow)

            # Outer subtle emerald border ring
            if -2.2 <= dist_box <= -0.4:
                r, g, b = 18, 128, 88

            # Crisp vector 'M' glyph in normalized coordinates [-0.52, 0.52]
            stroke = max(0.095, 1.8 / max(16, size))
            in_m = False
            if -0.46 <= ny <= 0.46:
                # Left & Right vertical pillars of 'M'
                if abs(nx + 0.40) <= stroke or abs(nx - 0.40) <= stroke:
                    in_m = True
                # Left & Right inner diagonals meeting at center (0.0, 0.14)
                if -0.40 <= nx <= 0.0:
                    target_y = -0.44 + (nx + 0.40) * (0.58 / 0.40)
                    if abs(ny - target_y) <= stroke * 1.15:
                        in_m = True
                elif 0.0 < nx <= 0.40:
                    target_y = 0.14 - nx * (0.58 / 0.40)
                    if abs(ny - target_y) <= stroke * 1.15:
                        in_m = True

            if in_m:
                # Bright emerald-to-cyan gradient glyph
                t = (ny + 0.5)
                r = int(28 + 30 * t)
                g = int(238 - 35 * t)
                b = int(162 + 78 * t)

            row.extend((max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), alpha))
        rows.append(bytes(row))
    return b"".join(rows)


def encode_png(size: int) -> bytes:
    raw = _render_rgba_icon(size)

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)  # 8-bit RGBA
    idat = zlib.compress(raw, level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def build_ico(out_ico_path: str | Path, out_png_path: str | Path | None = None) -> Path:
    sizes = (16, 32, 48, 64, 256)
    png_blobs = [encode_png(s) for s in sizes]

    out_p = Path(out_ico_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = bytearray()
    for s, blob in zip(sizes, png_blobs):
        w_byte = 0 if s >= 256 else s
        h_byte = 0 if s >= 256 else s
        entries.extend(
            struct.pack(
                "<BBBBHHII",
                w_byte,
                h_byte,
                0,
                0,
                1,
                32,
                len(blob),
                offset,
            )
        )
        offset += len(blob)

    out_p.write_bytes(header + bytes(entries) + b"".join(png_blobs))
    if out_png_path is not None:
        png_p = Path(out_png_path)
        png_p.parent.mkdir(parents=True, exist_ok=True)
        png_p.write_bytes(png_blobs[-1])
    return out_p


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    ico_dst = Path(args[0]) if args else Path("dist/matrix.ico")
    png_dst = Path(args[1]) if len(args) > 1 else ico_dst.with_suffix(".png")
    built = build_ico(ico_dst, png_dst)
    print(f"Generated Matrix icons: {built} ({built.stat().st_size} bytes) & {png_dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
