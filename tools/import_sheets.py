#!/usr/bin/env python3
"""Import the hand-picked character sheets in raw_sprites/user/ into the game.

turnaround.png and actions.png: 16x9 grids of 84px cells, 18 characters (left block = cols 0-7,
right block = cols 8-15), 8 frames each.
  turnaround: the 8 Doom rotations in order (front, front-left, left, back-left, back, back-right, right, front-right)
  actions, left-block characters:  stance, stance, side, charge, aura, fire, fire, lying dead
  actions, right-block characters: stance, stance, hurt, hurt, falling, lying, lying, lying (smoking)
Walk frames A-D become full 8-rotation sprites; attack/pain/death frames are front-facing.
"""
import os, sys
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
RAW = os.path.join(ROOT, "raw_sprites", "user")
PK3 = os.path.join(ROOT, "pk3")
OUT = os.path.join(PK3, "usersprites")
SPR = os.path.join(PK3, "sprites")
CELL = 84

# sprite name -> (block 'L'/'R', row 0-8, base sprite whose placeholder sets the in-world size)
CAST = {
    # Frieza Force troopers
    "DZSC": ("R", 4, "DZSC"),   # green reptilian trooper
    "DZX1": ("R", 6, "DZSC"),   # blue horned trooper (scout variant)
    "DZX2": ("R", 8, "DZSC"),   # purple trooper (scout variant)
    "DZX3": ("L", 6, "DZSC"),   # green lizard trooper (scout variant)
    "DZHV": ("L", 7, "DZHV"),   # orange elite (hover-jet)
    "DZX4": ("R", 7, "DZHV"),   # caped beaked elite (hover variant)
    "DZBR": ("L", 8, "DZBR"),   # red horned brute (heavy bruiser)
    # rogue Saiyans
    "DZSR": ("L", 0, "DZSR"),   # low-class raider
    "DZY1": ("L", 1, "DZSR"),   # raider, green armour + headband
    "DZY2": ("L", 4, "DZSR"),   # raider, green armour + scouter
    "DZY3": ("R", 3, "DZSR"),   # raider, female
    "DZY4": ("R", 1, "DZSR"),   # raider, navy armour
    "DZY5": ("R", 2, "DZSR"),   # raider, long hair
    "DZSE": ("L", 2, "DZSE"),   # elite commander (prince armour)
    "DZY6": ("R", 0, "DZSE"),   # elite, long-haired caped
    "DZY7": ("L", 3, "DZSE"),   # elite, wild-haired berserker
    "DZX5": ("L", 5, "DZHV"),   # green-haired caped officer (hover variant)
    "DZX6": ("R", 5, "DZBR"),   # purple horned brute (bruiser variant)
}

RRA = {             # sprite: (row, in-world height or placeholder to match)
    "DZRF": (0, "DZRF"),    # RRA rifleman
    "DZBZ": (1, "DZRF"),    # RRA bazooka trooper
    "DZRT": (2, "DZRT"),    # riot trooper (black gas-mask armour)
    "DZTR": (3, "DZTR"),    # rebel: red-beret trooper with a cyan plasma rifle
    "DZR4": (4, "DZTR"),    # rebel variant: red-scarf officer
    "DZR5": (5, "DZRF"),    # rifleman variant: greatcoat officer
    "DZCB": (6, 124),       # boss: prototype power-armour cyborg (MAP02)
    "DZEN": (7, 128),       # boss: power-armour Enforcer (MAP05)
}

CIV = {             # civilians.png: stance, walk, panic, run, cower, cower, falling, down
    "DZC1": (0, "DZC1"),    # farmer with a hoe
    "DZC2": (1, "DZC1"),    # young woman with a satchel
    "DZC3": (2, "DZC1"),    # lab-coat scientist
    "DZC4": (3, "DZC1"),    # woman in an apron
}
RRA_FRAMES = dict(E=9, M=9, F=10, N=11, G=12, H=13, I=14, J=14, K=15, L=15)
CIV_FRAMES = dict(E=8, F=8, M=10, N=11, G=12, H=13, I=14, J=14, K=15, L=15)
# weapons.png: 10 rows x 3 frames (idle, fire, recoil); reloads.png: same rows, cols 3-6 = reload.
# sprite: (row, on-screen width in 320x200 units, anchor x of the hands, pickup sprite)
GUNS = {
    "DZW2": (0, 150, 248, "DZI2"),   # Kame-Buster pulse carbine (SMG)
    "DZW6": (1, 136, 246, "DZIM"),   # machine pistol
    "DZW7": (2, 150, 250, "DZIL"),   # Red Ribbon laser rifle
    "DZW5": (3, 150, 246, "DZI5"),   # Spirit launcher (bazooka)
    "DZW8": (4, 196, 188, "DZIT"),   # RR gatling (held centred)
    "DZW1": (5, 100, 248, "DZIB"),   # RRA-99 Buster plasma pistol
    "DZWG": (6, 62, 220, "DZIG"),    # Ki Gauntlet
    "DZW4": (7, 84, 212, "DZI4"),   # Galick cannon
    "DZW3": (8, 104, 206, "DZI3"),   # Dodon shotgun
    "DZW9": (9, 116, 236, "DZIF"),   # Ki Torch
}
WCOLS = [(110, 350), (550, 800), (1010, 1250)]
PSP = []


