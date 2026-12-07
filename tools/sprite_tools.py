#!/usr/bin/env python3
"""Sprite pipeline: slice /raw_sprites/ sheets -> anime palette + black outline -> GZDoom PNGs with grAb offsets.

Usage:
  python3 tools/sprite_tools.py                 # process every raw_sprites/*.png that has a matching .txt spec
Spec file raw_sprites/<sheet>.txt:  first line "SPRT 64 64"  (4-char sprite name, frame w, h)
  then one line per frame: "<frameLetter><rotation> <col> <row>"   e.g.  "A1 0 0"
Sheets without a spec are skipped.  Helpers are importable for procedural sprites (Milestone 2/3).
"""
import os, struct, zlib, glob
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "raw_sprites")
OUT = os.path.join(HERE, "..", "pk3", "sprites")
INK = (16, 12, 24, 255)


def add_outline(im):
    """1px black ink outline around opaque pixels."""
    a = np.array(im.convert("RGBA"))
    alpha = a[..., 3] > 0
    grow = alpha.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        grow |= np.roll(np.roll(alpha, dy, 0), dx, 1)
    edge = grow & ~alpha
    a[edge] = INK
    return Image.fromarray(a, "RGBA")


def quantize(im, colors=24):
    rgba = im.convert("RGBA")
    alpha = rgba.split()[3]
    q = rgba.convert("RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT).convert("RGBA")
    q.putalpha(alpha)
    return q


def crop_to_content(im, pad=2):
    bbox = im.getbbox()
    if not bbox:
        return im
    l, t, r, b = bbox
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def save_with_grab(im, path, xoff, yoff):
    """Write PNG and inject a 'grAb' chunk (GZDoom sprite offsets) right after IHDR."""
    im.save(path)
    data = open(path, "rb").read()
    body = b"grAb" + struct.pack(">ii", xoff, yoff)
    chunk = struct.pack(">I", 8) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    ihdr_end = 8 + 8 + 13 + 4
    open(path, "wb").write(data[:ihdr_end] + chunk + data[ihdr_end:])


def export_sprite(im, name, outline=True, colors=24):
    """Bottom-center offsets: actor feet sit on the floor."""
    im = crop_to_content(im)
    im = quantize(im, colors)
    if outline:
        im = add_outline(im)
    os.makedirs(OUT, exist_ok=True)
    save_with_grab(im, os.path.join(OUT, name + ".png"), im.width // 2, im.height - 1)


def process_sheets():
    n = 0
    for sheet in glob.glob(os.path.join(RAW, "*.png")):
        spec = os.path.splitext(sheet)[0] + ".txt"
        if not os.path.exists(spec):
            continue
        lines = [l.split() for l in open(spec) if l.strip() and not l.startswith("#")]
        sprt, fw, fh = lines[0][0], int(lines[0][1]), int(lines[0][2])
        src = Image.open(sheet).convert("RGBA")
        for fr, col, row in lines[1:]:
            tile = src.crop((int(col) * fw, int(row) * fh, (int(col) + 1) * fw, (int(row) + 1) * fh))
            export_sprite(tile, sprt + fr); n += 1
    print("sprites from raw sheets:", n)


if __name__ == "__main__":
    process_sheets()
