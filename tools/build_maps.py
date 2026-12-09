#!/usr/bin/env python3
"""ASCII area blocks -> UDMF (namespace "zdoom") maps + progression validator + overview PNGs.

Each map = left-to-right chain of areas (see maps_data.py). assemble() wraps them in fence rings,
out-of-bounds wasteland strips and an outer boundary wall, joins neighbours with link triples
(passage / door / gate), then compile_map() flood-fills sectors, emits linedefs with specials,
places things and validates that the map can't soft-lock.
"""
import os, sys, struct
from collections import Counter, deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CELL = 64
SKY = "F_SKY1"
STEP, JUMP, PAD_JUMP, PLAYER_H = 24, 40, 200, 56

# ----------------------------------------------------------------------------- legend
def F(h, c=384, ftex="DBGRND1", ctex=SKY, light=224, wall="DBRCAN1", **kw):
    d = dict(kind="floor", h=h, c=c, ftex=ftex, ctex=ctex, light=light, wall=wall); d.update(kw); return d

LEGEND = {
    # void / walls
    " ": dict(kind="void", tex="DBRCAN1"), "R": dict(kind="void", tex="DBRCAN1"),
    "#": dict(kind="void", tex="DBMETL1"), "B": dict(kind="void", tex="DBCITY1"),
    "M": dict(kind="void", tex="DBRRA1"), "C": dict(kind="void", tex="DBTANK"),
    # floors
    ".": F(0), ",": F(0, ftex="DBWASTE", oob=True), "=": F(0, ftex="DBASPH"),
    "f": F(32, ftex="DBMETL1", wall="DBFENCE", fence=True),
    "s": F(24, ftex="DBSTEP", wall="DBSTEP"), "t": F(48, ftex="DBSTEP", wall="DBSTEP"),
    "-": F(72, ftex="DBPAVE", wall="DBMETL1"), "v": F(96, ftex="DBSTEP", wall="DBSTEP"),
    "w": F(120, ftex="DBSTEP", wall="DBSTEP"), ":": F(144, ftex="DBRFLR", wall="DBRCAN1"),
    "i": F(0, 160, "DBFLR1", "DBMETL1", 176, "DBTECH1"), "I": F(0, 288, "DBFLR1", "DBMETL1", 176, "DBTECH1"),
    "e": F(72, 288, "DBFLR1", "DBMETL1", 176, "DBTECH1"), "a": F(0, ftex="DBARROW"),
    # movers
    "D": dict(kind="door", tex="DBDOOR1"),
    "G": dict(kind="gate", tag=10, tex="DBGATE1", by="K"), "V": dict(kind="gate", tag=11, tex="DBGATE1", by="N"),
    "W": dict(kind="gate", tag=12, tex="DBGATE1", by="boss"), "Z": dict(kind="gate", tag=13, tex="DBGATE1", by="E"),
    "L": dict(kind="lift", h=144, tex="DBLIFT"),
    "U": dict(kind="mover", tag=20, h=168, drop=168, by="A", ftex="DBRFLR", wall="DBRCAN1"),
    # switches (void walls with a usable face)
    "K": dict(kind="switch", tex="SW1DBZ", special=11, args=[10, 32], opens=10),
    "N": dict(kind="switch", tex="SW1DBZ", special=11, args=[11, 32], opens=11),
    "A": dict(kind="switch", tex="SW1DBZ", special=20, args=[20, 16, 168], opens=20),
    "X": dict(kind="switch", tex="SW1EXIT", special=243, args=[0], exit=True),
    # things
    "P": dict(kind="thing", type=1, angle=0),
    "J": dict(kind="thing", type=25101, args=[24], pad=True),
    "z": dict(kind="thing", type=25001), "h": dict(kind="thing", type=25002), "k": dict(kind="thing", type=25003),
    "H": dict(kind="thing", type=25004), "y": dict(kind="thing", type=25005), "Y": dict(kind="thing", type=25006),
    "r": dict(kind="thing", type=25007), "T": dict(kind="thing", type=25008, angle=0),
    "O": dict(kind="thing", type=25009), "d": dict(kind="thing", type=25010), "m": dict(kind="thing", type=25011),
    "c": dict(kind="thing", type=25012), "Q": dict(kind="thing", type=25013, special=11, args=[12, 32], boss=True),
    "E": dict(kind="thing", type=25014, special=11, args=[13, 32], boss=True),
    "F": dict(kind="thing", type=25026, special=11, args=[12, 32], boss=True),
    "x": dict(kind="thing", type=25024), "p": dict(kind="thing", type=25025),
    "<": dict(kind="thing", type=25015, special=11, args=[12, 32], boss=True),   # Saiyan Vanguard Captain
    ">": dict(kind="thing", type=25016, special=11, args=[12, 32], boss=True),   # Legendary Berserker
    "{": dict(kind="thing", type=25017, special=11, args=[12, 32], boss=True),   # Saiyan King
    "}": dict(kind="thing", type=25018, special=11, args=[12, 32], boss=True),   # Demon Warlord
    "(": dict(kind="thing", type=25020, special=11, args=[12, 32], boss=True),   # Prototype Cyborg
    ")": dict(kind="thing", type=25021, special=11, args=[12, 32], boss=True),   # RRA Enforcer
    "b": dict(kind="thing", type=25019),
    "j": dict(kind="thing", type=25022),                                         # dark demon
    "g": dict(kind="thing", type=25023, angle=0),                                # namekian ally                                         # bazooka trooper
    "+": dict(kind="thing", type=25200), "$": dict(kind="thing", type=25201), "*": dict(kind="thing", type=25202),
    "&": dict(kind="thing", type=25203), "@": dict(kind="thing", type=25204), "%": dict(kind="thing", type=25210),
    "^": dict(kind="thing", type=25205), "?": dict(kind="thing", type=25206), "~": dict(kind="thing", type=25207),
    "!": dict(kind="thing", type=25103),
}
for _d in "123456789":
    LEGEND[_d] = dict(kind="thing", type=25100, args=[int(_d), 160], trigger=True)

