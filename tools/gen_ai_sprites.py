#!/usr/bin/env python3
"""HQ anime pixel-art sprites via the OpenAI image API -> sliced, palette-cleaned GZDoom sprites.

Target look: high-detail 90s anime fighting-game pixel art (JUS/MUGEN-style sprite sheets), original
Dragon Ball Z-inspired characters. One sheet per character (8 poses in a row) keeps the character
consistent; the slicer cuts poses apart on transparent gaps and maps them onto our frame letters.

  python3 tools/gen_ai_sprites.py --generate [NAME ...]   # call the API for missing sheets (needs key)
  python3 tools/gen_ai_sprites.py --force NAME            # regenerate a sheet
  python3 tools/gen_ai_sprites.py                         # process cached sheets only (what CI runs)
  --backend pollinations                                   # free Pollinations account key instead of OpenAI

Raw sheets are cached in raw_sprites/ai/<NAME>.png and committed, so builds never need the key.
Keys: OPENAI_API_KEY / POLLINATIONS_API_KEY env vars, or network secrets on api.openai.com / gen.pollinations.ai
(the session proxy injects them). Backgrounds without alpha are chroma-keyed from the sheet borders.
Processed sprites overwrite the procedural placeholders of the same name.
"""
import os, sys, json, base64, argparse, urllib.request
import numpy as np
from PIL import Image
from sprite_tools import add_outline, save_with_grab

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "raw_sprites", "ai")
SPR = os.path.join(HERE, "..", "pk3", "sprites")
GFX = os.path.join(HERE, "..", "pk3", "graphics")
AIS = os.path.join(HERE, "..", "pk3", "aisprites")      # hi-res frames, mapped onto sprite names via TEXTURES
TEXDEFS = []


def emit(name, img, ox, oy, scale):
    """Save a hi-res frame and register it as sprite `name` drawn `scale`x smaller (same world size as placeholder)."""
    os.makedirs(AIS, exist_ok=True)
    img.save(os.path.join(AIS, name + ".png"))
    TEXDEFS.append(f'sprite {name}, {img.width}, {img.height} {{ XScale {scale:.4f} YScale {scale:.4f} '
                   f'Offset {ox}, {oy} Patch "aisprites/{name}.png", 0, 0 }}')
    bm = os.path.join(HERE, "..", "pk3", "brightmaps", name + ".png")
    if os.path.exists(bm): os.remove(bm)                 # procedural brightmap no longer matches

STYLE = ("High-detail 16-bit fighting game pixel art sprite sheet, 90s anime fighting game style like JUS / MUGEN "
         "character sheets, Dragon Ball Z inspired ORIGINAL character (not an existing character), bold dark outlines, "
         "cel shading with 3-4 tones per colour, detailed muscles and cloth folds, vibrant saturated colours, crisp hard "
         "pixels, no blur. Fully transparent background. All poses show the SAME character at the SAME scale, full body "
         "head to feet, evenly spaced in ONE horizontal row with clear empty space between poses. No text, no labels, no "
         "ground shadow, no frame borders.")

POSES8 = ("Eight poses left to right, all in a 3/4 front view facing the viewer: 1 combat stance; 2 walking toward viewer, "
          "left leg forward; 3 walking toward viewer, right leg forward; 4 charging an energy attack with a glowing aura; "
          "5 firing an energy blast straight at the viewer with a bright muzzle glow; 6 hurt, recoiling backwards; "
          "7 falling backwards, knocked off their feet; 8 lying defeated flat on the ground.")
# pose index (0-based) for each frame letter we use in ZScript
MAP8 = dict(A=1, B=0, C=2, D=0, E=3, F=4, M=3, G=5, H=5, I=6, J=6, K=7, L=7)

