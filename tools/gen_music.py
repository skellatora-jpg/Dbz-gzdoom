#!/usr/bin/env python3
"""Procedural soundtrack: writes General-MIDI songs to pk3/music/ (GZDoom plays them with its built-in soundfont).

Every track is composed from a seed: a chord progression in a mode, a drum groove, a pumping bass line,
power-chord guitars, a motif-based lead melody (repeated with variation) and optional pad/arpeggio layers.
Sections: intro -> A -> B -> A' -> bridge -> B' ; the engine loops the file.
"""
import os, random, struct

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "pk3", "music")
TPQ = 480                    # ticks per quarter note
BAR = TPQ * 4

MODES = {
    "aeolian": [0, 2, 3, 5, 7, 8, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "harmonic": [0, 2, 3, 5, 7, 8, 11],
    "ionian": [0, 2, 4, 5, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
}

# name: (seed, root, mode, bpm, progA, progB, style)
#  style: rock (driving 8ths), march (snare rolls), thrash (16th double-kick), calm (pads), anthem (big major)
SONGS = {
    "D_DBZTTL": (11, 40, "aeolian", 150, [0, 5, 2, 6], [3, 4, 0, 0], "anthem"),
    "D_DBZM1": (21, 45, "aeolian", 144, [0, 6, 5, 6], [3, 4, 5, 4], "rock"),
    "D_DBZM2": (32, 43, "dorian", 138, [0, 3, 0, 6], [5, 6, 3, 4], "march"),
    "D_DBZM3": (43, 40, "phrygian", 152, [0, 1, 0, 6], [5, 4, 1, 0], "rock"),
    "D_DBZM4": (54, 38, "harmonic", 120, [0, 5, 3, 4], [0, 1, 4, 4], "calm"),
    "D_DBZM5": (65, 42, "aeolian", 160, [0, 0, 5, 6], [3, 6, 4, 4], "thrash"),
    "D_DBZM6": (76, 47, "dorian", 148, [0, 6, 3, 4], [5, 6, 0, 0], "rock"),
    "D_DBZM7": (87, 41, "harmonic", 156, [0, 5, 1, 4], [3, 4, 5, 4], "march"),
    "D_DBZM8": (98, 40, "phrygian", 166, [0, 1, 5, 4], [0, 6, 1, 4], "thrash"),
    "D_DBZM9": (142, 38, "harmonic", 170, [0, 1, 5, 6], [3, 4, 1, 0], "thrash"),
    "D_DBZBOS": (109, 39, "phrygian", 172, [0, 1, 0, 1], [5, 4, 6, 1], "thrash"),
    "D_DBZINT": (120, 45, "dorian", 96, [0, 3, 5, 4], [0, 3, 6, 4], "calm"),
    "D_DBZEND": (131, 43, "ionian", 116, [0, 4, 5, 3], [3, 4, 0, 4], "anthem"),
}

# GM programs per style: (lead, guitar, bass, pad, arp)
PROGRAMS = {
    "rock": (29, 30, 34, 48, 81),
    "march": (56, 30, 33, 48, 81),
    "thrash": (30, 30, 34, 50, 84),
    "calm": (80, 27, 38, 89, 88),
    "anthem": (61, 30, 33, 48, 81),
}
KICK, SNARE, HAT, OHAT, CRASH, TOM_L, TOM_H, RIDE = 36, 38, 42, 46, 49, 45, 50, 51


class Track:
    def __init__(self, ch):
        self.ch = ch; self.ev = []

    def note(self, t, n, dur, vel):
        n = max(0, min(127, n)); vel = max(1, min(127, int(vel)))
        self.ev.append((int(t), 1, 0x90 | self.ch, n, vel))
        self.ev.append((int(t + dur), 0, 0x80 | self.ch, n, 0))

    def prog(self, p):
        self.ev.append((0, -1, 0xC0 | self.ch, p))

    def cc(self, t, c, v):
        self.ev.append((int(t), -1, 0xB0 | self.ch, c, v))

    def bytes(self):
        out = bytearray(); last = 0
        for e in sorted(self.ev, key=lambda e: (e[0], e[1])):
            out += vlq(e[0] - last); last = e[0]
            out += bytes(e[2:])
        out += vlq(0) + b"\xff\x2f\x00"
        return b"MTrk" + struct.pack(">I", len(out)) + out


def vlq(v):
    b = [v & 0x7F]; v >>= 7
    while v: b.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(b))


def chord(scale, root, degree, octave=0):
    """Triad (root, third, fifth) on a scale degree, as MIDI notes."""
    return [root + 12 * octave + scale[(degree + i) % 7] + 12 * ((degree + i) // 7) for i in (0, 2, 4)]


def compose(name, seed, root, mode, bpm, prog_a, prog_b, style):
    rnd = random.Random(seed)
    scale = MODES[mode]
    lead_p, gtr_p, bass_p, pad_p, arp_p = PROGRAMS[style]
    tempo = Track(0); tempo.ev.append((0, -1, 0xFF, 0x51, 3, *struct.pack(">I", int(60e6 / bpm))[1:]))
    lead, gtr, bass, pad, arp, drum = Track(0), Track(1), Track(2), Track(3), Track(4), Track(9)
    for tr, p in ((lead, lead_p), (gtr, gtr_p), (bass, bass_p), (pad, pad_p), (arp, arp_p)):
        tr.prog(p); tr.cc(0, 7, 100); tr.cc(0, 91, 40)
    lead.cc(0, 7, 92); pad.cc(0, 7, 70); arp.cc(0, 7, 64); gtr.cc(0, 10, 40); arp.cc(0, 10, 88)

    # lead motif: 2 bars of (start in 8ths, length in 8ths, scale step)
    def make_motif():
        m = []; t = 0
        while t < 16:
            ln = rnd.choice([1, 1, 2, 2, 3, 4] if style != "calm" else [2, 3, 4, 4, 6])
            if rnd.random() < 0.18 and t > 0: t += 1; continue
            m.append((t, min(ln, 16 - t), rnd.choice([0, 1, 2, 2, 3, 4, 4, 5, 7, -1, -3])))
            t += ln
        return m
    motif_a, motif_b = make_motif(), make_motif()

    sections = [("intro", prog_a, 1), ("A", prog_a, 2), ("B", prog_b, 2), ("A", prog_a, 2),
                ("bridge", prog_b[::-1], 1), ("B", prog_b, 2), ("A", prog_a, 1), ("B", prog_b, 1)]
    t0 = 0
    for si, (sec, prog, reps) in enumerate(sections):
        for rep in range(reps):
            for bi, deg in enumerate(prog):
                bar_t = t0; last_bar = (rep == reps - 1 and bi == len(prog) - 1)
                ch = chord(scale, root, deg)
                # ---------------- drums
                if bar_t == 0 or (bi == 0 and rep == 0): drum.note(bar_t, CRASH, TPQ, 110)
                for e in range(8):
                    t = bar_t + e * TPQ // 2
                    if style == "calm":
                        if sec != "intro":
                            if e in (0, 5): drum.note(t, KICK, 100, 90)
                            if e in (2, 6): drum.note(t, 37 if sec == "bridge" else SNARE, 100, 70)
                        drum.note(t, RIDE if sec == "B" else HAT, 80, 50 + 10 * (e % 2 == 0))
                        continue
                    if sec == "intro" and bi < 2:
                        if e % 2 == 0: drum.note(t, TOM_L if e < 4 else TOM_H, 120, 90)
                        continue
                    if style == "thrash":
                        drum.note(t, KICK, 60, 105); drum.note(t + TPQ // 4, KICK, 60, 90)
                    elif e in (0, 3, 4) or (style == "rock" and e == 7 and bi % 2):
                        drum.note(t, KICK, 100, 110)
                    if e in (2, 6): drum.note(t, SNARE, 100, 112)
                    if style == "march" and e in (5, 7): drum.note(t, SNARE, 60, 70); drum.note(t + TPQ // 4, SNARE, 60, 60)
                    drum.note(t, OHAT if (sec == "B" and e % 2 == 1) else HAT, 60, 70 + 20 * (e % 2 == 0))
                if last_bar and style != "calm":       # fill into the next section
                    for k in range(8):
                        drum.note(bar_t + 3 * TPQ + k * TPQ // 8, (SNARE, TOM_H, TOM_L)[k // 3], 60, 80 + k * 5)
                # ---------------- bass: pumping 8ths with octave pops / walking on calm
                for e in range(8):
                    t = bar_t + e * TPQ // 2
                    if style == "calm":
                        if e in (0, 3, 6): bass.note(t, ch[0] - 12, TPQ, 90)
                        continue
                    n = ch[0] - 12 + (12 if (e in (3, 7) and style != "march") else 0)
                    if e == 7 and rnd.random() < 0.4: n = ch[2] - 12
                    bass.note(t, n, TPQ // 2 - 30, 100 - 8 * (e % 2))
                # ---------------- guitar power chords / pad
                pw = [ch[0], ch[0] + 7, ch[0] + 12]
                if style == "calm":
                    for n in ch: pad.note(bar_t, n + 12, BAR - 20, 70)
                elif sec in ("intro", "bridge"):
                    for n in pw: gtr.note(bar_t, n, BAR - 40, 92)
                    for n in ch: pad.note(bar_t, n + 12, BAR - 20, 60)
                else:
                    pattern = [0, 3, 4, 6] if style != "thrash" else range(8)
                    for e in pattern:
                        for n in pw: gtr.note(bar_t + e * TPQ // 2, n, TPQ // 2 - 40, 96)
                    if style == "anthem":
                        for n in ch: pad.note(bar_t, n + 12, BAR - 20, 66)
                # ---------------- arpeggio (B, bridge, calm)
                if sec in ("B", "bridge") or style == "calm":
                    seq = ch + [ch[0] + 12, ch[2], ch[1]] + ch[:2]
                    for k in range(16 if style != "calm" else 8):
                        step = TPQ // 4 if style != "calm" else TPQ // 2
                        arp.note(bar_t + k * step, seq[k % len(seq)] + 24, step - 20, 72)
                # ---------------- lead melody: motif per 2 bars, re-pitched to the chord
                if sec in ("A", "B") or (sec == "bridge" and style == "calm"):
                    motif = motif_a if sec == "A" else motif_b
                    half = bi % 2
                    var = rep == 1 or si >= 3
                    for (st, ln, step) in motif:
                        if st // 8 != half: continue
                        st8 = st % 8
                        if var and rnd.random() < 0.25: step += rnd.choice([-1, 1, 2])
                        base_deg = deg + (step if st8 != 0 else (0 if step < 3 else 4))
                        n = root + 24 + scale[base_deg % 7] + 12 * (base_deg // 7)
                        lead.note(bar_t + st8 * TPQ // 2, n, ln * TPQ // 2 - 20, 96 + (8 if st8 == 0 else 0))
                t0 += BAR
    tracks = [tempo, lead, gtr, bass, pad, arp, drum]
    data = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), TPQ) + b"".join(t.bytes() for t in tracks)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".mid"), "wb") as f:
        f.write(data)
    return t0 / TPQ * 60 / bpm


def main():
    total = 0
    for name, args in SONGS.items():
        total += compose(name, *args)
    print(f"music: {len(SONGS)} tracks, {total / 60:.1f} min")


if __name__ == "__main__":
    main()
