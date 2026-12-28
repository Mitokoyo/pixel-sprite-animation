#!/usr/bin/env python3
"""
Pixel Sprite Sheet Audit & Utility Tool (zero external Python dependencies; uses magick or ffmpeg/ffprobe).

Subcommands:
  pick-bg   Measure concept art min RGB distance & collision count against #00FF00 / #FF00FF / #0000FF.
  raw       Audit a raw 2K sprite sheet (4x4 or 2x2): corner purity, cell margins, edge clips, cross-cell bleed, y1 baseline.
  crop-ref  Crop 1 single clean cell from an approved anchor sheet to serve as a single-frame reference.
  png       Audit processed RGBA PNG(s) for hard binary alpha (semi_alpha==0) and chroma spill (spill==0).
"""

from __future__ import annotations

import argparse
import math
import shutil
import struct
import subprocess
import zlib
from pathlib import Path


def find_bin(name: str) -> str | None:
    p = shutil.which(name)
    if p:
        return p
    for d in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"):
        cand = Path(d) / name
        if cand.exists():
            return str(cand)
    return None


MAGICK = find_bin("magick")
FFMPEG = find_bin("ffmpeg")
FFPROBE = find_bin("ffprobe")


def load_rgba(path: Path) -> tuple[int, int, bytes]:
    if MAGICK:
        wh = subprocess.check_output([MAGICK, "identify", "-format", "%w %h", str(path)], text=True).split()
        w, h = int(wh[0]), int(wh[1])
        raw = subprocess.check_output([MAGICK, str(path), "-depth", "8", "rgba:-"])
        return w, h, raw
    if FFMPEG and FFPROBE:
        wh = (
            subprocess.check_output(
                [FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(path)],
                text=True,
            )
            .strip()
            .split("x")
        )
        w, h = int(wh[0]), int(wh[1])
        raw = subprocess.check_output([FFMPEG, "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgba", "-"])
        return w, h, raw
    raise RuntimeError("Neither ImageMagick `magick` nor `ffmpeg`/`ffprobe` was found in PATH.")


def save_png(path: Path, w: int, h: int, rgba: bytes | bytearray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    stride = w * 4
    rows = [b"\x00" + bytes(rgba[y * stride : (y + 1) * stride]) for y in range(h)]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b"")
    path.write_bytes(data)


def is_bg_pixel(r: int, g: int, b: int, bg: str) -> bool:
    if bg == "green":
        return g >= 130 and (g - max(r, b)) >= 52
    if bg == "magenta":
        return r >= 165 and b >= 155 and (min(r, b) - g) >= 55
    if bg == "blue":
        return b >= 145 and (b - max(r, g)) >= 55
    raise ValueError(f"Unknown bg mode: {bg}")


def cmd_pick_bg(args: argparse.Namespace) -> None:
    path = Path(args.image).expanduser().resolve()
    w, h, raw = load_rgba(path)
    targets = {
        "green (#00FF00)": (0, 255, 0),
        "magenta (#FF00FF)": (255, 0, 255),
        "blue (#0000FF)": (0, 0, 255),
    }
    fg_count = 0
    min_dist = {k: 999.0 for k in targets}
    close_140 = {k: 0 for k in targets}
    for i in range(0, len(raw), 4):
        r, g, b, a = raw[i], raw[i + 1], raw[i + 2], raw[i + 3]
        if a < 128:
            continue
        fg_count += 1
        for k, (tr, tg, tb) in targets.items():
            d = math.sqrt((r - tr) ** 2 + (g - tg) ** 2 + (b - tb) ** 2)
            if d < min_dist[k]:
                min_dist[k] = d
            if d < 140.0:
                close_140[k] += 1

    print(f"IMAGE: {path.name} ({w}x{h}, opaque_px={fg_count})")
    ranked = sorted(targets.keys(), key=lambda k: (close_140[k], -min_dist[k]))
    for idx, k in enumerate(ranked):
        pct = (close_140[k] / fg_count * 100.0) if fg_count else 0.0
        tag = "  <-- RECOMMENDED" if idx == 0 else ""
        print(f"  {k:18s} | min_dist={min_dist[k]:5.1f} | near<140={close_140[k]:6d} ({pct:5.2f}%){tag}")


