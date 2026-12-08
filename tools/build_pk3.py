#!/usr/bin/env python3
"""One-shot build: generate textures, sounds, sprites, maps (validated) and zip dist/dbz_boltgun.pk3."""
import os, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PK3_SRC = os.path.join(ROOT, "pk3")
DIST = os.path.join(ROOT, "dist")


def run(script):
    print(f"== {script}")
    subprocess.run([sys.executable, os.path.join(HERE, script)], check=True)


def main():
    for s in ("gen_textures.py", "gen_sfx.py", "gen_sprites.py", "gen_hud.py", "gen_hudart.py", "sprite_tools.py", "gen_ai_sprites.py", "import_sheets.py", "gen_music.py", "gen_frontend.py", "build_maps.py"):
        run(s)
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "dbz_boltgun.pk3")
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(PK3_SRC):
            for f in sorted(files):
                full = os.path.join(base, f)
                arc = os.path.relpath(full, PK3_SRC).replace(os.sep, "/")
                # maps are already-compressed WADs; store them so GZDoom can seek quickly
                z.write(full, arc, zipfile.ZIP_STORED if arc.endswith(".wad") else zipfile.ZIP_DEFLATED)
                n += 1
    print(f"== wrote {out} ({n} files, {os.path.getsize(out) // 1024} KiB)")


if __name__ == "__main__":
    main()
