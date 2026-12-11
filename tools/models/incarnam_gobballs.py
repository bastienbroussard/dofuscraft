"""
The four gobballs of Incarnam, made after their Dofus 3 sprites (dofus-tools/monstres/incarnam) in the simple style of
the gobball, of the gobblies and of the gobball war chief, which Dofus draws on the very same skeletons: few big boxes,
the face painted flat on the front of the ball, one texel per unit.
- little_gobball (Bouftou Nuageux, monster 971, bone 3245): a ball of cloud, white above and pale blue below, with no
  face of its own: two half closed eyes under heavy blue lids, two stubby pale horns on its sides, sage green hooves, a
  puff of cloud for a tail;
- young_white_gobbly (Boufton Pâlichon, monster 972, bone 3239): its lamb, smaller, one huge round eye on each side;
- young_black_gobbly (Boufton Orageux, monster 973): the same one, a storm cloud: grey green wool, nearly black below,
  mint legs;
- ethereal_gobbalator (Bouftor Éthéré, monster 984, bone 3240): the ram, two enormous curled horns, dark green, carved
  with a labyrinth, three scars on its forehead, pointed locks on it and for a beard, a lotus of locks at the end of its
  tail.
Like in Dofus the whole ball is the upper jaw: it tips up over a lower jaw full of big yellow teeth.

Writes, for each of them:
- src/client/resources/assets/dofuscraft/geckolib/models/<name>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>.animation.json: idle, walk, run, attack (the
  bite) and, but for the little gobball, cast (the lambs spit, the ram charges)
- <models folder>/<name>.bbmodel and .png, to edit it in Blockbench
- previews in <preview folder>/<name>/, among them comparaison.png, next to the sprites

Run with: python tools/models/incarnam_gobballs.py [--models E:/Desktop/dofuscraft_models]
[--preview E:/Desktop/dofuscraft/build/incarnam] [--only <name>] [--no-export]. Needs numpy and Pillow. It overwrites
the .bbmodel: once edited in Blockbench, do not run it again.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import field_plants as fp
import gobball_family as fam
import incarnam_halo
import model_kit as kit
import prespic as pr
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

SPRITES = Path("E:/Desktop/dofus-tools/monstres/incarnam")
BACKGROUND = (62, 70, 86, 255)

# the times the spells leave in their animations, and their lengths
RELEASES = {
    "little_gobball": {"attack": (0.4, 1.3)},
    "young_white_gobbly": {"attack": (0.4, 1.3), "cast": (0.4, 0.8)},
    "young_black_gobbly": {"attack": (0.4, 1.3), "cast": (0.4, 0.8)},
    "ethereal_gobbalator": {"attack": (0.4, 1.5), "cast": (0.7, 1.5)},
}
CHARGE_END = 1.1  # the ram gallops from the release of its cast until then, the entity moving by itself

# their colors, taken on the sprites. cloud: from the top of the ball to its underside
TEETH = {"tooth": rgb("#fff6d8"), "tooth_side": rgb("#d8d09a"), "tooth_dark": rgb("#a4a069")}
LITTLE = {
    "cloud": (rgb("#ffffff"), rgb("#f3fdfd"), rgb("#cfeff5"), rgb("#a6dfe9"), rgb("#8fd0de")),
    "horn_light": rgb("#f5f5ea"), "horn": rgb("#d3ddd2"), "horn_dark": rgb("#92b0ae"),
    "leg": rgb("#646460"), "leg_dark": rgb("#535250"), "hoof": rgb("#639a76"), "hoof_dark": rgb("#4f7e66"),
    "lid_light": rgb("#a5dcec"), "lid": rgb("#82c6dc"), "lid_dark": rgb("#5fa3ba"),
    "eye": rgb("#fcfbe7"), "ring": rgb("#cdcfab"), "pupil": rgb("#101214"),
    "lip": rgb("#86cadb"), "lip_dark": rgb("#70a7af"), "gum": rgb("#416555"), "tongue": rgb("#71b779"), **TEETH,
}
WHITE = {
    "cloud": (rgb("#ffffff"), rgb("#f1ffff"), rgb("#cdf3f5"), rgb("#96e0ef"), rgb("#a2e2dc")),
    "horn_light": rgb("#b5d4c8"), "horn": rgb("#94b9ae"), "horn_dark": rgb("#7a969a"),
    "leg": rgb("#90b3ad"), "leg_dark": rgb("#769697"), "hoof": rgb("#57876b"), "hoof_dark": rgb("#477059"),
    "eye": rgb("#fafae7"), "ring": rgb("#cfcda6"), "pupil": rgb("#2e3f34"), "shine": rgb("#ffffff"),
    "lip": rgb("#7cc4d8"), "lip_dark": rgb("#6d9fb0"), "gum": rgb("#4bbdd6"), "tongue": rgb("#c0e4ed"), **TEETH,
}
BLACK = {
    "cloud": (rgb("#96beab"), rgb("#84a998"), rgb("#648576"), rgb("#3f5445"), rgb("#26392c")),
    "horn_light": rgb("#d4dee0"), "horn": rgb("#a9c2bf"), "horn_dark": rgb("#82a0a2"),
    "leg": rgb("#d2fbf7"), "leg_dark": rgb("#baf3e9"), "hoof": rgb("#88b9b3"), "hoof_dark": rgb("#6f9d98"),
    "eye": rgb("#fafae7"), "ring": rgb("#cfcda6"), "pupil": rgb("#1c2626"), "shine": rgb("#ffffff"),
    "lip": rgb("#2f4738"), "lip_dark": rgb("#1c3024"), "gum": rgb("#8b8a2c"), "tongue": rgb("#f0f060"), **TEETH,
}
RAM = {
    "cloud": (rgb("#ffffff"), rgb("#f3fefe"), rgb("#cfedf5"), rgb("#a9dce8"), rgb("#98d0de")),
    "horn_white": rgb("#e8efee"), "horn_light": rgb("#7b9488"), "horn": rgb("#4a5f54"), "horn_dark": rgb("#2d3f35"),
    "leg": rgb("#63625f"), "leg_dark": rgb("#53524f"), "hoof": rgb("#629975"), "hoof_dark": rgb("#4e7c64"),
    "lid": rgb("#86cce0"), "lid_dark": rgb("#5fa6bb"),
    "eye": rgb("#f6f8f6"), "pupil": rgb("#163a53"), "scar": rgb("#4c4937"),
    "lock_light": rgb("#fafdff"), "lock": rgb("#c1e4ed"), "lock_dark": rgb("#84cadd"), "chin": rgb("#bfdcd2"),
    "stem": rgb("#657c75"), "stem_dark": rgb("#4d615b"),
    "lip": rgb("#88cbdc"), "lip_dark": rgb("#75b7c9"), "gum": rgb("#73740c"), "tongue": rgb("#b8cac1"), **TEETH,
}


# --- materials ----------------------------------------------------------------------------------------------------

def along(ctx):
    """The integer coordinate of a texel along a side of a cube."""
    x, _, z = cell(ctx)
    return x if ctx.face in ("north", "south") else z


def cloud(p, bottom, height, lobe=(0, 1, 1, 1, 0)):
    """Wool made of cloud: white above, then bluer and bluer layers towards the underside, each one hanging over the
    next one in round lobes (`lobe`: how far each texel of one hangs)."""
    light, white, shade, blue, dark = p["cloud"]
    edges = ((0.5, shade, 0), (0.26, blue, 2))

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down":
            return dark
        color = light if noise(x // 3, y // 2, z // 3, 7) > 0.45 else white
        if ctx.face == "up":
            return color if y > bottom + height * 0.5 else shade
        for share, below, shift in edges:
            if y + 1 <= round(bottom + height * share) - lobe[(along(ctx) + shift) % len(lobe)]:
                color = below
        return color

    return paint


def drawn(rows, colors, across, top, around):
    """Two eyes painted on the front of the ball, the same on both sides of its nose: rows from the top (`top`), from
    the outer side (`across` from the middle) to the nose, a color by letter; the material `around` elsewhere."""
    def paint(ctx):
        if ctx.face == "north":
            row, column = int(math.floor(top - ctx.local[1])), int(math.floor(across - abs(ctx.local[0])))
            if 0 <= row < len(rows) and 0 <= column < len(rows[0]) and rows[row][column] != ".":
                return colors[rows[row][column]]
        return around(ctx)

    return paint


def leg(p):
    """A short leg ending in a green hoof three texels high."""
    def paint(ctx):
        row = int(ctx.local[1] - ctx.cube.frm[1])
        if row >= 3:
            return p["leg_dark"] if ctx.face == "up" else p["leg"]
        return p["hoof_dark"] if ctx.face == "down" or row == 0 else p["hoof"]

    return paint


def horn(p):
    """A smooth stubby horn, light above, greyer below."""
    def paint(ctx):
        if ctx.face == "down" or ctx.local[1] < ctx.cube.frm[1] + 1 and ctx.cube.name == "horn":
            return p["horn_dark"]
        return p["horn_light"] if ctx.face == "up" or ctx.local[1] > ctx.cube.to[1] - 1 else p["horn"]

    return paint


def jaw(p, size):
    """The lower jaw: lobes of cloud outside, dark gums and the tongue above, seen when it opens."""
    def paint(ctx):
        c = ctx.cube
        if ctx.face == "up":
            inside = abs(ctx.local[0]) < size and c.frm[2] + 2 < ctx.local[2]
            return p["tongue"] if inside else p["gum"]
        low = ctx.local[1] - c.frm[1] < (0, 1, 1, 1, 0)[along(ctx) % 5]
        return p["lip_dark"] if ctx.face == "down" or low else p["lip"]

    return paint


def teeth(p, width=2):
    """A ring of fat square teeth cut out of one cube, open in its middle: a dark gap every `width` texels."""
    def paint(ctx):
        c = ctx.cube
        if ctx.face == "down" or ctx.face == "south":
            return CLEAR
        if ctx.face == "up":
            edge = min(ctx.local[0] - c.frm[0], c.to[0] - ctx.local[0], ctx.local[2] - c.frm[2])
            if edge > 2:
                return CLEAR
            side = min(ctx.local[0] - c.frm[0], c.to[0] - ctx.local[0]) < 2
            return p["tooth_side"] if (ctx.j if side else ctx.i) % (width + 1) == width else p["tooth"]
        if ctx.i % (width + 1) == width:
            return p["tooth_dark"] if ctx.j > 0 else CLEAR
        return p["tooth"] if ctx.j < 2 and ctx.face == "north" else p["tooth_side"]

    return paint


# --- the ball, and what they share --------------------------------------------------------------------------------

LEGS = (("leg_front_left", -1, -1), ("leg_front_right", 1, -1), ("leg_back_left", -1, 1), ("leg_back_right", 1, 1))


def frame(name, hip, ball):
    """The bones of a gobball: its legs stay on the ground while the ball (the upper jaw) and the jaw move."""
    model, root = fp.frame(name)
    body = model.bone("body", (0, hip, 0), root)
    return model, body, model.bone("ball", ball, body), model.bone("jaw", ball, body)


def legs(model, body, p, hip, across, behind, width, front, back):
    """Four legs turning at their `hip`, going on inside the ball, up to `front` and `back`, for when it rises."""
    for name, sx, sz in LEGS:
        x, z, half = across * sx, behind * sz, width / 2
        bone = model.bone(name, (x, hip, z), body)
        model.cube(bone, (x - half, 0, z - half), (x + half, front if sz < 0 else back, z + half), leg(p), name=name)


def stub_horns(model, bone, p, root, tip):
    """A stubby horn on each side: out of the wool, then its tip turned up in front. Given for the right one."""
    for s in (1, -1):
        for name, (frm, to) in (("horn", root), ("horn_tip", tip)):
            model.cube(bone, (frm[0] * s, frm[1], frm[2]), (to[0] * s, to[1], to[2]), horn(p), name=name)


# --- the three small ones -----------------------------------------------------------------------------------------

# the half closed eye of the little gobball under its heavy lid, and the huge round eye of the lambs, their pupils
# towards the nose: W white, R its ring, P pupil, S its shine, l, L and D the lid, from its top to its edge
SLEEPY = (".ll.",
          "lLLL",
          "LLLL",
          "WDDD",
          "WWPP",
          ".RWW")
ROUND = ("RWW.",
         "RWSP",
         "RWPP",
         "RWPP",
         ".RR.")


def build_little():
    """About 0.9 block wide and 1 tall."""
    p = LITTLE
    model, body, ball, jaw_bone = frame("little_gobball", 5, (0, 5, 5))
    legs(model, body, p, 5, 4, 4, 3, 5, 8)
    wool = cloud(p, 3, 13)
    eyes = {"W": p["eye"], "R": p["ring"], "P": p["pupil"], "l": p["lid_light"], "L": p["lid"], "D": p["lid_dark"]}
    # a ball like the one of the gobball: a box, one wider and shorter, a plate and a puff on top of it
    model.cube(ball, (-6, 4, -7), (6, 14, 7), drawn(SLEEPY, eyes, 6, 12, wool), name="ball")
    model.cube(ball, (-7, 5, -5), (7, 13, 6), wool, name="ball_side")
    model.cube(ball, (-5, 14, -6), (5, 15, 6), wool, name="ball_top")
    model.cube(ball, (-3, 15, -3), (4, 16, 4), wool, name="ball_puff")
    stub_horns(model, ball, p, ((6, 9, -6), (10, 12, -2)), ((8, 11, -7), (10, 14, -5)))
    model.cube(jaw_bone, (-5, 3, -7), (5, 5, 3), jaw(p, 3), name="jaw")
    model.cube(jaw_bone, (-4, 5, -6), (4, 8, 2), teeth(p), name="teeth")
    tail = model.bone("tail", (0, 12, 6), ball)
    model.cube(tail, (-2.5, 10, 6), (2.5, 15, 11), cloud(p, 9, 9), name="tail")
    return model


def build_gobbly(name, p):
    """About 0.65 block wide and 0.75 tall."""
    model, body, ball, jaw_bone = frame(name, 4, (0, 4, 3))
    legs(model, body, p, 4, 2.5, 2.5, 2, 6, 8)
    wool = cloud(p, 3, 9)
    eyes = {"W": p["eye"], "R": p["ring"], "P": p["pupil"], "S": p["shine"]}
    model.cube(ball, (-5, 3, -5), (5, 10, 5), drawn(ROUND, eyes, 5, 9, wool), name="ball")
    model.cube(ball, (-6, 4, -1), (6, 9, 4), wool, name="ball_side")
    model.cube(ball, (-4, 10, -4), (4, 11, 4), wool, name="ball_top")
    stub_horns(model, ball, p, ((5, 6, -4), (7, 8, -1)), ((5, 8, -5), (7, 10, -3)))
    model.cube(jaw_bone, (-4, 2, -5), (4, 4, 2), jaw(p, 2), name="jaw")
    model.cube(jaw_bone, (-3, 4, -4), (3, 6, 2), teeth(p, 2), name="teeth")
    tail = model.bone("tail", (0, 8, 4), ball)
    model.cube(tail, (-2, 7, 4), (2, 11, 8), cloud(p, 6, 7), name="tail")
    return model


# --- the ram ------------------------------------------------------------------------------------------------------

# its small angry eye under its frowning lid, and the three scars on its forehead: cells (x, y)
ANGRY = ("LLL.",
         "DDLL",
         "WWDD",
         "WWPP")
SCARS = {(1, 15), (0, 16), (-2, 13), (-3, 14), (-5, 12), (-6, 13)}
# the labyrinth of its horns: # a light green line, . the dark green between them
MAZE = ("######.", ".....#.", ".###.#.", ".#.#.#.", ".#.###.", ".#.....", ".######")


def ram_face(p, wool):
    """The front of the ball: the scars on the forehead, the chin yellower."""
    def paint(ctx):
        x, y, _ = cell(ctx)
        if ctx.face == "north" and (x, y) in SCARS:
            return p["scar"]
        return p["chin"] if ctx.face == "north" and y < 6 and abs(ctx.local[0]) < 4 else wool(ctx)

    return paint


def carved(p):
    """Dark green horn, a labyrinth carved on its sides, white on its edges above."""
    def paint(ctx):
        if ctx.face == "down":
            return p["horn_dark"]
        if ctx.face == "up":
            return p["horn_white"] if min(ctx.i, ctx.w - 1 - ctx.i) == 0 else p["horn"]
        if ctx.j == 0:
            return p["horn_white"] if ctx.i % 7 < 5 else p["horn_light"]
        return p["horn_light"] if MAZE[(ctx.j - 1) % 7][ctx.i % 7] == "#" else p["horn"]

    return paint


def horn_tip(p):
    """Its end turned up, dark green below, then white."""
    def paint(ctx):
        low = ctx.local[1] - ctx.cube.frm[1]
        if ctx.face == "down" or low < 2:
            return p["horn"]
        return p["horn_light"] if low < 3 else p["horn_white"]

    return paint


def leaves(p, spikes, center, axis="x"):
    """Pointed locks drawn on a vertical plane, like the petals of a lotus: each one (angle from the vertical in
    degrees, towards +axis, length, half width) leaves from `center`, (along the axis, height)."""
    def paint(ctx):
        a = ctx.local[0 if axis == "x" else 2] - center[0]
        h = ctx.local[1] - center[1]
        for angle, length, half in spikes:
            rad = math.radians(angle)
            t = (a * math.sin(rad) + h * math.cos(rad)) / length
            across = a * math.cos(rad) - h * math.sin(rad)
            if 0 <= t <= 1 and abs(across) <= half * (4 * t * (1 - t)) ** 0.6 * (1.15 - 0.45 * t) + 0.3:
                return p["lock_dark"] if t < 0.3 else p["lock"] if t < 0.5 or across > half * 0.45 else p["lock_light"]
        return CLEAR

    return paint


PLUME = ((0, 10, 2.1), (-42, 9, 2.0), (42, 9, 2.0), (-84, 7, 1.7), (84, 7, 1.7))
BEARD = ((-115, 7, 1.7), (115, 7, 1.7), (-148, 8, 1.9), (148, 8, 1.9), (180, 9, 2.0))
FRINGE = ((-58, 5, 1.3), (-20, 6, 1.4), (20, 6, 1.4), (58, 5, 1.3))


def build_ram():
    """About 1.2 blocks wide and 1.35 tall without its horns and its tail."""
    p = RAM
    model, body, ball, jaw_bone = frame("ethereal_gobbalator", 6, (0, 6, 6))
    legs(model, body, p, 6, 5, 5, 4, 10, 10)
    wool = cloud(p, 3, 18, (0, 1, 2, 2, 2, 1))
    eyes = {"W": p["eye"], "P": p["pupil"], "L": p["lid"], "D": p["lid_dark"]}
    model.cube(ball, (-8, 4, -9), (8, 18, 8), drawn(ANGRY, eyes, 7, 11, ram_face(p, wool)), name="ball")
    model.cube(ball, (-9, 6, -6), (9, 16, 7), wool, name="ball_side")
    model.cube(ball, (-7, 18, -7), (7, 19, 7), wool, name="ball_top")
    model.cube(ball, (-5, 19, -4), (4, 21, 5), wool, name="ball_puff")

    # its horns, a C open towards the front like the ones of the war chief: out of the wool and down round the side of
    # the head, then forward, the white tip turned up by the eye
    for s in (1, -1):
        for frm, to, paint, name in (((8, 9, -5), (15, 18, 3), carved(p), "horn_root"),
                                     ((10, 5, -14), (17, 11, -3), carved(p), "horn_bottom"),
                                     ((12, 10, -16), (15, 17, -13), horn_tip(p), "horn_tip")):
            model.cube(ball, (frm[0] * s, frm[1], frm[2]), (to[0] * s, to[1], to[2]), paint, name=name)
    model.cube(ball, (-6, 18, -8), (6, 24, -8), leaves(p, FRINGE, (0, 18)), rotation=(24, 0, 0), origin=(0, 18, -8),
               name="fringe")

    model.cube(jaw_bone, (-6, 2, -8), (6, 4, 4), jaw(p, 3), name="jaw")
    model.cube(jaw_bone, (-5, 4, -8), (6, 7, 3), teeth(p, 3), name="teeth")
    model.cube(jaw_bone, (-8, -5, -8), (8, 5, -8), leaves(p, BEARD, (0, 4)), rotation=(62, 0, 0), origin=(0, 4, -8),
               name="beard")

    tail = model.bone("tail", (0, 14, 7), ball)
    turn, length = (38, 0, 0), 8
    model.cube(tail, (-1, 14, 6), (1, 14 + length, 8), lambda ctx: p["stem_dark" if ctx.j % 4 == 3 else "stem"],
               rotation=turn, origin=(0, 14, 7), name="stem")
    x, y, z = np.round(np.array([0, 14, 7]) + kit.euler_matrix(*turn) @ [0, length - 0.5, 0], 2)
    plume = model.bone("plume", (x, y, z), tail)
    for turned in (45, -45):
        model.cube(plume, (x - 7, y - 2, z), (x + 7, y + 10, z), leaves(p, PLUME, (x, y)), rotation=(0, turned, 0),
                   origin=(x, y, z), name="plume")
    return model


BUILDS = {"little_gobball": build_little, "young_white_gobbly": lambda: build_gobbly("young_white_gobbly", WHITE),
          "young_black_gobbly": lambda: build_gobbly("young_black_gobbly", BLACK), "ethereal_gobbalator": build_ram}


def build(name):
    return BUILDS[name]()


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back, a tail stands up), -x raises it (a leg
# swings forward, a tail hangs back), +z raises its right side; positions: -z forward, -x to its right. `u`: the size
# of the gobball against the little one

def pose(bone, rotation=(0, 0, 0), position=(0, 0, 0), scale=(1, 1, 1)):
    return {bone: {"rotation": list(rotation), "position": list(position), "scale": list(scale)}}


# its front legs, behind its lower jaw when it opens wide, down to the ground
HIDDEN = {name: {"scale": [0, 0, 0]} for name in ("leg_front_left", "leg_front_right")}


def feet(front, back=None, **channels):
    """Its front legs and its back legs, by their rotations around x."""
    back = front if back is None else back
    return {name: {"rotation": [front if "front" in name else back, 0, 0], **channels} for name, _, _ in LEGS}


def mouth_shut(animation, start=99.0, end=99.0, **keys):
    """Its jaw turns with the ball, its mouth shut, but from `start` to `end`, where it has its own keys."""
    ball, own = animation["bones"]["ball"], {}
    for channel in ("rotation", "position", "scale"):
        followed = [k for k in ball.get(channel, []) if not start < k[0] < end]
        own[channel] = sorted(followed + keys.get(channel, []), key=lambda k: k[0])
    animation["bones"]["jaw"] = {channel: frames for channel, frames in own.items() if frames}
    return animation


def idle_little(model, length=5.2):
    """It breathes, looks aside (AnimAttaque4), then yawns: its whole ball tips back (AnimAttaque6)."""
    L, yawn = length, 3.0
    return mouth_shut({"length": L, "loop": "loop", "bones": {
        "ball": {
            "rotation": [(0, [0, 0, 0], None), (0.9, [0, 0, 0], S), (1.15, [6, 0, 0], S), (1.4, [0, 32, 0], S),
                         (2.1, [0, 32, 0], None), (2.4, [0, 0, 0], S), (yawn - 0.15, [0, 0, 0], None),
                         (yawn, [5, 0, 0], S), (yawn + 0.3, [-44, 0, 3], S), (yawn + 0.8, [-48, 0, -3], S),
                         (yawn + 0.95, [-44, 0, 0], S), (yawn + 1.1, [4, 0, 0], I), (yawn + 1.3, [0, 0, 0], S),
                         (L, [0, 0, 0], None)],
            "position": [(0, [0, 0, 0], None), (yawn, [0, 0, 0], None), (yawn + 0.3, [0, 0.8, 0], S),
                         (yawn + 0.95, [0, 0.8, 0], None), (yawn + 1.1, [0, 0, 0], I), (L, [0, 0, 0], None)],
            "scale": [(0, [1, 1, 1], None), (0.5, [1.01, 0.97, 1.01], S), (1.0, [1, 1, 1], S),
                      (1.8, [1.01, 0.97, 1.01], S), (2.6, [1, 1, 1], S), (yawn + 1.1, [1.05, 0.9, 1.05], S),
                      (yawn + 1.3, [1, 1, 1], S), (4.8, [1.01, 0.97, 1.01], S), (L, [1, 1, 1], S)]},
        "tail": {"rotation": [(0, [0, 0, 0], None), (0.3, [0, 0, 14], S), (0.6, [0, 0, -14], S), (0.9, [0, 0, 0], S),
                              (yawn, [0, 0, 0], None), (yawn + 0.3, [30, 0, 0], S), (yawn + 0.95, [30, 0, 0], None),
                              (yawn + 1.2, [-10, 0, 0], S), (yawn + 1.4, [0, 0, 0], S), (L, [0, 0, 0], None)]},
    }}, yawn - 0.1, yawn + 1.05, rotation=[(yawn, [0, 0, 0], None), (yawn + 0.3, [12, 0, 0], S),
                                           (yawn + 0.95, [14, 0, 0], S)])


def idle_white(model, length=4.8):
    """It looks up in front of it, then turns to look aside (AnimAttaque5)."""
    L = length
    return mouth_shut({"length": L, "loop": "loop", "bones": {
        "ball": {
            "rotation": [(0, [0, 0, 0], None), (1.0, [0, 0, 0], None), (1.2, [8, 0, 0], S), (1.4, [-14, -14, 0], S),
                         (2.2, [-14, -14, 0], None), (2.45, [4, 0, 0], S), (2.65, [0, 34, 0], S),
                         (3.4, [0, 34, 0], None), (3.65, [5, 12, 0], S), (3.9, [0, 0, 0], S), (L, [0, 0, 0], None)],
            "scale": [(0, [1, 1, 1], None), (0.5, [1.02, 0.96, 1.02], S), (1.0, [1, 1, 1], S),
                      (1.2, [1.04, 0.93, 1.04], S), (1.4, [0.97, 1.05, 0.97], S), (2.2, [1, 1, 1], S),
                      (2.45, [1.04, 0.93, 1.04], S), (2.65, [1, 1, 1], S), (3.65, [1.04, 0.94, 1.04], S),
                      (3.9, [1, 1, 1], S), (4.35, [1.02, 0.96, 1.02], S), (L, [1, 1, 1], S)]},
        "tail": {"rotation": [(0, [0, 0, 0], None), (0.2, [0, 0, 18], S), (0.4, [0, 0, -18], S), (0.6, [0, 0, 18], S),
                              (0.8, [0, 0, 0], S), (2.8, [0, 0, 0], None), (3.0, [0, 0, 18], S), (3.2, [0, 0, -18], S),
                              (3.4, [0, 0, 0], S), (L, [0, 0, 0], None)]},
    }})


def idle_black(model, length=4.8):
    """It looks around, then scrapes the ground with a back leg, which kicks the grass far behind it, its head turned
    the other way (AnimAttaque6)."""
    L, a, b = length, 1.6, 3.1
    turns, moves = [], []
    for k in range(4):
        t = a + 0.2 + 0.32 * k
        for later, turn, move in ((0, -56, [-0.7, 0.8, -1.8]), (0.12, 66, [-1, 0.8, 2]), (0.22, 15, [-0.5, 0.3, 0.5])):
            turns.append((round(t + later, 3), [turn, 0, 0], S))
            moves.append((round(t + later, 3), move, S))
    aside = [(round(a + 0.2 + 0.16 * k, 3), [-11 if k % 2 else -7, -16, -6 if k % 2 else -3], S) for k in range(8)]
    return mouth_shut({"length": L, "loop": "loop", "bones": {
        "ball": {
            "rotation": [(0, [0, 0, 0], None), (0.5, [0, 18, 0], S), (1.1, [0, 18, 0], None), (a, [0, 0, 0], S)] + aside
            + [(b + 0.1, [0, 0, 0], S), (b + 0.4, [0, 0, 0], None), (b + 0.6, [-8, -12, 0], S),
               (b + 1.1, [-8, -12, 0], None), (b + 1.4, [0, 0, 0], S), (L, [0, 0, 0], None)],
            "position": [(0, [0, 0, 0], None), (a, [0, 0, 0], None), (a + 0.2, [0, 1, 0], S),
                         (b - 0.1, [0, 1, 0], None), (b + 0.1, [0, 0, 0], S), (L, [0, 0, 0], None)],
            "scale": [(0, [1, 1, 1], None), (0.8, [1.02, 0.96, 1.02], S), (a, [1, 1, 1], S),
                      (b + 0.1, [1.05, 0.92, 1.05], S), (b + 0.3, [1, 1, 1], S), (4.3, [1.02, 0.96, 1.02], S),
                      (L, [1, 1, 1], S)]},
        "leg_back_right": {
            "rotation": [(0, [0, 0, 0], None), (a, [0, 0, 0], None)] + turns + [(b + 0.1, [0, 0, 0], S),
                                                                                (L, [0, 0, 0], None)],
            "position": [(0, [0, 0, 0], None), (a, [0, 0, 0], None)] + moves + [(b + 0.1, [0, 0, 0], S),
                                                                                (L, [0, 0, 0], None)]},
        "tail": {"rotation": [(0, [0, 0, 0], None), (0.2, [0, 0, 18], S), (0.4, [0, 0, -18], S), (0.6, [0, 0, 0], S),
                              (a, [0, 0, 0], None), (a + 0.2, [-10, 0, -15], S), (b - 0.2, [-10, 0, -15], None),
                              (b, [10, 0, 0], S), (b + 0.2, [0, 0, 0], S), (L, [0, 0, 0], None)]},
    }})


def idle_ram(model, length=5.0):
    """It breathes heavily, its tail whipping the air now and then, then shakes its head and snorts."""
    L = length
    return mouth_shut({"length": L, "loop": "loop", "bones": {
        "ball": {
            "rotation": [(0, [0, 0, 0], None), (1.2, [2, 0, 0], S), (2.4, [0, 0, 0], S), (2.9, [9, 0, 0], S),
                         (3.1, [7, 16, 6], S), (3.28, [7, -16, -6], S), (3.46, [7, 12, 5], S), (3.62, [5, -8, -3], S),
                         (3.9, [-5, 0, 0], S), (4.2, [0, 0, 0], S), (L, [0, 0, 0], None)],
            "scale": [(0, [1, 1, 1], None), (0.6, [1.015, 0.97, 1.015], S), (1.2, [1, 1, 1], S),
                      (1.8, [1.015, 0.97, 1.015], S), (2.4, [1, 1, 1], S), (2.9, [1.03, 0.94, 1.03], S),
                      (3.9, [0.98, 1.03, 0.98], S), (4.3, [1.02, 0.96, 1.02], S), (L, [1, 1, 1], S)]},
        "tail": {"rotation": [(0, [0, 0, 0], None), (0.5, [6, 0, 10], S), (1.0, [0, 0, 0], S), (1.2, [12, 0, 24], S),
                              (1.4, [12, 0, -24], S), (1.6, [12, 0, 22], S), (1.8, [8, 0, -12], S), (2.1, [0, 0, 0], S),
                              (2.9, [-12, 0, 0], S), (3.9, [14, 0, 0], S), (4.3, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "plume": {"rotation": [(0, [0, 0, 0], None), (1.1, [0, 0, 0], None), (1.3, [0, 0, 22], S),
                               (1.5, [0, 0, -22], S), (1.7, [0, 0, 18], S), (2.0, [0, 0, 0], S), (L, [0, 0, 0], None)]},
    }}, 3.7, 4.0, rotation=[(3.9, [4, 0, 0], S)])


def walk(model, length, swing, bounce, wag):
    """AnimMarche: a trot, the legs across from each other together, taking big steps, the ball swaying over them."""
    h, q = length / 2, length / 4
    ahead = [(0, [-swing, 0, 0], None), (h, [swing, 0, 0], S), (length, [-swing, 0, 0], S)]
    behind = [(0, [swing, 0, 0], None), (h, [-swing, 0, 0], S), (length, [swing, 0, 0], S)]
    return {"length": length, "loop": "loop", "sounds": [(0.0, "walk"), (h, "walk")], "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, bounce, 0], O), (length, [0, 0, 0], I)]},
        "ball": {"rotation": [(0, [3, 2, 3], None), (q, [-2, 0, 0], S), (h, [3, -2, -3], S), (3 * q, [-2, 0, 0], S),
                              (length, [3, 2, 3], S)]},
        "tail": {"rotation": [(0, [4, 0, wag], None), (q, [-8, 0, 0], S), (h, [4, 0, -wag], S), (3 * q, [-8, 0, 0], S),
                              (length, [4, 0, wag], S)]},
        "leg_front_left": {"rotation": ahead}, "leg_back_right": {"rotation": ahead},
        "leg_front_right": {"rotation": behind}, "leg_back_left": {"rotation": behind}}}


def run(model, length, height, u):
    """AnimCourse: a gallop of great leaps: lands on its front legs, its tail up, gathers itself, springs up off its
    back legs, flies with its four legs stretched out, and comes down head first."""
    frames = [  # the share of the cycle, the height, the tilt of the ball, its scale, front legs, back legs, tail
        (0, 0, 13, (1.04, 0.93, 1.02), 12, 48, 35), (0.1, 0, 6, (1.07, 0.87, 1.03), 35, 5, 10),
        (0.2, 0, -8, (1.04, 0.93, 1.02), 10, -18, -20), (0.32, 0.6, -15, (0.97, 1.02, 1.06), -40, 35, -35),
        (0.48, 1, -9, (0.98, 0.98, 1.08), -68, 62, -30), (0.64, 0.9, -1, (0.98, 0.98, 1.08), -62, 66, -10),
        (0.8, 0.5, 11, (0.98, 1.03, 1.02), -28, 62, 15), (0.92, 0.12, 16, (1, 1, 1), -6, 56, 30)]
    frames.append((1, *frames[0][1:]))

    def keys(value):
        return [(round(f[0] * length, 4), value(f), S if k else None) for k, f in enumerate(frames)]

    front, back = ({"rotation": keys(lambda f, i=i: [f[i], 0, 0])} for i in (4, 5))
    return {"length": length, "loop": "loop", "sounds": [(0.0, "run")], "bones": {
        "body": {"position": keys(lambda f: [0, f[1] * height, 0])},
        "ball": {"rotation": keys(lambda f: [f[2], 0, 0]), "scale": keys(lambda f: list(f[3])),
                 "position": keys(lambda f: [0, 2 * u if f[1] > 0.4 else 0, 0])},
        "jaw": {"rotation": keys(lambda f: [f[2] * 0.6, 0, 0]),
                "position": keys(lambda f: [0, 2 * u if f[1] > 0.4 else 0, 0])},
        "tail": {"rotation": keys(lambda f: [f[6], 0, 0])},
        "leg_front_left": front, "leg_front_right": front, "leg_back_left": back, "leg_back_right": back}}


def bite(model, release, length, chews, u, gape=24):
    """AnimAttaque0: swells up, throws its whole ball back over a huge jaw full of teeth, and snaps it shut stretched
    forward at `release`; then munches twice, rolled on one side then on the other. chews: (when it gapes, when it
    bites, its roll) of each of them."""
    ram = model.name == "ethereal_gobbalator"
    drop = min(c.frm[1] for c in model.cubes() if c.name == "jaw") - 0.6  # down to the ground
    up = {**pose("ball", (6, 0, 0), (0, 0.6 * u, 0.4 * u), (0.97, 1.08, 0.97)), **pose("tail", (28, 0, 0))}

    def opened(amount, roll=0.0):
        lean = roll * 0.8
        return {**pose("ball", (-gape * amount, lean * 0.6, lean), (0, 2.2 * u * amount, -0.5 * u), (1, 0.93, 1.1)),
                **pose("jaw", (3 * amount, -lean * 0.8, -lean * 0.3), (-lean * 0.06 * u, -drop * amount, -1.6 * u)),
                **pose("tail", (-62 if ram else -18, 0, -roll)), **feet(6, 14), **HIDDEN}

    def shut(amount, roll=0.0):
        return {**pose("ball", (7, roll * 0.3, roll * 0.5), (0, 0.4 * u, -2.6 * u * amount),
                       (1.04, 1 - 0.16 * amount, 1 + 0.16 * amount)),
                **pose("jaw", (0, 0, 0), (0, 0.4 * u, -2.6 * u * amount), (1.04, 0.9, 1.1)),
                **pose("tail", (-6, 0, 0)), **feet(8, 16)}

    r = release
    frames = [(0, {}, None), (r * 0.3, up, S), (r * 0.48, up, S), (r * 0.66, opened(1), O), (r * 0.88, opened(0.85), S),
              (r, shut(1), I), (r + 0.05, shut(0.8), S), (r + 0.11, {}, S)]
    for start, snap, roll in chews:
        frames += [(start - 0.09, up, S), (start, opened(0.8, roll), O), (snap - 0.02, opened(0.5, roll), S),
                   (snap + 0.02, shut(0.8, roll), I), (snap + 0.1, shut(0.25, roll * 0.5), S)]
    frames += [(chews[-1][1] + 0.16, up, S), (length, {}, S)]
    return pr.cast(model, length, [(round(t, 3), p, e) for t, p, e in frames])


def spit(model, release, length):
    """AnimAttaque1 of the lambs: stands up on its long legs, its head down between them and its tail up, then throws
    its head up and forward, its legs left behind, its mouth open: it spits at `release`. It lands squashed."""
    up = {**pose("ball", (20, 0, 0), (0, 3.2, 1), (0.95, 1.08, 0.95)), **pose("jaw", (12, 0, 0), (0, 2.6, 0.8)),
          **pose("tail", (36, 0, 0))}
    top = {**up, **pose("ball", (23, 0, 0), (0, 3.5, 1.4), (0.94, 1.1, 0.94))}
    level = {**up, **pose("ball", (6, 0, 0), (0, 3.3, 1), (0.97, 1.05, 1)), **pose("tail", (10, 0, 0)),
             **pose("jaw", (4, 0, 0), (0, 3, 0.6))}
    out = {**pose("body", position=(0, 0, -3)), **pose("ball", (-24, 0, 0), (0, 2.6, -1), (1, 0.97, 1.1)),
           **pose("jaw", (6, 0, 0), (0, 2.0, -2.2), (1, 1, 1.1)), **pose("tail", (-34, 0, 0)), **feet(30, 34)}
    held = {**out, **pose("ball", (-20, 0, 0), (0, 2.4, -0.8), (1, 0.98, 1.07))}
    down = {**pose("body", position=(0, 0, -1)), **pose("ball", (8, 0, 0), (0, -0.3, -0.5), (1.07, 0.87, 1.05)),
            **pose("tail", (20, 0, 0))}
    r = release
    return pr.cast(model, length, [(0, {}, None), (r * 0.4, up, S), (r * 0.7, top, S), (r * 0.88, level, S),
                                   (r, out, I), (r + 0.12, held, S), (r + 0.22, down, I),
                                   (r + 0.3, pose("ball", (-2, 0, 0), scale=(0.98, 1.04, 0.98)), S), (length, {}, S)])


def fury(model, release, length, end):
    """AnimAttaque1 of the ram, Fureur: gathers itself, its head lower and lower, its tail whipping; gallops from
    `release`, its horns forward, until `end`, when it throws its head and its horns up to the sky, up on its legs;
    comes back down."""
    frames = [(0, {}, None)]
    for k in range(1, 7):
        t, share = release * 0.97 * k / 6, k / 6
        shiver = 1.2 * share * (1 if k % 2 else -1)
        frames.append((t, {**pose("body", position=(0, 0, 2 * share)),
                           **pose("ball", (20 * share, shiver, shiver), (0, 1.8 * share, 1 * share),
                                  (1 + 0.04 * share, 1 - 0.08 * share, 1)),
                           **pose("jaw", (5 * share, 0, 0), (0, 1.6 * share, 0.6 * share)),
                           **pose("tail", (14, 0, 20 if k % 2 else -20)), **pose("plume", (0, 0, 14 if k % 2 else -14)),
                           **feet(-10 * share, 16 * share)}, S))
    steps = 4
    for k in range(steps + 1):
        t = release + 0.03 + (end - 0.07 - release) * k / steps
        stride = 1 if k % 2 == 0 else -1
        frames.append((t, {**pose("body", position=(0, 2.4 if k % 2 else 1, -1)),
                           **pose("ball", (23 + 2 * stride, 0, 0), (0, 2.2, -1.5), (0.98, 0.94, 1.1)),
                           **pose("jaw", (10, 0, 0), (0, 1.5, -2)),
                           **pose("tail", (-42 + 8 * stride, 0, 0)), **pose("plume", (-14 * stride, 0, 0)),
                           **feet(-46 * stride, 46 * stride)}, S))
    thrown = {**pose("body", position=(0, 0, -2)), **pose("ball", (-38, 0, 0), (0, 6, 1.5), (1, 1.04, 1.02)),
              **pose("jaw", (-20, 0, 0), (0, 4.4, -0.5)), **pose("tail", (-52, 0, 0)),
              **feet(16, 24)}
    held = {**thrown, **pose("ball", (-34, 0, 0), (0, 5.5, 1.2), (1, 1.02, 1))}
    down = {**pose("ball", (5, 0, 0), (0, 0, -0.5), (1.05, 0.9, 1.05)), **pose("tail", (16, 0, 0))}
    frames += [(end, thrown, I), (end + 0.16, held, S), (end + 0.28, down, I), (length, {}, S)]
    animation = pr.cast(model, length, [(round(t, 3), p, e) for t, p, e in frames])
    return fp.only(model, animation)


IDLES = {"little_gobball": idle_little, "young_white_gobbly": idle_white, "young_black_gobbly": idle_black,
         "ethereal_gobbalator": idle_ram}


def animations(model):
    """The steps last as long as the ones of Dofus."""
    name = model.name
    idle = fp.only(model, IDLES[name](model))
    attack = RELEASES[name]["attack"]
    if name == "little_gobball":
        anims = (idle, walk(model, 0.4, 40, 0.8, 14), run(model, 0.4, 5.0, 1.0),
                 bite(model, *attack, ((0.62, 0.7, -14), (0.95, 1.05, 14)), 1.0))
    elif name == "ethereal_gobbalator":
        anims = (idle, walk(model, 0.64, 30, 0.8, 10), run(model, 0.4, 4.5, 1.2),
                 bite(model, *attack, ((0.64, 0.73, -12), (1.04, 1.13, 12)), 1.35, 20),
                 fury(model, *RELEASES[name]["cast"], CHARGE_END))
    else:
        anims = (idle, walk(model, 0.24, 38, 0.6, 14), run(model, 0.28, 4.0, 0.7),
                 bite(model, *attack, ((0.62, 0.7, -14), (0.95, 1.05, 14)), 0.7),
                 spit(model, *RELEASES[name]["cast"]))
    return {f"animation.model.{key}": fp.only(model, animation)
            for key, animation in zip(("idle", "walk", "run", "attack", "cast"), anims)}


# --- the comparison with the sprites --------------------------------------------------------------------------------

UNITS = 200 / 16  # pixels of the sprites per texel: they draw a block 200 pixels high
FRONT, BACK = 135, 315  # the azimuths of the sprites _1 and _5
ELEVATION = 28


def sprite(name, animation, number):
    files = sorted((SPRITES / name / "sprites/poses" / animation).glob("*.png"))
    return Image.open(files[min(number, len(files) - 1)]).convert("RGBA")


def opaque_box(image):
    return image.getchannel("A").point(lambda v: 255 if v > 100 else 0).getbbox()


def view(model, pose, azimuth, scale, size, ground):
    """The model in a pose, its origin at `ground` in an image of the given size."""
    image = kit.render(model, azimuth, ELEVATION, scale, pose, background=(0, 0, 0, 0))
    matrices = kit.bone_matrices(model, pose)
    points = []
    for cube in model.cubes():
        m, o = matrices[cube.bone.name]
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        frm, to = np.array(cube.frm) - cube.inflate, np.array(cube.to) + cube.inflate
        for corner in np.array(np.meshgrid(*zip(frm, to))).T.reshape(-1, 3):
            points.append(m @ (rot @ (corner - origin) + origin) + o)
    points = np.array(points)
    lo, hi = points.min(0), points.max(0)
    points = np.vstack([points, [[x, 0, z] for x in (lo[0], hi[0]) for z in (lo[2], hi[2])]])
    az, el = math.radians(azimuth), math.radians(ELEVATION)
    cam = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    right = np.cross(-cam, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, -cam)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.alpha_composite(image, (max(0, round(ground[0] + (points @ right).min() * scale - 2 * scale)),
                                max(0, round(ground[1] - (points @ up).max() * scale - 2 * scale))))
    return out


def comparison(model, anims, name, rows, path, scale=8.0, extent=(30, 34), factor=1.0):
    """The sheet which judges a model: the sprite and the model at rest, from the front and from the back, then for
    each animation a row of frames of the sprite and under it the model at the same moments. rows: (animation of the
    sprite, animation of the model, [(frame, time)...]); extent: the size of a cell, in texels of the model; factor:
    the scale of the sprites against the model."""
    poses = kit.animation_json(anims)["animations"]
    k = scale / UNITS * factor
    big = 1.5
    width, height = int(extent[0] * scale), int(extent[1] * scale)
    font = ImageDraw.ImageDraw(Image.new("RGBA", (1, 1))).getfont()

    def drawn(animation, number, size, ground, k):
        """A frame of the sprite, the middle of the feet of its first frame at `ground`."""
        first, image = opaque_box(sprite(name, animation, 0)), sprite(name, animation, number)
        out = Image.new("RGBA", size, (0, 0, 0, 0))
        image = image.resize((round(image.width * k), round(image.height * k)), Image.LANCZOS)
        x, y = round(ground[0] - (first[0] + first[2]) / 2 * k), round(ground[1] + 2.2 * scale - first[3] * k)
        out.alpha_composite(image.crop((max(0, -x), max(0, -y), image.width, image.height)), (max(0, x), max(0, y)))
        return out

    columns = max([4] + [len(frames) for _, _, frames in rows])
    sheet = Image.new("RGBA", (max(columns * width, int(4 * width * big)), int(height * big) + len(rows) * 2 * height),
                      BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    size = (int(width * big), int(height * big))
    ground = (size[0] // 2, int(size[1] * 0.82))
    for column, image in enumerate((drawn("AnimStatique_1", 0, size, ground, k * big),
                                    view(model, rest, FRONT, scale * big, size, ground),
                                    drawn("AnimStatique_5", 0, size, ground, k * big),
                                    view(model, rest, BACK, scale * big, size, ground))):
        sheet.alpha_composite(image, (column * size[0], 0))
    ground = (int(width * 0.45), int(height * 0.8))
    for r, (animation, ours, frames) in enumerate(rows):
        top = size[1] + 2 * r * height
        azimuth = BACK if animation.endswith("_5") else FRONT
        for column, (number, time) in enumerate(frames):
            sheet.alpha_composite(drawn(animation, number, (width, height), ground, k), (column * width, top))
            pose = kit.pose_from_animation(poses[f"animation.model.{ours}"], time)
            sheet.alpha_composite(view(model, pose, azimuth, scale, (width, height), ground),
                                  (column * width, top + height))
            draw.text((column * width + 4, top + 2), f"{animation} {number}", fill=(255, 230, 120), font=font)
            draw.text((column * width + 4, top + height + 2), f"{ours} {time:.2f}", fill=(190, 220, 255), font=font)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(path)


# the rows of the comparison: (animation of the sprite, ours, [(frame, time)...])
CHEWS = [(3, 0.16), (6, 0.28), (9, 0.4), (15, 0.64), (17, 0.72), (23, 0.96), (25, 1.07)]
STEPS = [(k, 0.04 * k) for k in (0, 2, 4, 5, 7, 8)]
SMALL_STEPS = [(k, 0.04 * k) for k in (0, 1, 2, 3, 4, 5)]
SPITS = [(2, 0.12), (5, 0.28), (7, 0.35), (9, 0.43), (10, 0.5), (12, 0.62)]
ROWS = {
    "little_gobball": [("AnimAttaque0_1", "attack", CHEWS), ("AnimMarche_1", "walk", STEPS),
                       ("AnimCourse_1", "run", STEPS),
                       ("AnimAttaque6_1", "idle", [(10, 3.0), (16, 3.2), (24, 3.6), (32, 3.9), (36, 4.1)])],
    "young_white_gobbly": [("AnimAttaque0_1", "attack", CHEWS), ("AnimAttaque1_1", "cast", SPITS),
                           ("AnimMarche_1", "walk", SMALL_STEPS), ("AnimCourse_1", "run", SMALL_STEPS)],
    "ethereal_gobbalator": [
        ("AnimAttaque0_1", "attack", [(3, 0.14), (6, 0.27), (10, 0.4), (16, 0.65), (18, 0.75), (26, 1.05), (28, 1.15)]),
        ("AnimAttaque1_1", "cast", [(4, 0.34), (10, 0.6), (12, 0.69), (13, 0.8), (14, 1.1), (17, 1.25), (20, 1.4)]),
        ("AnimAttaque1_5", "cast", [(4, 0.34), (10, 0.6), (12, 0.69), (13, 0.9), (14, 1.1), (17, 1.25), (20, 1.4)]),
        ("AnimCourse_1", "run", [(7, 0.0), (8, 0.06), (9, 0.1), (1, 0.16), (3, 0.24), (5, 0.32), (6, 0.37)])]}
ROWS["young_black_gobbly"] = ROWS["young_white_gobbly"] + [
    ("AnimAttaque6_1", "idle", [(0, 0.0), (8, 1.8), (12, 1.92), (16, 2.12), (20, 2.02), (24, 2.24)])]


def lowest(model, pose):
    """The height of the lowest corner of the model in a pose, and its cube; the planes of locks left out."""
    matrices, found = kit.bone_matrices(model, pose), []
    for cube in model.cubes():
        if any(t - f < 1e-6 for f, t in zip(cube.frm, cube.to)):
            continue
        m, o = matrices[cube.bone.name]
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            found.append(((m @ (rot @ (corner - origin) + origin) + o)[1], cube.name))
    return min(found)


def report(model, anims):
    """The lowest point of each animation, and where its mouth is when its spells leave, in texels from the feet."""
    for name, animation in kit.animation_json(anims)["animations"].items():
        (low, cube), time = min((lowest(model, kit.pose_from_animation(animation, t)), round(float(t), 2))
                                for t in np.linspace(0, animation["animation_length"], 60))
        print(f"  {name}: lowest {low:+.2f} ({cube}) at {time}")
    teeth_cube = next(c for c in model.cubes() if c.name == "teeth")
    point = np.array([0, teeth_cube.to[1], teeth_cube.frm[2]])
    for spell, (release, length) in RELEASES.get(model.name, {}).items():
        pose = kit.pose_from_animation(kit.animation_json(anims)["animations"][f"animation.model.{spell}"], release)
        m, o = kit.bone_matrices(model, pose)["jaw"]
        x, y, z = m @ point + o
        print(f"  {spell}: its mouth at the release: {y:.1f} high, {-z:.1f} ahead")


def separate(model, step=0.012):
    """The faces in the same plane flicker. The kit shrinks the smaller cube of each pair, but two cubes it has both
    shrunk are still flush: shrinks one of them further, until no face is left in the plane of another one."""
    kit.separate_touching_faces(model)
    cubes = [c for c in model.cubes() if not any(c.rotation) and all(t - f > 0 for f, t in zip(c.frm, c.to))]

    def sides(c):
        return np.array([np.array(c.frm) - c.inflate, np.array(c.to) + c.inflate])

    def flush(a, b):
        a, b = sides(a), sides(b)
        for axis in range(3):
            others = [k for k in range(3) if k != axis]
            if (np.abs(a[:, axis] - b[:, axis]) < step / 2).any() and \
                    all(min(a[1][k], b[1][k]) - max(a[0][k], b[0][k]) > 1e-6 for k in others):
                return True
        return False

    for _ in range(12):
        pairs = [(a, b) for k, a in enumerate(cubes) for b in cubes[k + 1:] if flush(a, b)]
        if not pairs:
            return 0
        for pair in pairs:
            if flush(*pair):
                min(pair, key=lambda c: np.prod(np.subtract(c.to, c.frm))).inflate -= step
    return len(pairs)


def write(model, anims, rows, args, factor=1.2, extent=(30, 34), scale=8.0, check=report):
    """Paints, reports, previews and exports a mob."""
    name = model.name
    height, width = fp.bounds(model)
    flickering = separate(model)
    model.texture = kit.pack_box_uv_and_paint(model, 128 if len(model.cubes()) > 18 else 64)
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {flickering} flush faces, "
          f"{height:.2f} high, {width:.2f} wide")
    check(model, anims)
    folder = Path(args.preview) / name
    folder.mkdir(parents=True, exist_ok=True)
    comparison(model, anims, name, rows, folder / "comparaison.png", scale, extent, factor)
    front(model, anims).save(folder / "front.png")
    model.texture.resize((model.texture.width * 6, model.texture.height * 6), 0).save(folder / "texture.png")
    if not args.no_export:
        box = (round(max(1.5, width + 1), 2), round(height + 1, 2), (0, round(height / 2, 2), 0))
        fam.export(model, anims, name, args.models, box, (box[0], box[1], box[2][1]))
        incarnam_halo.write(name)


def front(model, anims):
    """The model at rest, 12 pixels of background around it."""
    rest = kit.pose_from_animation(kit.animation_json(anims)["animations"]["animation.model.idle"], 0)
    box = kit.render(model, 150, 25, 8, rest, background=(0, 0, 0, 0)).getchannel("A").getbbox()
    return kit.render(model, 150, 25, 8, rest, background=BACKGROUND).crop(
        tuple(side + (-12 if k < 2 else 12) for k, side in enumerate(box)))


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview", default="E:/Desktop/dofuscraft/build/incarnam")
    parser.add_argument("--only")
    parser.add_argument("--no-export", action="store_true")
    return parser.parse_args()


def main():
    args = arguments()
    for name in BUILDS:
        if args.only in (None, name):
            model = build(name)
            ram = name == "ethereal_gobbalator"
            write(model, animations(model), ROWS[name], args, extent=(64, 56) if ram else (34, 38),
                  scale=5.0 if ram else 8.0 if name == "little_gobball" else 9.0)


if __name__ == "__main__":
    main()
