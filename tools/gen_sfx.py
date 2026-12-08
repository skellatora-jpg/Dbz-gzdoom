#!/usr/bin/env python3
"""Synthesize retro anime SFX as 16-bit mono WAVs (numpy only) + write SNDINFO."""
import os, wave
import numpy as np

SR = 22050
ROOT = os.path.join(os.path.dirname(__file__), "..", "pk3")
OUT = os.path.join(ROOT, "sounds")
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.005, r=0.1):
    e = np.ones(n); na = max(1, int(a * SR)); nr = max(1, min(n, int(r * SR)))
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr)
    return e


def sweep(f0, f1, d, wave_fn=np.sin):
    f = np.linspace(f0, f1, int(SR * d))
    return wave_fn(2 * np.pi * np.cumsum(f) / SR)


def square(x):
    return np.sign(np.sin(x))


def noise(d):
    return rng.uniform(-1, 1, int(SR * d))


def lowpass(x, k=8):
    return np.convolve(x, np.ones(k) / k, mode="same")


def crush(x, bits=6):
    q = 2 ** bits
    return np.round(x * q) / q


def write(name, x, vol=0.8):
    x = np.asarray(x, dtype=float)
    x = x / max(1e-6, np.abs(x).max()) * vol
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


SOUNDS = {}


def snd(alias, name):
    SOUNDS[alias] = name