# ----------------------------------------------------------------------------- assembly
def assemble(areas, links, boundary="R", battle=False):
    H = len(areas[0]["rows"])
    for i, a in enumerate(areas):
        w = len(a["rows"][0])
        for r, row in enumerate(a["rows"]):
            if len(row) != w:
                raise ValueError(f"area {i} row {r} width {len(row)} != {w}: {row!r}")
        if len(a["rows"]) != H:
            raise ValueError(f"area {i} has {len(a['rows'])} rows, expected {H}")
    widths = [len(a["rows"][0]) for a in areas]
    W = 1 + 2 + sum(w + 2 for w in widths) + (len(areas) - 1) + 2 + 1
    R = H + 8
    g = [[boundary] * W for _ in range(R)]
    x = 3
    starts = []
    for i, a in enumerate(areas):
        w = widths[i]; fence = a.get("fence", "f")
        x0, x1 = x, x + w + 1                    # fence columns
        lo = 1 if i == 0 else x0
        hi = W - 2 if i == len(areas) - 1 else x1
        for r in range(1, R - 1):
            for c in range(lo, hi + 1):
                g[r][c] = ","
        for c in range(x0, x1 + 1):
            g[3][c] = fence; g[4 + H][c] = fence
        for r in range(3, 5 + H):
            g[r][x0] = fence; g[r][x1] = fence
        for r, row in enumerate(a["rows"]):
            for c, ch in enumerate(row):
                g[4 + r][x0 + 1 + c] = ch
        for side, col in a.get("hatch", []):
            g[3 if side == "top" else 4 + H][x0 + 1 + col] = "D"
        for side, col, ch in a.get("oob", []):
            g[1 if side == "top" else 6 + H][x0 + col] = ch
        starts.append(x0)
        x = x1 + 2
    for (i, rows, triple) in links:
        xr = starts[i] + widths[i] + 1
        for r in rows:
            for k, ch in enumerate(triple):
                g[4 + r][xr + k] = ch
    if battle:                                   # "Big Battle" emitters out in the wasteland
        for c in range(6, W - 4, 18):
            for r in (1, R - 2):
                if g[r][c] == ",":
                    g[r][c] = "!"
    return ["".join(row) for row in g]