CHARS = {
    "DZSC": (112, "Frieza Force scout trooper: lean green-skinned alien soldier, white chest battle armour with pale yellow "
                  "shoulder pads over a navy bodysuit, purple helmet, green glass scouter over the left eye, white gloves "
                  "and boots, shoots magenta energy blasts from the palm."),
    "DZHV": (112, "Hover-jet elite soldier of an alien space army: orange-skinned horned alien in white battle armour with "
                  "cream shoulder pads, purple bodysuit, red scouter, twin jet thrusters on his back blasting orange flame "
                  "under his feet as he hovers, fires yellow ki bolts."),
    "DZSB": (96,  "Small bio-engineered plant warrior: bright green wrinkled skin, bulbous veined head, glowing red eyes, "
                  "clawed hands, hunched predatory posture, faint green glow, grows from a seed pod."),
    "DZBR": (128, "Huge hulking alien heavy bruiser: pink skin, horned head, massive arms, white battle armour with huge "
                  "brown shoulder pads, dark bodysuit, green scouter, fists crackling with purple energy."),
    "DZSR": (116, "Low-class Saiyan-style raider warrior: spiky black hair, brown monkey tail wrapped at the waist, dark "
                  "brown chest armour with tan shoulder straps over a black bodysuit, bare muscular arms, green scouter, "
                  "yellow ki aura."),
    "DZSE": (122, "Elite Saiyan-style commander: tall spiky black hair, white and gold battle armour with long yellow shoulder "
                  "guards, royal blue bodysuit, flowing crimson cape, red scouter, cupping hands to charge a purple "
                  "beam attack."),
    "DZRF": (112, "Red Ribbon Army style rifleman: human soldier in a grey-tan military uniform and steel helmet, red "
                  "armband, brown boots and gloves, holding a chunky futuristic plasma rifle that fires red bolts."),
    "DZTR": (112, "Rebel deserter soldier: human in a tattered grey-tan military uniform, no helmet, messy brown hair with a "
                  "cyan cloth headband, torn-off red armband, holding a chunky futuristic plasma rifle firing cyan bolts."),
    "DZRT": (118, "Heavy riot trooper of a villainous private army: bulky black body armour, dark helmet with a glowing red "
                  "visor, red armband, carrying a large translucent cyan energy riot shield in front of the body."),
    "DZC1": (104, "Frightened 90s anime city civilian: young man in an orange t-shirt, blue jeans, white sneakers, yellow "
                  "baseball cap, panicking with arms raised."),
    "DZC2": (104, "Frightened 90s anime city civilian: woman with long black hair in a light blue blouse and cream trousers, "
                  "red shoes, panicking with arms raised."),
    "DZC3": (104, "Frightened 90s anime city civilian: teenager with teal hair in a pink hoodie and purple shorts, white "
                  "sneakers, panicking with arms raised."),
    "DZAN": (124, "Cyborg army commander: older man with a white military cap bearing a red ribbon emblem, pale grey skin, "
                  "glowing red cybernetic eyes, black and crimson armoured uniform with a white emblem, mechanical arm."),
    "DZA2": (136, "Monstrous bio-android transformation: green-skinned hulking android with white spiky hair, exposed glowing "
                  "red circuitry, cracked black and green armour plates, red ribbon emblem fused into the chest."),
    "DZGN": (126, "Alien warlord general: lavender-skinned horned alien with a purple cape, white chest armour with large "
                  "white shoulder plates, purple bodysuit, glowing magenta eyes, hovering slightly, pink death-beam finger."),
    "DZG2": (132, "Golden transformed alien warlord: sleek gold carapace with white armour plates, black horns, glowing "
                  "magenta eyes, golden cape, radiant gold aura, hovering."),
    "DZDR": (64,  "Red Ribbon Army style flying recon drone: round grey metal sphere robot with a single red laser eye, "
                  "two small side wings with rotor blades, antenna, no legs."),
    "DZMC": (150, "Red Ribbon Army style piloted battle jacket mech: squat red armoured walking mech with a glass cockpit "
                  "dome showing the pilot, twin shoulder missile pods, a gatling cannon arm, thick stompy legs."),
}

WEAPON_STYLE = ("High-detail 16-bit pixel art, 90s anime style, first-person shooter weapon viewmodel as in retro "
                "boomer shooters: the gun is held in a brown-gloved right hand with a grey-tan sleeve and red ribbon cuff, "
                "seen from behind the shooter's right shoulder, angled so the barrel points up and to the left toward the "
                "centre of the screen. Bold dark outlines, cel shading, transparent background, no text. Two versions side "
                "by side with empty space between them: LEFT = idle, RIGHT = firing with a big bright muzzle flash.")
WEAPONS = {
    "DZW1": "RRA-99 'Buster' sidearm: compact chunky red and gunmetal energy pistol with a glowing cyan power cell.",
    "DZW2": "'Kame-Buster' pulse carbine: yellow and gunmetal energy carbine with a vented barrel shroud and a glowing "
            "yellow magazine.",
    "DZW3": "RR-40 'Dodon' rail-shotgun: heavy dark red twin-barrel shotgun wrapped in glowing orange rail coils with a pump grip.",
    "DZW4": "'Galick' heavy beam cannon: big purple-grey cylindrical beam cannon with four glowing violet coil rings and a crystal lens.",
    "DZW5": "'Spirit Overload' launcher: bulky white and blue launcher with a glass cage holding a glowing blue energy sphere.",
}