def hand_anchor(img):
    """x of the hands: centroid of the bottom quarter of the figure (stable across fire/reload frames)."""
    a = np.asarray(img)[..., 3] > 0
    ys, xs = np.nonzero(a)
    if not len(ys): return img.width / 2
    cut = ys.max() - (ys.max() - ys.min()) * 0.25
    return xs[ys >= cut].mean()


def emit_psp(name, img, S, anchor_screen_x):
    """Viewmodel frame: hands at anchor_screen_x, bottom edge at the bottom of the 320x200 screen."""
    b = img.getbbox()
    if not b: return
    crop = img.crop(b)
    ax = hand_anchor(img) - b[0]
    left = anchor_screen_x - ax / S
    top = 202 - crop.height / S
    os.makedirs(OUT, exist_ok=True)
    crop.save(os.path.join(OUT, name + ".png"))
    PSP.append(f'sprite {name}, {crop.width}, {crop.height} {{ XScale {S:.4f} YScale {S:.4f} '
               f'Offset {int(-left * S)}, {int((32 - top) * S)} Patch "usersprites/{name}.png", 0, 0 }}')


def import_guns(replaced):
    ws = Image.open(os.path.join(RAW, "weapons.png")).convert("RGB")
    rl = Image.open(os.path.join(RAW, "reloads.png")).convert("RGB")
    rh = ws.height / 10
    for name, (row, width, ax, pickup) in GUNS.items():
        y0, y1 = round(row * rh), round((row + 1) * rh)
        idle, fire, recoil = [cutout(ws.crop((x0, y0, x1, y1)), loose=(k == 1)) for k, (x0, x1) in enumerate(WCOLS)]
        reload = [cutout(rl.crop((c * 168, y0, (c + 1) * 168, y1))) for c in range(3, 7)]
        S = idle.getbbox()[2] - idle.getbbox()[0]
        S = S / width
        Sr = (reload[3].getbbox()[2] - reload[3].getbbox()[0]) / (width * 1.1)
        frames = dict(A=(idle, S), B=(fire, S), C=(recoil, S))
        if name == "DZW4":      # Galick: B-D charge up, E fires
            frames = dict(A=(idle, S), B=(idle, S), C=(idle, S), D=(fire, S), E=(fire, S))
        for i, letter in enumerate("RSTU"):
            frames[letter] = (reload[i], Sr)
        for letter, (im, sc) in frames.items():
            emit_psp(f"{name}{letter}0", im, sc, ax)
        if name == "DZWG":      # off-hand Ki-Jab: the same gauntlet, mirrored onto the left hand
            for letter, im in (("A", idle), ("B", fire), ("C", recoil)):
                emit_psp(f"DZKJ{letter}0", im.transpose(Image.FLIP_LEFT_RIGHT), S, 72)
            replaced.add("DZKJ")
        # world pickup: the idle gun, about 34 units wide, standing on its bottom edge
        b = idle.getbbox(); crop = idle.crop(b)
        sc = crop.width / 34.0
        crop.save(os.path.join(OUT, pickup + "A0.png"))
        PSP.append(f'sprite {pickup}A0, {crop.width}, {crop.height} {{ XScale {sc:.4f} YScale {sc:.4f} '
                   f'Offset {crop.width // 2}, {crop.height - 1} Patch "usersprites/{pickup}A0.png", 0, 0 }}')
        replaced.update((name, pickup))


# extras.png: uneven rows, so each band is given as (y0, y1)
EXTRAS = {          # sprite: ((y0, y1), in-world height or placeholder, frame map)
    "DZMC": ((86, 196), "DZMC", dict(E=8, M=8, F=9, N=12, G=13, H=13, I=13, J=13, K=-13, L=-13)),  # RRA battle tank
    "DZDM": ((233, 385), 118, dict(E=10, M=10, F=12, N=11, G=13, H=13, I=14, J=14, K=14, L=14)),  # dark demon
    "DZIN": ((417, 573), "DZSB", dict(E=10, M=10, F=11, N=12, G=13, H=13, I=14, J=14, K=15, L=15)),  # bio-saibaman
    "DZNM": ((611, 756), 116, dict(E=9, M=9, F=10, N=11, G=13, H=13, I=14, J=14, K=15, L=15)),  # namekian ally
}
GRIDS = [("rra.png", 8, RRA, RRA_FRAMES), ("civilians.png", 4, CIV, CIV_FRAMES)]

# bosses.png: 6 rows of 84x126 cells. cols 0-6 = rotations 1-7 (8 is mirrored from 2);
# cols 7-15 = stance, ready, charge, orb, fire, special attack, hurt, falling, defeated
BOSS_CELL_H = 126
BOSSES = {          # sprite: (row, in-world height)
    "DZK1": (0, 128),   # Saiyan King (red cape)
    "DZGN": (1, 124),   # Frieza Force Elite General
    "DZK2": (2, 140),   # Legendary Berserker
    "DZAN": (3, 132),   # Bio-Android Black (silver cyborg)
    "DZK3": (4, 144),   # Demon Warlord
    "DZK4": (5, 120),   # Saiyan Vanguard Captain
}