def cmd_raw(args: argparse.Namespace) -> None:
    path = Path(args.sheet).expanduser().resolve()
    w, h, raw = load_rgba(path)
    g = args.grid
    cw, ch = w // g, h // g
    stride = w * 4

    def px(x: int, y: int) -> tuple[int, int, int]:
        o = y * stride + x * 4
        return raw[o], raw[o + 1], raw[o + 2]

    corners = [px(2, 2), px(w - 3, 2), px(2, h - 3), px(w - 3, h - 3)]
    print(f"SHEET: {path.name} ({w}x{h}, {g}x{g} cell={cw}x{ch}, bg={args.bg})")
    print(f"CORNERS RGB: {corners}")

    # Check cross-cell bleed along internal grid seams
    h_bleed, v_bleed = [], []
    for row in range(1, g):
        y = row * ch
        hits = sum(1 for x in range(w) if not is_bg_pixel(*px(x, y), args.bg) and not is_bg_pixel(*px(x, y - 1), args.bg))
        if hits > 0:
            h_bleed.append((row, hits))
    for col in range(1, g):
        x = col * cw
        hits = sum(1 for y in range(h) if not is_bg_pixel(*px(x, y), args.bg) and not is_bg_pixel(*px(x - 1, y), args.bg))
        if hits > 0:
            v_bleed.append((col, hits))
    print(f"SEAM BLEED: H={h_bleed} V={v_bleed}")

    y1s = []
    for idx in range(g * g):
        r0, c0 = divmod(idx, g)
        x_off, y_off = c0 * cw, r0 * ch
        xmin, ymin, xmax, ymax = cw, ch, -1, -1
        fg = 0
        top_clip = bot_clip = left_clip = right_clip = 0
        for ly in range(ch):
            row_base = (y_off + ly) * stride + x_off * 4
            for lx in range(cw):
                o = row_base + lx * 4
                if not is_bg_pixel(raw[o], raw[o + 1], raw[o + 2], args.bg):
                    fg += 1
                    if lx < xmin: xmin = lx
                    if lx > xmax: xmax = lx
                    if ly < ymin: ymin = ly
                    if ly > ymax: ymax = ly
                    if ly == 0: top_clip += 1
                    if ly == ch - 1: bot_clip += 1
                    if lx == 0: left_clip += 1
                    if lx == cw - 1: right_clip += 1
        if fg == 0:
            print(f"  F{idx+1:02d} (idx {idx:2d}): EMPTY!")
            continue
        y1s.append(ymax)
        cov = fg / (cw * ch) * 100.0
        clips = []
        if top_clip: clips.append(f"T={top_clip}px")
        if bot_clip: clips.append(f"B={bot_clip}px")
        if left_clip: clips.append(f"L={left_clip}px")
        if right_clip: clips.append(f"R={right_clip}px")
        clip_str = f" CLIP[{','.join(clips)}]" if clips else ""
        print(
            f"  F{idx+1:02d} (idx {idx:2d}): L={xmin:3d} R={cw-1-xmax:3d} T={ymin:3d} B={ch-1-ymax:3d} "
            f"| h={ymax-ymin+1:3d} y1={ymax:3d} cov={cov:4.1f}%{clip_str}"
        )
    if y1s:
        print(f"FOOT BASELINE y1: min={min(y1s)} max={max(y1s)} span={max(y1s)-min(y1s)}px")