def api_generate(prompt, size="1536x1024"):
    key = os.environ.get("OPENAI_API_KEY", "sk-proxy-injected")
    body = json.dumps(dict(model="gpt-image-1", prompt=prompt, size=size, quality="high",
                           background="transparent", output_format="png", n=1)).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", body,
                                 {"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read())
    return base64.b64decode(data["data"][0]["b64_json"])


def api_generate_pollinations(prompt, w=1536, h=640):
    import urllib.parse
    key = os.environ.get("POLLINATIONS_API_KEY", "proxy-injected")
    prompt = prompt.replace("Fully transparent background.", "Solid flat pure magenta #FF00FF background.")
    url = ("https://gen.pollinations.ai/image/" + urllib.parse.quote(prompt) +
           f"?model=flux&width={w}&height={h}&nologo=true&enhance=false&seed=1989")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def key_background(im, thresh=70):
    """Opaque sheet (JPEG/flat colour bg): flood the border colour to transparency."""
    im = im.convert("RGBA")
    if np.array(im)[..., 3].min() < 250:
        return im                                   # already has real transparency
    from PIL import ImageDraw
    w, h = im.size
    for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]:
        if im.getpixel(xy)[3]:
            ImageDraw.floodfill(im, xy, (0, 0, 0, 0), thresh=thresh)
    a = np.array(im); a[(a[..., 0] > 200) & (a[..., 2] > 200) & (a[..., 1] < 90), 3] = 0   # leftover magenta specks
    return Image.fromarray(a, "RGBA")


def split_poses(im, expect):
    """Cut a sheet into pose images on transparent column gaps (largest gaps first)."""
    a = np.array(im)[..., 3] > 40
    cols = a.any(axis=0)
    runs, x = [], 0
    while x < len(cols):
        if cols[x]:
            s = x
            while x < len(cols) and cols[x]: x += 1
            runs.append([s, x])
        x += 1
    # merge fragments (stray hair/aura pixels) into neighbours until we have `expect` poses
    while len(runs) > expect:
        gaps = [(runs[i + 1][0] - runs[i][1], i) for i in range(len(runs) - 1)]
        _, i = min(gaps)
        runs[i] = [runs[i][0], runs[i + 1][1]]; del runs[i + 1]
    out = []
    for s, e in runs:
        crop = im.crop((s, 0, e, im.height))
        bb = crop.getbbox()
        out.append(crop.crop(bb) if bb else crop)
    return out


def pixelize(im, scale, colors=40):
    w, h = max(1, round(im.width * scale)), max(1, round(im.height * scale))
    small = im.resize((w, h), Image.LANCZOS)
    arr = np.array(small); arr[..., 3] = np.where(arr[..., 3] > 110, 255, 0)
    small = Image.fromarray(arr, "RGBA")
    alpha = small.split()[3]
    q = small.convert("RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGBA")
    q.putalpha(alpha)
    return add_outline(q)


def find_raw(name):
    """Sheets may be dropped in by hand (e.g. made in Microsoft Copilot / Designer): any common format,
    any case, e.g. raw_sprites/ai/DZSC.jpg or dzsc.webp."""
    if not os.path.isdir(RAW):
        return None
    for f in sorted(os.listdir(RAW)):
        stem, ext = os.path.splitext(f)
        if stem.upper() == name and ext.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            return os.path.join(RAW, f)
    return None


