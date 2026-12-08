#!/usr/bin/env python3
"""Front-end art: logo, title page, menu logo, intermission backdrop, help/controls page, ending + credits pages,
and the ENDOOM quit screen. Composed from the generated skies and the imported character art, so it runs
after gen_textures / import_sheets. Pages are 1280x800 sources registered at 320x200 (scale 4) in TEXTURES.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
PK3 = os.path.join(HERE, "..", "pk3")
OUT = os.path.join(PK3, "frontend")
USR = os.path.join(PK3, "usersprites")
GFX = os.path.join(PK3, "graphics")
TEX = os.path.join(PK3, "textures")
W, H = 1280, 800
DEFS = []

FONT_BOLD = ["/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
FONT_MONO = ["/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"]


def font(size, mono=False):
    for p in (FONT_MONO if mono else FONT_BOLD):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def load(path):
    return Image.open(path).convert("RGBA") if os.path.exists(path) else None


def spr(name):
    return load(os.path.join(USR, name + ".png")) or load(os.path.join(PK3, "sprites", name + ".png"))


def paste(dst, im, x, y, scale=1.0, dark=0.0, tint=None, add=False, flip=False, anchor="bottom"):
    """Paste a sprite scaled (nearest - keeps the pixel look) with its bottom-centre (or centre) at x, y."""
    if im is None: return
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.NEAREST)
    if dark or tint:
        a = np.asarray(im).astype(float)
        if dark: a[..., :3] *= (1 - dark)
        if tint: a[..., :3] = a[..., :3] * 0.55 + np.array(tint) * 0.45 * (a[..., :3].mean(2, keepdims=True) / 255 + 0.3)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    px, py = int(x - im.width / 2), int(y - (im.height if anchor == "bottom" else im.height / 2))
    if add:
        layer = Image.new("RGBA", dst.size, (0, 0, 0, 0)); layer.paste(im, (px, py), im)
        a = np.asarray(layer).astype(float); al = a[..., 3:] / 255
        base = np.asarray(dst).astype(float)
        base[..., :3] = np.minimum(255, base[..., :3] + a[..., :3] * al)
        dst.paste(Image.fromarray(base.astype(np.uint8), "RGBA"))
    else:
        layer = Image.new("RGBA", dst.size, (0, 0, 0, 0)); layer.paste(im, (px, py), im)
        dst.alpha_composite(layer)


def sky(name, dark=0.0, warm=None):
    s = load(os.path.join(TEX, name + ".png"))
    if s is None:
        s = Image.new("RGBA", (W, H), (60, 20, 30, 255))
    s = s.resize((int(s.width * H / s.height * 1.0), H), Image.NEAREST)
    if s.width < W: s = s.resize((W, H), Image.NEAREST)
    s = s.crop((0, 0, W, H))
    a = np.asarray(s).astype(float)
    g = np.linspace(0, 1, H)[:, None, None]
    a[..., :3] *= (1 - dark * g)                       # darker towards the ground
    if warm: a[..., :3] = a[..., :3] * 0.7 + np.array(warm) * 0.3
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def outline_text(d_img, xy, text, f, fill, stroke=(0, 0, 0), sw=6, anchor="mm"):
    d = ImageDraw.Draw(d_img)
    d.text(xy, text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)


def logo():
    """RED RIBBON / REBELLION: gradient-filled block letters, black + white outline, ribbon swoosh."""
    L = Image.new("RGBA", (1100, 380), (0, 0, 0, 0))
    lines = [("RED RIBBON", 150, 110), ("REBELLION", 182, 262)]
    mask = Image.new("L", L.size, 0); md = ImageDraw.Draw(mask)
    od = ImageDraw.Draw(L)
    for text, size, y in lines:
        f = font(size)
        od.text((550 + 8, y + 10), text, font=f, fill=(0, 0, 0, 200), anchor="mm", stroke_width=16, stroke_fill=(0, 0, 0, 200))
        od.text((550, y), text, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=16, stroke_fill=(255, 255, 255, 255))
        od.text((550, y), text, font=f, fill=(0, 0, 0, 255), anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0, 255))
        md.text((550, y), text, font=f, fill=255, anchor="mm")
    # vertical gradient: gold top -> orange -> blood red, with a highlight band
    gy = np.linspace(0, 1, L.height)[:, None]
    top = np.array([255, 236, 120]); mid = np.array([255, 128, 24]); bot = np.array([200, 16, 24])
    grad = np.where(gy[..., None] < 0.5, top + (mid - top) * (gy[..., None] / 0.5), mid + (bot - mid) * ((gy[..., None] - 0.5) / 0.5))
    grad = np.repeat(grad, L.width, 1)
    # per-line gradient (restart for each line)
    for text, size, y in lines:
        y0, y1 = int(y - size * 0.45), int(y + size * 0.45)
        t = np.clip((np.arange(L.height) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
        line_grad = np.where(t < 0.5, top + (mid - top) * (t / 0.5), mid + (bot - mid) * ((t - 0.5) / 0.5))
        rows = slice(max(0, y0 - 20), min(L.height, y1 + 20))
        grad[rows] = np.repeat(line_grad[rows], L.width, 1)
    fill = np.zeros((L.height, L.width, 4), np.uint8)
    fill[..., :3] = grad.astype(np.uint8); fill[..., 3] = np.asarray(mask)
    L.alpha_composite(Image.fromarray(fill, "RGBA"))
    # ribbon swoosh between the lines
    sw = Image.new("RGBA", L.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sw)
    pts = [(60 + i * 10, 186 + int(14 * np.sin(i / 9.0))) for i in range(99)]
    sd.line(pts, fill=(0, 0, 0, 255), width=22); sd.line(pts, fill=(220, 20, 40, 255), width=12)
    sd.line([(x, y - 3) for x, y in pts], fill=(255, 120, 120, 255), width=3)
    L = Image.alpha_composite(sw, L)
    return L


def save_page(img, name, w=320, h=200):
    os.makedirs(OUT, exist_ok=True)
    src = "fe_" + name.lower()
    img.convert("RGBA").save(os.path.join(OUT, src + ".png"))
    sc = img.width / w
    DEFS.append(f'graphic {name}, {img.width}, {img.height} {{ XScale {sc:.4f} YScale {sc:.4f} Patch "frontend/{src}.png", 0, 0 }}')


def title_scene(lg, with_logo=True):
    img = sky("DBSKY3", dark=0.55)
    # distant explosions
    for (x, y, s, n) in ((180, 380, 2.4, "DZEXCA0"), (980, 330, 2.0, "DZEXDA0"), (640, 430, 1.6, "DZEXBA0"),
                         (1150, 460, 1.4, "DZEXCA0"), (90, 480, 1.2, "DZEXEA0")):
        e = spr(n.replace("A0", "0")) or spr(n)
        paste(img, e, x, y, s * 0.6, add=True, anchor="center")
    # looming bosses
    paste(img, spr("DZGNA1"), 1060, 800, 2.6, dark=0.45, tint=(120, 20, 40))
    paste(img, spr("DZANA1"), 230, 800, 2.5, dark=0.5, tint=(40, 20, 90))
    # the battle line: Frieza troops vs RRA rebels
    for i, (n, x, fl) in enumerate((("DZSCF0", 860, True), ("DZSRF0", 980, True), ("DZBRE0", 1120, True),
                                    ("DZTRF0", 330, False), ("DZRFF0", 450, False), ("DZNMF0", 200, False))):
        paste(img, spr(n), x, 800, 1.8, dark=0.15, flip=fl)
    # the hero: Ribbon-7 front and centre
    hero = load(os.path.join(GFX, "PFP4.png"))
    if hero:
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.ellipse((640 - 300, 520 - 120, 640 + 300, 860), fill=(255, 140, 30, 120))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))
        paste(img, hero, 640, 800, 2.6)
    v = Image.new("RGBA", img.size, (0, 0, 0, 0)); vd = ImageDraw.Draw(v)   # vignette
    for i in range(40):
        vd.rectangle((i * 4, i * 3, W - i * 4, H - i * 3), outline=(0, 0, 0, 6))
    img.alpha_composite(v)
    if with_logo:
        img.alpha_composite(lg.resize((880, 304), Image.LANCZOS), (200, 20))
        outline_text(img, (640, 336), "A FAN-MADE BOOMER SHOOTER", font(30), (255, 240, 200), sw=4)
    return img


def interpic():
    img = Image.new("RGBA", (W, H), (6, 22, 26, 255)); d = ImageDraw.Draw(img)
    for x in range(0, W, 40): d.line((x, 0, x, H), fill=(14, 52, 56), width=1)
    for y in range(0, H, 40): d.line((0, y, W, y), fill=(14, 52, 56), width=1)
    for r in range(120, 900, 120): d.ellipse((W - 260 - r, 560 - r, W - 260 + r, 560 + r), outline=(20, 80, 70), width=2)
    for k in range(60):
        a = np.radians(k * 0.9 + 20); d.line((W - 260, 560, W - 260 + 900 * np.cos(a), 560 - 900 * np.sin(a)), fill=(10, 60 + k, 50 + k // 2))
    paste(img, spr("DZGNA1"), 1080, 800, 2.4, dark=0.7, tint=(20, 120, 90))
    paste(img, spr("DZANA1"), 180, 800, 2.2, dark=0.75, tint=(20, 120, 90))
    d.rectangle((0, 0, W, 36), fill=(0, 0, 0)); d.rectangle((0, H - 36, W, H), fill=(0, 0, 0))
    d.text((24, 18), "SCOUTER // MISSION DEBRIEF", font=font(22, True), fill=(80, 255, 200), anchor="lm")
    d.text((W - 24, H - 18), "RIBBON-7  ::  STATUS NOMINAL", font=font(22, True), fill=(80, 255, 200), anchor="rm")
    return img


def text_page(title, lines, bg, accent=(255, 200, 60), hero=None, size=30):
    img = bg.copy(); d = ImageDraw.Draw(img)
    shade = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shade).rounded_rectangle((90, 60, W - 90, H - 60), 24, fill=(0, 8, 14, 205), outline=(64, 220, 255, 255), width=4)
    img.alpha_composite(shade)
    if hero: paste(img, hero, W - 230, H - 64, 1.7)
    outline_text(img, (W // 2, 120), title, font(64), accent, sw=5)
    f = font(size, True); y = 200
    for ln in lines:
        if ln.startswith("#"):
            d.text((150, y), ln[1:], font=font(size + 2), fill=accent); y += size + 16
        else:
            d.text((150, y), ln, font=f, fill=(225, 240, 245)); y += size + 10
    return img


def endoom():
    """80x25 text-mode quit screen (char, attribute) pairs."""
    rows = [""] * 25
    msg = ["RED RIBBON REBELLION", "", "Thanks for playing, Ribbon-7.",
           "The Z-Fighters will be back. Until then, Earth is in your hands.", "",
           "A non-commercial fan project. Engine: GZDoom  |  IWAD: Freedoom",
           "Dragon Ball is the property of its owners; this mod is not affiliated with them."]
    buf = bytearray()
    for r in range(25):
        line = ""
        attr = 0x4F if r < 3 else 0x07
        if 3 <= r - 6 + 3 < 3 + len(msg) and r >= 6 and r - 6 < len(msg):
            line = msg[r - 6].center(80)
            attr = 0x0E if r == 6 else (0x0B if r in (8, 9) else 0x07)
        if r == 1: line = "R E D   R I B B O N   R E B E L L I O N".center(80); attr = 0x4E
        line = line.ljust(80)[:80]
        for ch in line:
            buf += bytes([ord(ch) if ord(ch) < 128 else 32, attr])
    with open(os.path.join(PK3, "ENDOOM"), "wb") as f:
        f.write(bytes(buf))


def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(GFX, exist_ok=True)
    lg = logo()
    lg.save(os.path.join(OUT, "FELOGO.png"))
    DEFS.append(f'graphic DBZLOGO, 1100, 380 {{ XScale {1100 / 275:.4f} YScale {380 / 95:.4f} Patch "frontend/FELOGO.png", 0, 0 }}')
    DEFS.append(f'graphic M_DOOM, 1100, 380 {{ XScale {1100 / 240:.4f} YScale {380 / 83:.4f} Patch "frontend/FELOGO.png", 0, 0 }}')
    save_page(title_scene(lg), "TITLEPIC")
    save_page(interpic(), "INTERPIC")
    dawn = sky("DBSKY1", dark=0.3)
    for n, x in (("DZTRA1", 380), ("DZNMA1", 520), ("DZR4A1", 760), ("DZC2A1", 900), ("DZC3A1", 980)):
        paste(dawn, spr(n), x, 780, 1.6)
    paste(dawn, load(os.path.join(GFX, "PFP1.png")), 640, 800, 2.4)
    outline_text(dawn, (640, 96), "EARTH STILL STANDS", font(84), (255, 220, 90), sw=7)
    outline_text(dawn, (640, 170), "Thanks for playing, Ribbon-7", font(36), (255, 255, 255), sw=4)
    save_page(dawn, "DBZEND1")
    bg = sky("DBSKY2", dark=0.6)
    save_page(text_page("FIELD MANUAL", [
        "#MOVEMENT",
        "WASD move   MOUSE aim   SPACE jump",
        "Hold SPACE in the air  - ki-hover (uses ki)",
        "Q  ki dash: kills light enemies on contact",
        "#COMBAT",
        "LMB fire   R reload   1-7 weapons",
        "F  ki-jab with the off-hand gauntlet",
        "Red line on screen = beam charging: MOVE",
        "#SCOUTER",
        "Radar blips: red enemies, green allies",
        "Rescue civilians for morale armour",
    ], bg, hero=load(os.path.join(GFX, "PFP1.png")), size=28), "HELP1")
    save_page(text_page("CREDITS", [
        "#RED RIBBON REBELLION",
        "Design, code, maps, music & sound",
        "  generated with Claude Code tooling",
        "Character, weapon & HUD art",
        "  supplied by the project owner",
        "#BUILT ON",
        "GZDoom engine (GPL)  -  Freedoom IWAD (BSD)",
        "#FAN PROJECT",
        "Non-commercial. Dragon Ball belongs to its",
        "owners; this mod is not affiliated with them.",
    ], sky("DBSKY4", dark=0.6), size=28), "DBZCRED")
    for i, sk in ((1, "DBSKY2"), (2, "DBSKY3"), (3, "DBSKY4")):     # act-end text backdrops
        save_page(sky(sk, dark=0.0).convert("RGB").point(lambda v: int(v * 0.17)), f"DBZTXT{i}")
    endoom()
    with open(os.path.join(PK3, "textures.frontend"), "w") as f:
        f.write("// generated by tools/gen_frontend.py\n" + "\n".join(DEFS) + "\n")
    print(f"frontend: {len(DEFS)} graphics + ENDOOM")


if __name__ == "__main__":
    main()
