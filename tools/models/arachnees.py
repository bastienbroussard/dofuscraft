"""
The arachnees of the undergrounds of Astrub, made after their Dofus 3 sprites (dofus-tools/monstres/souterrains_astrub
and egouts_astrub) in the Minecraft style of the gobball and of the piwi: few big boxes, their faces painted flat, two
or three close tones per material.

What makes an arachnee: a hairy ball that is all head, low over the ground, a lighter crest of hair on its top, the
lower edge of both cut in teeth, a peak and two small tufts like ears, and four fat legs like worms, bent, their tips
paler. They share one builder (body, hair, legs); what tells each apart:
- sick_arachnee (Arakne Malade): sickly grey green, its eyes half closed over red bags, pimples, two small crooked
  fangs, drooling
- arachnausea (Araknosé): bright green, two huge goggling eyes sticking out, one higher than the other, two long fangs
- sewer_arachnee (Arakne des Égouts): bigger, dark slate, mean slanted yellow eyes, two long fangs
- tiny_arachnee (Arakne Minuscule, summoned by the sewer one): a baby, dark teal, its light crest falling between two
  very big white eyes

Writes, for each of them:
- src/client/resources/assets/dofuscraft/geckolib/models/<name>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>.animation.json: idle, walk, run, and its spells (see
  RELEASES)
- <models folder>/<name>.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>/<name>

Run with: python tools/models/arachnees.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import sacarid as sc
from gobball_family import CLEAR, I, O, S, noise, rgb

SPRITES = Path("E:/Desktop/dofus-tools/monstres")
FOLDERS = {"sick_arachnee": "souterrains_astrub/arakne_malade", "arachnausea": "souterrains_astrub/araknose",
           "sewer_arachnee": "egouts_astrub/arakne_des_egouts", "tiny_arachnee": "egouts_astrub/arakne_minuscule"}

LEGS = {"thigh": rgb("#5f5150"), "thigh_light": rgb("#6b5c5a"), "shin": rgb("#7f6b6a"), "shin_light": rgb("#927b79"),
        "tip": rgb("#b39b96"), "tip_light": rgb("#c4ada7")}

# the fur of each, (light, base, dark), dark low down: of its ball, of the crest over it
PALETTES = {
    "sick_arachnee": {
        "fur": (rgb("#6c8c73"), rgb("#638169"), rgb("#4d635a")),
        "crest": (rgb("#9ab8a0"), rgb("#8dab93"), rgb("#7a9a82")),
        "lid": rgb("#6f9077"), "line": rgb("#453f33"), "eye": rgb("#fbeec0"), "pupil": rgb("#6e0f14"),
        "bag": rgb("#84564c"), "fang": rgb("#f1dfae"), "fang_dark": rgb("#d3bc86"), "pimple": rgb("#ae8f80"),
        "sore": rgb("#cf4a44"),
        "gum": rgb("#3c0c14"), "tongue": rgb("#7b5aa0"), "tongue_light": rgb("#9474b8"), "drool": rgb("#b9dc7a"),
        "drool_light": rgb("#d8f0a4")},
    "arachnausea": {
        "fur": (rgb("#437010"), rgb("#3a630b"), rgb("#2c4b07")),
        "crest": (rgb("#83ab14"), rgb("#719b0c"), rgb("#5f860a")),
        "eye": rgb("#fbf0c4"), "ring": rgb("#a83c14"), "pupil": rgb("#0c0a06"),
        "fang": rgb("#f3e2b2"), "fang_dark": rgb("#d3bc86"), "line": rgb("#1f3604"), "cheek": rgb("#4c7a12"),
        "cheek_light": rgb("#7fae22"), "cheek_dark": rgb("#34590a"), "lips": rgb("#2b4a06"), "gum": rgb("#1c0b04")},
    "sewer_arachnee": {
        "fur": (rgb("#4b4f5c"), rgb("#434754"), rgb("#30333c")),
        "crest": (rgb("#6f7a87"), rgb("#636f7b"), rgb("#535e69")),
        "brow": rgb("#23252c"), "eye": rgb("#ffe81e"), "pupil": rgb("#e01818"),
        "line": rgb("#1b1c22"), "fang": rgb("#f1dfae"), "fang_dark": rgb("#d3bc86"), "gum": rgb("#2c0a20"),
        "tongue": rgb("#a8329a"), "tongue_light": rgb("#c455b6")},
    "tiny_arachnee": {
        "fur": (rgb("#3d4c4c"), rgb("#354444"), rgb("#263030")),
        "crest": (rgb("#7fa0a0"), rgb("#6f8f8f"), rgb("#5d7a7b")),
        "eye": rgb("#ffffff"), "pupil": rgb("#050505")},
}


# --- materials ----------------------------------------------------------------------------------------------------

def texel(ctx):
    """The texel in its cube, counted from its lowest corner."""
    return tuple(int(a - b) for a, b in zip(ctx.local, ctx.cube.frm))


def fur(tones, low=0, seed=7):
    """Two close tones in patches of two or three texels, lighter on top; the dark one below and on the `low` lowest
    rows."""
    light, base, dark = tones

    def paint(ctx):
        x, y, z = texel(ctx)
        patch = noise(x // 3, y // 2, z // 3, seed)
        if ctx.face == "down" or y < low:
            return dark
        if ctx.face == "up":
            return light if patch > 0.4 else base
        return light if patch > 0.62 else base

    return paint


def toothed(hide, rows):
    """Hair whose lower edge is cut in teeth, open below: `hide` is its fur, `rows` (from the top, # for hair) the lowest
    rows of its faces, repeated or cut to their width from their middle; a dict gives them by face."""

    def paint(ctx):
        if ctx.face == "down":
            return CLEAR
        if ctx.face == "up":
            return hide(ctx)
        cut = rows.get(ctx.face, rows.get("side")) if isinstance(rows, dict) else rows
        row = ctx.j - (ctx.h - len(cut))
        if row < 0:
            return hide(ctx)
        line = cut[row]
        # a face is seen from outside: its first column is on the left of who looks at it
        column = (ctx.i + (len(line) - ctx.w) // 2) % len(line)
        return hide(ctx) if line[column] == "#" else CLEAR

    return paint


def drawn(rows, colors, around):
    """The front drawn by `rows` from the top (. for what is `around` it), seen from the front; `around` elsewhere."""

    def paint(ctx):
        key = rows[ctx.j][ctx.i] if ctx.face == "north" and ctx.j < len(rows) else "."
        return around(ctx) if key == "." else colors[key]

    return paint


def fang(p, cut=0):
    """A fang, its lowest texel cut to a point on one side (cut -1 or 1) if it is two texels wide."""

    def paint(ctx):
        x, y, _ = texel(ctx)
        outer = x == (ctx.cube.to[0] - ctx.cube.frm[0] - 1 if cut > 0 else 0)
        if cut and y == 0 and (ctx.face == ("east" if cut > 0 else "west")
                               or ctx.face in ("north", "south", "down") and outer):
            return CLEAR
        return p["fang_dark"] if ctx.face in ("down", "east", "west") or ctx.face == "north" and y == 0 else p["fang"]

    return paint


def pimples(hide, p, spots):
    """Pimples on its fur, each a small swollen patch with a red head: (face, column, row) of the heads."""

    def paint(ctx):
        color = hide(ctx)
        for face, i, j in spots:
            if ctx.face == face and color != CLEAR and 0 <= ctx.i - i <= 1 and 0 <= ctx.j - j <= 1:
                return p["sore"] if (ctx.i, ctx.j) == (i, j) else p["pimple"]
        return color

    return paint


def worm(ctx):
    """The lower half of a leg: a fat worm, its knee lighter, its tip paler."""
    _, y, _ = texel(ctx)
    height = ctx.cube.to[1] - ctx.cube.frm[1]
    if y < height // 3:
        return LEGS["tip_light"] if ctx.face in ("north", "up") and ctx.i == 0 else LEGS["tip"]
    return LEGS["shin_light"] if ctx.face == "up" or ctx.face == "north" and ctx.i == 0 else LEGS["shin"]


def thigh(ctx):
    return LEGS["thigh_light"] if ctx.face == "up" else LEGS["thigh"]


# --- the body they share ------------------------------------------------------------------------------------------

# their legs: the side (-1 for its left) and how far each turns from straight ahead
CORNERS = {"front_left": (-1, 65), "front_right": (1, 65), "back_left": (-1, 125), "back_right": (1, 125)}


class Shape:
    """The measures of an arachnee: its ball (width, height, depth, above the ground), and its legs (thickness and
    length of the thigh, then of the shin, height of the hip, slant of the shin)."""

    def __init__(self, width, height, depth, above, thigh, shin, hip, slant=24):
        self.width, self.height, self.depth, self.above = width, height, depth, above
        self.thigh, self.shin, self.hip, self.slant = thigh, shin, hip, slant
        self.x, self.z = width / 2, depth / 2
        self.top = above + height
        self.middle = (0, above + height / 2, 0)


def legs(model, body, s):
    """Four legs at the corners of the ball, each built straight ahead then turned: a thigh going out of the hair, and a
    shin slanted outwards, the lowest corner of its tip on the ground."""
    (tw, tl), (sw, sl) = s.thigh, s.shin
    lean = np.radians(s.slant)
    for corner, (side, turn) in CORNERS.items():
        x, y, z = side * (s.x - s.width / 11), s.hip, (-1 if turn < 90 else 1) * s.z / 2
        leg = model.bone(f"leg_{corner}", (x, y, z), body, rotation=(0, -side * turn, 0))
        model.cube(leg, (x - tw / 2, y - tw / 2, z - tl), (x + tw / 2, y + tw / 2, z), thigh, name="thigh")
        knee = z - tl
        shin = model.bone(f"shin_{corner}", (x, y, knee), leg)
        below = (y - sw / 2 * np.sin(lean)) / np.cos(lean)
        model.cube(shin, (x - sw / 2, y - below, knee - sw / 2), (x + sw / 2, y - below + sl, knee + sw / 2), worm,
                   rotation=(s.slant, 0, 0), origin=(x, y, knee), name="shin")


# --- the four arachnees -------------------------------------------------------------------------------------------

SHAPES = {
    "sick_arachnee": Shape(11, 9, 11, 1, (2, 3), (3, 5), 3.8, 35),
    "arachnausea": Shape(11, 9, 11, 1, (2, 3), (3, 5), 3.8, 35),
    "sewer_arachnee": Shape(13, 10, 13, 1, (2, 4), (3, 6), 4.6, 33),
    "tiny_arachnee": Shape(7, 5, 6, 1, (1, 2), (2, 3), 2.3, 30),
}

# the teeth of the lower edges, seen from outside, from above: of the crest on the sides and the back, of the ball
CREST = ["#####.#######", ".###...#####.", "..#.....###.."]
CREST_SIDE = ["######.######", ".####...####.", "..##.....##.."]
UNDER = ["###.####.##", ".#...##...#"]

# the faces, seen from the front, from the top of the ball to its teeth
SICK_FACE = ["...........",
             "LLLLLLLLLLL",
             "LKKKKLKKKKL",
             "LWPPWBWPPWL",
             "LWWWWBWWWWL",
             ".BBBB.BBBB.",
             "...........",
             "..KKKKKK..."]
NAUSEA_FACE = ["...........", "...........", "...........", "...........", "...........",
               "...........", ".KKKKKKKKK."]
SEWER_FACE = [".............",
              "DDDD.....DDDD",
              "YYDDDD.DDDDYY",
              "YYYYDDDDDYYYY",
              "YYYRRDDDRRYYY",
              ".YYYRYDYRYYY.",
              "..DDD...DDD..",
              ".LLLLLLLLLLL."]
TINY_FACE = [".......",
             "WWW.WWW",
             "WKK.KKW",
             "WKK.KKW",
             ".WW.WW."]


def ball(model, head, s, p, face, colors, under=UNDER, sores=()):
    """The ball, its face drawn on it (its letters: the names of `colors` in the palette), the lower edge of its
    hair cut in teeth."""
    hide = fur(p["fur"], 2 if s.height > 6 else 1)
    bottom = fam.mix(p["fur"][2], (0, 0, 0, 255), 0.55)
    edge = toothed(drawn(face, {key: p[name] for key, name in colors.items()}, pimples(hide, p, sores)), under)
    model.cube(head, (-s.x, s.above, -s.z), (s.x, s.top, s.z), lambda ctx: bottom if ctx.face == "down" else edge(ctx),
               name="ball")


def hair(model, head, s, p, front, side=CREST_SIDE, back=CREST, drop=3, over=1, peak=(7, 5, 6), ear=(2, 5, 3),
         tones=None, sores=()):
    """Its crest: a box over the top of the ball, its lower edge cut in teeth, and three tufts leaning on it: a wide
    peak going backwards, two ears."""
    tones = tones or fur(p["crest"])
    x, z, y = s.x + over, s.z + over, s.top + 1
    crest = model.bone("crest", (0, y, s.z / 2), head)
    model.cube(crest, (-x, s.top - drop, -z), (x, y, z), toothed(pimples(tones, p, sores), {
        "north": front, "south": back, "side": side}), name="crest")
    for name, size, place, rotation in (
            ("peak", peak, (0, s.top - 1, -0.1 * s.depth), (-28, 0, 0)),
            ("ear_left", ear, (0.5 - s.x, s.top - 1, 0.5), (-8, 0, 22)),
            ("ear_right", ear, (s.x - 0.5, s.top - 1, 0.5), (-8, 0, -22))):
        bone = model.bone(name, place, crest)
        (w, h, d), (a, b, c) = size, place
        model.cube(bone, (a - w / 2, b, c - d / 2), (a + w / 2, b + h, c + d / 2), tones, rotation=rotation,
                   origin=place, name=name)
    return crest


def inside(model, head, s, name, x, y, size, material, depth=1.0):
    """A part of its face hidden inside the ball, `depth` behind the face, until an attack brings it out: a mouth wide
    open, a swollen cheek."""
    w, h, d = size
    bone = model.bone(name, (x, y + h / 2, -s.z + depth + d / 2), head)
    model.cube(bone, (x - w / 2, y, -s.z + depth), (x + w / 2, y + h, -s.z + depth + d), material, name=name)
    return bone


def fangs(model, head, s, p, x):
    """Two long fangs, `x` away from the middle of its face."""
    bone = model.bone("fangs", (0, 4, -s.z), head)
    for side in (-1, 1):
        model.cube(bone, (side * x - 1, 1, -s.z - 1), (side * x + 1, 4, -s.z), fang(p, side), name="fang")


def start(name):
    """What they all start from: its palette, its measures, its body on its four legs, its head to be filled."""
    s = SHAPES[name]
    model, root = fp.frame(name)
    body = model.bone("body", s.middle, root)
    head = model.bone("head", s.middle, body)
    legs(model, body, s)
    return PALETTES[name], s, model, head


def sick():
    p, s, model, head = start("sick_arachnee")
    ball(model, head, s, p, SICK_FACE, {"L": "lid", "K": "line", "W": "eye", "P": "pupil", "B": "bag"}, sores=[
        ("east", 4, 5), ("west", 7, 5), ("south", 2, 4)])
    hair(model, head, s, p, ["###.#####.###", "............."], sores=[("up", 10, 8), ("east", 9, 1), ("south", 9, 1)])
    model.cube(head, (-3.5, 1, -s.z - 1), (-1.5, 3, -s.z), fang(p), rotation=(0, 0, 10), name="fang")
    model.cube(head, (1.5, 1.5, -s.z - 1), (2.5, 3.5, -s.z), fang(p), rotation=(0, 0, -12), name="fang")
    drool = model.bone("drool", (3.5, 3, -s.z), head)
    model.cube(drool, (3, 1, -s.z - 1), (4, 3, -s.z), lambda ctx: p["drool"] if texel(ctx)[1] else p["drool_light"],
               name="drool")
    inside(model, head, s, "mouth", 0, 2, (7, 5, 2), drawn(
        ["GGGGGGG", "GGTTTGG", "GTUUTTG", "GTTTTTG", "......."],
        {"G": p["gum"], "T": p["tongue"], "U": p["tongue_light"]}, fur(p["fur"])))
    # its eyelids, brought out over its eyes to shut them
    inside(model, head, s, "eyelids", 0, 5, (9, 3, 1), lambda ctx: p["line" if texel(ctx)[1] == 0 else "lid"])
    return model


def nausea():
    p, s, model, head = start("arachnausea")
    ball(model, head, s, p, NAUSEA_FACE, {"K": "line"})
    hair(model, head, s, p, ["#############"])
    eye = ["RYYYR", "YYYYY", "YYKYY", "YYKYY", "YYKYY", "RYYYR"]
    for name, x, y in (("eye_left", -3, 4), ("eye_right", 3, 5.5)):
        bone = model.bone(name, (x, y + 3, -s.z), head)
        model.cube(bone, (x - 2.5, y, -s.z - 2), (x + 2.5, y + 6, -s.z + 1),
                   drawn(eye, {"R": p["ring"], "Y": p["eye"], "K": p["pupil"]}, lambda ctx: p["ring"]), name="eye")
    fangs(model, head, s, p, 2.5)
    inside(model, head, s, "mouth", 0, 3, (3, 3, 2), drawn(["LLL", "LGL", "LLL"], {"L": p["lips"], "G": p["gum"]},
                                                          lambda ctx: p["lips"]))
    swollen = {"H": p["cheek_light"], "D": p["cheek_dark"]}
    cheek = drawn([".HH.", ".HH.", "....", "D..D"], swollen,
                  lambda ctx: p["cheek_light" if ctx.face == "up" else "cheek"])
    for name, x in (("cheek_left", -2.5), ("cheek_right", 2.5)):
        inside(model, head, s, name, x, 2, (4, 4, 4), cheek)
    return model


def sewer():
    p, s, model, head = start("sewer_arachnee")
    ball(model, head, s, p, SEWER_FACE, {"D": "brow", "Y": "eye", "R": "pupil", "L": "line"},
         ["####.####.###", ".##...##...#."])
    hair(model, head, s, p, ["..####.#.####..", "..............."], peak=(8, 6, 7), ear=(3, 6, 3))
    fangs(model, head, s, p, 3)
    inside(model, head, s, "mouth", 0, 2, (7, 6, 2), drawn(
        ["GGGGGGG", "GGTTTGG", "GTUUTTG", "FTUTTTF", "FFTTTFF", "......."],
        {"G": p["gum"], "T": p["tongue"], "U": p["tongue_light"], "F": p["fang"]}, fur(p["fur"])))
    return model


def tiny():
    p, s, model, head = start("tiny_arachnee")
    light, dark = fur(p["crest"]), fur(p["fur"])

    def shaded(ctx):
        """Light over its brow, dark behind."""
        behind = texel(ctx)[2] >= 4 if ctx.cube.name == "crest" else ctx.face in ("south", "east", "west")
        return dark(ctx) if behind and not ctx.cube.name.startswith("ear") else light(ctx)

    ball(model, head, s, p, TINY_FACE, {"W": "eye", "K": "pupil"},
         {"north": ["#######"], "south": [".##.##."], "side": [".##.#."]})
    hair(model, head, s, p, ["..####..", "...##..."], [".###.##", "..#...#"], [".###.##.", "..#...#."], 2, 0.5,
         (4, 4, 4), (2, 3, 2), shaded)
    return model


BUILDS = {"sick_arachnee": sick, "arachnausea": nausea, "sewer_arachnee": sewer, "tiny_arachnee": tiny}


# --- texture ------------------------------------------------------------------------------------------------------

def pack(model, width=64):
    """Box UV like kit.pack_box_uv_and_paint, the legs, the eyes and the cheeks sharing one area each, and packed
    tighter: each area goes as high as it can, so that it all holds in 64x64."""
    areas = {}
    for cube in model.cubes():
        w, h, d = (int(round(t - f)) for f, t in zip(cube.frm, cube.to))
        twins = cube.name in ("thigh", "shin", "eye", "cheek_left", "cheek_right")
        key = cube.name.split("_")[0] if twins else cube.uuid
        areas.setdefault(key, ((w, h, d), []))[1].append(cube)
    skyline = [0] * width  # how far down each column is taken
    for (w, h, d), cubes in sorted(areas.values(), key=lambda a: (-(a[0][1] + a[0][2]), -(a[0][0] + a[0][2]))):
        across, down = 2 * d + 2 * w, d + h
        v, u = min((max(skyline[x:x + across]), x) for x in range(width - across + 1))
        skyline[u:u + across] = [v + down] * across
        for cube in cubes:
            cube.box_uv, cube.uvs = (u, v), kit.box_uv_layout(u, v, (w, h, d))
    height = 16
    while height < max(skyline):
        height *= 2
    image = np.zeros((height, width, 4), dtype=np.uint8)
    for cube in model.cubes():
        for face in kit.FACES:
            kit._paint_face(image, cube, face)
    model.texture, model.texture_size = Image.fromarray(image, "RGBA"), (width, height)
    return model.texture


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone, -x raises it; positions: -z forward. A pose gives the
# channels of some bones, the others at rest.

REST = {"rotation": [0, 0, 0], "position": [0, 0, 0], "scale": [1, 1, 1]}


def leg(corner, lift, out=0.0, sweep=0.0):
    """One leg: raised by `lift` degrees, its shin turned outwards by `out`, swept forward by `sweep`."""
    side, _ = CORNERS[corner]
    return {f"leg_{corner}": {"rotation": [-lift, -side * sweep, 0]}, f"shin_{corner}": {"rotation": [-out, 0, 0]}}


def free(lift, out=0.0, sweep=0.0, back=None):
    """Its four legs in the air, mirrored; `back` for the ones behind if they differ."""
    pose = {}
    for corner in CORNERS:
        pose.update(leg(corner, *(back if back and "back" in corner else (lift, out, sweep))))
    return pose


class Feet:
    """Finds how to bend the legs so that the feet stay where they are on the ground while the body moves."""

    def __init__(self, model):
        self.model = model
        self.bones = {b.name: b for b in model.bones}
        self.rest = {corner: self.tip(corner, *kit.bone_matrices(model)["body"], np.zeros(3)) for corner in CORNERS}

    def tip(self, corner, m, o, angles):
        """The middle of the tip of a leg, its height the one of its lowest corner, for the matrix of the body."""
        lift, out, sweep = angles
        side, _ = CORNERS[corner]
        for name, (x, y, z) in ((f"leg_{corner}", (lift, side * sweep, 0)), (f"shin_{corner}", (out, 0, 0))):
            bone = self.bones[name]
            turn = kit.euler_matrix(bone.rotation[0] + x, bone.rotation[1] + y, bone.rotation[2] + z)
            pivot = np.array(bone.pivot)
            m, o = m @ turn, m @ (pivot - turn @ pivot) + o
        cube = bone.cubes[0]
        (x0, y0, z0), (x1, _, z1) = cube.frm, cube.to
        lean, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        corners = np.array([m @ (lean @ (np.array(c) - origin) + origin) + o
                            for c in ((x0, y0, z0), (x1, y0, z0), (x0, y0, z1), (x1, y0, z1))])
        x, _, z = corners.mean(0)
        return np.array([x, corners[:, 1].min(), z])

    def plant(self, pose, moved=None, spread=0.0):
        """The pose with its feet on the ground where they stand at rest, each moved by `moved` (by corner, or the same
        for all), all pushed outwards by `spread`."""
        m, o = kit.bone_matrices(self.model, {b: {k: np.array(v, dtype=float) for k, v in c.items()}
                                              for b, c in pose.items()})["body"]
        out = dict(pose)
        for corner, rest in self.rest.items():
            step = moved.get(corner, (0, 0, 0)) if isinstance(moved, dict) else moved or (0, 0, 0)
            outwards = np.array([rest[0], 0, rest[2]]) / np.hypot(rest[0], rest[2])
            target = rest + np.array(step, dtype=float) + outwards * spread
            angles = np.zeros(3)
            for _ in range(25):
                miss = self.tip(corner, m, o, angles) - target
                slope = np.stack([(self.tip(corner, m, o, angles + d) - target - miss) / 0.5
                                  for d in np.eye(3) * 0.5], axis=1)
                # a little reluctant to bend, so that it stays near its rest when the foot is out of reach
                a = slope.T @ slope + np.eye(3) * 2e-4
                step_ = np.linalg.solve(a, -(slope.T @ miss) - 2e-5 * angles)
                angles = np.clip(angles + np.clip(step_, -15, 15), (-60, -110, -70), (95, 110, 70))
                if np.abs(step_).max() < 0.02:
                    break
            out.update(leg(corner, *(round(float(a), 1) for a in angles)))
        return out


def body(y=0.0, z=0.0, tilt=0.0, scale=(1, 1), roll=0.0, turn=0.0, x=0.0):
    """Its body: its height, how far back it is (z), tilted forward (the front raised if negative), squashed or
    stretched, (wide, high)."""
    wide, high = scale
    return {"body": {"position": [x, y, z], "rotation": [tilt, turn, roll], "scale": [wide, high, wide]}}


def laid(model, scale, above=0.0):
    """How far down a squashed body goes to have its underside at this height."""
    ball = next(c for c in model.cubes() if c.name == "ball")
    middle = ball.bone.pivot[1]
    return round(above - (middle - scale[1] * (middle - ball.frm[1])), 2)


def play(model, length, frames, loop="once", sounds=None, every=True):
    """An animation from its poses, (time, pose, easing). Every channel of every bone is keyed in a spell (`every`), so
    that the walk does not show through; in a loop only what moves."""
    bones = {}
    for bone in (b.name for b in model.bones if b.name != model.name):
        for channel, rest in REST.items():
            values = [[round(float(v), 2) for v in pose.get(bone, {}).get(channel, rest)] for _, pose, _ in frames]
            still = all(v == values[0] for v in values)
            if still and not every and values[0] == rest:
                continue
            bones.setdefault(bone, {})[channel] = [(0, values[0], None)] if still else [
                (round(t, 3), v, None if k == 0 else easing)
                for k, ((t, _, easing), v) in enumerate(zip(frames, values))]
    animation = {"length": length, "loop": loop, "bones": bones}
    if sounds:
        animation["sounds"] = sounds
    return animation


def merged(*poses):
    out = {}
    for pose in poses:
        for bone, channels in pose.items():
            out[bone] = {**out.get(bone, {}), **channels}
    return out


def scuttle(model, length, stride, lift, bob, sway, lean, sound, steps=12, wide=1.0):
    """Its walk and its run, as in Dofus: the legs go round in wide circles, raised high, two by two across, the body
    bobbing at each step."""
    feet, frames = Feet(model), []
    for k in range(steps + 1):
        time = k / steps
        wave = np.sin(2 * np.pi * time)
        hop = abs(np.sin(2 * np.pi * time))
        moved = {}
        for corner in CORNERS:
            phase = (time + (0 if corner in ("front_left", "back_right") else 0.5)) % 1
            if phase < 0.5:  # on the ground, going back
                step = (0, 0, stride * (4 * phase - 1))
            else:  # in the air, coming forward
                u = (phase - 0.5) * 2
                arc = np.sin(np.pi * u)
                step = (CORNERS[corner][0] * wide * arc, lift * arc, stride * np.cos(np.pi * u))
            moved[corner] = step
        squash = (1 + 0.03 * (1 - hop), 1 - 0.05 * (1 - hop))
        pose = merged(body(bob * hop, 0, lean + 2 * np.cos(4 * np.pi * time), squash, sway * wave, 2 * wave),
                      {"crest": {"rotation": [1.5 - 3 * hop, 0, 0]}, "ear_left": {"rotation": [0, 0, 5 - 10 * hop]},
                       "ear_right": {"rotation": [0, 0, 10 * hop - 5]},
                       "drool": {"rotation": [-1.5 * lean, 0, 8 * wave]}})
        frames.append((length * time, feet.plant(pose, moved), None))
    return play(model, length, frames, "loop", [(0.0, sound), (length / 2, sound)], every=False)


# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {
    "sick_arachnee": {"stomp": (0.62, 1.4), "spit": (0.6, 1.3)},
    "arachnausea": {"web": (0.42, 1.5), "vomit": (0.66, 1.55)},
    "sewer_arachnee": {"bite": (0.46, 1.3), "birth": (0.7, 1.6)},
    "tiny_arachnee": {"whirl": (0.5, 1.4)},
}


# the eyes of the sick one shut
SHUT = {"eyelids": {"position": [0, 0, -1.25]}}


def sick_idle(model, length=4.0):
    """It breathes heavily, nods off, its crest falling on its eyes, starts awake and shakes its head; it drools."""
    plant, L = Feet(model).plant, length

    def at(pose, drool=1.0, **more):
        return merged(plant(pose), {"drool": {"scale": [1, drool, 1]}}, more)

    rest, breath = at(body()), at(body(-0.4, 0, 1, (1.03, 0.96)), 1.2)
    asleep = {"crest": {"scale": [1, 1.2, 1]}, **SHUT}
    return play(model, L, [
        (0, rest, None), (L * 0.14, breath, S), (L * 0.28, at(body(0.2, 0, -2, (0.99, 1.03))), S),
        (L * 0.5, at(body(-0.3, -0.5, 6, (1.03, 0.97)), 1.0, **asleep), S),
        (L * 0.62, at(body(-0.4, -0.5, 7, (1.04, 0.95)), 1.0, **asleep), S),
        (L * 0.66, at(body(0.9, 0.3, -6, (0.97, 1.06)), 1.7), O),
        (L * 0.71, at(body(0.2, 0, -1), 1.2, head={"rotation": [0, 9, 3]}), S),
        (L * 0.76, at(body(0, 0, 0), 1.0, head={"rotation": [0, -9, -3]}), S),
        (L * 0.81, at(body(-0.2, 0, 1), 1.1, head={"rotation": [0, 4, 1]}), S), (L, rest, S)], "loop", every=False)


def nausea_idle(model, length=3.2):
    """It stares, its two eyes looking about each on its own, bulging, its head tilted one way then the other."""
    plant, L = Feet(model).plant, length

    def at(pose, left, right, tilt=0.0, bulge=1.0):
        return merged(plant(pose), {"head": {"rotation": [0, tilt, tilt * 0.6]},
                                    "eye_left": {"rotation": [*left, 0], "scale": [bulge, bulge, 1]},
                                    "eye_right": {"rotation": [*right, 0], "scale": [2 - bulge, 2 - bulge, 1]}})

    rest = at(body(), (0, 0), (0, 0))
    return play(model, L, [
        (0, rest, None), (L * 0.14, at(body(-0.4, 0, 0, (1.03, 0.96)), (-6, 14), (8, 10), -6, 1.06), O),
        (L * 0.3, at(body(0, 0, 0), (-6, 14), (8, 10), -6, 1.0), S),
        (L * 0.38, at(body(-0.4, 0, 1, (1.03, 0.96)), (10, -12), (-8, 14), 7, 0.94), O),
        (L * 0.58, at(body(0, 0, 0), (10, -12), (-8, 14), 7, 1.0), S),
        (L * 0.64, at(body(0.6, 0.4, -5, (0.98, 1.05)), (0, 0), (0, 0), 0, 1.1), O),
        (L * 0.7, at(body(0.5, 0.4, -5, (0.98, 1.05)), (0, 4), (0, -4), 3, 1.0), S),
        (L * 0.76, at(body(0.4, 0.4, -4, (0.98, 1.05)), (0, -4), (0, 4), -3, 1.08), S),
        (L, rest, S)], "loop", every=False)


def sewer_idle(model, length=3.6):
    """It sways, low on its legs, watching one side then the other, tapping the ground with a front leg."""
    plant, L = Feet(model).plant, length

    def at(pose, turn=0.0, nod=0.0, foot=None, bristle=0.0):
        return merged(plant(pose, foot), {"head": {"rotation": [nod, turn, 0]}, "crest": {"rotation": [-bristle, 0, 0]},
                                          "ear_left": {"rotation": [0, 0, -bristle * 2]},
                                          "ear_right": {"rotation": [0, 0, bristle * 2]}})

    rest = at(body())
    up, down = {"front_right": (0.5, 3, -2)}, {"front_right": (0.5, 0, -2)}
    return play(model, L, [
        (0, rest, None), (L * 0.16, at(body(-0.5, 0, 2, (1.03, 0.96)), 10, 3), S),
        (L * 0.3, at(body(0, 0, 0, (1, 1), 1.5), 12, 0), S), (L * 0.46, at(body(-0.5, 0, 2, (1.03, 0.96)), -10, 3), S),
        (L * 0.56, at(body(0, 0, 0, (1, 1), -1.5), -12, 0), S), (L * 0.62, at(body(0.2, 0, 1), -6, 2, up, 3), O),
        (L * 0.66, at(body(0, 0, 2), -5, 4, down, 4), I), (L * 0.71, at(body(0.2, 0, 1), -4, 2, up, 4), O),
        (L * 0.75, at(body(0, 0, 2), -3, 4, down, 4), I), (L * 0.84, at(body(-0.2, 0, 1), 0, 2, None, 1), S),
        (L, rest, S)], "loop", every=False)


def tiny_idle(model, length=2.4):
    """It cannot keep still: quick looks around, then a hop on the spot."""
    plant, L = Feet(model).plant, length

    def at(pose, turn=0.0, roll=0.0):
        return merged(plant(pose), {"head": {"rotation": [0, turn, roll]}})

    rest = at(body())
    flat, long = (1.08, 0.86), (0.95, 1.08)
    return play(model, L, [
        (0, rest, None), (L * 0.12, at(body(-0.3, 0, 0, (1.04, 0.94)), 18, 3), O), (L * 0.24, at(body(), 18, 3), S),
        (L * 0.32, at(body(-0.3, 0, 0, (1.04, 0.94)), -18, -3), O), (L * 0.46, at(body(), -18, -3), S),
        (L * 0.56, at(body(laid(model, flat, 0.5), 0, 3, flat)), S),
        (L * 0.64, merged(body(2.5, 0, -5, long), free(-25, -10)), O),
        (L * 0.72, at(body(laid(model, flat, 0.4), 0, 2, flat)), I), (L * 0.8, at(body(0.2, 0, 0, (0.98, 1.03))), S),
        (L, rest, S)], "loop", every=False)


def stomp(model, release, length):
    """Frappe Morveuse: crouches, leaps up its legs hanging, and falls back flat on the ground at `release`, its legs
    spread; it lies there a moment, then stands up."""
    plant = Feet(model).plant
    low, flat, held = (1.1, 0.8), (1.28, 0.55), (1.18, 0.7)
    lidded = {"crest": {"scale": [1, 1.15, 1]}, **SHUT}
    return play(model, length, [
        (0, {}, None), (0.2, plant(body(laid(model, low, 0.3), 0, 4, low)), S),
        (0.3, merged(body(5, 0, -8, (0.92, 1.16)), free(-35, -20)), I),
        (0.44, merged(body(15, 0, -4, (0.98, 1.04)), free(-10, 15)), O),
        (0.5, merged(body(14.5, 0, 4), free(15, 20)), S),
        (release - 0.04, merged(body(4, 0, 2, (0.95, 1.1)), free(50, 60)), I),
        (release, merged(plant(body(laid(model, flat), 0, 0, flat), None, 3.0), lidded), None),
        (release + 0.1, merged(plant(body(laid(model, held), 0, 0, held), None, 2.6), lidded), O),
        (release + 0.38, merged(plant(body(laid(model, (1.14, 0.76)), 0, 0, (1.14, 0.76)), None, 2.4), lidded), S),
        (release + 0.58, plant(body(0.7, 0, -3, (0.97, 1.05))), S), (length, plant({}), S)])


def opened(y, z, wide=1.0, high=1.0):
    """Its mouth brought out on its face, wide open."""
    return {"mouth": {"position": [0, y, z], "scale": [wide, high, 1]}}


def spit(model, release, length):
    """Glaire Obscure: sags, rears back swelling, then throws itself forward at `release`, its eyes shut, its mouth
    wide open: the slime leaves from there; it falls back on its legs."""
    plant = Feet(model).plant
    shut = {"crest": {"scale": [1.02, 1.35, 1.02]}, **SHUT, "drool": {"scale": [0.1, 0.1, 0.1]}}
    raised = {"crest": {"position": [0, 0.5, 0], "rotation": [-5, 0, 0]}}
    back = (5, 25, 10)
    return play(model, length, [
        (0, {}, None), (0.14, plant(body(-0.6, -0.5, 6, (1.04, 0.94))), S),
        (0.34, merged(plant(body(1.4, 2.5, -18, (1.08, 1.06))), raised), S),
        (release - 0.1, merged(plant(body(1.8, 3, -23, (1.14, 1.14))), raised), S),
        (release, merged(body(4, -5, 8, (0.96, 0.96)), free(10, 35, -40, back), shut, opened(-2.6, -1.7)), I),
        (release + 0.1, merged(body(3.8, -5.5, 4), free(5, 30, -38, back), shut, opened(-2.8, -1.7, 1.1, 1.15)), S),
        (release + 0.22, merged(body(3.2, -5, 7), free(0, 20, -30, back), shut, opened(-2.6, -1.7, 1, 0.95)), S),
        (release + 0.32, merged(body(1.8, -4, 2), free(-5, 5, -10), opened(-1, 0, 0.8, 0.5)), S),
        (release + 0.42, plant(body(-1, -2.5, 4, (1.08, 0.88)), (0, 0, -2)), I),
        (release + 0.54, plant(body(0.3, -1, -2, (0.99, 1.03)), (0, 0, -0.8)), S), (length, plant({}), S)])


def web(model, release, length):
    """Toile Fragile: gathers itself, jerks forward off its front legs at `release`, the thread leaving from between its
    fangs, then braces on its front legs and pulls back hard, three times."""
    plant = Feet(model).plant
    braced = {"front_left": (-0.5, 0, -2), "front_right": (0.5, 0, -2)}

    def pull(y, z, tilt, bulge, scale=(1, 1)):
        eyes = {name: {"scale": [bulge, bulge, 1]} for name in ("eye_left", "eye_right")}
        return merged(plant(body(y, z, tilt, scale), braced), eyes)

    return play(model, length, [
        (0, {}, None), (0.14, plant(body(-0.6, 1, 3, (1.05, 0.93))), S),
        (release - 0.12, plant(body(-0.4, 2.8, -9, (1.06, 0.95))), S),
        (release, merged(body(3, -5, 9, (0.95, 1.02)), free(-5, 25, -30, (0, 35, 15))), I),
        (release + 0.12, plant(body(-0.6, -3, 4, (1.06, 0.92)), (0, 0, -2.5)), I),
        (release + 0.26, pull(1.8, 2.6, -17, 1.12, (0.98, 1.04)), O), (release + 0.38, pull(1, 0.4, -7, 1.0), S),
        (release + 0.48, pull(2, 3, -20, 1.14, (0.98, 1.04)), O), (release + 0.6, pull(1.1, 0.8, -9, 1.0), S),
        (release + 0.7, pull(2, 3.2, -21, 1.14, (0.98, 1.04)), O), (release + 0.84, pull(0.8, 1.4, -8, 1.0), S),
        (length, plant({}), S)])


def vomit(model, release, length):
    """Rejet Acide: its cheeks swell and rise to its mouth while it leans back, looking up; at `release` it vomits
    upwards and forward, its body sinking, its mouth open, shaken; then it swallows and comes back."""
    plant = Feet(model).plant

    def cheeks(size, y, z, x=0.0):
        return {"cheek_left": {"position": [x, y, z], "scale": [size] * 3},
                "cheek_right": {"position": [-x, y, z], "scale": [size] * 3}, "fangs": {"position": [0, 2, 2]}}

    def retch(y, tilt, roll, size, high):
        # held up against the tilt of the body
        return merged(plant(body(y, 2, tilt, (1.07, high), roll)), cheeks(size, 0.6, -3.2, -0.2),
                      opened(1.5, -3.4, 1.25, 1.2))

    return play(model, length, [
        (0, {}, None), (0.16, merged(plant(body(-0.7, 0, 7, (1.05, 0.93))), cheeks(0.6, -0.6, -2.2)), S),
        (0.34, merged(plant(body(0.8, 1, -14, (1.02, 1))), cheeks(1.0, 0, -3.3)), S),
        (0.54, merged(plant(body(3.4, 2.5, -36, (1.05, 1.08))), cheeks(1.3, 1, -4.2, 0.3)), S),
        (release - 0.05, merged(plant(body(3.6, 2.6, -38, (1.08, 1.1))), cheeks(1.35, 1.2, -4.3, 0.3)), S),
        (release, retch(2.2, -40, 0, 0.95, 0.94), I), (release + 0.08, retch(2.6, -41, 2.5, 0.85, 1.0), S),
        (release + 0.16, retch(2.2, -39, -2.5, 0.9, 0.95), S), (release + 0.24, retch(2.6, -41, 2.5, 0.75, 1.0), S),
        (release + 0.32, retch(2.3, -39, -2, 0.7, 0.97), S),
        (release + 0.44, merged(plant(body(2.2, 1.6, -30)), cheeks(0.5, 0, -2), opened(1, -3.4, 0.8, 0.6)), S),
        (release + 0.56, merged(plant(body(1.4, 1, -20)), cheeks(0.3, 0, 0),
                                {"fangs": {"position": [0, 0.5, 0.5]}}), S),
        (release + 0.7, plant(body(-0.4, 0, 3, (1.04, 0.95))), S), (length, plant({}), S)])


def bite(model, release, length):
    """Mandibules: rises, its mouth wide open, lunges and snaps it shut at `release`, then is thrown back in a
    somersault and lands on its feet."""
    plant = Feet(model).plant
    low, flat = (1.07, 0.88), (1.16, 0.74)
    gape = opened(-3, -1.7, 1.1, 1.25)
    frames = [
        (0, {}, None), (0.12, plant(body(laid(model, low, 0.4), 0.5, 5, low)), S),
        (release - 0.16, merged(plant(body(3, 2, -22, (0.98, 1.05))), gape, {"crest": {"rotation": [-5, 0, 0]}}), O),
        (release - 0.06, merged(body(4, -5, -10), free(5, 20, -30, (-5, 30, 15)), opened(-3.4, -1.7, 1.2, 1.35)), I),
        (release, merged(body(0.8, -9, 14, (1.08, 0.92)), free(15, 25, -45, (0, 30, 20)),
                         {"crest": {"scale": [1, 1.25, 1]}}), I),
        (release + 0.08, merged(body(1.6, -8.5, 6), free(0, 10, -20)), S),
        (release + 0.28, merged(body(15, -3.5, 0), free(35, 10)), O),
        (release + 0.46, merged(body(3, 0, 0, (0.95, 1.08)), free(-10, 5)), I),
        (release + 0.53, plant(body(laid(model, flat, 0.2), 0, 4, flat), None, 1), None),
        (release + 0.67, plant(body(0.4, 0, -3, (0.98, 1.04))), S), (length, plant({}), S)]
    anim = play(model, length, frames)
    # one turn backwards in the air, dropped at once when it is over (or it would unwind it)
    turn = anim["bones"]["body"]["rotation"]
    over = round(release + 0.46, 3)
    anim["bones"]["body"]["rotation"] = [k for k in turn if k[0] < release + 0.1] + [
        (over, [-360, 0, 0], S), (round(over + 0.001, 3), [0, 0, 0], None)] + [k for k in turn if k[0] > over]
    return anim


def birth(model, release, length):
    """Mère Porteuse: crouches, jumps and hangs about a block up, shaking, its legs curled under it; at `release` it
    pushes, its legs thrown out, and the egg comes out under it; it shakes a moment more and falls back."""
    plant = Feet(model).plant
    low, flat = (1.12, 0.74), (1.16, 0.72)

    def hang(y, roll, scale, legs_, x=0.0):
        return merged(body(y, 0, 3, scale, roll, 0, x), legs_)

    curled, thrown = free(-25, -65), free(30, 45)
    return play(model, length, [
        (0, {}, None), (0.2, plant(body(laid(model, low, 0.6), 0, 5, low)), S),
        (0.29, merged(body(7, 0, -6, (0.92, 1.14)), free(-40, -20)), I),
        (0.4, hang(15.5, 0, (1, 1), free(-25, -35)), O), (0.46, hang(16, 5, (1.04, 0.96), curled, 0.4), S),
        (0.52, hang(16, -5, (1.06, 0.93), curled, -0.4), S), (0.58, hang(16, 6, (1.09, 0.89), curled, 0.5), S),
        (release - 0.05, hang(15.6, -6, (1.14, 0.82), curled, -0.5), S),
        (release, hang(17.6, 0, (0.92, 1.18), thrown), I),
        (release + 0.09, hang(17, 4, (1.04, 0.96), free(20, 35), 0.4), S),
        (release + 0.18, hang(17, -4, (0.98, 1.03), free(26, 40), -0.4), S),
        (release + 0.27, hang(16.6, 3, (1.02, 0.98), free(20, 35), 0.3), S),
        (release + 0.36, hang(15.5, 0, (1, 1), free(45, 50)), S),
        (release + 0.49, merged(body(3, 0, 2, (0.92, 1.14)), free(68, 80)), I),
        (release + 0.54, plant(body(laid(model, flat, 0.2), 0, 3, flat), None, 1.2), None),
        (release + 0.68, plant(body(0.5, 0, -3, (0.98, 1.04))), S), (length, plant({}), S)])


def whirl(model, release, length):
    """Mandibules Toxiques: crouches, jumps and spins on itself in the air, its legs out, the flames around it from
    `release` on; then it drops, its legs folded over its head, and lands squashed."""
    plant = Feet(model).plant
    low, flat = (1.14, 0.7), (1.22, 0.62)
    out = free(30, 55)
    spin, over = 0.28, 0.98
    anim = play(model, length, [
        (0, {}, None), (0.2, plant(body(laid(model, low, 0.2), 0, 4, low)), S),
        (spin, merged(body(5, 0, 0, (0.9, 1.18)), free(-35, -15)), I),
        (0.4, merged(body(11, 0, 0, (1.04, 0.97)), out), O),
        (release, merged(body(12.5, 0, 0, (1.1, 0.92)), out), O), (0.7, merged(body(13, 0, 0, (1.08, 0.94)), out), S),
        (0.88, merged(body(13, 0, 0, (1.04, 0.98)), free(35, 40)), S),
        (over, merged(body(12, 0, 0, (0.88, 1.2)), free(66, 84)), S),
        (1.08, merged(body(3, 0, 0, (0.86, 1.24)), free(70, 84)), I),
        (1.12, plant(body(laid(model, flat), 0, 0, flat), None, 0.8), None),
        (1.25, plant(body(0.4, 0, 0, (0.96, 1.07))), S), (length, plant({}), S)])
    # three turns in the air, dropped at once when they are over (or it would unwind them)
    anim["bones"]["body"]["rotation"] = [(0, [0, 0, 0], None), (0.2, [4, 0, 0], S), (spin, [0, 0, 0], S),
                                         (over, [0, 1080, 0], None), (round(over + 0.001, 3), [0, 0, 0], None),
                                         (length, [0, 0, 0], None)]
    return anim


IDLES = {"sick_arachnee": sick_idle, "arachnausea": nausea_idle, "sewer_arachnee": sewer_idle,
         "tiny_arachnee": tiny_idle}
SPELLS = {"stomp": stomp, "spit": spit, "web": web, "vomit": vomit, "bite": bite, "birth": birth, "whirl": whirl}
# (length, stride, height of the steps, bobbing, swaying, leaning forward) of their walk and of their run
GAITS = {"sick_arachnee": ((0.8, 2.2, 4.0, 0.9, 5, 3), (0.48, 3.0, 4.5, 1.4, 4, 7)),
         "arachnausea": ((0.64, 2.4, 4.5, 1.0, 4, 1), (0.4, 3.2, 5.0, 1.5, 4, 5)),
         "sewer_arachnee": ((0.72, 2.8, 5.0, 1.0, 4, 2), (0.44, 3.8, 5.5, 1.6, 4, 7)),
         "tiny_arachnee": ((0.4, 1.3, 2.4, 0.8, 6, 2), (0.28, 1.8, 2.8, 1.2, 5, 7))}


def animations(name, model):
    walking, running = GAITS[name]
    anims = {"animation.model.idle": IDLES[name](model), "animation.model.walk": scuttle(model, *walking, "walk"),
             "animation.model.run": scuttle(model, *running, "run")}
    for spell, times in RELEASES[name].items():
        anims[f"animation.model.{spell}"] = SPELLS[spell](model, *times)
    return anims


# where each spell leaves from: the bone, the point in the model at rest
SOURCES = {"stomp": ("body", (0, 1, 0), "under its body"), "spit": ("mouth", (0, 4.5, -4.5), "its open mouth"),
           "web": ("fangs", (0, 3, -6.5), "between its fangs"), "vomit": ("mouth", (0, 4.5, -4.5), "its open mouth"),
           "bite": ("fangs", (0, 2, -7.5), "its fangs"), "birth": ("body", (0, 1, 0), "under its body"),
           "whirl": ("body", (0, 3.5, 0), "the middle of its body")}


def report(name, model, anims):
    """Where the spells leave, in units from the feet (x to its right, y up, z forward), and what goes under the
    ground."""
    poses = kit.animation_json(anims)["animations"]
    for spell, (release, length) in RELEASES[name].items():
        bone, point, label = SOURCES[spell]
        m, o = kit.bone_matrices(model, kit.pose_from_animation(poses[f"animation.model.{spell}"], release))[bone]
        x, y, z = m @ np.array(point, dtype=float) + o
        print(f"  {spell} leaves at {release} s of {length} s from {label}: x {x:+.1f}, y {y:+.1f}, z {-z:+.1f} units")
    for key, animation in poses.items():
        low = min((corners(model, kit.pose_from_animation(animation, t))[:, 1].min(), t)
                  for t in np.arange(0, animation["animation_length"] + 0.001, 0.02))
        print(f"  {key.split('.')[-1]}: lowest point {low[0]:+.2f} units at {low[1]:.2f} s")


def corners(model, pose=None):
    """The corners of all its cubes."""
    mats, points = kit.bone_matrices(model, pose), []
    for cube in model.cubes():
        m, o = mats[cube.bone.name]
        rotation, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        box = np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3)
        points.append((box - origin) @ (m @ rotation).T + m @ origin + o)
    return np.concatenate(points)


def size(model):
    """Its size at rest, its legs included, in blocks: (height, width)."""
    points = corners(model)
    across = points.max(0) - points.min(0)
    return points.max(0)[1] / 16, max(across[0], across[2]) / 16


# the key poses shown in the previews, beside the walk and the run
SHOTS = {"stomp": ((0.2, "crouch"), (0.44, "up"), (0.62, "flat (release)"), (1.0, "lying")),
         "spit": ((0.14, "sags"), (0.5, "swollen"), (0.6, "slime (release)"), (1.02, "lands")),
         "web": ((0.3, "gathers"), (0.42, "thread (release)"), (0.68, "pulls"), (0.8, "gives way")),
         "vomit": ((0.16, "cheeks"), (0.34, "rising"), (0.6, "swollen"), (0.66, "acid (release)")),
         "bite": ((0.3, "rises"), (0.4, "lunges"), (0.46, "snaps (release)"), (0.74, "somersault")),
         "birth": ((0.2, "crouch"), (0.58, "hangs"), (0.7, "egg (release)"), (1.19, "falls")),
         "whirl": ((0.2, "crouch"), (0.5, "spins (release)"), (1.0, "legs folded"), (1.12, "lands"))}


def shots(name):
    walking, running = GAITS[name]
    out = [("animation.model.walk", walking[0] * k / 4, "walk") for k in (0, 1)]
    out += [("animation.model.run", running[0] * k / 4, "run") for k in (0, 1)]
    return out + [(f"animation.model.{spell}", t, f"{spell}: {label}") for spell in RELEASES[name]
                  for t, label in SHOTS[spell]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="some of " + ", ".join(BUILDS))
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    fam.SPRITES = SPRITES
    for name in args.names or BUILDS:
        model = BUILDS[name]()
        anims = animations(name, model)
        height, width = size(model)
        shrunk = kit.separate_touching_faces(model)
        pack(model)
        print(f"{name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {model.texture_size}, "
              f"{len(shrunk)} faces shrunk, {height * 16:.1f} units high, {width * 16:.1f} wide")
        report(name, model, anims)
        if args.preview:
            folder = Path(args.preview) / name
            key = shots(name)
            fam.preview(model, anims, folder, name, FOLDERS[name], 14, attack_poses=[(a, t) for a, t, _ in key[4:]])
            sc.summary(model, anims, folder, name, key, 12)
        if args.no_export:
            continue
        if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
            print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to "
                  "overwrite)")
            continue
        box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
        fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))


if __name__ == "__main__":
    main()