TEXDEFS = []


def cell(sheet, block, row, i, ch=CELL):
    col = (0 if block == "L" else 8) + i
    return sheet.crop((col * CELL, row * ch, (col + 1) * CELL, (row + 1) * ch))


def cutout(im, loose=False, dark=False):
    """Remove the noisy grey studio background: flood from the border through low-saturation
    mid-grey pixels, stopping at the dark ink outlines, then keep the main figure + nearby bits."""
    a = np.asarray(im.convert("RGB")).astype(int)
    h, w, _ = a.shape
    mx, mn = a.max(2), a.min(2)
    lum = a.mean(2)
    bgish = ((mx - mn) < 27) & (lum > 60) & (lum < 174)
    if loose:   # weapon sheets: muzzle smoke is a beige haze, so key semi-saturated light pixels too
        bgish = (((mx - mn) < 27) & (lum > 60) & (lum < 174)) | (((mx - mn) < 70) & (lum > 95) & (lum < 215) & (a[..., 2] > a[..., 0] * 0.55))
    if dark:    # navy grid-paper sheets: key the median border colour and the faint grid lines
        border = np.concatenate([a[:2].reshape(-1, 3), a[-2:].reshape(-1, 3), a[:, :2].reshape(-1, 3), a[:, -2:].reshape(-1, 3)])
        ref = np.median(border, 0)
        bgish = ((np.abs(a - ref).max(2) < 34) | (((mx - mn) < 30) & (lum < 120) & (a[..., 2] >= a[..., 0]))) & (lum >= ref.mean() - 6)
    bg = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bgish[y, x]: bg[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if bgish[y, x] and not bg[y, x]: bg[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and bgish[ny, nx]:
                bg[ny, nx] = True; q.append((ny, nx))
    # peel the soft grey shadow halo hugging the figure (2 passes)
    halo = ((mx - mn) < 32) & (lum > 48) & (lum < 182)
    if dark: halo = (np.abs(a - ref).max(2) < 44) & (lum >= ref.mean() - 6)
    for _ in range(2):
        nb = np.zeros((h, w), bool)
        nb[1:] |= bg[:-1]; nb[:-1] |= bg[1:]; nb[:, 1:] |= bg[:, :-1]; nb[:, :-1] |= bg[:, 1:]
        bg |= nb & halo
    fg = ~bg
    fg[:, :3] = False; fg[:, -3:] = False      # cell seams / sheet-edge junk
    # connected components
    lab = np.zeros((h, w), int); comps = []
    for y in range(h):
        for x in range(w):
            if fg[y, x] and not lab[y, x]:
                n = len(comps) + 1; lab[y, x] = n; q = deque([(y, x)]); pts = []
                while q:
                    cy, cx = q.popleft(); pts.append((cy, cx))
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < h and 0 <= nx < w and fg[ny, nx] and not lab[ny, nx]:
                            lab[ny, nx] = n; q.append((ny, nx))
                comps.append(pts)
    if not comps:
        return None
    main = max(comps, key=len)
    ys = [p[0] for p in main]; xs = [p[1] for p in main]
    y0, y1, x0, x1 = min(ys) - 8, max(ys) + 8, min(xs) - 14, max(xs) + 14
    keep = np.zeros((h, w), bool)
    for pts in comps:
        if len(pts) < 30 and pts is not main: continue
        cy = sum(p[0] for p in pts) / len(pts); cx = sum(p[1] for p in pts) / len(pts)
        if pts is not main:                        # drop drifting grey/tan smoke puffs, keep glows & flashes
            px = np.array([a[p] for p in pts]); sat = (px.max(1) - px.min(1)).mean(); lm = px.mean()
            if sat < 60 and lm < 200 and not dark: continue
        if pts is main or (y0 <= cy <= y1 and x0 <= cx <= x1):
            for p in pts: keep[p] = True
    # trim the 1px grey fringe hugging the outline
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = a; out[..., 3] = np.where(keep, 255, 0)
    img = Image.fromarray(out, "RGBA")
    return img


def tilt(img, deg):
    """Lean a figure backwards about its feet (synth pain / falling frames)."""
    b = img.getbbox()
    if not b: return img
    pad = Image.new("RGBA", (img.width * 2, img.height * 2))
    pad.paste(img, (img.width // 2, img.height // 2))
    cx = img.width // 2 + (b[0] + b[2]) / 2; cy = img.height // 2 + b[3]
    return pad.rotate(deg, resample=Image.NEAREST, center=(cx, cy))


def add_blast(img, color=(255, 240, 160)):
    """Firing frame for characters drawn without one: a bright ki burst at the leading hand."""
    b = img.getbbox()
    out = img.copy()
    if not b: return out
    glow = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(glow)
    x = b[2] - 2; y = b[1] + (b[3] - b[1]) * 0.42
    for r, al in ((11, 90), (8, 160), (5, 255)):
        c = color if r > 5 else (255, 255, 255)
        d.ellipse((x - r, y - r, x + r, y + r), fill=c + (al,))
    out.alpha_composite(glow)
    return out


def emit(name, img, scale, bob=0):
    """Save a frame and register it as a hi-res TEXTURES sprite anchored at the cell centre / feet."""
    os.makedirs(OUT, exist_ok=True)
    full = img
    b = full.getbbox()
    if not b:
        return
    crop = full.crop(b)
    path = os.path.join(OUT, name + ".png")
    crop.save(path)
    ox = full.width // 2 - b[0]
    oy = b[3] - b[1] - 1 + bob
    TEXDEFS.append(f'sprite {name}, {crop.width}, {crop.height} {{ XScale {scale:.4f} YScale {scale:.4f} '
                   f'Offset {ox}, {oy} Patch "usersprites/{name}.png", 0, 0 }}')



# misc.png: recon drone, item icons, FX strip, pilot portraits, codec faces (hand-measured x spans)
MISC_DRONE = [(20, 122), (148, 249), (254, 331), (341, 419), (435, 510), (519, 601), (610, 684), (700, 780),
              (788, 865), (900, 1003), (1009, 1130), (1120, 1222), (1225, 1325)]
MISC_ITEMS = {      # sprite: (x span, world width, soft glow key?)
    "DZH3": ((30, 95), 18, False),    # ki capsule pill
    "DZH1": ((115, 190), 26, False),  # capsule medkit
    "DZZB": ((205, 275), 20, False),  # zeni pouch
    "DZH2": ((290, 365), 14, True),   # senzu bean
    "DZR1": ((405, 478), 28, False),  # battle vest
    "DZR3": ((483, 586), 36, False),  # heavy plate armour
    "DZR2": ((588, 666), 30, False),  # saiyan armour
    "DZSH": ((685, 752), 22, False),  # morale shield
    "DZM1": ((805, 860), 18, False),  # pulse cells
    "DZM2": ((882, 962), 26, False),  # dodon slug box
    "DZM3": ((990, 1034), 12, False), # galick core
    "DZAX": ((1058, 1143), 32, False),# ammo crate
    "DZM4": ((1146, 1234), 22, True), # spirit core
    "DZRD": ((1243, 1302), 18, False),# dragon radar
}
MISC_FX = [(18, 91), (97, 175), (178, 250), (255, 326), (338, 409), (418, 462), (465, 532), (533, 597),
           (600, 678), (688, 800), (805, 935), (935, 1070), (1071, 1190), (1195, 1330)]
CODEC_X = [25, 92, 159, 243, 310, 377, 462, 529, 596, 681, 748, 815, 900, 967, 1034, 1118, 1185, 1252]
CODEC_SETS = ["CPBLACK", "CPMIRA", "CPR7", "CPKOVAC", "CPTERM", "CPRADIO"]   # 3 tiles each
GFX = os.path.join(PK3, "graphics")


def fx_key(im):
    """Soft key for glowing FX: alpha from the distance to the cell's median border colour."""
    a = np.asarray(im.convert("RGB")).astype(int)
    border = np.concatenate([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3), a[:, :3].reshape(-1, 3), a[:, -3:].reshape(-1, 3)])
    d = np.abs(a - np.median(border, 0)).max(2)
    out = np.zeros(a.shape[:2] + (4,), np.uint8)
    al = np.clip((d - 30) / 45, 0, 1) ** 1.4
    out[..., :3] = a; out[..., 3] = (al * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def emit_world(name, img, world_w, centred=False):
    """Item / FX frame sized by width in world units; items stand on their bottom edge, FX are centred."""
    b = img.getbbox()
    if not b: return
    crop = img.crop(b)
    sc = crop.width / float(world_w)
    os.makedirs(OUT, exist_ok=True)
    crop.save(os.path.join(OUT, name + ".png"))
    oy = crop.height // 2 if centred else crop.height - 1
    TEXDEFS.append(f'sprite {name}, {crop.width}, {crop.height} {{ XScale {sc:.4f} YScale {sc:.4f} '
                   f'Offset {crop.width // 2}, {oy} Patch "usersprites/{name}.png", 0, 0 }}')


def emit_dir_fx(name, img, world_w, frames="AB"):
    """Projectile drawn flying right: 8 rotations - side views, squashed diagonals, head-on = the head."""
    b = img.getbbox(); crop = img.crop(b)
    w, h = crop.size
    side_l = crop.transpose(Image.FLIP_LEFT_RIGHT)
    diag = crop.resize((max(1, int(w * 0.55)), h)); diag_l = diag.transpose(Image.FLIP_LEFT_RIGHT)
    hw = max(h, int(w * 0.38))
    head = crop.crop((w - hw, 0, w, h))
    rots = {1: head, 2: diag_l, 3: side_l, 4: diag_l, 5: head, 6: diag, 7: crop, 8: diag}
    for f in frames:
        for r, im in rots.items():
            emit_world(f"{name}{f}{r}", im, world_w * im.width / w, centred=True)


def import_misc(replaced):
    m = Image.open(os.path.join(RAW, "misc.png")).convert("RGB")
    # recon drone: frames 1-8 turn around, then hover / laser / hit / explosion
    d = [cutout(m.crop((x0, 30, x1, 155))) for x0, x1 in MISC_DRONE[:12]] + [fx_key(m.crop(MISC_DRONE[12][:1] + (30,) + MISC_DRONE[12][1:] + (155,)))]
    sc = (d[1].getbbox()[3] - d[1].getbbox()[1]) / 30.0
    for letter, bob in (("A", 0), ("B", 2), ("C", 0), ("D", -2)):
        for r in range(8):
            emit(f"DZDR{letter}{r + 1}", d[r + 1], sc, bob)
    for letter, idx in dict(E=9, F=10, G=11).items():
        emit(f"DZDR{letter}0", d[idx], sc)
    emit_world("DZDRH0", d[12], 60, centred=True)
    replaced.add("DZDR")
    for name, ((x0, x1), ww, soft) in MISC_ITEMS.items():
        c = m.crop((x0, 160, x1, 252))
        im = fx_key(c) if soft else cutout(c)
        for f in ("AB" if name in ("DZH2", "DZH3", "DZM4") else "A"):
            emit_world(f"{name}{f}0", im, ww)
        replaced.add(name)
    fx = [fx_key(m.crop((x0, 282, x1, 412))) for x0, x1 in MISC_FX]
    emit_dir_fx("DZP2", fx[0], 22)          # fireball
    emit_dir_fx("DZP4", fx[1], 22)          # blue ki
    emit_dir_fx("DZP6", fx[2], 24)          # red laser
    emit_dir_fx("DZRK", fx[3], 26)          # rocket
    for f in "AB":
        emit_world(f"DZP3{f}0", fx[4], 28 if f == "A" else 26, centred=True)    # purple orb
        emit_world(f"DZSP{f}0", fx[4], 48 if f == "A" else 46, centred=True)    # spirit sphere
        emit_world(f"DZOG{f}0", fx[6], 24 if f == "A" else 21, centred=True)    # gold burst
    for f, im, ww in (("A", fx[5], 12), ("B", fx[6], 18), ("C", fx[5], 24)):
        emit_world(f"DZSK{f}0", im, ww, centred=True)
    for f, i, ww in zip("ABCDE", (8, 9, 10, 12, 11), (28, 44, 60, 68, 74)):
        emit_world(f"DZEX{f}0", fx[i], ww, centred=True)
    for f, ww in zip("ABC", (15, 21, 27)):
        emit_world(f"DZSM{f}0", fx[13], ww, centred=True)
    replaced.update(("DZP2", "DZP4", "DZP6", "DZRK", "DZP3", "DZSP", "DZOG", "DZSK", "DZEX", "DZSM"))
    # pilot portraits -> HUD graphics PFP1..8 (cut out, padded to a square)
    os.makedirs(GFX, exist_ok=True)
    for i in range(8):
        im = cutout(m.crop((i * 168, 430, i * 168 + 168, 608)))
        im.crop((10, 8, 160, 178)).save(os.path.join(GFX, f"PFP{i + 1}.png"))
    # codec faces: 2 talking frames (+ a third, or static) per speaker
    for k, base in enumerate(CODEC_SETS):
        for j in range(3):
            x = CODEC_X[k * 3 + j]
            tile = m.crop((x + 2, 649, x + 65, 714))
            tile.save(os.path.join(GFX, f"{base}{j + 1}.png"))
    import shutil
    for n, src in enumerate(("CPBLACK3", "CPR73", "CPKOVAC3")):   # the static tiles
        shutil.copy(os.path.join(GFX, src + ".png"), os.path.join(GFX, f"CPSTAT{n + 1}.png"))


def codec_from_sprite(sprite, base, crop_frac=0.42, bg=(10, 24, 34)):
    """Codec face from a character's front frame: the top of the figure, squared, on a dark panel."""
    path = os.path.join(OUT, sprite + ".png")
    if not os.path.exists(path): return
    im = Image.open(path).convert("RGBA")
    h = int(im.height * crop_frac); w = im.width
    side = max(h, min(w, h))
    cx = w // 2; head = im.crop((cx - side // 2, 0, cx + side // 2, side))
    tile = Image.new("RGBA", (63, 65), bg + (255,))
    head = head.resize((63, 63), Image.NEAREST)
    tile.alpha_composite(head, (0, 2))
    os.makedirs(GFX, exist_ok=True)
    tile.save(os.path.join(GFX, base + "1.png"))
    talk = tile.copy(); d = ImageDraw.Draw(talk)
    talk = talk.transform(talk.size, Image.AFFINE, (1, 0, 0, 0, 1, -1), Image.NEAREST)   # 1px head bob while talking
    talk.save(os.path.join(GFX, base + "2.png"))


# pickups.png: 10 guns (weapons.png row order) x 8 views; col 1 faces the viewer, then clockwise
def import_pickups(replaced):
    pk = Image.open(os.path.join(RAW, "pickups.png")).convert("RGB")
    rh = pk.height / 10
    for name, (row, _, _, pickup) in GUNS.items():
        c = [cutout(pk.crop((i * 168, round(row * rh), (i + 1) * 168, round((row + 1) * rh)))) for i in range(8)]
        side = c[7].getbbox()
        sc = (side[2] - side[0]) / 32.0
        for r in range(8):
            im = c[(r + 1) % 8]
            b = im.getbbox(); crop = im.crop(b)
            crop.save(os.path.join(OUT, f"{pickup}A{r + 1}.png"))
            PSP.append(f'sprite {pickup}A{r + 1}, {crop.width}, {crop.height} {{ XScale {sc:.4f} YScale {sc:.4f} '
                       f'Offset {crop.width // 2}, {crop.height - 1} Patch "usersprites/{pickup}A{r + 1}.png", 0, 0 }}')
        PSP[:] = [l for l in PSP if not l.startswith(f"sprite {pickup}A0,")]
        try: os.remove(os.path.join(OUT, pickup + "A0.png"))
        except OSError: pass



# full-rotation sheets (8 cols = rotations 1-8 in Doom order, or action strips): see FULL
FULL = {   # sprite: sheet, rows, base (placeholder height), walk rows A-D, 8-rot rows per letter, rot-0 (row, col) frames
    "DZSB": dict(sheet="saibaman.png", rows=6, base="DZSB", walk=[0, 1, 0, 1], rot={},
                 frames=dict(E=(2, 1), F=(2, 2), G=(4, 1), H=(4, 2), I=(4, 5), J=(5, 0), K=(5, 6), L=(5, 6),
                             M=(5, 2), N=(5, 1), O=(3, 1), P=(3, 3), Q=(5, 3), R=(3, 2)), fx=dict(S=(5, 4))),
    "DZX7": dict(sheet="brute.png", rows=6, base="DZBR", walk=[0, 1, 2, 1], rot=dict(E=0, F=3, G=4),
                 frames=dict(M=(3, 0), H=(5, 1), I=(5, 2), J=(5, 3), K=(5, 5), L=(5, 7))),
    "DZY8": dict(sheet="saiyan_f.png", rows=5, base="DZSR", walk=[0, 0, 0, 0], rot={},
                 frames=dict(E=(2, 1), F=(2, 3), G=(3, 1), H=(4, 1), I=(4, 2), J=(4, 3), K=(4, 5), L=(4, 7))),
    "DZR6": dict(sheet="rra2.png", rows=6, base="DZRF", walk=[0, 0, 0, 0], rot={},
                 frames=dict(E=(2, 1), F=(2, 2), G=(2, 4), H=(2, 5), I=(2, 6), J=(2, 6), K=(2, 7), L=(2, 7))),
    "DZR7": dict(sheet="rra2.png", rows=6, base="DZRF", walk=[3, 3, 3, 3], rot={},
                 frames=dict(E=(5, 1), F=(5, 2), G=(5, 4), H=(5, 5), I=(5, 6), J=(5, 6), K=(5, 7), L=(5, 7))),
    "DZGP": dict(sheet="scout_blue.png", rows=5, base="DZTR", walk=[0, 0, 0, 0], rot={},
                 frames=dict(E=(2, 1), F=(2, 3), G=(3, 1), H=(4, 1), I=(4, 2), J=(4, 3), K=(4, 5), L=(4, 7))),
    "DZGQ": dict(sheet="scouts2.png", rows=6, base="DZTR", walk=[0, 1, 0, 1], rot={},
                 frames=dict(E=(2, 0), F=(2, 1), G=(2, 4), H=(2, 4), I=(2, 5), J=(2, 6), K=(2, 7), L=(2, 7))),
    "DZX9": dict(sheet="scouts2.png", rows=6, base="DZSC", walk=[3, 4, 3, 4], rot={},
                 frames=dict(E=(5, 0), F=(5, 1), G=(5, 4), H=(5, 4), I=(5, 5), J=(5, 6), K=(5, 7), L=(5, 7))),
    "DZHC": dict(sheet="gunship.png", rows=4, base=64, walk=[0, 1, 0, 1], rot=dict(E=0, F=2),
                 frames=dict(G=(3, 0), H=(3, 1), I=(3, 3), L=(3, 6), M=(3, 7)), fx=dict(J=(3, 4), K=(3, 5))),
}

# Frost Demon boss: frost_dirs.jpg = 8 directions x 4 flying frames; frost_actions.jpg = labelled action strips
FROST_DIR_ROWS = [(85, 251), (252, 411), (412, 576), (577, 735)]
FROST_DIRS = {(2, 0): 1, (2, 1): 2, (3, 0): 3, (3, 1): 4, (0, 0): 5, (0, 1): 6, (1, 0): 7, (1, 1): 8}   # (row, half) -> rotation
FROST_ACTS = {      # letter: (y0, y1, x0, x1) on frost_actions.jpg
    "E": (198, 312, 38, 137), "F": (198, 312, 906, 1004), "N": (198, 312, 508, 660), "M": (338, 468, 348, 405),
    "G": (636, 748, 156, 238), "H": (636, 748, 713, 791), "I": (636, 748, 819, 888), "J": (636, 748, 909, 1019),
    "K": (636, 748, 1033, 1135), "L": (636, 748, 1033, 1135),
}


def import_frost(replaced, world=124):
    d = Image.open(os.path.join(RAW, "frost_dirs.jpg")).convert("RGB")
    a = Image.open(os.path.join(RAW, "frost_actions.jpg")).convert("RGB")
    frames = {}
    for (row, half), rot in FROST_DIRS.items():
        y0, y1 = FROST_DIR_ROWS[row]
        for f in range(4):
            x0 = 21 + half * 651 + f * 162.5
            frames[(rot, f)] = cutout(d.crop((round(x0) + 6, y0 + 26, round(x0 + 162.5) - 6, y1 - 5)), dark=True)
    sb = frames[(1, 0)].getbbox()
    scale = (sb[3] - sb[1]) / world
    for f, letter in enumerate("ABCD"):
        for rot in range(1, 9):
            emit(f"DZFT{letter}{rot}", frames[(rot, f)], scale)
    idle = cutout(a.crop((43, 45, 119, 172)), dark=True).getbbox()      # action art is drawn at its own size
    ascale = (idle[3] - idle[1]) / world
    for letter, (y0, y1, x0, x1) in FROST_ACTS.items():
        emit(f"DZFT{letter}0", cutout(a.crop((x0 - 6, y0, x1 + 6, y1)), dark=True), ascale)
    replaced.add("DZFT")


def import_full(replaced, heights):
    for name, d in FULL.items():
        sh = Image.open(os.path.join(RAW, d["sheet"])).convert("RGB")
        cw, rh = sh.width / 8, sh.height / d["rows"]
        cache = {}
        def c(r, k, soft=False):
            if (r, k, soft) not in cache:
                box = (round(k * cw), round(r * rh), round((k + 1) * cw), round((r + 1) * rh))
                cache[(r, k, soft)] = fx_key(sh.crop(box)) if soft else cutout(sh.crop(box))
            return cache[(r, k, soft)]
        world = d["base"] if isinstance(d["base"], int) else heights.get(d["base"], 56)
        sb = c(0, 0).getbbox()
        scale = (sb[3] - sb[1]) / world
        same = len(set(d["walk"])) == 1          # a single turnaround row: bob the walk cycle instead
        for letter, row, bob in zip("ABCD", d["walk"], (0, 2, 0, 2) if same else (0, 0, 0, 0)):
            for r in range(8):
                emit(f"{name}{letter}{r + 1}", c(row, r), scale, bob)
        for letter, row in d["rot"].items():
            for r in range(8):
                emit(f"{name}{letter}{r + 1}", c(row, r), scale)
        for letter, (row, k) in d["frames"].items():
            emit(f"{name}{letter}0", c(row, k), scale)
        for letter, (row, k) in d.get("fx", {}).items():
            emit(f"{name}{letter}0", c(row, k, True), scale)
        replaced.add(name)
        for f in os.listdir(SPR):
            if f[:4] == name and f.endswith(".png"):
                os.remove(os.path.join(SPR, f))


def main():
    turn = Image.open(os.path.join(RAW, "turnaround.png")).convert("RGB")
    act = Image.open(os.path.join(RAW, "actions.png")).convert("RGB")
    replaced = set()
    heights = {}
    for _, _, base in CAST.values():      # read placeholder heights before any are deleted
        ref = os.path.join(SPR, base + "A0.png")
        heights[base] = Image.open(ref).height if os.path.exists(ref) else heights.get(base, 110)
    for base in ("DZRF", "DZRT", "DZTR", "DZC1", "DZMC", "DZSB"):
        ref = os.path.join(SPR, base + "A0.png")
        if os.path.exists(ref): heights[base] = Image.open(ref).height
    for name, (block, row, base) in CAST.items():
        rots = [cutout(cell(turn, block, row, i)) for i in range(8)]
        acts = [cutout(cell(act, block, row, i)) for i in range(8)]
        stance = acts[0]
        # in-world height = the procedural placeholder's height (keeps hitboxes and scale tuned)
        world = heights[base]
        sb = rots[0].getbbox()
        scale = (sb[3] - sb[1]) / world
        for letter, bob in (("A", 0), ("B", 0), ("C", 2), ("D", 0)):
            for r in range(8):
                src = rots[r]
                emit(f"{name}{letter}{r + 1}", src, scale, bob if letter != "B" else 0)
        if block == "L":
            fr = dict(E=acts[3], M=acts[4], F=acts[5], G=tilt(stance, 10), H=tilt(stance, 30),
                      I=tilt(stance, 60), J=acts[7], K=acts[7], L=acts[7])
        else:
            fr = dict(E=stance, M=stance, F=add_blast(acts[1]), G=acts[2], H=acts[2], I=acts[3],
                      J=acts[4], K=acts[5], L=acts[7])
        for letter, im in fr.items():
            emit(f"{name}{letter}0", im, scale)
        replaced.add(name)
        # the procedural placeholder frames are superseded (rot-0 lumps would clash with rotations)
        for f in os.listdir(SPR):
            if f[:4] == name and f.endswith(".png"):
                os.remove(os.path.join(SPR, f))
    boss = Image.open(os.path.join(RAW, "bosses.png")).convert("RGB")
    for name, (row, world) in BOSSES.items():
        c = [cutout(boss.crop((i * CELL, row * BOSS_CELL_H, (i + 1) * CELL, (row + 1) * BOSS_CELL_H))) for i in range(16)]
        rots = c[:7] + [c[1].transpose(Image.FLIP_LEFT_RIGHT)]
        sb = c[0].getbbox()
        scale = (sb[3] - sb[1]) / world
        for letter, bob in (("A", 0), ("B", 0), ("C", 2), ("D", 0)):
            for r in range(8):
                emit(f"{name}{letter}{r + 1}", rots[r], scale, bob)
        fr = dict(E=c[9], M=c[10], F=c[11], N=c[12], G=c[13], H=c[13], I=c[14], J=c[14], K=c[15], L=c[15])
        for letter, im in fr.items():
            emit(f"{name}{letter}0", im, scale)
        replaced.add(name)
        for f in os.listdir(SPR):
            if f[:4] == name and f.endswith(".png"):
                os.remove(os.path.join(SPR, f))
    ex = Image.open(os.path.join(RAW, "extras.png")).convert("RGB")
    for name, ((y0, y1), world, fmap) in EXTRAS.items():
        if isinstance(world, str):
            world = heights.get(world) or Image.open(os.path.join(SPR, world + "A0.png")).height
        c = [cutout(ex.crop((i * CELL - (26 if i == 15 else 0), y0, (i + 1) * CELL, y1))) for i in range(16)]
        sb = c[0].getbbox()
        scale = (sb[3] - sb[1]) / world
        for letter, bob in (("A", 0), ("B", 0), ("C", 2 if name != "DZMC" else 0), ("D", 0)):
            for r in range(8):
                emit(f"{name}{letter}{r + 1}", c[r], scale, bob)
        for letter, idx in fmap.items():
            im = c[abs(idx)]
            if idx < 0:                                  # negative index = burnt-out wreck version
                arr = np.asarray(im).copy(); arr[..., :3] = (arr[..., :3] * 0.38).astype(np.uint8)
                im = Image.fromarray(arr, "RGBA")
            emit(f"{name}{letter}0", im, scale)
        replaced.add(name)
        for f in os.listdir(SPR):
            if f[:4] == name and f.endswith(".png"):
                os.remove(os.path.join(SPR, f))
    # grid sheets: N rows x 16 cols; cols 0-7 = rotations 1-8, cols 8-15 = actions (see GRIDS)
    for fname, nrows, cast, fmap in GRIDS:
        sheet = Image.open(os.path.join(RAW, fname)).convert("RGB")
        rh = sheet.height / nrows
        for name, (row, world) in cast.items():
            if isinstance(world, str):
                world = heights.get(world) or Image.open(os.path.join(SPR, world + "A0.png")).height
            c = [cutout(sheet.crop((i * CELL - (26 if i == 15 else 0), round(row * rh), (i + 1) * CELL, round((row + 1) * rh)))) for i in range(16)]
            sb = c[0].getbbox()
            scale = (sb[3] - sb[1]) / world
            for letter, bob in (("A", 0), ("B", 0), ("C", 2), ("D", 0)):
                for r in range(8):
                    emit(f"{name}{letter}{r + 1}", c[r], scale, bob)
            for letter, idx in fmap.items():
                emit(f"{name}{letter}0", c[idx], scale)
            replaced.add(name)
            for f in os.listdir(SPR):
                if f[:4] == name and f.endswith(".png"):
                    os.remove(os.path.join(SPR, f))
    import_full(replaced, heights)
    import_frost(replaced)
    import_guns(replaced)
    import_misc(replaced)
    import_pickups(replaced)
    codec_from_sprite("DZGPA1", "CPPATRL")
    codec_from_sprite("DZFTA1", "CPFROST", 0.5, (30, 8, 30))
    for f in os.listdir(SPR):
        if f[:4] in replaced and f.endswith(".png"):
            os.remove(os.path.join(SPR, f))
    with open(os.path.join(PK3, "textures.usersprites"), "w") as f:
        f.write("// generated by tools/import_sheets.py from raw_sprites/user/\n" + "\n".join(TEXDEFS + PSP) + "\n")
    bm = os.path.join(PK3, "gldefs.brightmaps")
    if os.path.exists(bm):
        keep = [l for l in open(bm).read().splitlines()
                if not (l.startswith("brightmap sprite") and l.split()[2][:4] in replaced)]
        open(bm, "w").write("\n".join(keep) + "\n")
    print(f"user sheets: {len(replaced)} characters, {len(TEXDEFS)} frames")


if __name__ == "__main__":
    if "--preview" in sys.argv:
        turn = Image.open(os.path.join(RAW, "turnaround.png")).convert("RGB")
        act = Image.open(os.path.join(RAW, "actions.png")).convert("RGB")
        sheet = Image.new("RGBA", (16 * 90, 18 * 90), (40, 120, 200, 255))
        for k, (name, (block, row, _)) in enumerate(CAST.items()):
            for i in range(8):
                for j, sh in enumerate((turn, act)):
                    c = cutout(cell(sh, block, row, i))
                    if c: sheet.alpha_composite(c, ((j * 8 + i) * 90, k * 90))
        sheet.save(sys.argv[-1])
    else:
        main()