def main():
    # scouter beep: two short square chirps
    b = np.concatenate([square(2 * np.pi * 2200 * t(0.05)) * env(int(SR * .05), r=.01), np.zeros(int(SR * .04)),
                        square(2 * np.pi * 2900 * t(0.07)) * env(int(SR * .07), r=.02)])
    write("dscouter", b, .5); snd("dbz/scouter", "dscouter")
    # beam charge: rising pitch + tremolo + noise shimmer (1.3s telegraph)
    d = 1.3; c = sweep(180, 1400, d, square) * 0.5 + sweep(360, 2800, d) * 0.3
    c *= (0.6 + 0.4 * np.sin(2 * np.pi * np.linspace(6, 30, len(c)) * t(d))) * np.linspace(0.3, 1, len(c))
    c += lowpass(noise(d), 3) * np.linspace(0, .4, len(c))
    write("dcharge", c * env(len(c), .02, .02), .7); snd("dbz/charge", "dcharge")
    # beam fire: roaring noise + low sweep
    d = 1.0; f = lowpass(noise(d), 4) * 0.7 + sweep(300, 120, d, square) * 0.4
    write("dbeam", crush(f * env(len(f), .005, .4)), .9); snd("dbz/beam", "dbeam")
    # Z-vanish "bzz-shhh": buzz then airy whoosh
    bz = square(2 * np.pi * 90 * t(.08)) * square(2 * np.pi * 1300 * t(.08)) * env(int(SR * .08), r=.02)
    sh = lowpass(noise(.22), 2) * np.linspace(1, 0, int(SR * .22)) ** 2
    write("dvanish", np.concatenate([bz, sh]), .7); snd("dbz/vanish", "dvanish")
    # blaster pew
    write("dblast", sweep(1800, 300, .18, square) * env(int(SR * .18), r=.12), .6); snd("dbz/blaster", "dblast")
    # explosion
    d = 1.2; e = lowpass(noise(d), 12) * np.exp(-3 * t(d)) + sweep(90, 30, d) * np.exp(-4 * t(d))
    write("dexplode", crush(e, 5), .95); snd("dbz/explode", "dexplode")
    # ki jab: punchy thump + crack
    j = sweep(220, 50, .12) * env(int(SR * .12), .001, .08) + noise(.12) * np.exp(-40 * t(.12)) * .6
    write("dkijab", j, .9); snd("dbz/kijab", "dkijab")
    # dash whoosh
    w = lowpass(noise(.3), 3) * np.sin(np.pi * np.linspace(0, 1, int(SR * .3)))
    write("ddash", w, .7); snd("dbz/dash", "ddash")
    # radio / codec chirp
    r = np.concatenate([square(2 * np.pi * 1200 * t(.04)), square(2 * np.pi * 1600 * t(.04)), noise(.1) * .3])
    write("dradio", crush(r * env(len(r), .001, .05), 4), .45); snd("dbz/radio", "dradio")
    # ki vent launch
    write("dkivent", sweep(200, 900, .35) * env(int(SR * .35), .01, .2) + lowpass(noise(.35), 4) * .3, .7)
    snd("dbz/kivent", "dkivent")
    # weapon shots
    write("dpistol", (sweep(900, 200, .14, square) + noise(.14) * .4) * env(int(SR * .14), .001, .1), .7)
    write("dcarbine", (sweep(1400, 500, .09, square) * .7 + noise(.09) * .2) * env(int(SR * .09), .001, .06), .6)
    write("dshotgun", crush((lowpass(noise(.45), 3) * np.exp(-7 * t(.45)) + sweep(160, 40, .45) * np.exp(-6 * t(.45)))), .95)
    write("dlaunch", sweep(120, 600, .5) * env(int(SR * .5), .01, .2) + lowpass(noise(.5), 6) * .4, .8)
    write("dpickup", np.concatenate([square(2 * np.pi * f * t(.05)) for f in (880, 1320, 1760)]) * .5, .5)
    for a, n in (("dbz/pistol", "dpistol"), ("dbz/carbine", "dcarbine"), ("dbz/shotgun", "dshotgun"),
                 ("dbz/launcher", "dlaunch"), ("dbz/pickup", "dpickup")):
        snd(a, n)
    # ---- creatures, impacts, world
    write("dhover", lowpass(noise(.4), 6) * (0.6 + 0.4 * np.sin(2 * np.pi * 18 * t(.4))) * env(int(SR * .4), .05, .15), .35)
    write("dhit", (noise(.08) * np.exp(-30 * t(.08)) + sweep(400, 120, .08) * .6), .7)
    for i, (f0, f1) in enumerate(((260, 140), (200, 110))):
        g = sweep(f0, f1, .22, square) * (0.7 + 0.3 * np.sin(2 * np.pi * 30 * t(.22))) * env(int(SR * .22), .01, .1)
        write("dgrunt" if i == 0 else "ddeath", lowpass(g, 4) if i == 0 else lowpass(np.concatenate([g, sweep(110, 50, .4, square) * np.linspace(1, 0, int(SR * .4))]), 5), .7)
    write("dpump", np.concatenate([noise(.04) * .8, np.zeros(int(SR * .06)), noise(.05)]) * .9, .6)
    write("dshield", (np.sin(2 * np.pi * 900 * t(.2)) + np.sin(2 * np.pi * 1350 * t(.2)) * .6) * np.exp(-12 * t(.2)), .55)
    pw = sweep(100, 500, 1.4, square) * .4 + lowpass(noise(1.4), 3) * np.linspace(.2, .8, int(SR * 1.4))
    write("dpowerup", crush(pw * env(len(pw), .05, .3), 5), .85)
    write("dmissile", lowpass(noise(.5), 3) * np.linspace(1, 0, int(SR * .5)) + sweep(700, 300, .5) * .3, .55)
    write("dthanks", np.concatenate([np.sin(2 * np.pi * f * t(.08)) * env(int(SR * .08), .005, .03) for f in (660, 880, 990)]), .45)
    write("dboomfar", lowpass(lowpass(noise(2.0), 30), 30) * np.exp(-1.6 * t(2.0)), .8)
    write("dpound", sweep(90, 30, .5) * np.exp(-5 * t(.5)) + lowpass(noise(.5), 20) * np.exp(-6 * t(.5)), .95)
    write("dgib", lowpass(noise(.35), 2) * np.exp(-9 * t(.35)) + sweep(300, 60, .35) * np.exp(-8 * t(.35)) * .5, .8)
    write("dsaiba", crush(sweep(1600, 700, .25, square) * (0.5 + 0.5 * square(2 * np.pi * 40 * t(.25))) * env(int(SR * .25), .005, .1), 4), .45)
    write("dmagout", np.concatenate([noise(.03) * np.exp(-60 * t(.03)), np.zeros(int(SR * .05)), sweep(900, 500, .05, square) * .4 * np.exp(-30 * t(.05))]), .6)
    write("dmagin", np.concatenate([noise(.02), np.zeros(int(SR * .03)), noise(.04) * np.exp(-50 * t(.04)) + sweep(1400, 900, .04, square) * .5]), .7)
    for a in ("magout", "magin", "hover", "hit", "grunt", "death", "pump", "shield", "powerup", "missile", "thanks", "boomfar", "pound", "gib", "saiba"):
        snd("dbz/" + a, "d" + a)
    with open(os.path.join(ROOT, "SNDINFO"), "w") as f:
        f.write("// generated by tools/gen_sfx.py\n")
        for a, n in SOUNDS.items():
            f.write(f"{a:<16} {n}\n")
    print("sounds:", len(SOUNDS))


if __name__ == "__main__":
    main()