def process_char(name, target_h):
    path = find_raw(name)
    if not path:
        return False
    poses = split_poses(key_background(Image.open(path).convert("RGBA")), 8)
    if len(poses) < 8:
        print(f"  ! {name}: found {len(poses)} poses, need 8 - regenerate with --force {name}")
        return False
    scale = target_h / poses[0].height            # stance pose sets the scale; others keep relative size
    ref = os.path.join(SPR, f"{name}A0.png")       # placeholder defines the in-world size
    world = Image.open(ref).height if os.path.exists(ref) else target_h
    for letter, idx in MAP8.items():
        p = pixelize(poses[idx], scale)
        emit(f"{name}{letter}0", p, p.width // 2, p.height - 1, target_h / world)
    return True


def process_weapon(name):
    path = find_raw(name)
    if not path:
        return False
    halves = split_poses(key_background(Image.open(path).convert("RGBA")), 2)
    if len(halves) < 2:
        return False
    HI = 2.0                                           # viewmodels stored at 2x the 320x200 HUD resolution
    scale = 190 * HI / max(h.width for h in halves)
    frames = {"A": 0, "B": 1, "C": 1, "D": 1, "E": 1}
    for letter, idx in frames.items():
        if not os.path.exists(os.path.join(SPR, f"{name}{letter}0.png")):
            continue                                   # only replace frames the weapon actually uses
        p = pixelize(halves[idx], scale, 48)
        x = 330 - p.width / HI; y = 204 - p.height / HI  # hug the bottom-right corner (off-center, Boltgun-style)
        emit(f"{name}{letter}0", p, int(-x * HI), int((32 - y) * HI), HI)
    return True


MANUAL = (" IMPORTANT: plain flat solid white background, nothing else in the image; one single horizontal row; "
          "poses must not touch or overlap.")


def write_prompt_sheet():
    out = os.path.join(HERE, "..", "SPRITE_PROMPTS.md")
    L = ["# Sprite prompts for Microsoft Copilot / Designer (or any image generator)", "",
         "1. Open https://copilot.microsoft.com (or https://designer.microsoft.com/image-creator), signed in.",
         "2. Paste one prompt below. Pick the best result where all poses are separate, in one row, on a plain background.",
         "   Wide images work best: if the tool offers a size, choose **landscape / wide**.",
         "3. Save it named exactly as the heading (e.g. `DZSC.jpg` or `DZSC.png`).",
         "4. On GitHub: open the repo, go to `raw_sprites/ai/`, **Add file -> Upload files**, drop the images, Commit.",
         "5. The build turns them into in-game sprites automatically. Grab the new zip from the latest Release.",
         "", "Tips: if a pose sheet comes out with text, labels, or overlapping poses, regenerate. Characters need",
         "**8 separate poses**; weapons need **2** (idle and firing).", ""]
    for n, (h, d) in CHARS.items():
        L += [f"## {n}", "", "```", STYLE.replace("Fully transparent background. ", "") + " " + POSES8 + " Character: " + d + MANUAL, "```", ""]
    for n, d in WEAPONS.items():
        L += [f"## {n}", "", "```", WEAPON_STYLE.replace("transparent background", "plain flat white background") + " Weapon: " + d + MANUAL.replace(" one single horizontal row;", ""), "```", ""]
    open(out, "w").write("\n".join(L))
    print("wrote", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", action="store_true"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--backend", choices=["openai", "pollinations"], default="openai")
    ap.add_argument("--prompts", action="store_true", help="write SPRITE_PROMPTS.md for manual generation")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    os.makedirs(RAW, exist_ok=True)
    jobs = [(n, STYLE + " " + POSES8 + " Character: " + d) for n, (_, d) in CHARS.items()] + \
           [(n, WEAPON_STYLE + " Weapon: " + d) for n, d in WEAPONS.items()]
    if a.prompts:
        write_prompt_sheet(); return
    if a.generate or a.force:
        for n, prompt in jobs:
            if a.names and n not in a.names:
                continue
            path = os.path.join(RAW, n + ".png")
            if os.path.exists(path) and not a.force:
                continue
            print("generating", n, "...", flush=True)
            try:
                gen = api_generate_pollinations if a.backend == "pollinations" else api_generate
                open(path, "wb").write(gen(prompt))
            except Exception as e:
                print(f"  ! {n}: {e}");
                if "401" in str(e) or "403" in str(e): sys.exit("no usable OpenAI key - see gen_ai_sprites.py header")
    done = [n for n, (h, _) in CHARS.items() if process_char(n, h)] + [n for n in WEAPONS if process_weapon(n)]
    with open(os.path.join(HERE, "..", "pk3", "textures.aisprites"), "w") as f:
        f.write("// generated by tools/gen_ai_sprites.py: hi-res AI frames scaled onto sprite names\n" + "\n".join(TEXDEFS) + "\n")
    bm = os.path.join(HERE, "..", "pk3", "gldefs.brightmaps")     # placeholder brightmaps don't fit the new art
    replaced = {t.split()[1].rstrip(",") for t in TEXDEFS}
    if replaced and os.path.exists(bm):
        keep = [l for l in open(bm).read().splitlines() if not (l.startswith("brightmap sprite") and l.split()[2] in replaced)]
        open(bm, "w").write("\n".join(keep) + "\n")
    print("ai sprites processed:", len(done), done if done else "(none cached yet - procedural placeholders in use)")


if __name__ == "__main__":
    main()
