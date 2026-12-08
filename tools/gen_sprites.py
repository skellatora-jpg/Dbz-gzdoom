#!/usr/bin/env python3
"""Procedural 90s-anime character & FX sprites (bold flat colours, black ink outlines, glow brightmaps).

Every character is drawn front-facing from a parametric humanoid rig, so one config = 13 frames:
  A-D walk, E wind-up, F attack (muzzle glow), G pain, H-L death (fall-over), M charge pose.
Glowing parts (scouters, eyes, ki) are tracked on a mask and exported as GZDoom brightmaps.
Real art dropped in /raw_sprites/ (see sprite_tools.py) overrides these by using the same names.
"""
import os, math
from PIL import Image, ImageDraw
from sprite_tools import add_outline, save_with_grab

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "pk3")
SPR = os.path.join(ROOT, "sprites")
BM = os.path.join(ROOT, "brightmaps")
INK = (16, 12, 24, 255)
BRIGHTMAPS = []


def sh(c, f=0.72):
    return tuple(int(v * f) for v in c[:3]) + (255,)


def rgba(c, a=255):
    return tuple(c[:3]) + (a,)


class Cv:
    def __init__(s, w, h):
        s.im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); s.gl = Image.new("L", (w, h), 0)
        s.d = ImageDraw.Draw(s.im); s.g = ImageDraw.Draw(s.gl)

    def rect(s, box, c, glow=False, ol=True):
        s.d.rectangle(box, fill=rgba(c), outline=INK if ol else None)
        if glow: s.g.rectangle(box, fill=255)

    def ell(s, box, c, glow=False, ol=True):
        s.d.ellipse(box, fill=rgba(c), outline=INK if ol else None)
        if glow: s.g.ellipse(box, fill=255)

    def poly(s, pts, c, glow=False, ol=True):
        s.d.polygon(pts, fill=rgba(c), outline=INK if ol else None)
        if glow: s.g.polygon(pts, fill=255)

    def line(s, pts, c=INK, w=1):
        s.d.line(pts, fill=rgba(c), width=w)

    def rotated(s, ang, center, pad=90):
        w, h = s.im.size
        o = Cv(w + 2 * pad, h + 2 * pad)
        o.im.paste(s.im, (pad, pad)); o.gl.paste(s.gl, (pad, pad))
        c = (center[0] + pad, center[1] + pad)
        o.im = o.im.rotate(ang, Image.NEAREST, center=c); o.gl = o.gl.rotate(ang, Image.NEAREST, center=c)
        return o