# ----------------------------------------------------------------------------- compile
class MapBuild:
    def __init__(self, name, grid, legend_over=None):
        self.name = name
        self.grid = [list(r) for r in grid]
        self.H = len(grid); self.W = max(len(r) for r in grid)
        for r in self.grid:
            r += [" "] * (self.W - len(r))
        self.L = {k: dict(v) for k, v in LEGEND.items()}
        for k, v in (legend_over or {}).items():
            base = dict(self.L.get(k, {})); base.update(v); self.L[k] = base
        self.things = []
        self.resolve_things()

    def spec(self, r, c):
        if 0 <= r < self.H and 0 <= c < self.W:
            ch = self.grid[r][c]
            if ch not in self.L:
                raise ValueError(f"{self.name}: unknown char {ch!r} at row {r} col {c}")
            return self.L[ch]
        return self.L[" "]

    def resolve_things(self):
        pending = [(r, c) for r in range(self.H) for c in range(self.W) if self.spec(r, c)["kind"] == "thing"]
        for r, c in pending:
            self.things.append((r, c, self.grid[r][c]))
        self.pads = {(r, c) for r, c, ch in self.things if self.L[ch].get("pad")}
        for _ in range(8):
            left = []
            for r, c in pending:
                cnt = Counter()
                for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    s = self.spec(r + dr, c + dc)
                    if s["kind"] == "floor" and not s.get("fence"):
                        cnt[self.grid[r + dr][c + dc]] += 1
                if cnt:
                    self.grid[r][c] = cnt.most_common(1)[0][0]
                else:
                    left.append((r, c))
            for r, c in left:
                if _ == 7:
                    self.grid[r][c] = "."
            pending = left
            if not pending:
                break

    # -- sectors
    def build_sectors(self):
        self.sec = [[-1] * self.W for _ in range(self.H)]
        self.sectors = []
        auto_tag = 100
        for r in range(self.H):
            for c in range(self.W):
                s = self.spec(r, c)
                if s["kind"] in ("void", "switch") or self.sec[r][c] >= 0:
                    continue
                ch = self.grid[r][c]; idx = len(self.sectors)
                q = deque([(r, c)]); self.sec[r][c] = idx; cells = []
                while q:
                    y, x = q.popleft(); cells.append((y, x))
                    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < self.H and 0 <= nx < self.W and self.sec[ny][nx] < 0 and self.grid[ny][nx] == ch:
                            self.sec[ny][nx] = idx; q.append((ny, nx))
                sd = dict(char=ch, spec=s, cells=cells, tag=0)
                k = s["kind"]
                if k in ("door", "lift"):
                    sd["tag"] = auto_tag; auto_tag += 1
                elif k in ("gate", "mover"):
                    sd["tag"] = s["tag"]
                self.sectors.append(sd)
        # derive door/gate/lift heights from neighbours
        for sd in self.sectors:
            k = sd["spec"]["kind"]; s = sd["spec"]
            if k == "floor":
                sd.update(h=s["h"], c=s["c"], ftex=s["ftex"], ctex=s["ctex"], light=s["light"], wall=s["wall"])
            else:
                nb = self.neighbour_sectors(sd)
                nbf = [self.sectors[n] for n in nb if self.sectors[n]["spec"]["kind"] == "floor"]
                base = min((n["spec"]["h"] for n in nbf), default=0)
                light = max((n["spec"]["light"] for n in nbf), default=192)
                if k in ("door", "gate"):
                    sd.update(h=base, c=base, ftex="DBFLR1", ctex="DBMETL1", light=light, wall=s["tex"])
                elif k == "lift":
                    sd.update(h=s["h"], c=max((n["spec"]["c"] for n in nbf), default=384),
                              ftex="DBLIFT", ctex=SKY, light=light, wall=s["tex"])
                elif k == "mover":
                    sd.update(h=s["h"], c=384, ftex=s["ftex"], ctex=SKY, light=light, wall=s["wall"])

    def neighbour_sectors(self, sd):
        out = set()
        for y, x in sd["cells"]:
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < self.H and 0 <= nx < self.W and self.sec[ny][nx] >= 0 and self.sec[ny][nx] != self.sec[y][x]:
                    out.add(self.sec[ny][nx])
        return out

    # -- lines
    def build_lines(self):
        edges = []   # (v1, v2, front, back, attrs)
        def pos(r, c):
            return (c * CELL, -r * CELL)
        for r in range(self.H):
            for c in range(self.W):
                a = self.sec[r][c]
                if a < 0:
                    continue
                for dr, dc in ((-1, 0), (1, 0), (0, 1), (0, -1)):
                    nr, nc = r + dr, c + dc
                    b = self.sec[nr][nc] if 0 <= nr < self.H and 0 <= nc < self.W else -1
                    if b == a or (b >= 0 and b < a):
                        continue
                    if dr == -1: v1, v2 = pos(r, c), pos(r, c + 1)
                    elif dr == 1: v1, v2 = pos(r + 1, c + 1), pos(r + 1, c)
                    elif dc == 1: v1, v2 = pos(r, c + 1), pos(r + 1, c + 1)
                    else: v1, v2 = pos(r + 1, c), pos(r, c)
                    edges.append([v1, v2, a, b, self.line_attrs(a, b, nr, nc)])
        self.lines = self.merge(edges)

    def line_attrs(self, a, b, nr, nc):
        A = self.sectors[a]
        special = None
        def mover_special(sd):
            k = sd["spec"]["kind"]
            if k == "door":
                return (12, [sd["tag"], 32, 150], True, True)
            if k == "lift":
                return (62, [sd["tag"], 32, 105], True, True)
            return None
        if b < 0:
            vs = self.spec(nr, nc)
            special = mover_special(A)
            if vs["kind"] == "switch":
                return dict(mid=vs["tex"], special=(vs["special"], vs["args"], False, False), uid=(nr, nc))
            return dict(mid=vs.get("tex", "DBRCAN1"), special=special)
        B = self.sectors[b]
        special = mover_special(A) or mover_special(B)
        hi = A if A["h"] >= B["h"] else B
        lo_c = A if A["c"] <= B["c"] else B
        door = A if A["spec"]["kind"] in ("door", "gate") else (B if B["spec"]["kind"] in ("door", "gate") else None)
        lower = hi["wall"]
        upper = door["wall"] if door else lo_c["wall"]
        return dict(lower=lower, upper=upper, special=special)

    def merge(self, edges):
        def key(e):
            at = e[4]
            return (e[2], e[3], at.get("mid"), at.get("lower"), at.get("upper"), str(at.get("special")), at.get("uid"))
        deg = Counter()
        for e in edges:
            deg[e[0]] += 1; deg[e[1]] += 1
        by_start = {}
        for e in edges:
            by_start.setdefault(e[0], []).append(e)
        alive = {id(e): e for e in edges}
        changed = True
        while changed:
            changed = False
            for e in list(alive.values()):
                if id(e) not in alive:
                    continue
                while deg[e[1]] == 2:
                    nxt = [f for f in by_start.get(e[1], []) if id(f) in alive and f is not e and key(f) == key(e)]
                    if not nxt:
                        break
                    f = nxt[0]
                    d1 = (e[1][0] - e[0][0], e[1][1] - e[0][1]); d2 = (f[1][0] - f[0][0], f[1][1] - f[0][1])
                    if d1[0] * d2[1] - d1[1] * d2[0] != 0:
                        break
                    e[1] = f[1]; del alive[id(f)]; changed = True
        return list(alive.values())

    # -- validation
    def eff(self, r, c, opened):
        sid = self.sec[r][c]
        if sid < 0:
            return None
        sd = self.sectors[sid]; k = sd["spec"]["kind"]
        if k == "gate" and sd["tag"] not in opened:
            return None
        if k == "mover":
            h = sd["h"] - (sd["spec"]["drop"] if sd["tag"] in opened else 0)
            return (h, 384, k)
        if k in ("door", "gate"):
            return (sd["h"], 9999, k)
        return (sd["h"], sd["c"], k)

    def can_step(self, a, b, opened):
        ea = self.eff(*a, opened); eb = self.eff(*b, opened)
        if ea is None or eb is None:
            return False
        if "lift" in (ea[2], eb[2]):
            return True
        climb = eb[0] - ea[0]
        limit = PAD_JUMP if a in self.pads else JUMP
        if climb > limit:
            return False
        if min(ea[1], eb[1]) - max(ea[0], eb[0]) < PLAYER_H:
            return False
        return True

    def flood(self, starts, opened, reverse=False):
        seen = set(starts); q = deque(starts)
        while q:
            y, x = q.popleft()
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                n = (y + dy, x + dx)
                if n in seen or not (0 <= n[0] < self.H and 0 <= n[1] < self.W):
                    continue
                ok = self.can_step(n, (y, x), opened) if reverse else self.can_step((y, x), n, opened)
                if ok:
                    seen.add(n); q.append(n)
        return seen

    def adjacent_switch_cells(self, cells):
        out = set()
        for y, x in cells:
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                s = self.spec(y + dy, x + dx)
                if s["kind"] == "switch":
                    out.add(self.grid[y + dy][x + dx])
        return out

    def validate(self):
        errs = []
        starts = [(r, c) for r, c, ch in self.things if ch == "P"]
        if len(starts) != 1:
            return [f"need exactly one player start, found {len(starts)}"]
        tags = {sd["tag"] for sd in self.sectors if sd["tag"]}
        for r in range(self.H):
            for c in range(self.W):
                s = self.spec(r, c)
                if s["kind"] == "switch" and s.get("opens") and s["opens"] not in tags:
                    errs.append(f"switch {self.grid[r][c]} targets missing tag {s['opens']}")
        boss_chars = {ch for _, _, ch in self.things if self.L[ch].get("boss")}
        for sd in self.sectors:
            by = sd["spec"].get("by")
            if by == "boss":
                if not boss_chars: errs.append(f"{sd['char']} (tag {sd['tag']}) needs a boss on the map")
                continue
            if by and by not in boss_chars and not any(self.grid[r][c] == by for r in range(self.H) for c in range(self.W)):
                errs.append(f"{sd['char']} (tag {sd['tag']}) has no opener {by!r}")
        opened = set()
        while True:
            reach = self.flood(starts, opened)
            new = set(opened)
            for ch in self.adjacent_switch_cells(reach):
                if self.L[ch].get("opens"):
                    new.add(self.L[ch]["opens"])
            for r, c, ch in self.things:
                if self.L[ch].get("boss") and (r, c) in reach:
                    new.add(self.L[ch]["args"][0])
            if new == opened:
                break
            opened = new
        exit_cells = {(y, x) for y, x in reach
                      if any(self.spec(y + dy, x + dx).get("exit") for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)))}
        if not exit_cells:
            errs.append("exit switch not reachable from start")
        else:
            back = self.flood(list(exit_cells), opened, reverse=True)
            stuck = reach - back
            if stuck:
                errs.append(f"{len(stuck)} reachable cells cannot reach the exit (soft-lock), e.g. {sorted(stuck)[:4]}")
        oob = [p for p in reach if self.spec(*p).get("oob")]
        if not oob:
            errs.append("no walkable out-of-bounds area reachable")
        for r, c, ch in self.things:
            if self.L[ch].get("trigger") and (r, c) not in reach:
                errs.append(f"story trigger {ch} unreachable")
        self.stats = dict(reach=len(reach), oob=len(oob), opened=sorted(opened))
        return errs

    # -- output
    def textmap(self):
        verts = {}; out = ['namespace = "zdoom";\n']
        def vid(v):
            if v not in verts:
                verts[v] = len(verts)
            return verts[v]
        lines_txt, sides_txt = [], []
        for v1, v2, a, b, at in self.lines:
            i1, i2 = vid(v1), vid(v2)
            front = len(sides_txt)
            if b < 0:
                sides_txt.append(f'sidedef {{ sector = {a}; texturemiddle = "{at["mid"]}"; }}\n')
                ln = f"linedef {{ v1 = {i1}; v2 = {i2}; sidefront = {front}; blocking = true;"
            else:
                for s in (a, b):
                    sides_txt.append(f'sidedef {{ sector = {s}; texturetop = "{at["upper"]}"; '
                                     f'texturebottom = "{at["lower"]}"; }}\n')
                ln = f"linedef {{ v1 = {i1}; v2 = {i2}; sidefront = {front}; sideback = {front + 1}; twosided = true;"
            sp = at.get("special")
            if sp:
                num, args, repeat, mon = sp
                ln += f" special = {num};" + "".join(f" arg{i} = {v};" for i, v in enumerate(args))
                ln += " playeruse = true;" + (" repeatspecial = true;" if repeat else "") + (" monsteruse = true;" if mon else "")
            lines_txt.append(ln + " }\n")
        for v, i in sorted(verts.items(), key=lambda kv: kv[1]):
            out.append(f"vertex {{ x = {v[0]}.0; y = {v[1]}.0; }}\n")
        out += lines_txt + sides_txt
        for sd in self.sectors:
            out.append(f'sector {{ heightfloor = {sd["h"]}; heightceiling = {sd["c"]}; texturefloor = "{sd["ftex"]}"; '
                       f'textureceiling = "{sd["ctex"]}"; lightlevel = {sd["light"]};' +
                       (f' id = {sd["tag"]};' if sd["tag"] else "") + " }\n")
        for r, c, ch in self.things:
            s = self.L[ch]
            ang = s.get("angle", 180)
            t = (f"thing {{ x = {c * CELL + 32}.0; y = {-r * CELL - 32}.0; type = {s['type']}; angle = {ang}; "
                 "skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; coop = true; dm = true;")
            if s.get("special"):
                t += f" special = {s['special']};"
            for i, v in enumerate(s.get("args", [])):
                t += f" arg{i} = {v};"
            out.append(t + " }\n")
        self.counts = dict(vertices=len(verts), lines=len(lines_txt), sides=len(sides_txt),
                           sectors=len(self.sectors), things=len(self.things))
        return "".join(out)

    def preview(self, path):
        try:
            from PIL import Image
        except ImportError:
            return
        col = {"void": (30, 25, 35), "door": (240, 200, 40), "gate": (230, 50, 50), "lift": (60, 200, 255),
               "mover": (255, 120, 0), "switch": (60, 255, 120)}
        im = Image.new("RGB", (self.W, self.H))
        for r in range(self.H):
            for c in range(self.W):
                s = self.spec(r, c); k = s["kind"]
                if k == "floor":
                    v = 70 + min(150, s["h"])
                    rgb = (90, 80, 60) if s.get("oob") else ((150, 150, 160) if s.get("fence") else (v, v, int(v * .8)))
                else:
                    rgb = col.get(k, (255, 0, 255))
                im.putpixel((c, r), rgb)
        for r, c, ch in self.things:
            s = self.L[ch]
            rgb = (0, 255, 0) if ch == "P" else (0, 150, 255) if s.get("trigger") else \
                  (255, 0, 200) if s.get("boss") else (255, 255, 255) if s["type"] < 25000 else (255, 40, 40)
            im.putpixel((c, r), rgb)
        im.resize((self.W * 8, self.H * 8), Image.NEAREST).save(path)