def cmd_crop_ref(args: argparse.Namespace) -> None:
    path = Path(args.sheet).expanduser().resolve()
    w, h, raw = load_rgba(path)
    g = args.grid
    cw, ch = w // g, h // g
    r0, c0 = divmod(args.index, g)
    x_off, y_off = c0 * cw, r0 * ch
    out = bytearray(cw * ch * 4)
    for ly in range(ch):
        src_o = ((y_off + ly) * w + x_off) * 4
        dst_o = ly * cw * 4
        out[dst_o : dst_o + cw * 4] = raw[src_o : src_o + cw * 4]
    out_path = Path(args.output).expanduser().resolve()
    save_png(out_path, cw, ch, out)
    print(f"CROPPED F{args.index+1:02d} (idx {args.index}) -> {out_path} ({cw}x{ch}, {out_path.stat().st_size}B)")


def audit_one_png(path: Path, bg: str | None) -> bool:
    w, h, raw = load_rgba(path)
    semi = 0
    spill = 0
    opaque = 0
    stride = w * 4

    def is_trans(x: int, y: int) -> bool:
        if x < 0 or y < 0 or x >= w or y >= h:
            return True
        return raw[y * stride + x * 4 + 3] == 0

    for y in range(h):
        row_o = y * stride
        for x in range(w):
            o = row_o + x * 4
            r, g, b, a = raw[o], raw[o + 1], raw[o + 2], raw[o + 3]
            if 0 < a < 255:
                semi += 1
            elif a == 255:
                opaque += 1
                if bg and (is_trans(x - 1, y) or is_trans(x + 1, y) or is_trans(x, y - 1) or is_trans(x, y + 1)):
                    if bg == "green" and g >= 140 and (g - max(r, b)) >= 55:
                        spill += 1
                    elif bg == "magenta" and r >= 175 and b >= 165 and (min(r, b) - g) >= 60:
                        spill += 1
                    elif bg == "blue" and b >= 165 and (b - max(r, g)) >= 75:
                        spill += 1
    ok = semi == 0 and spill == 0
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {path.name:28s} | {w}x{h} | opaque={opaque:6d} | semi={semi} | spill={spill}")
    return ok


def cmd_png(args: argparse.Namespace) -> None:
    target = Path(args.path).expanduser().resolve()
    files = sorted(target.glob("*.png")) if target.is_dir() else [target]
    all_ok = True
    for f in files:
        if not audit_one_png(f, args.bg):
            all_ok = False
    if not all_ok:
        raise SystemExit(1)


def main() -> None:
    p = argparse.ArgumentParser(description="Pixel sprite-sheet QA & utility tool.")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_bg = sub.add_parser("pick-bg", help="Recommend anti-collision chroma-key color from concept art.")
    p_bg.add_argument("--image", required=True)
    p_bg.set_defaults(func=cmd_pick_bg)

    p_raw = sub.add_parser("raw", help="Audit raw 2K sprite sheet margins, clips, bleed, and foot baseline.")
    p_raw.add_argument("--sheet", required=True)
    p_raw.add_argument("--grid", type=int, choices=[2, 4], default=4)
    p_raw.add_argument("--bg", choices=["green", "magenta", "blue"], default="green")
    p_raw.set_defaults(func=cmd_raw)

    p_crop = sub.add_parser("crop-ref", help="Crop 1 single cell from an anchor sheet as a single-frame reference.")
    p_crop.add_argument("--sheet", required=True)
    p_crop.add_argument("--grid", type=int, choices=[2, 4], default=4)
    p_crop.add_argument("--index", type=int, default=0, help="0-based cell index (0 = F1)")
    p_crop.add_argument("--output", required=True)
    p_crop.set_defaults(func=cmd_crop_ref)

    p_png = sub.add_parser("png", help="Verify processed RGBA PNG(s) have semi_alpha=0 and spill=0.")
    p_png.add_argument("--path", required=True)
    p_png.add_argument("--bg", choices=["green", "magenta", "blue"], default=None)
    p_png.set_defaults(func=cmd_png)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