def export(cv, name, outline=True, offsets=None):
    """Crop, ink-outline, write sprite with bottom-centre offsets (+ brightmap when anything glows)."""
    bbox = cv.im.getbbox()
    if not bbox:
        return
    l, t, r, b = bbox
    box = (max(0, l - 1), max(0, t - 1), min(cv.im.width, r + 1), min(cv.im.height, b + 1))
    im = cv.im.crop(box); gl = cv.gl.crop(box)
    if outline:
        im = add_outline(im)
    os.makedirs(SPR, exist_ok=True); os.makedirs(BM, exist_ok=True)
    ox, oy = offsets(box) if offsets else (im.width // 2, im.height - 1)
    save_with_grab(im, os.path.join(SPR, name + ".png"), ox, oy)
    if gl.getbbox():
        Image.merge("RGB", (gl, gl, gl)).save(os.path.join(BM, name + ".png"))
        BRIGHTMAPS.append(name)


# ------------------------------------------------------------------ humanoid rig
W, H, CX, GY = 96, 88, 48, 84


def humanoid(c, pose):
    cv = Cv(W, H); cx = CX
    leg = pose.get("leg", 0); arm = pose.get("arm", c.get("idle_arm", "down"))
    hover = c.get("hover"); foot = GY - (9 if hover else 0)
    skin = c["skin"]; suit = c["suit"]; glowc = c.get("glow", (255, 230, 80))
    if c.get("cape"):
        cv.poly([(cx - 13, 30), (cx + 13, 30), (cx + 17, foot - 4), (cx - 17, foot - 4)], c["cape"])
    if c.get("hair") == "long":
        cv.rect((cx - 9, 13, cx + 9, 36), c["hairc"])
    if c.get("tail"):
        cv.poly([(cx + 7, 48), (cx + 15, 44), (cx + 17, 52), (cx + 9, 53)], (110, 70, 40))
    if hover:
        for sx in (-5, 5):
            cv.poly([(cx + sx - 4, foot), (cx + sx + 4, foot), (cx + sx, GY + 3 - (leg & 1) * 3)], (255, 170, 40), True, False)
            cv.poly([(cx + sx - 2, foot), (cx + sx + 2, foot), (cx + sx, GY - 3)], (255, 245, 170), True, False)
    # legs
    for side in (-1, 1):
        x0 = cx + side * 5 - 3
        bot = foot if leg == side else foot - (4 if leg == -side else 1)
        cv.rect((x0, 49, x0 + 6, bot - 5), c.get("pants", suit)); cv.rect((x0 + 4, 50, x0 + 5, bot - 6), sh(c.get("pants", suit)), ol=False)
        cv.rect((x0 - 1, bot - 6, x0 + 7, bot), c.get("boots", (240, 240, 230)))
    # torso
    cv.poly([(cx - 11, 30), (cx + 11, 30), (cx + 8, 50), (cx - 8, 50)], suit)
    if c.get("chest"):
        cv.poly([(cx - 8, 31), (cx + 8, 31), (cx + 6, 43), (cx - 6, 43)], c["chest"])
        cv.line([(cx, 32), (cx, 42)], sh(c["chest"])); cv.poly([(cx + 3, 32), (cx + 7, 32), (cx + 5, 42), (cx + 3, 42)], sh(c["chest"], .85), ol=False)
    if c.get("emblem"):
        cv.poly([(cx - 4, 34), (cx + 4, 34), (cx + 2, 37), (cx + 4, 40), (cx - 4, 40), (cx - 2, 37)], c["emblem"])
    cv.rect((cx - 8, 47, cx + 8, 50), c.get("belt", sh(suit, .6)))
    # arms
    sleeve = c.get("sleeve", suit); glove = c.get("gloves", (240, 240, 230))
    def arm_down(side):
        x = cx + side * 13
        cv.rect((x - 2, 31, x + 2, 45), sleeve); cv.ell((x - 3, 44, x + 3, 50), glove)
        if c.get("band") and side == -1:
            cv.rect((x - 3, 35, x + 3, 38), c["band"])
    def arm_up(side):
        x = cx + side * 14
        cv.rect((x - 2, 13, x + 2, 32), sleeve); cv.ell((x - 3, 8, x + 3, 14), glove)
    if arm == "down":
        arm_down(-1); arm_down(1)
    elif arm == "up":
        arm_up(-1); arm_up(1)
    elif arm == "aim":
        arm_down(-1)
        cv.poly([(cx + 11, 31), (cx + 15, 34), (cx + 5, 42), (cx + 1, 38)], sleeve)
        wc = c.get("weapon", glove)
        if pose.get("flash"):
            cv.ell((cx - 9, 29, cx + 9, 47), glowc, True, False); cv.ell((cx - 5, 33, cx + 5, 43), (255, 255, 255), True, False)
        else:
            cv.ell((cx - 4, 34, cx + 4, 42), wc); cv.ell((cx - 2, 36, cx + 2, 40), INK[:3])
    elif arm == "rifle":
        arm_down(-1); arm_down(1)
        cv.poly([(cx - 15, 45), (cx + 12, 33), (cx + 14, 37), (cx - 13, 49)], c.get("weapon", (60, 60, 70)))
    elif arm == "cup":
        cv.poly([(cx - 11, 31), (cx - 7, 33), (cx - 14, 46), (cx - 18, 43)], sleeve)
        cv.poly([(cx + 11, 31), (cx + 13, 35), (cx - 10, 47), (cx - 12, 43)], sleeve)
        r = pose.get("orb", 6)
        cv.ell((cx - 17 - r, 44 - r, cx - 17 + r, 44 + r), glowc, True, False)
        cv.ell((cx - 17 - r // 2, 44 - r // 2, cx - 17 + r // 2, 44 + r // 2), (255, 255, 255), True, False)
    if c.get("pads"):
        for side in (-1, 1):
            x = cx + side * 13; pw = c.get("padw", 6)
            cv.ell((x - pw, 25, x + pw, 34), c["pads"]); cv.line([(x - pw + 2, 31), (x + pw - 2, 31)], sh(c["pads"]))
    # head
    hs = c.get("head", 7)
    cv.ell((cx - hs, 14, cx + hs, 14 + hs * 2 + 1), skin)
    eye = c.get("eyes", INK[:3]); ey = 21
    for side in (-1, 1):
        cv.rect((cx + side * 3 - 1, ey, cx + side * 3, ey + 1), eye, glow=c.get("eyeglow", False), ol=False)
        cv.line([(cx + side * 5, ey - 3), (cx + side * 1, ey - 1)])
    if pose.get("mouth", "flat") == "open":
        cv.rect((cx - 2, 25, cx + 2, 27), (120, 20, 20))
    else:
        cv.line([(cx - 2, 26), (cx + 2, 26)])
    hair = c.get("hair"); hc = c.get("hairc", (20, 18, 28))
    if hair == "spiky":
        k = c.get("spike", 0)
        cv.poly([(cx - 8, 20), (cx - 13, 9), (cx - 7, 13), (cx - 7, 2 - k), (cx - 2, 10), (cx + 1, -k), (cx + 3, 10),
                 (cx + 9, 3 - k), (cx + 7, 13), (cx + 13, 10), (cx + 8, 20), (cx + 5, 16), (cx, 14), (cx - 5, 16)], hc)
    elif hair == "helmet":
        cv.d.pieslice((cx - hs - 2, 10, cx + hs + 2, 32), 180, 360, fill=rgba(hc), outline=INK)
        cv.rect((cx - hs - 2, 19, cx + hs + 2, 21), sh(hc))
        if c.get("visor"):
            cv.rect((cx - 6, 20, cx + 6, 24), c["visor"], glow=True)
    elif hair == "horns":
        for side in (-1, 1):
            cv.poly([(cx + side * 4, 16), (cx + side * 9, 6), (cx + side * 7, 17)], hc)
    elif hair in ("cap", "long"):
        cv.d.pieslice((cx - hs - 1, 11, cx + hs + 1, 29), 180, 360, fill=rgba(hc), outline=INK)
        if hair == "cap":
            cv.rect((cx - hs - 3, 18, cx + hs + 3, 20), c.get("capc", hc))
    elif hair == "band":
        cv.d.pieslice((cx - hs - 1, 11, cx + hs + 1, 29), 180, 360, fill=rgba(hc), outline=INK)
        cv.rect((cx - hs - 1, 17, cx + hs + 1, 19), c["band"])
    if c.get("scouter"):
        cv.rect((cx - 7, 19, cx - 1, 24), c["scouter"], glow=True); cv.ell((cx - 10, 18, cx - 7, 25), (235, 235, 235))
    if c.get("shield") and not pose.get("noshield"):
        cv.d.rounded_rectangle((cx - 17, 27, cx + 3, 66), 4, fill=rgba((90, 220, 255), 185), outline=INK)
        cv.g.rounded_rectangle((cx - 17, 27, cx + 3, 66), 4, fill=140)
        cv.line([(cx - 13, 31), (cx - 13, 60)], (220, 250, 255))
    return cv


def char_frames(name, c, draw=humanoid):
    foot = (CX, GY)
    poses = {
        "A": dict(leg=-1), "B": dict(leg=0), "C": dict(leg=1), "D": dict(leg=0),
        "E": dict(leg=0, arm="aim"), "F": dict(leg=0, arm="aim", flash=True),
        "M": dict(leg=0, arm="cup", orb=7),
    }
    if c.get("walk_arm"):
        for k in "ABCD":
            poses[k]["arm"] = c["walk_arm"]
    for k, p in poses.items():
        export(draw(c, p), name + k + "0")
    hurt = draw(c, dict(leg=0, arm="up", mouth="open", noshield=True))
    export(hurt.rotated(10, foot), name + "G0")
    for k, ang in zip("HIJK", (25, 50, 72, 90)):
        export(hurt.rotated(ang, foot), name + k + "0")
    export(hurt.rotated(90, foot), name + "L0")   # corpse


# ------------------------------------------------------------------ non-humanoids
def drone(c, pose):
    cv = Cv(W, H); cx, cy = CX, 60
    bob = 2 if pose.get("leg") else 0
    cv.poly([(cx - 22, cy - 6 + bob), (cx - 8, cy - 2), (cx - 8, cy + 3)], (90, 95, 110))
    cv.poly([(cx + 22, cy - 6 + bob), (cx + 8, cy - 2), (cx + 8, cy + 3)], (90, 95, 110))
    cv.ell((cx - 11, cy - 11, cx + 11, cy + 11), (150, 155, 170)); cv.ell((cx - 9, cy - 9, cx + 4, cy + 2), (190, 195, 205), ol=False)
    flash = pose.get("flash") or pose.get("arm") in ("aim", "cup")
    cv.ell((cx - 5, cy - 5, cx + 5, cy + 5), (255, 60, 50) if flash else (150, 30, 30), True)
    if flash:
        cv.ell((cx - 2, cy - 2, cx + 2, cy + 2), (255, 255, 255), True, False)
    cv.rect((cx - 3, cy + 10, cx + 3, cy + 14), (200, 40, 40))
    return cv


def mech(c, pose):
    cv = Cv(120, 110); cx, gy = 60, 106
    leg = pose.get("leg", 0)
    for side in (-1, 1):
        x = cx + side * 18; lift = 4 if leg == -side else 0
        cv.rect((x - 7, 62, x + 7, gy - 12 - lift), (110, 40, 40)); cv.rect((x - 10, gy - 12 - lift, x + 10, gy - lift), (70, 70, 80))
    cv.d.rounded_rectangle((cx - 30, 26, cx + 30, 66), 8, fill=rgba((170, 50, 45)), outline=INK)
    cv.rect((cx + 14, 30, cx + 28, 62), sh((170, 50, 45)), ol=False)
    cv.ell((cx - 14, 30, cx + 14, 54), (90, 220, 255), True); cv.ell((cx - 9, 33, cx + 2, 42), (220, 250, 255), True, False)
    cv.poly([(cx - 5, 56), (cx + 5, 56), (cx + 3, 60), (cx + 5, 64), (cx - 5, 64), (cx - 3, 60)], (240, 240, 240))
    for side in (-1, 1):                                    # shoulder missile pods
        x = cx + side * 40
        cv.rect((x - 9, 18, x + 9, 40), (80, 80, 92))
        for yy in (23, 33):
            for xx in (-4, 4):
                cv.ell((x + xx - 3, yy - 3, x + xx + 3, yy + 3), (255, 200, 60) if pose.get("flash") else (40, 40, 50), bool(pose.get("flash")))
    arm = pose.get("arm")                                   # gatling arm
    cv.rect((cx - 40, 42, cx - 32, 70), (80, 80, 92))
    if arm in ("aim", "cup"):
        cv.ell((cx - 46, 62, cx - 26, 82), (60, 60, 70))
        cv.ell((cx - 41, 67, cx - 31, 77), (255, 240, 120) if pose.get("flash") else INK[:3], bool(pose.get("flash")))
    else:
        cv.rect((cx - 41, 70, cx - 31, 90), (60, 60, 70))
    cv.rect((cx + 32, 42, cx + 40, 78), (80, 80, 92)); cv.ell((cx + 30, 76, cx + 42, 88), (60, 60, 70))
    return cv


def mech_frames(name):
    foot = (60, 106)
    for k, p in dict(A=dict(leg=-1), B=dict(), C=dict(leg=1), D=dict(), E=dict(arm="aim"),
                     F=dict(arm="aim", flash=True), M=dict(arm="cup")).items():
        export(mech({}, p), name + k + "0")
    base = mech({}, dict(arm="aim"))
    export(base.rotated(6, foot), name + "G0")
    for k, ang in zip("HIJKL", (8, 16, 28, 40, 55)):
        export(base.rotated(ang, foot), name + k + "0")


# ------------------------------------------------------------------ FX
def orb(name, r, col, frames=2, core=(255, 255, 255)):
    for i in range(frames):
        cv = Cv(r * 2 + 8, r * 2 + 8); c = r + 4; rr = r - (i % 2)
        cv.ell((c - rr - 2, c - rr - 2, c + rr + 2, c + rr + 2), sh(col, .7), True, False)
        cv.ell((c - rr, c - rr, c + rr, c + rr), col, True, False)
        k = max(1, rr * 5 // 9)
        cv.ell((c - k, c - k, c + k, c + k), core, True, False)
        export(cv, name + "AB"[i] + "0", outline=False, offsets=lambda b: (cv_w(b) // 2, cv_h(b) // 2))


def cv_w(b): return b[2] - b[0]
def cv_h(b): return b[3] - b[1]


def explosion(name="DZEX"):
    import random
    rnd = random.Random(5)
    for i, (r, cols) in enumerate([(10, [(255, 255, 255), (255, 240, 120)]), (18, [(255, 240, 120), (255, 170, 40)]),
                                   (26, [(255, 170, 40), (240, 90, 30)]), (30, [(240, 90, 30), (120, 60, 50)]),
                                   (32, [(90, 80, 90), (60, 55, 65)])]):
        cv = Cv(80, 80); c = 40
        pts = []
        for k in range(14):
            a = k / 14 * math.tau; rr = r * (1.0 if k % 2 else 0.62 + rnd.random() * .15)
            pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
        cv.poly(pts, cols[1], i < 4, False)
        cv.ell((c - r * .55, c - r * .55, c + r * .55, c + r * .55), cols[0], i < 4, False)
        export(cv, name + "ABCDE"[i] + "0", outline=(i >= 3), offsets=lambda b: (cv_w(b) // 2, cv_h(b) // 2))


def smoke_spark():
    for i, r in enumerate((6, 9, 12)):
        cv = Cv(40, 40)
        g = 150 - i * 30
        cv.ell((20 - r, 20 - r, 20 + r, 20 + r), (g, g, g + 10), ol=False); cv.ell((20 - r // 2, 18 - r // 2, 20 + r // 3, 18 + r // 3), (g + 40, g + 40, g + 50), ol=False)
        export(cv, "DZSM" + "ABC"[i] + "0", offsets=lambda b: (cv_w(b) // 2, cv_h(b) // 2))
    for i, r in enumerate((4, 7, 9)):
        cv = Cv(32, 32)
        pts = []
        for k in range(8):
            a = k / 8 * math.tau; rr = r if k % 2 == 0 else r * .35
            pts.append((16 + math.cos(a) * rr, 16 + math.sin(a) * rr))
        cv.poly(pts, (255, 250, 200) if i < 2 else (255, 190, 80), True, False)
        export(cv, "DZSK" + "ABC"[i] + "0", outline=False, offsets=lambda b: (cv_w(b) // 2, cv_h(b) // 2))


def aura(name, col):
    for i in range(3):
        cv = Cv(96, 110); cx = 48
        pts = [(cx - 30, 108)]
        n = 9
        for k in range(n):
            x = cx - 30 + (k + .5) * 60 / n
            tip = 14 + ((k * 37 + i * 23) % 30) + abs(k - n // 2) * 8
            pts += [(x - 3, 60 + abs(k - n // 2) * 4), (x, tip), (x + 3, 60 + abs(k - n // 2) * 4)]
        pts.append((cx + 30, 108))
        cv.d.polygon(pts, fill=rgba(col, 120)); cv.g.polygon(pts, fill=255)
        inner = [(cx + (x - cx) * .6, 108 - (108 - y) * .7) for x, y in pts]
        cv.d.polygon(inner, fill=rgba(tuple(min(255, v + 90) for v in col), 150))
        export(cv, name + "ABC"[i] + "0", outline=False)


def shock_seg():
    cv = Cv(40, 24)
    cv.d.pieslice((2, 4, 38, 40), 180, 360, fill=rgba((255, 120, 220)), outline=None); cv.g.pieslice((2, 4, 38, 40), 180, 360, fill=255)
    cv.d.pieslice((9, 11, 31, 33), 180, 360, fill=rgba((255, 240, 255)))
    cv.im = cv.im.crop((0, 0, 40, 22)); cv.gl = cv.gl.crop((0, 0, 40, 22))
    export(cv, "DZSWA0", outline=False)


def pickup(name, body, cell, long=40):
    cv = Cv(64, 32)
    cv.poly([(6, 12), (6 + long, 12), (6 + long, 18), (22, 18), (20, 27), (12, 27), (13, 18), (6, 18)], body)
    cv.rect((6 + long, 13, 10 + long, 17), (60, 60, 70)); cv.rect((16, 9, 30, 12), cell, True)
    export(cv, name + "A0")


# ------------------------------------------------------------------ roster
SK = (240, 200, 160)
ROSTER = {
    "DZSC": dict(skin=(150, 200, 130), suit=(40, 55, 130), chest=(236, 236, 226), pads=(240, 225, 170), hair="helmet",
                 hairc=(110, 60, 150), scouter=(90, 255, 130), glow=(255, 70, 210), weapon=(200, 200, 210)),
    "DZHV": dict(skin=(240, 150, 70), suit=(90, 40, 120), chest=(236, 236, 226), pads=(240, 225, 170), hair="horns",
                 hairc=(250, 240, 220), scouter=(255, 70, 60), glow=(255, 230, 70), hover=True),
    "DZSB": dict(skin=(90, 190, 70), suit=(60, 150, 50), pants=(60, 150, 50), boots=(40, 110, 40), gloves=(40, 110, 40),
                 head=9, eyes=(255, 40, 40), eyeglow=True, glow=(160, 255, 90)),
    "DZBR": dict(skin=(235, 130, 160), suit=(50, 40, 70), chest=(230, 220, 200), pads=(200, 170, 110), padw=9, head=8,
                 hair="horns", hairc=(200, 90, 120), scouter=(90, 255, 130), glow=(190, 80, 255), boots=(200, 170, 110)),
    "DZSR": dict(skin=SK, suit=(30, 30, 40), chest=(70, 60, 55), pads=(200, 170, 90), hair="spiky", tail=True,
                 scouter=(90, 255, 130), glow=(255, 230, 70), boots=(200, 170, 90), sleeve=SK, gloves=(200, 170, 90)),
    "DZSE": dict(skin=SK, suit=(30, 50, 140), chest=(240, 240, 235), pads=(240, 200, 60), hair="spiky", spike=3, tail=True,
                 scouter=(255, 70, 60), glow=(200, 90, 255), cape=(150, 30, 40), gloves=(240, 240, 235)),
    "DZRF": dict(skin=SK, suit=(170, 150, 105), pants=(120, 110, 90), boots=(50, 45, 40), gloves=(50, 45, 40), hair="helmet",
                 hairc=(120, 125, 120), band=(220, 30, 40), glow=(255, 240, 150), weapon=(60, 60, 70), idle_arm="rifle", walk_arm="rifle"),
    "DZTR": dict(skin=SK, suit=(170, 150, 105), pants=(120, 110, 90), boots=(50, 45, 40), gloves=(50, 45, 40), hair="band",
                 hairc=(120, 60, 30), band=(60, 220, 255), glow=(120, 230, 255), weapon=(60, 60, 70), idle_arm="rifle",
                 walk_arm="rifle", chest=(90, 110, 100)),
    "DZRT": dict(skin=SK, suit=(55, 58, 70), chest=(85, 88, 100), pads=(40, 40, 50), boots=(30, 30, 36), gloves=(30, 30, 36),
                 hair="helmet", hairc=(35, 35, 45), visor=(255, 80, 60), band=(220, 30, 40), shield=True, glow=(255, 240, 150)),
    "DZC1": dict(skin=SK, suit=(250, 120, 60), pants=(60, 90, 170), boots=(240, 240, 240), sleeve=SK, gloves=SK, hair="cap",
                 hairc=(90, 50, 30), capc=(250, 220, 60), walk_arm="up"),
    "DZC2": dict(skin=(200, 150, 110), suit=(120, 210, 230), pants=(230, 230, 210), boots=(200, 60, 60), sleeve=(120, 210, 230),
                 gloves=(200, 150, 110), hair="long", hairc=(40, 30, 40), walk_arm="up"),
    "DZC3": dict(skin=SK, suit=(240, 110, 190), pants=(110, 60, 140), boots=(250, 250, 250), sleeve=SK, gloves=SK, hair="long",
                 hairc=(60, 170, 200), walk_arm="up"),
    "DZAN": dict(skin=(225, 215, 205), suit=(30, 30, 38), chest=(150, 30, 35), pads=(60, 60, 70), hair="cap", hairc=(235, 235, 235),
                 capc=(150, 30, 35), emblem=(240, 240, 240), eyes=(255, 60, 60), eyeglow=True, glow=(255, 70, 60), boots=(150, 30, 35)),
    "DZA2": dict(skin=(130, 200, 120), suit=(25, 40, 30), chest=(60, 120, 60), pads=(30, 30, 38), padw=9, hair="spiky",
                 hairc=(240, 240, 240), spike=2, emblem=(220, 30, 40), eyes=(255, 60, 60), eyeglow=True, glow=(255, 70, 60),
                 boots=(60, 120, 60), gloves=(60, 120, 60)),
    "DZGN": dict(skin=(190, 150, 230), suit=(90, 50, 130), chest=(240, 240, 235), pads=(240, 240, 235), padw=8, hair="horns",
                 hairc=(40, 30, 50), cape=(110, 30, 110), eyes=(255, 60, 200), eyeglow=True, glow=(255, 90, 220), hover=True),
    "DZG2": dict(skin=(250, 220, 120), suit=(160, 120, 30), chest=(255, 250, 200), pads=(255, 250, 200), padw=9, hair="horns",
                 hairc=(255, 255, 255), cape=(200, 160, 40), eyes=(255, 60, 200), eyeglow=True, glow=(255, 240, 120), hover=True),
}


def main():
    for name, cfg in ROSTER.items():
        char_frames(name, cfg)
    char_frames("DZDR", {}, drone)
    mech_frames("DZMC")
    orb("DZP1", 5, (255, 70, 210)); orb("DZP2", 4, (255, 230, 70)); orb("DZP3", 11, (190, 80, 255))
    orb("DZP4", 4, (90, 220, 255)); orb("DZP5", 2, (255, 240, 160)); orb("DZP6", 5, (255, 90, 50), core=(255, 230, 120))
    orb("DZOR", 8, (255, 60, 70)); orb("DZOG", 8, (255, 210, 70)); orb("DZSP", 22, (90, 200, 255))
    orb("DZBC", 10, (90, 220, 255)); orb("DZBP", 11, (200, 90, 255)); orb("DZBG", 11, (255, 220, 80)); orb("DZBD", 4, (255, 60, 50))
    explosion(); smoke_spark(); shock_seg()
    aura("DZAG", (255, 220, 60)); aura("DZAR", (255, 60, 70)); aura("DZAC", (90, 220, 255))
    pickup("DZI2", (70, 80, 110), (90, 220, 255), 34); pickup("DZI3", (110, 60, 50), (255, 220, 80), 44)
    pickup("DZI4", (80, 50, 110), (200, 90, 255), 48); pickup("DZI5", (60, 100, 90), (120, 255, 200), 40)
    with open(os.path.join(ROOT, "gldefs.brightmaps"), "w") as f:
        f.write("// generated by tools/gen_sprites.py\n")
        for n in sorted(BRIGHTMAPS):
            f.write(f'brightmap sprite {n} {{ map "brightmaps/{n}.png" }}\n')
    print("sprites:", len([x for x in os.listdir(SPR) if x.endswith('.png')]), "brightmaps:", len(BRIGHTMAPS))


if __name__ == "__main__":
    main()