def write_wad(path, mapname, textmap):
    lumps = [(mapname, b""), ("TEXTMAP", textmap.encode()), ("ENDMAP", b"")]
    data = b""; dirents = []; off = 12
    for name, body in lumps:
        dirents.append(struct.pack("<ii8s", off, len(body), name.encode().ljust(8, b"\0")))
        data += body; off += len(body)
    with open(path, "wb") as f:
        f.write(b"PWAD" + struct.pack("<ii", len(lumps), off) + data + b"".join(dirents))


def main():
    from maps_data import MAPS
    out_dir = os.path.join(HERE, "..", "pk3", "maps")
    prev_dir = os.path.join(HERE, "..", "site", "maps")
    os.makedirs(out_dir, exist_ok=True); os.makedirs(prev_dir, exist_ok=True)
    failed = False
    for name, m in MAPS.items():
        grid = assemble(m["areas"], m["links"], m.get("boundary", "R"), m.get("battle", False))
        mb = MapBuild(name, grid, m.get("legend"))
        mb.build_sectors(); mb.build_lines()
        errs = [] if m.get("nocheck") else mb.validate()
        tm = mb.textmap()
        write_wad(os.path.join(out_dir, name + ".wad"), name, tm)
        mb.preview(os.path.join(prev_dir, name + ".png"))
        with open(os.path.join(prev_dir, name + ".txt"), "w") as f:
            f.write("\n".join(grid) + "\n")
        status = "OK " if not errs else "ERR"
        print(f"{status} {name} {m['title']:<32} {mb.counts} {getattr(mb, 'stats', '')}")
        for e in errs:
            print("     -", e)
        failed |= bool(errs)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
