#!/usr/bin/env python3
"""Procedural cel-shaded 90s-anime textures & skies for the DBZ Boltgun mod.

Technique: tileable value noise -> quantize into 3-4 tone bands -> map to a hand-picked
anime palette -> black ink lines where bands change (cel outline) -> optional decals.
Outputs PNGs into pk3/textures/ (names <= 8 chars, usable as walls AND flats in GZDoom).
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), "..", "pk3", "textures")
INK = (16, 12, 24)
rng = np.random.default_rng(1989)


def value_noise(size, cells, seed):
    """Tileable smooth value noise in [0,1]."""
    r = np.random.default_rng(seed)
    g = r.random((cells, cells))
    xs = np.linspace(0, cells, size, endpoint=False)
    i0 = np.floor(xs).astype(int); f = xs - i0
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % cells
    a = g[np.ix_(i0, i0)]; b = g[np.ix_(i0, i1)]
    c = g[np.ix_(i1, i0)]; d = g[np.ix_(i1, i1)]
    fx = f[None, :]; fy = f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(size, seed, octaves=(4, 8, 16), weights=(0.6, 0.3, 0.1)):
    n = sum(w * value_noise(size, c, seed + i) for i, (c, w) in enumerate(zip(octaves, weights)))
    n -= n.min(); n /= max(n.max(), 1e-6)
    return n


def cel(noise, palette, thresholds, ink=True):
    """Band the noise and colourize; draw ink where band index changes."""
    bands = np.digitize(noise, thresholds)
    pal = np.array(palette, dtype=np.uint8)
    img = pal[np.clip(bands, 0, len(pal) - 1)]
    if ink:
        e = (bands != np.roll(bands, 1, 0)) | (bands != np.roll(bands, 1, 1))
        img[e] = INK
    return img


def save(name, arr):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(arr.astype(np.uint8), "RGB").save(os.path.join(OUT, name + ".png"))


def ink_rect(d, box, fill, w=2):
    d.rectangle(box, fill=fill, outline=INK, width=w)


def to_img(arr):
    return Image.fromarray(arr.astype(np.uint8), "RGB")


# ---------------------------------------------------------------- textures
def ground(name, pal, seed, size=64, th=(0.35, 0.55, 0.75), ink=False, octaves=(4, 8, 16)):
    """Floors: no ink (keeps distant floors calm); walls pass ink=True for bold cel outlines."""
    save(name, cel(fbm(size, seed, octaves), pal, th, ink))


def city_wall():
    im = to_img(cel(fbm(128, 11), [(214, 196, 160), (232, 218, 186), (244, 236, 210)], (0.4, 0.7)))
    d = ImageDraw.Draw(im)
    for y in (12, 76):
        for x in (10, 74):
            ink_rect(d, (x, y, x + 44, y + 40), (90, 160, 220))
            d.line((x + 4, y + 6, x + 18, y + 6), fill=(220, 240, 255), width=3)
            d.line((x + 22, y, x + 22, y + 40), fill=INK, width=2)
    d.line((0, 0, 127, 0), fill=INK, width=2); d.line((0, 64, 127, 64), fill=(150, 130, 100), width=2)
    im.save(os.path.join(OUT, "DBCITY1.png"))


def metal(name, base, seed, rivets=True, stripe=None):
    im = to_img(cel(fbm(64, seed, (2, 4, 8)), [tuple(max(0, c - 30) for c in base), base,
                                                tuple(min(255, c + 30) for c in base)], (0.3, 0.75)))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=INK, width=2)
    d.line((0, 31, 63, 31), fill=INK, width=2)
    if rivets:
        for x, y in ((5, 5), (58, 5), (5, 26), (58, 26), (5, 36), (58, 36), (5, 58), (58, 58)):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(230, 230, 230), outline=INK)
    if stripe:
        d.rectangle((0, 40, 63, 50), fill=stripe, outline=INK, width=2)
    im.save(os.path.join(OUT, name + ".png"))


def rra_wall():
    metal("DBRRA1", (150, 40, 40), 21, stripe=(240, 240, 240))
    im = Image.open(os.path.join(OUT, "DBRRA1.png")); d = ImageDraw.Draw(im)
    # stylized ribbon emblem
    d.polygon([(22, 8), (42, 8), (36, 18), (42, 28), (22, 28), (28, 18)], fill=(220, 30, 40), outline=INK)
    im.save(os.path.join(OUT, "DBRRA1.png"))


def tech():
    metal("DBTECH1", (70, 80, 100), 31)
    im = Image.open(os.path.join(OUT, "DBTECH1.png")); d = ImageDraw.Draw(im)
    for i, y in enumerate((8, 16, 44, 52)):
        d.rectangle((10, y, 30 + i * 6, y + 4), fill=(60, 230, 240), outline=INK)
    d.rectangle((40, 6, 56, 22), fill=(20, 30, 40), outline=INK, width=2)
    d.line((42, 18, 47, 12, 50, 16, 54, 9), fill=(120, 255, 140), width=1)
    im.save(os.path.join(OUT, "DBTECH1.png"))


def door():
    im = Image.new("RGB", (64, 128), (120, 125, 135)); d = ImageDraw.Draw(im)
    ink_rect(d, (0, 0, 63, 127), (125, 130, 140), 3)
    for y in range(0, 128, 16):
        d.line((3, y, 60, y), fill=(95, 100, 110), width=1)
    for i in range(-8, 8):
        d.polygon([(i * 12, 100), (i * 12 + 6, 100), (i * 12 + 30, 124), (i * 12 + 24, 124)], fill=(240, 200, 30))
    d.rectangle((0, 98, 63, 126), outline=INK, width=2)
    ink_rect(d, (24, 30, 40, 60), (220, 40, 40))
    im.save(os.path.join(OUT, "DBDOOR1.png"))


def gate():
    im = Image.new("RGB", (64, 128), (60, 20, 20)); d = ImageDraw.Draw(im)
    for x in range(4, 64, 12):
        d.rectangle((x, 0, x + 6, 127), fill=(200, 60, 50), outline=INK, width=2)
    d.rectangle((0, 50, 63, 62), fill=(240, 200, 30), outline=INK, width=2)
    d.text((8, 51), "LOCK", fill=INK)
    im.save(os.path.join(OUT, "DBGATE1.png"))


def switch(name, lit):
    metal(name, (90, 95, 110), 41, rivets=False)
    im = Image.open(os.path.join(OUT, name + ".png")); d = ImageDraw.Draw(im)
    ink_rect(d, (16, 16, 48, 48), (40, 40, 50), 2)
    col = (60, 255, 120) if lit else (255, 50, 40)
    d.ellipse((24, 24, 40, 40), fill=col, outline=INK, width=2)
    d.ellipse((28, 27, 33, 31), fill=(255, 255, 255))
    im.save(os.path.join(OUT, name + ".png"))


def exit_switch(name, lit):
    switch(name, lit)
    im = Image.open(os.path.join(OUT, name + ".png")); d = ImageDraw.Draw(im)
    d.rectangle((14, 2, 50, 13), fill=(30, 200, 60) if lit else (200, 30, 30), outline=INK)
    d.text((19, 2), "EXIT", fill=(255, 255, 255))
    im.save(os.path.join(OUT, name + ".png"))


def fence():
    im = Image.new("RGB", (64, 64), (90, 90, 95)); d = ImageDraw.Draw(im)
    for i in range(-4, 8):
        d.polygon([(i * 16, 0), (i * 16 + 8, 0), (i * 16 + 40, 63), (i * 16 + 32, 63)], fill=(240, 190, 20))
    d.rectangle((0, 0, 63, 63), outline=INK, width=2)
    im.save(os.path.join(OUT, "DBFENCE.png"))


def tank():
    im = Image.new("RGB", (64, 128), (20, 40, 50)); d = ImageDraw.Draw(im)
    ink_rect(d, (0, 0, 63, 14), (110, 115, 125)); ink_rect(d, (0, 113, 63, 127), (110, 115, 125))
    ink_rect(d, (6, 15, 57, 112), (60, 210, 200))
    for y in range(20, 110, 14):
        d.ellipse((18 + (y % 20), y, 24 + (y % 20), y + 6), fill=(200, 255, 250), outline=INK)
    d.ellipse((22, 50, 42, 70), fill=(60, 120, 110), outline=INK, width=2)   # silhouette head
    d.rectangle((24, 70, 40, 100), fill=(60, 120, 110), outline=INK, width=2)
    im.save(os.path.join(OUT, "DBTANK.png"))


def arrow_floor():
    im = to_img(cel(fbm(64, 51), [(70, 70, 75), (85, 85, 90)], (0.5,)))
    d = ImageDraw.Draw(im)
    d.polygon([(32, 6), (54, 30), (40, 30), (40, 58), (24, 58), (24, 30), (10, 30)], fill=(250, 200, 30), outline=INK)
    im.save(os.path.join(OUT, "DBARROW.png"))


def asphalt():
    im = to_img(cel(fbm(64, 61, (8, 16, 32)), [(55, 55, 62), (70, 70, 78), (82, 82, 90)], (0.35, 0.7), ink=False))
    d = ImageDraw.Draw(im)
    d.rectangle((29, 4, 35, 28), fill=(245, 245, 240)); d.rectangle((29, 36, 35, 60), fill=(245, 245, 240))
    im.save(os.path.join(OUT, "DBASPH.png"))


def vent():
    im = Image.new("RGB", (64, 64), (60, 60, 70)); d = ImageDraw.Draw(im)
    for r, c in ((30, (40, 120, 255)), (22, (80, 200, 255)), (14, (200, 245, 255))):
        d.ellipse((32 - r, 32 - r, 32 + r, 32 + r), fill=c, outline=INK, width=2)
    im.save(os.path.join(OUT, "DBVENT.png"))


def lift():
    metal("DBLIFT", (110, 110, 60), 71, stripe=(30, 30, 30))


def crate():
    im = Image.new("RGB", (64, 64), (230, 230, 225)); d = ImageDraw.Draw(im)
    ink_rect(d, (1, 1, 62, 62), (235, 235, 230), 3)
    d.ellipse((18, 18, 46, 46), fill=(250, 120, 30), outline=INK, width=3)
    d.text((24, 26), "CC", fill=INK)
    im.save(os.path.join(OUT, "DBCRATE.png"))


# ---------------------------------------------------------------- skies
def sky(name, top, bottom, mountains, beams=0, seed=0, stars=False):
    W, H = 1024, 256
    r = np.random.default_rng(seed)
    t = np.linspace(0, 1, H)[:, None, None]
    grad = (np.array(top)[None, None] * (1 - t) + np.array(bottom)[None, None] * t)
    arr = np.repeat(grad, W, axis=1).astype(np.uint8)
    im = Image.fromarray(arr, "RGB"); d = ImageDraw.Draw(im)
    if stars:
        for _ in range(250):
            x, y = r.integers(0, W), r.integers(0, H // 2)
            d.point((x, y), fill=(255, 255, 230))
    # anime clouds: flat ovals with ink outline
    for _ in range(14):
        cx, cy = r.integers(0, W), r.integers(20, 120)
        for k in range(4):
            w, h = r.integers(40, 90), r.integers(16, 30)
            ox = cx + k * 30
            for wrap in (-W, 0, W):
                d.ellipse((ox - w + wrap, cy - h, ox + w + wrap, cy + h), fill=(250, 250, 255), outline=INK, width=2)
    # beam clashes on the horizon ("big battle" backdrop)
    for i in range(beams):
        x = r.integers(0, W); y = r.integers(90, 150)
        col = [(255, 230, 60), (90, 200, 255), (255, 80, 200)][i % 3]
        d.line((x, y, x + r.integers(120, 260), y + r.integers(-30, 30)), fill=col, width=7)
        d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=(255, 255, 255), outline=col, width=4)
    # mountain silhouettes (tileable)
    mh = fbm(W, seed + 7, (8, 16, 32), (0.6, 0.3, 0.1))[0]
    for x in range(W):
        top_y = int(H - 40 - mh[x] * 90)
        d.line((x, top_y, x, H), fill=mountains)
        d.point((x, top_y), fill=INK); d.point((x, top_y + 1), fill=INK)
    im.save(os.path.join(OUT, name + ".png"))


def main():
    os.makedirs(OUT, exist_ok=True)
    ground("DBGRND1", [(172, 144, 100), (184, 156, 110), (196, 168, 122), (206, 180, 134)], 1)
    ground("DBWASTE", [(120, 100, 70), (140, 118, 84), (160, 138, 100)], 2, th=(0.4, 0.7))
    ground("DBGRASS", [(40, 130, 50), (60, 160, 60), (90, 190, 80), (130, 210, 100)], 3)
    ground("DBRCAN1", [(150, 55, 40), (178, 72, 48), (205, 100, 62), (226, 135, 85)], 4, 128, (0.3, 0.5, 0.72), True, (6, 12, 24))
    ground("DBRFLR", [(150, 70, 45), (180, 95, 60), (205, 125, 80)], 5, th=(0.4, 0.7))
    ground("DBPAVE", [(180, 175, 165), (200, 195, 185), (215, 210, 200)], 6, th=(0.45, 0.75))
    ground("DBFLR1", [(70, 75, 85), (85, 90, 100), (100, 105, 115)], 7, th=(0.45, 0.75))
    ground("DBSTEP", [(200, 190, 60), (230, 210, 70)], 8, th=(0.5,))
    city_wall(); metal("DBMETL1", (120, 125, 135), 9); rra_wall(); tech(); door(); gate()
    switch("SW1DBZ", False); switch("SW2DBZ", True); exit_switch("SW1EXIT", False); exit_switch("SW2EXIT", True)
    fence(); tank(); arrow_floor(); asphalt(); vent(); lift(); crate()
    sky("DBSKY1", (70, 140, 230), (190, 225, 255), (90, 120, 150), beams=2, seed=1)      # West City day
    sky("DBSKY2", (230, 110, 60), (255, 200, 120), (120, 40, 30), beams=4, seed=2)       # Red canyon dusk
    sky("DBSKY3", (20, 10, 50), (140, 40, 70), (40, 20, 40), beams=9, seed=3, stars=True)  # Citadel siege night
    sky("DBSKY4", (0, 0, 10), (40, 20, 80), (30, 30, 60), beams=6, seed=4, stars=True)   # Orbital spire
    print("textures:", len(os.listdir(OUT)))


if __name__ == "__main__":
    main()
