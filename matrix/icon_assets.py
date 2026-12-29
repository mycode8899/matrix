"""
Pure-Python Zero-Dependency Matrix Application Icon Renderer (`matrix/icon_assets.py`).

Bundled directly inside the `matrix` package so `Matrix Core` can set its native window
titlebar icon (`tk.PhotoImage(data=...)`) across Windows, macOS, and Linux, and generate
multi-resolution `.ico` files during packaging without Pillow or external binaries.
"""

from __future__ import annotations

import base64
import math
from pathlib import Path
import struct
import zlib


def render_matrix_rgba(size: int) -> bytes:
    """Render an anti-aliased cybernetic emerald Matrix 'M' & glowing orb into PNG filter-0 rows."""
    rows: list[bytes] = []
    cx = (size - 1) / 2.0
    cy = (size - 1) / 2.0
    half = size / 2.0
    corner_r = size * 0.22

    for y in range(size):
        row = bytearray()
        row.append(0)  # PNG filter type 0
        ny = (y - cy) / half
        for x in range(size):
            nx = (x - cx) / half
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
            rad = math.hypot(nx, ny)
            glow = math.exp(-3.4 * rad * rad)
            r = int(5 + 14 * glow)
            g = int(14 + 62 * glow)
            b = int(10 + 44 * glow)

            if -2.2 <= dist_box <= -0.4:
                r, g, b = 18, 128, 88

            stroke = max(0.095, 1.8 / max(16, size))
            in_m = False
            if -0.46 <= ny <= 0.46:
                if abs(nx + 0.40) <= stroke or abs(nx - 0.40) <= stroke:
                    in_m = True
                if -0.40 <= nx <= 0.0:
                    target_y = -0.44 + (nx + 0.40) * (0.58 / 0.40)
                    if abs(ny - target_y) <= stroke * 1.15:
                        in_m = True
                elif 0.0 < nx <= 0.40:
                    target_y = 0.14 - nx * (0.58 / 0.40)
                    if abs(ny - target_y) <= stroke * 1.15:
                        in_m = True

            if in_m:
                t = ny + 0.5
                r = int(28 + 30 * t)
                g = int(238 - 35 * t)
                b = int(162 + 78 * t)

            row.extend(
                (
                    max(0, min(255, r)),
                    max(0, min(255, g)),
                    max(0, min(255, b)),
                    alpha,
                )
            )
        rows.append(bytes(row))
    return b"".join(rows)


def encode_matrix_png(size: int = 64) -> bytes:
    raw = render_matrix_rgba(size)

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw, level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def matrix_icon_png_base64(size: int = 64) -> str:
    return base64.b64encode(encode_matrix_png(size)).decode("ascii")


def build_matrix_ico(
    out_ico_path: str | Path, out_png_path: str | Path | None = None
) -> Path:
    sizes = (16, 32, 48, 64, 256)
    png_blobs = [encode_matrix_png(s) for s in sizes]

    out_p = Path(out_ico_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = bytearray()
    for s, blob in zip(sizes, png_blobs):
        w_byte = 0 if s >= 256 else s
        h_byte = 0 if s >= 256 else s
        entries.extend(
            struct.pack("<BBBBHHII", w_byte, h_byte, 0, 0, 1, 32, len(blob), offset)
        )
        offset += len(blob)

    out_p.write_bytes(header + bytes(entries) + b"".join(png_blobs))
    if out_png_path is not None:
        png_p = Path(out_png_path)
        png_p.parent.mkdir(parents=True, exist_ok=True)
        png_p.write_bytes(png_blobs[-1])
    return out_p
