#!/usr/bin/env python3
"""Cut the HUD art (raw_sprites/user/hud.png, a 1344x756 mock-up) into usable pieces.

Only the bottom console and the two small top readouts are used: the full-screen frame, the dragon
ball row and the painted crosshair would cover the view. Every painted number/blip is wiped so the
game can draw live values on top (coordinates below are in the mock-up's pixels; hud.zs uses them too).
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRC = os.path.join(ROOT, "raw_sprites", "user", "hud.png")
OUT = os.path.join(ROOT, "pk3", "graphics")

BAR_Y = 580          # bottom console starts here
WIPE = [             # (x0, y0, x1, y1) regions whose painted contents get replaced by live values
    (284, 637, 405, 686),    # KI percentage
    (234, 703, 401, 729),    # KI lightning bar
    (627, 652, 784, 697),    # power level digits
    (612, 716, 663, 740),    # "RAGE" label (becomes DASH)
    (665, 721, 795, 736),    # rage bar
    (906, 638, 1002, 673),   # health value
    (912, 709, 1000, 737),   # armour value
    (1066, 621, 1236, 646),  # ammo text
    (66, 62, 312, 116),      # top-left box text
    (1033, 60, 1279, 116),   # top-right box text
]
RADAR = (101, 657, 56)   # centre x, y, radius of the radar glass


def fill_color(a, x0, y0, x1, y1):
    """Typical background colour of a box: the darkest common colour along its inner border."""
    ring = np.concatenate([a[y0, x0:x1], a[y1 - 1, x0:x1], a[y0:y1, x0], a[y0:y1, x1 - 1]])
    lum = ring.mean(1)
    dark = ring[lum <= np.percentile(lum, 40)]
    return np.median(dark, 0).astype(np.uint8)


def main():
    im = np.asarray(Image.open(SRC).convert("RGB")).copy()
    for x0, y0, x1, y1 in WIPE:
        im[y0:y1, x0:x1] = fill_color(im, x0, y0, x1, y1)
    # radar: paint out the baked-in blips (anything clearly red/yellow inside the glass)
    cx, cy, r = RADAR
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
    disc = (xx - cx) ** 2 + (yy - cy) ** 2 < r * r
    a = im.astype(int)
    blip = disc & (a[..., 0] > a[..., 1] * 0.9) & (a[..., 0] > 90)
    green = np.median(im[disc & ~blip], 0).astype(np.uint8)
    grow = blip.copy()
    for _ in range(2):
        g = grow.copy(); g[1:] |= grow[:-1]; g[:-1] |= grow[1:]; g[:, 1:] |= grow[:, :-1]; g[:, :-1] |= grow[:, 1:]
        grow = g & disc
    im[grow] = green
    img = Image.fromarray(im)
    os.makedirs(OUT, exist_ok=True)
    img.crop((0, BAR_Y, 1344, 756)).save(os.path.join(OUT, "HUDBAR.png"))
    img.crop((52, 50, 326, 128)).save(os.path.join(OUT, "HUDTL.png"))
    img.crop((1019, 48, 1293, 128)).save(os.path.join(OUT, "HUDTR.png"))
    print("hud art: HUDBAR, HUDTL, HUDTR")


if __name__ == "__main__":
    main()
