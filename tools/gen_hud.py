#!/usr/bin/env python3
"""Off-center weapon viewmodels, ki-jab fist, item sprites, HUD self-portraits and codec portraits."""
import os, math
from PIL import Image, ImageDraw
from gen_sprites import Cv, export, sh, rgba, INK, BRIGHTMAPS, ROOT, SPR, BM
from sprite_tools import add_outline, save_with_grab

GFX = os.path.join(ROOT, "graphics")
GLOVE = (70, 50, 40); SLEEVE = (165, 145, 100)


# ------------------------------------------------------------------ viewmodels
def place_psprite(cv, name, angle, at, outline=True):
    """Rotate the side-on gun so the barrel aims up-left, park it bottom-right, write psprite offsets."""
    big = cv.rotated(angle, (cv.im.width // 2, cv.im.height // 2), pad=60)
    screen = Cv(400, 260)
    at = (at[0] - 60, at[1] - 60)
    screen.im.alpha_composite(big.im, at); screen.gl.paste(big.gl, at, big.gl)
    screen.im = screen.im.crop((0, 0, 400, 222)); screen.gl = screen.gl.crop((0, 0, 400, 222))
    # psprite: screen X = -leftoffset, Y = 32 - topoffset  (WEAPONTOP = 32)
    export(screen, name, outline, offsets=lambda b: (-b[0], 32 - b[1]))


def hand(cv, x, y):
    cv.poly([(x - 4, y), (x + 22, y - 4), (x + 60, y + 60), (x + 20, y + 70)], SLEEVE)
    cv.rect((x - 2, y + 26, x + 30, y + 34), (220, 30, 40))                       # red ribbon cuff
    cv.d.rounded_rectangle((x - 8, y - 12, x + 22, y + 12), 5, fill=rgba(GLOVE), outline=INK)
    for k in range(3):
        cv.line([(x - 6, y - 5 + k * 6), (x + 6, y - 5 + k * 6)], sh(GLOVE, .6))


def flash(cv, x, y, col, r=16):
    pts = []
    for k in range(12):
        a = k / 12 * math.tau; rr = r if k % 2 == 0 else r * .45
        pts.append((x + math.cos(a) * rr * 1.4, y + math.sin(a) * rr))
    cv.poly(pts, col, True, False)
    cv.ell((x - r * .4, y - r * .4, x + r * .4, y + r * .4), (255, 255, 255), True, False)


def buster(f):
    cv = Cv(200, 120)
    cv.rect((24, 50, 70, 60), (90, 92, 104)); cv.rect((24, 52, 70, 54), (140, 145, 160), ol=False)
    cv.d.rounded_rectangle((62, 40, 160, 66), 6, fill=rgba((150, 40, 45)), outline=INK)
    cv.rect((70, 42, 150, 48), (190, 70, 70), ol=False)
    cv.rect((86, 33, 124, 40), (90, 230, 255), True)
    cv.poly([(122, 64), (150, 64), (160, 104), (134, 104)], (60, 60, 70))
    hand(cv, 140, 82)
    if f == "B": flash(cv, 18, 55, (90, 230, 255))
    return cv


def carbine(f):
    cv = Cv(220, 120)
    cv.rect((6, 50, 70, 60), (80, 82, 92))
    for x in range(14, 66, 10): cv.rect((x, 47, x + 5, 63), (60, 62, 72))
    cv.d.rounded_rectangle((64, 36, 190, 68), 6, fill=rgba((215, 180, 70)), outline=INK)
    cv.rect((72, 38, 180, 46), (240, 210, 110), ol=False); cv.rect((150, 46, 190, 66), sh((215, 180, 70), .8), ol=False)
    cv.rect((104, 66, 126, 96), (255, 230, 80), True); cv.rect((104, 66, 126, 70), (90, 90, 100))
    cv.poly([(62, 66), (78, 66), (74, 86), (60, 86)], (60, 60, 70))
    cv.poly([(150, 66), (172, 66), (182, 104), (160, 104)], (60, 60, 70))
    hand(cv, 166, 84)
    if f in ("B", "C"): flash(cv, 4, 55, (255, 230, 80), 14 if f == "B" else 10)
    return cv


def dodon(f):
    cv = Cv(230, 130)
    pump = 14 if f == "C" else 0
    for y in (40, 54):
        cv.rect((2, y, 100, y + 11), (70, 70, 80)); cv.rect((2, y + 2, 100, y + 4), (130, 130, 145), ol=False)
    for x in (16, 36, 56, 76):
        cv.rect((x, 36, x + 7, 69), (255, 150, 40), True)
    cv.d.rounded_rectangle((96, 32, 200, 74), 8, fill=rgba((110, 30, 35)), outline=INK)
    cv.rect((104, 34, 194, 42), (160, 50, 55), ol=False)
    cv.rect((40 + pump, 68, 92 + pump, 80), (60, 45, 40))
    cv.poly([(166, 72), (192, 72), (204, 112), (178, 112)], (50, 40, 36))
    hand(cv, 186, 92)
    if f == "B": flash(cv, 0, 52, (255, 170, 60), 22)
    return cv


def galick(f):
    cv = Cv(240, 130)
    lvl = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 3}[f]
    cv.d.rounded_rectangle((14, 30, 200, 80), 18, fill=rgba((80, 70, 100)), outline=INK)
    cv.rect((24, 34, 190, 44), (120, 110, 150), ol=False)
    for i, x in enumerate((40, 70, 100, 130)):
        lit = i < lvl + 1
        cv.rect((x, 28, x + 10, 82), (220, 120, 255) if lit else (110, 70, 140), lit)
    cv.ell((4, 34, 30, 76), (200, 90, 255), True); cv.ell((10, 44, 22, 66), (255, 230, 255), True, False)
    cv.poly([(170, 78), (196, 78), (206, 116), (180, 116)], (50, 45, 60))
    hand(cv, 190, 96)
    if f in ("C", "D"):
        r = 10 if f == "C" else 16
        cv.ell((14 - r, 55 - r, 14 + r, 55 + r), (220, 120, 255), True, False); cv.ell((14 - r // 2, 55 - r // 2, 14 + r // 2, 55 + r // 2), (255, 255, 255), True, False)
    if f == "E": flash(cv, 10, 55, (220, 120, 255), 28)
    return cv


def spirit(f):
    cv = Cv(240, 140)
    cv.d.rounded_rectangle((34, 30, 206, 92), 10, fill=rgba((230, 232, 240)), outline=INK)
    cv.rect((40, 76, 200, 84), (220, 30, 40), ol=False); cv.rect((160, 34, 200, 92), (200, 202, 215), ol=False)
    cv.rect((84, 38, 140, 72), (40, 70, 100)); cv.ell((96, 42, 128, 70), (90, 200, 255), True)
    cv.ell((104, 49, 118, 63), (255, 255, 255), True, False)
    for x in (92, 104, 116, 128): cv.line([(x, 38), (x, 72)], (200, 210, 220))
    cv.ell((2, 26, 46, 96), (140, 150, 170)); cv.ell((10, 36, 38, 86), (40, 60, 90))
    if f == "A": cv.ell((14, 44, 34, 78), (90, 200, 255), True)
    cv.poly([(170, 90), (198, 90), (208, 128), (182, 128)], (60, 60, 70))
    hand(cv, 192, 108)
    if f == "B": flash(cv, 24, 61, (90, 200, 255), 30)
    return cv


WEAPONS = [  # sprite, painter, frames, rotation, paste position
    ("DZW1", buster, "AB", -14, (190, 112)),
    ("DZW2", carbine, "ABC", -14, (160, 108)),
    ("DZW3", dodon, "ABC", -12, (150, 104)),
    ("DZW4", galick, "ABCDE", -12, (140, 98)),
    ("DZW5", spirit, "AB", -12, (140, 96)),
]


def kijab():
    for f, (x, y, glow) in dict(A=(20, 170, False), B=(70, 112, True), C=(40, 150, False)).items():
        cv = Cv(400, 260)
        cv.poly([(x - 30, y + 30), (x + 10, y + 10), (x + 40, y + 120), (x - 20, y + 130)], SLEEVE)
        cv.rect((x - 24, y + 36, x + 22, y + 46), (60, 220, 255) if glow else (220, 30, 40))
        if glow:
            cv.ell((x - 30, y - 34, x + 46, y + 38), (90, 220, 255), True, False); cv.ell((x - 14, y - 18, x + 30, y + 22), (230, 250, 255), True, False)
        cv.d.rounded_rectangle((x - 18, y - 22, x + 26, y + 20), 8, fill=rgba(GLOVE), outline=INK)
        for k in range(4): cv.line([(x - 14 + k * 10, y - 20), (x - 14 + k * 10, y - 8)], sh(GLOVE, .55))
        cv.im = cv.im.crop((0, 0, 400, 222)); cv.gl = cv.gl.crop((0, 0, 400, 222))
        export(cv, "DZKJ" + f + "0", offsets=lambda b: (-b[0], 32 - b[1]))


# ------------------------------------------------------------------ items
def items():
    cv = Cv(40, 32); cv.d.rounded_rectangle((4, 8, 34, 30), 4, fill=rgba((245, 245, 240)), outline=INK)
    cv.rect((16, 12, 22, 26), (220, 30, 40), ol=False); cv.rect((12, 16, 26, 22), (220, 30, 40), ol=False); cv.rect((4, 8, 34, 11), (200, 200, 200))
    export(cv, "DZH1A0")
    for i in range(2):
        cv = Cv(24, 24); cv.ell((6, 8 - i, 18, 16 - i), (110, 200, 70), True); cv.ell((8, 9 - i, 12, 12 - i), (200, 255, 160), True, False)
        export(cv, "DZH2" + "AB"[i] + "0")
    for i in range(2):
        cv = Cv(20, 24); cv.d.rounded_rectangle((6, 4 + i, 13, 20 + i), 3, fill=rgba((90, 220, 255)), outline=INK); cv.g.rectangle((6, 4 + i, 13, 20 + i), 255)
        cv.rect((6, 11 + i, 13, 13 + i), (240, 240, 240), ol=False)
        export(cv, "DZH3" + "AB"[i] + "0")
    for name, body, trim in (("DZR1", (170, 150, 105), (220, 30, 40)), ("DZR2", (240, 240, 235), (240, 200, 60))):
        cv = Cv(48, 40)
        cv.poly([(8, 6), (40, 6), (36, 36), (12, 36)], body); cv.ell((2, 2, 16, 14), trim); cv.ell((32, 2, 46, 14), trim)
        cv.rect((18, 6, 30, 10), sh(body, .6)); cv.poly([(20, 16), (28, 16), (26, 20), (28, 24), (20, 24), (22, 20)], trim)
        export(cv, name + "A0")
    for name, col, n in (("DZM1", (255, 230, 80), 3), ("DZM2", (230, 60, 40), 5), ("DZM3", (200, 90, 255), 2), ("DZM4", (90, 200, 255), 1)):
        cv = Cv(48, 32)
        cv.rect((4, 16, 44, 30), (70, 72, 82))
        for k in range(n):
            x = 8 + k * (34 // max(1, n)); w = max(6, 30 // max(1, n) - 3)
            cv.rect((x, 4, x + w, 18), col, True); cv.rect((x, 4, x + w, 7), (240, 240, 240), ol=False)
        export(cv, name + "A0")
    cv = Cv(24, 24); cv.d.polygon([(12, 2), (22, 12), (12, 22), (2, 12)], fill=rgba((255, 255, 255), 255)); cv.g.polygon([(12, 2), (22, 12), (12, 22), (2, 12)], fill=255)
    export(cv, "DZFLA0", outline=False)


# ------------------------------------------------------------------ portraits
def face(helmet, look="C", mood="idle", size=40):
    cv = Cv(size, size); c = size // 2
    cv.rect((0, 0, size - 1, size - 1), (20, 50, 60) if helmet else (50, 30, 40), ol=False)
    skin = (240, 200, 160)
    cv.rect((c - 9, 30, c + 9, 40), SLEEVE if helmet else (90, 110, 100))
    cv.ell((c - 10, 8, c + 10, 34), skin)
    if helmet:
        cv.d.pieslice((c - 13, 2, c + 13, 30), 180, 360, fill=rgba((120, 125, 120)), outline=INK)
        cv.rect((c - 13, 15, c + 13, 18), (90, 95, 90))
        cv.poly([(c - 3, 6), (c + 3, 6), (c + 2, 9), (c + 3, 12), (c - 3, 12), (c - 2, 9)], (220, 30, 40))
    else:
        cv.poly([(c - 12, 16), (c - 13, 6), (c - 7, 9), (c - 5, 2), (c, 7), (c + 4, 1), (c + 7, 8), (c + 13, 5), (c + 12, 16), (c, 12)], (90, 55, 30))
        cv.rect((c - 11, 13, c + 11, 15), (60, 220, 255))
        cv.poly([(c + 11, 13), (c + 17, 18), (c + 15, 20), (c + 10, 15)], (60, 220, 255))
    dx = {"L": -2, "C": 0, "R": 2}[look]
    if mood == "dead":
        for ex in (c - 5, c + 5):
            cv.line([(ex - 2, 19), (ex + 2, 23)]); cv.line([(ex + 2, 19), (ex - 2, 23)])
    elif mood == "ouch":
        for ex in (c - 5, c + 5):
            cv.line([(ex - 3, 21), (ex + 2, 22)], w=1)
    else:
        for ex in (c - 5, c + 5):
            cv.rect((ex - 2, 19, ex + 2, 23), (255, 255, 255), ol=False); cv.rect((ex + dx - 1, 20, ex + dx, 22), INK[:3], ol=False)
        brow = 1 if mood in ("grit", "ouch") else 0
        cv.line([(c - 8, 17 + brow), (c - 3, 18 - brow)]); cv.line([(c + 3, 18 - brow), (c + 8, 17 + brow)])
    if mood == "grit":
        cv.rect((c - 4, 27, c + 4, 30), (255, 255, 255)); cv.line([(c - 4, 28), (c + 4, 28)])
    elif mood == "smirk":
        cv.line([(c - 3, 28), (c + 2, 28)]); cv.line([(c + 2, 28), (c + 5, 26)])
    elif mood in ("ouch", "dead"):
        cv.ell((c - 3, 26, c + 3, 31), (120, 20, 20))
    else:
        cv.line([(c - 3, 28), (c + 3, 28)])
    return cv.im


def crack(level, size=40):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line([(8, 4), (13, 10), (10, 14), (15, 19)], fill=INK, width=1)
    d.ellipse((24, 22, 30, 26), fill=(170, 40, 50, 230))
    if level >= 2:
        d.line([(30, 3), (26, 9), (31, 13)], fill=INK, width=1); d.ellipse((9, 25, 15, 30), fill=(170, 40, 50, 230))
        d.line([(14, 31), (12, 37)], fill=(170, 40, 50, 230), width=2)
    return im


def codec(kind, size=44):
    cv = Cv(size, size); c = size // 2
    cv.rect((0, 0, size - 1, size - 1), (16, 40, 48), ol=False)
    for y in range(0, size, 3): cv.line([(0, y), (size, y)], (24, 56, 64))
    if kind == "TERM":
        cv.rect((6, 8, 38, 34), (20, 30, 25)); [cv.rect((9, 11 + k * 5, 9 + (20 + k * 7) % 27, 13 + k * 5), (90, 255, 130), ol=False) for k in range(4)]
        return cv.im
    if kind == "RADIO":
        cv.ell((c - 8, c - 8, c + 8, c + 8), (60, 220, 255)); cv.ell((c - 3, c - 3, c + 3, c + 3), (255, 255, 255)); return cv.im
    spec = dict(BLACK=((200, 160, 120), (40, 40, 50), "cap", (220, 30, 40)), KOVAC=((230, 190, 150), (120, 125, 120), "helmet", None),
                MIRA=((240, 205, 170), (140, 60, 30), "hair", (60, 220, 255)), R7=((240, 200, 160), None, None, None),
                ANDR=((220, 215, 205), (235, 235, 235), "cap", (255, 60, 60)), GEN=((190, 150, 230), (40, 30, 50), "horns", (255, 60, 200)))[kind]
    if kind == "R7":
        return face(True, size=size)
    skin, hc, style, acc = spec
    cv.rect((c - 12, 34, c + 12, 44), (60, 60, 70)); cv.ell((c - 11, 10, c + 11, 38), skin)
    if style == "cap":
        cv.rect((c - 13, 6, c + 13, 14), hc); cv.rect((c - 15, 13, c + 15, 16), sh(hc)); cv.rect((c - 3, 7, c + 3, 12), acc)
    elif style == "helmet":
        cv.d.pieslice((c - 14, 4, c + 14, 32), 180, 360, fill=rgba(hc), outline=INK)
    elif style == "hair":
        cv.d.pieslice((c - 13, 6, c + 13, 30), 180, 360, fill=rgba(hc), outline=INK); cv.rect((c - 12, 15, c + 12, 17), acc)
        cv.rect((c - 13, 16, c - 9, 34), hc)
    elif style == "horns":
        for s_ in (-1, 1): cv.poly([(c + s_ * 5, 12), (c + s_ * 13, 2), (c + s_ * 9, 15)], hc)
    eye = acc if kind in ("ANDR", "GEN") else INK[:3]
    for ex in (c - 5, c + 5): cv.rect((ex - 2, 22, ex + 1, 24), eye, ol=False)
    if kind == "BLACK": cv.rect((c - 7, 28, c + 7, 30), (60, 40, 30), ol=False)
    if kind == "KOVAC": cv.line([(c + 3, 15), (c + 8, 27)], (170, 40, 50))
    cv.line([(c - 3, 31), (c + 3, 31)])
    return cv.im


def save_gfx(im, name, outline=False):
    os.makedirs(GFX, exist_ok=True)
    (add_outline(im) if outline else im).save(os.path.join(GFX, name + ".png"))


def main():
    for name, fn, frames, ang, at in WEAPONS:
        for f in frames:
            place_psprite(fn(f), name + f + "0", ang, at)
    kijab(); items()
    for h, tag in ((True, "H"), (False, "N")):
        for look in "LCR":
            save_gfx(face(h, look), f"PF{tag}{look}")
        for mood, k in (("grit", "G"), ("smirk", "S"), ("ouch", "O"), ("dead", "D")):
            save_gfx(face(h, "C", mood), f"PF{tag}{k}")
    save_gfx(crack(1), "PFCRK1"); save_gfx(crack(2), "PFCRK2")
    for k in ("BLACK", "KOVAC", "MIRA", "R7", "TERM", "RADIO", "ANDR", "GEN"):
        save_gfx(codec(k), "CP" + k)
    with open(os.path.join(ROOT, "gldefs.brightmaps"), "a") as f:
        for n in sorted(BRIGHTMAPS):
            f.write(f'brightmap sprite {n} {{ map "brightmaps/{n}.png" }}\n')
    print("viewmodels/items/portraits done; extra brightmaps:", len(BRIGHTMAPS))


if __name__ == "__main__":
    main()
