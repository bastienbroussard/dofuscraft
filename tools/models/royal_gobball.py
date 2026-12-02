"""
The royal gobball of the mod, made after the Dofus 3 sprites in a simple Minecraft style: few cubes, box UV, one
texel per unit, flat planes with cut out textures for the locks of wool, the beard and the leaves.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/royal_gobball.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/royal_gobball.png
- src/client/resources/assets/dofuscraft/geckolib/animations/royal_gobball.animation.json (idle, charge_windup, ram, bump, roar)
- <models folder>/royal_gobball_v3.bbmodel and .png, to edit it in Blockbench
- previews in --preview <folder>

Run with: python tools/models/royal_gobball.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
Needs numpy and Pillow. Once the model is edited in Blockbench, the .bbmodel is the reference: running this again
would overwrite those edits.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

import gobball_family as fam
import model_kit as kit

REPO = Path(__file__).resolve().parents[2]
ASSETS = REPO / "src/client/resources/assets/dofuscraft"
CLEAR = (0, 0, 0, 0)


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


# palette of the Dofus 3 sprites
WOOL_LIGHT = rgb("#fff8df")
WOOL = rgb("#f4e7c0")
WOOL_SHADOW = rgb("#e3d09b")
WOOL_DARK = rgb("#cfb67c")
FACE = rgb("#f1e1c0")
FACE_SHADOW = rgb("#e1cca2")
STONE_LIGHT = rgb("#97abb9")
STONE = rgb("#6f7d89")
STONE_DARK = rgb("#4c5760")
STONE_GROOVE = rgb("#39424a")
BAND_YELLOW = rgb("#fbd20f")
BAND_ORANGE = rgb("#c65f18")
BAND_RED = rgb("#8f3a16")
CROWN = rgb("#c65d18")
CROWN_LIGHT = rgb("#e27b2b")
CROWN_DARK = rgb("#7e2a13")
CROWN_RED = rgb("#c8281e")
CROWN_RIM = rgb("#f7c708")
GOLD = rgb("#fcd52a")
GOLD_LIGHT = rgb("#fff3a6")
GOLD_DARK = rgb("#c9900a")
VELVET = rgb("#3e6a12")
LEAF_LIGHT = rgb("#a6bd16")
LEAF = rgb("#7d9a12")
LEAF_DARK = rgb("#55700b")
STEM = rgb("#7f6137")
STEM_DARK = rgb("#5e4526")
LEG = rgb("#7a6a4e")
LEG_DARK = rgb("#5a4a30")
HOOF = rgb("#263741")
HOOF_LIGHT = rgb("#3d5669")
EYE_WHITE = rgb("#f6f5f2")
PUPIL = rgb("#1d1a16")
LID = rgb("#8a7656")
LID_LIGHT = rgb("#a48c66")
LID_LINE = rgb("#3d3122")
TOOTH = rgb("#fffdf0")
TOOTH_SHADOW = rgb("#d8d2bc")
MOUTH = rgb("#6e2412")
TONGUE = rgb("#b5452a")


def cell(ctx):
    """Integer coordinates of the texel, in the model."""
    return tuple(int(math.floor(c)) for c in ctx.model)


def noise(x, y, z, seed=0):
    h = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 0xFFFF


# --- materials ----------------------------------------------------------------------------------------------------

def wool(ctx):
    """Wool: light patches on a cream base, a few curls, a darker band at the bottom of the body."""
    x, y, z = cell(ctx)
    patch = noise(x // 3, y // 3, z // 3, 7)
    fine = noise(x, y, z, 1)
    color = WOOL_LIGHT if patch > 0.42 else WOOL
    if fine > 0.92:
        color = WOOL_SHADOW
    if ctx.normal[1] > 0.5:
        color = WOOL_LIGHT if patch > 0.25 or fine > 0.6 else WOOL
    elif ctx.normal[1] < -0.5:
        color = WOOL_SHADOW if fine > 0.3 else WOOL_DARK
    elif ctx.cube.params.get("ground") is not None and y < ctx.cube.params["ground"]:
        color = WOOL_SHADOW if fine > 0.25 else WOOL_DARK
    return color


def head(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "down":
        # roof of the mouth with the upper teeth at the front
        return TOOTH if z == int(math.floor(ctx.cube.frm[2])) and x % 3 != 2 else MOUTH
    if ctx.face != "north":
        return FACE if noise(x, y, z, 3) > 0.25 else FACE_SHADOW
    # angry eyes: a dark lid slanting down towards the nose, the pupil low, glaring
    for x0, step in ((-6, 1), (5, -1)):  # outer column of each eye, towards the nose
        column = (x - x0) * step
        if 0 <= column < 4:
            row = y - EYE_Y
            if 0 <= row < 3:
                pixel = EYE[2 - row][column]
                if pixel != ".":
                    return {"B": LID_LINE, "W": EYE_WHITE, "P": PUPIL}[pixel]
            if row == 3 and column < 2:
                return LID
    return FACE if noise(x, y, z, 4) > 0.15 else FACE_SHADOW


# one eye from its outer side to the nose, top row first: B lid, W white, P pupil, . skin
EYE = ["BB..",
       "WWBB",
       ".WPW"]


def jaw(ctx):
    """Lower jaw jutting out in front of the face: a lip in front of the face, the mouth behind it."""
    x, y, z = cell(ctx)
    c = ctx.cube
    if ctx.face == "up":
        if z == int(math.floor(c.frm[2])):
            return FACE_SHADOW
        return TONGUE if -3 <= x < 3 and z > c.frm[2] + 3 else MOUTH
    if ctx.face == "down" or y == int(math.floor(c.frm[1])):
        return FACE_SHADOW
    return FACE


def teeth(ctx):
    """Four big square teeth, cut out of one cube."""
    u = int(math.floor(ctx.model[0] - ctx.cube.frm[0]))
    if u % 3 == 2:
        return CLEAR
    if ctx.face == "down" or (ctx.face not in ("up", "down") and ctx.j == ctx.h - 1):
        return TOOTH_SHADOW
    return TOOTH


def spiky(tips, top, bottom_full, along="x"):
    """Cut out locks of wool hanging from `top`: full down to bottom_full, then triangles ending at each (position,
    tip height, half width)."""

    def paint(ctx):
        x, y, z = cell(ctx)
        a = x if along == "x" else z
        if y >= bottom_full:
            shape = True
        else:
            shape = False
            for position, tip, half in tips:
                height = bottom_full - tip
                if tip <= y < bottom_full:
                    width = half * (y - tip + 1) / height
                    if abs(a + 0.5 - position) <= width + 0.01:
                        shape = True
                        break
        if not shape:
            return CLEAR
        if y < bottom_full and not (inside(a - 1, y) and inside(a + 1, y) and inside(a, y - 1)):
            return WOOL_DARK  # outline
        t = (top - y) / max(1, top - min(t for _, t, _ in tips))
        return WOOL_SHADOW if t < 0.25 else WOOL if t < 0.6 else WOOL_LIGHT

    def inside(a, y):
        if y >= bottom_full:
            return True
        for position, tip, half in tips:
            if tip <= y < bottom_full and abs(a + 0.5 - position) <= half * (y - tip + 1) / (bottom_full - tip) + 0.01:
                return True
        return False

    return paint


MEANDER = ["1111110", "0000010", "0111010", "0100010", "0101110", "0100000", "0111111"]


def stone(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "up":
        return STONE_LIGHT
    if ctx.face == "down":
        return STONE_DARK
    # a carved meander on the sides of the coil
    if ctx.w >= 6 and ctx.h >= 6:
        if 0 < ctx.i < ctx.w - 1 and 0 < ctx.j < ctx.h - 1 and MEANDER[(ctx.j - 1) % 7][(ctx.i - 1) % 7] == "1":
            return STONE_GROOVE
    if ctx.j == 0:
        return STONE_LIGHT
    return STONE if noise(x, y, z, 5) > 0.2 else STONE_DARK


BANDS = ((0.30, 0.38, BAND_RED), (0.38, 0.46, BAND_ORANGE), (0.46, 0.54, BAND_YELLOW), (0.70, 0.77, BAND_YELLOW))


def horn(ctx):
    c = ctx.cube
    t = c.params["t0"] + (ctx.local[1] - c.frm[1]) / (c.to[1] - c.frm[1]) * (c.params["t1"] - c.params["t0"])
    if ctx.face not in ("up", "down"):
        for lo, hi, color in BANDS:
            if lo <= t < hi:
                return color
    return stone(ctx)


def crown(ctx):
    """Open crown: a band with a red stripe and a gold rim, prongs with gold balls in the corners and in the middle."""
    if ctx.face == "up":
        return CLEAR
    if ctx.face == "down":
        return VELVET
    row = ctx.h - 1 - ctx.j  # 0 at the bottom
    prong = ctx.i in (0, ctx.w // 2 - 1, ctx.w // 2, ctx.w - 1) if ctx.w % 2 == 0 else ctx.i in (0, ctx.w // 2, ctx.w - 1)
    if row == 0:
        return CROWN_DARK
    if row == 1:
        return CROWN_RED
    if row == 2:
        return CROWN_LIGHT if ctx.i % 3 == 0 else CROWN
    if row == 3:
        return CROWN_RIM
    if row == 4:
        return CROWN if prong else CLEAR
    if row == 5:
        return (GOLD_LIGHT if ctx.i in (0, ctx.w // 2 - 1) else GOLD) if prong else CLEAR
    return CLEAR


def leaf_star(inner, outer, count=8, offset=22.5):
    """Flat star of leaves around the middle of a horizontal plane."""

    def paint(ctx):
        c = ctx.cube
        dx, dz = ctx.model[0] - (c.frm[0] + c.to[0]) / 2, ctx.model[2] - (c.frm[2] + c.to[2]) / 2
        r = math.hypot(dx, dz)
        if not inner <= r <= outer:
            return CLEAR
        angle = (math.degrees(math.atan2(dz, dx)) - offset) % (360 / count)
        distance = min(angle, 360 / count - angle)  # degrees from the middle of the closest leaf
        width = 22 * math.sin(math.pi * (r - inner + 0.6) / (outer - inner + 1.2))
        if distance > width:
            return CLEAR
        if distance < 4:
            return LEAF_DARK
        return LEAF_LIGHT if ctx.face == "up" else LEAF

    return paint


def sapling(ctx):
    """Cut out leaves and a tuft of wool at the top of the tail, on crossed vertical planes 10 high."""
    c = ctx.cube
    a = ctx.model[0] - (c.frm[0] + c.to[0]) / 2 if c.params["axis"] == "x" else ctx.model[2] - (c.frm[2] + c.to[2]) / 2
    h = ctx.model[1] - c.frm[1]  # 0 at the bottom of the planes, 10 at the top
    # tuft of wool: a flame of locks at the top
    if h >= 4.5:
        half = 3.2 * math.sin(math.pi * min(1, (h - 4.5) / 5.8)) + 0.6
        if abs(a) <= half and not (h > 8 and abs(a) > 0.8 and abs(abs(a) - 1.6) < 0.6):
            return WOOL_LIGHT if h > 7 else WOOL if h > 5.5 else WOOL_SHADOW
        return CLEAR
    # two leaves on each side of the stem
    for side in (-1, 1):
        u = a * side
        v = h - (2.5 if side > 0 else 1.5)
        if 0.5 < u < 4.5 and abs(v - (u - 0.5) * 0.35) < 1.3 * math.sin(math.pi * (u - 0.5) / 4):
            return LEAF_DARK if abs(v - (u - 0.5) * 0.35) < 0.3 else LEAF_LIGHT if v > (u - 0.5) * 0.35 else LEAF
    return CLEAR


def stem(ctx):
    return STEM_DARK if ctx.j % 3 == 0 else STEM


def leg(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "down" or y == 0:
        return HOOF
    if y == 1:
        return HOOF_LIGHT if ctx.face != "up" else HOOF
    if ctx.face == "up":
        return LEG_DARK
    return LEG_DARK if y >= 6 else LEG if noise(x, y, z, 6) > 0.2 else LEG_DARK


# --- the model ----------------------------------------------------------------------------------------------------

def chain(model, bone, start, segments, material, name):
    """Cubes put end to end, each turned (degrees) around the middle of its base, starting where the previous one
    ends. segments: (width, height, depth, rotation, overlap)."""
    origin = np.array(start, dtype=float)
    total, done = sum(s[1] for s in segments), 0.0
    for width, height, depth, rotation, overlap in segments:
        model.cube(bone, (origin[0] - width / 2, origin[1], origin[2] - depth / 2),
                   (origin[0] + width / 2, origin[1] + height, origin[2] + depth / 2), material, rotation=rotation,
                   origin=tuple(origin), name=name, t0=done / total, t1=(done + height) / total)
        done += height
        origin = origin + kit.euler_matrix(*rotation) @ np.array([0, height - overlap, 0])
    return origin


HEAD_FRONT = -23
EYE_Y = 16


# the renderer draws it 1.25 times bigger (see DofusEntityRendererRegistry), to fill its 2 blocks wide hitbox, and it
# is put 6 pixels back, so that its face doesn't go into the walls it runs into
RENDER_SCALE = 1.25
OFFSET = (0, 0, 6)


def build():
    model = kit.Model("royal_gobball", OFFSET)
    root = model.bone("royal_gobball", (0, 0, 0))
    body = model.bone("body", (0, 12, 4), root)
    head_bone = model.bone("head", (0, 17, -13), body)
    jaw_bone = model.bone("jaw", (0, 12.5, -16.5), head_bone)
    crown_bone = model.bone("crown", (0, 25, -18), head_bone)
    tail = model.bone("tail", (0, 22, 11), body)

    for name, x, z in (("leg_front_left", -7.5, -6.5), ("leg_front_right", 7.5, -6.5),
                       ("leg_back_left", -7.5, 10.5), ("leg_back_right", 7.5, 10.5)):
        bone = model.bone(name, (x, 7, z), body)
        model.cube(bone, (x - 2.5, 0, z - 2.5), (x + 2.5, 7, z + 2.5), leg, name=name)

    # a ball of wool, rounded like the one of every gobball, its chest round in front too, as wide as the head
    fam.fleece(model, body, (-13, 7, -13), (13, 23, 15), wool, ground=9, front=True)

    # a short skull: the locks of the fringe right above the eyes
    model.cube(head_bone, (-7, 12, HEAD_FRONT), (7, 21, -13), head, name="head")
    model.cube(head_bone, (-8, 20, HEAD_FRONT - 1), (8, 25, -15), wool, name="fringe")
    model.cube(head_bone, (-8, 17, HEAD_FRONT - 1.5), (8, 21, HEAD_FRONT - 1.5),
               spiky([(-7, 17.5, 1.2), (-4.5, 19, 1.6), (0, 17.5, 1.6), (4, 19, 1.6), (7, 17.5, 1.2)], 21, 20),
               name="fringe_locks")
    for side in (1, -1):
        x0, x1 = (7, 13) if side == 1 else (-13, -7)
        model.cube(head_bone, (x0, 12, HEAD_FRONT + 1), (x1, 20, HEAD_FRONT + 8), stone, name="horn_coil")
        chain(model, head_bone, (10 * side, 19, HEAD_FRONT + 4.5), [
            (5, 5, 5, (4, 0, -30 * side), 1),
            (4, 5, 4, (10, 0, -8 * side), 1),
            (3, 4, 3, (16, 0, 14 * side), 1),
            (2, 3, 2, (22, 0, 34 * side), 0),
        ], horn, name="horn")

    # the lower jaw juts out a little in front of the face; its teeth stay inside the head until the mouth opens
    model.cube(jaw_bone, (-6, 9, HEAD_FRONT - 1), (6, 13, HEAD_FRONT + 7), jaw, name="jaw")
    model.cube(jaw_bone, (-5.5, 13, HEAD_FRONT + 0.25), (5.5, 15, HEAD_FRONT + 1.25), teeth, name="teeth")
    model.cube(jaw_bone, (-7, 3, HEAD_FRONT - 0.5), (7, 10, HEAD_FRONT - 0.5),
               spiky([(-5.5, 5, 1.6), (-2.5, 3, 1.8), (0.5, 4, 1.8), (3.5, 3, 1.8), (6, 5, 1.4)], 10, 8),
               name="beard")

    model.cube(crown_bone, (-4, 25, HEAD_FRONT + 1), (4, 31, HEAD_FRONT + 9), crown, name="crown")
    model.cube(crown_bone, (-7, 25.25, HEAD_FRONT - 2), (7, 25.25, HEAD_FRONT + 12), leaf_star(3.2, 7),
               name="crown_leaves")

    model.cube(tail, (-0.5, 22, 10.5), (0.5, 29, 11.5), stem, rotation=(25, 0, 0), origin=(0, 22, 11), name="tail_stem")
    top = np.array([0, 22, 11]) + kit.euler_matrix(25, 0, 0) @ np.array([0, 7, 0])
    model.cube(tail, (top[0] - 4.5, top[1] - 3, top[2]), (top[0] + 4.5, top[1] + 7, top[2]), sapling, name="tail_plant",
               axis="x")
    model.cube(tail, (top[0], top[1] - 3, top[2] - 4.5), (top[0], top[1] + 7, top[2] + 4.5), sapling, name="tail_plant",
               axis="z")
    # faces of two cubes in the same plane flicker in game: shrink one of them a tiny bit
    for smaller, other in kit.separate_touching_faces(model):
        print(f"  {smaller.name} shrunk a little, it touched {other.name}")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back), -x raises it (a leg swings forward)

S, O, I = "easeInOutSine", "easeOutSine", "easeInSine"


def legs(front, back):
    return {"leg_front_left": {"rotation": front}, "leg_front_right": {"rotation": front},
            "leg_back_left": {"rotation": back}, "leg_back_right": {"rotation": back}}


def shiver(base, times, amount, axis=2):
    keys = []
    for k, t in enumerate(times):
        v = list(base)
        v[axis] += amount if k % 2 == 0 else -amount
        keys.append((t, v, S))
    return keys


def animations():
    lowered = 35  # head lowered to charge, horns forward
    idle = {
        "length": 3.0, "loop": "loop",
        "bones": {
            "body": {"position": [(0, [0, 0, 0], None), (1.5, [0, -0.4, 0], S), (3.0, [0, 0, 0], S)]},
            "head": {"rotation": [(0, [0, 0, 0], None), (1.0, [2, 4, 0], S), (2.2, [2, -4, 0], S), (3.0, [0, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, 0], None), (0.75, [0, 0, 6], S), (2.25, [0, 0, -6], S), (3.0, [0, 0, 0], S)]},
        },
    }
    windup = {
        "length": 1.25, "loop": "hold",
        "bones": {
            "head": {"rotation": [(0, [0, 0, 0], None), (0.4, [lowered + 5, 0, 0], O), (0.55, [lowered, 0, 0], S)]
                     + shiver([lowered, 0, 0], (0.7, 0.8, 0.9, 1.0, 1.1), 2) + [(1.25, [lowered, 0, 0], S)]},
            "body": {"rotation": [(0, [0, 0, 0], None), (0.45, [4, 0, 0], O)]
                     + shiver([4, 0, 0], (0.7, 0.8, 0.9, 1.0, 1.1), 1) + [(1.25, [4, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (0.45, [0, -1, 1], O), (1.25, [0, -1, 1], None)]},
            "tail": {"rotation": [(0, [0, 0, 0], None)] + shiver([0, 0, 0], (0.5, 0.65, 0.8, 0.95, 1.1), 12) + [(1.25, [0, 0, 0], S)]},
            **legs([(0, [0, 0, 0], None), (0.45, [-14, 0, 0], O)], [(0, [0, 0, 0], None), (0.45, [14, 0, 0], O)]),
        },
    }
    ram = {
        "length": 0.5, "loop": "loop", "sounds": [(0.0, "run"), (0.25, "run")],
        "bones": {
            "head": {"rotation": [(0, [lowered, 0, 0], None), (0.125, [lowered - 4, 0, 0], S), (0.25, [lowered, 0, 0], S),
                                  (0.375, [lowered - 4, 0, 0], S), (0.5, [lowered, 0, 0], S)]},
            "body": {"rotation": [(0, [4, 0, 0], None), (0.125, [0, 0, 0], S), (0.25, [4, 0, 0], S), (0.375, [0, 0, 0], S),
                                  (0.5, [4, 0, 0], S)],
                     "position": [(0, [0, -1, 0], None), (0.125, [0, 1, 0], O), (0.25, [0, -1, 0], I), (0.375, [0, 1, 0], O),
                                  (0.5, [0, -1, 0], I)]},
            "tail": {"rotation": [(0, [-15, 0, 0], None), (0.125, [-28, 0, 0], S), (0.25, [-15, 0, 0], S),
                                  (0.375, [-28, 0, 0], S), (0.5, [-15, 0, 0], S)]},
            "crown": {"rotation": [(0, [0, 0, 3], None), (0.25, [0, 0, -3], S), (0.5, [0, 0, 3], S)]},
            **legs([(0, [-35, 0, 0], None), (0.25, [30, 0, 0], S), (0.5, [-35, 0, 0], S)],
                   [(0, [30, 0, 0], None), (0.25, [-30, 0, 0], S), (0.5, [30, 0, 0], S)]),
        },
    }
    # a heavy walk, diagonal legs together, a step every 0.4s: strides of 0.8 block per cycle, for its speed of about
    # 1 block per second (RoyalGobballEntity.WALK_SPEED)
    forward, back = [(0, [-22, 0, 0], None), (0.4, [22, 0, 0], S), (0.8, [-22, 0, 0], S)], \
        [(0, [22, 0, 0], None), (0.4, [-22, 0, 0], S), (0.8, [22, 0, 0], S)]
    walk = {
        "length": 0.8, "loop": "loop", "sounds": [(0.0, "walk"), (0.4, "walk")],
        "bones": {
            "body": {"position": [(0, [0, 0, 0], None), (0.2, [0, 0.5, 0], O), (0.4, [0, 0, 0], I),
                                  (0.6, [0, 0.5, 0], O), (0.8, [0, 0, 0], I)],
                     "rotation": [(0, [0, 0, 1.5], None), (0.4, [0, 0, -1.5], S), (0.8, [0, 0, 1.5], S)]},
            "head": {"rotation": [(0, [2, 0, 0], None), (0.2, [-1, 0, 0], S), (0.4, [2, 0, 0], S),
                                  (0.6, [-1, 0, 0], S), (0.8, [2, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, 5], None), (0.4, [0, 0, -5], S), (0.8, [0, 0, 5], S)]},
            "leg_front_left": {"rotation": forward}, "leg_back_right": {"rotation": forward},
            "leg_front_right": {"rotation": back}, "leg_back_left": {"rotation": back},
        },
    }
    bump = {
        "length": 1.2, "loop": "once",
        "bones": {
            # squashed by the impact, the head thrown back, then dazed
            "body": {"rotation": [(0, [4, 0, 0], None), (0.0833, [-10, 0, 0], None), (0.3, [-3, 0, 0], O),
                                  (0.45, [2, 0, 0], S), (0.65, [1, 0, 3], S), (0.85, [1, 0, -3], S), (1.05, [0, 0, 1], S),
                                  (1.2, [0, 0, 0], S)],
                     "position": [(0, [0, -1, 0], None), (0.0833, [0, 1, 3], None), (0.3, [0, 0, 1.5], O),
                                  (0.45, [0, -0.5, 0], S), (1.2, [0, 0, 0], S)],
                     "scale": [(0, [1, 1, 1], None), (0.0833, [1.06, 0.92, 1.06], None), (0.2, [0.97, 1.05, 0.97], O),
                               (0.35, [1, 1, 1], S)]},
            "head": {"rotation": [(0, [lowered, 0, 0], None), (0.0833, [-25, 0, 0], None), (0.25, [-15, 0, 0], O),
                                  (0.45, [10, 0, 0], S), (0.65, [8, 12, 10], S), (0.85, [6, -12, -8], S),
                                  (1.05, [3, 4, 2], S), (1.2, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (0.0833, [25, 0, 0], None), (0.45, [12, 0, 0], S),
                                 (1.05, [12, 0, 0], None), (1.2, [0, 0, 0], S)]},
            "crown": {"rotation": [(0, [0, 0, 0], None), (0.0833, [-20, 0, 0], None), (0.3, [10, 0, 0], O),
                                   (0.5, [0, 0, 0], S)],
                      "position": [(0, [0, 0, 0], None), (0.1, [0, 2, 0], O), (0.3, [0, 0, 0], I)]},
            "tail": {"rotation": [(0, [-15, 0, 0], None), (0.0833, [-30, 0, 0], None), (0.4, [20, 0, 0], O),
                                  (1.05, [20, 0, 0], None), (1.2, [0, 0, 0], S)]},
            "leg_front_left": {"rotation": [(0, [0, 0, 0], None), (0.0833, [-25, 0, 0], None), (0.3, [-10, 0, 0], O),
                                            (0.45, [0, 0, -6], S), (1.05, [0, 0, -6], None), (1.2, [0, 0, 0], S)]},
            "leg_front_right": {"rotation": [(0, [0, 0, 0], None), (0.0833, [-25, 0, 0], None), (0.3, [-10, 0, 0], O),
                                             (0.45, [0, 0, 6], S), (1.05, [0, 0, 6], None), (1.2, [0, 0, 0], S)]},
            "leg_back_left": {"rotation": [(0, [0, 0, 0], None), (0.0833, [10, 0, 0], None), (0.3, [0, 0, 0], O)]},
            "leg_back_right": {"rotation": [(0, [0, 0, 0], None), (0.0833, [10, 0, 0], None), (0.3, [0, 0, 0], O)]},
        },
    }
    roar = {
        "length": 3.0, "loop": "once", "sounds": [(0.5417, "roar")],
        "bones": {
            # rears up, throws its head back and opens its mouth wide
            "body": {"rotation": [(0, [0, 0, 0], None), (0.45, [-25, 0, 0], O), (2.2, [-27, 0, 0], None),
                                  (3.0, [0, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (0.45, [0, 3, 0], O), (2.2, [0, 3, 0], None), (3.0, [0, 0, 0], S)]},
            "head": {"rotation": [(0, [0, 0, 0], None), (0.3, [10, 0, 0], S), (0.55, [-30, 0, 0], O)]
                     + shiver([-32, 0, 0], (0.75, 0.95, 1.15, 1.35, 1.55, 1.75), 3, axis=1)
                     + [(2.0, [-32, 0, 0], S), (2.8, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (0.55, [35, 0, 0], O), (1.9, [38, 0, 0], None), (2.4, [0, 0, 0], S)]},
            "crown": {"rotation": [(0, [0, 0, 0], None), (0.55, [-10, 0, 0], O), (2.5, [0, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, 0], None), (0.45, [-20, 0, 0], O), (1.2, [10, 0, 0], S), (2.0, [-10, 0, 0], S),
                                  (3.0, [0, 0, 0], S)]},
            **legs([(0, [0, 0, 0], None), (0.45, [-45, 0, 0], O), (1.0, [-30, 0, 0], S), (1.5, [-50, 0, 0], S),
                    (2.0, [-35, 0, 0], S), (2.6, [0, 0, 0], S)],
                   [(0, [0, 0, 0], None), (0.45, [18, 0, 0], O), (2.2, [18, 0, 0], None), (3.0, [0, 0, 0], S)]),
        },
    }
    # after the one of the original model: plants its horns in the ground and digs, then flings up the rock it dug
    # out (released at 0.92s, RoyalGobballEntity.ROCK_RELEASE_TICK)
    dug_in, thrown = 105, -35
    rock_throw = {
        "length": 2.25, "loop": "once", "sounds": [(0.5, "rock_throw")],
        "bones": {
            "head": {"rotation": [(0, [0, 0, 0], None), (0.3, [-12, 0, 0], O), (0.7, [dug_in, 0, 0], I),
                                  (0.75, [dug_in + 5, 8, 6], S), (0.8, [dug_in - 1, -8, -6], S), (0.85, [dug_in + 5, 6, 4], S),
                                  (0.875, [dug_in, 0, 0], S), (0.9583, [thrown, -5, -8], None),
                                  (1.25, [thrown + 10, -5, -8], S), (2.0, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (0.875, [0, 0, 0], None), (0.9583, [40, 0, 0], None),
                                 (1.5, [0, 0, 0], S)]},
            "crown": {"rotation": [(0, [0, 0, 0], None), (0.875, [0, 0, 0], None), (0.9583, [-25, 0, 0], None),
                                   (1.3, [8, 0, 0], S), (1.6, [0, 0, 0], S)]},
            "body": {"rotation": [(0, [0, 0, 0], None), (0.3, [-4, 0, 0], O), (0.7, [14, 0, 0], I), (0.875, [14, 0, 0], None),
                                  (0.9583, [-10, 0, 0], None), (1.6, [0, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (0.3, [0, 0, 1], O), (0.7, [0, -1.5, -1], I),
                                  (0.875, [0, -1.5, -1], None), (0.9583, [0, 1, 0], None), (1.6, [0, 0, 0], S)],
                     "scale": [(0, [1, 1, 1], None), (0.875, [1, 1, 1], None), (0.9583, [1.06, 1.06, 1.06], None),
                               (1.05, [1, 1, 1], S)]},
            "tail": {"rotation": [(0, [0, 0, 0], None), (0.875, [0, 0, 0], None), (0.9583, [-30, 0, 0], None),
                                  (2.0, [0, 0, 0], S)]},
            **legs([(0, [0, 0, 0], None), (0.7, [-18, 0, 0], I), (0.875, [-18, 0, 0], None), (0.9583, [-40, 0, 0], None),
                    (1.4, [0, 0, 0], S)],
                   [(0, [0, 0, 0], None), (0.7, [15, 0, 0], I), (0.875, [15, 0, 0], None), (0.9583, [-10, 0, 0], None),
                    (1.4, [0, 0, 0], S)]),
        },
    }
    # after the one of the original model: rears up, paws the air, then slams its hooves down at 1.25s
    # (RoyalGobballEntity.STOMP_IMPACT_TICK); moved back and up while reared so that its hind legs stay in place
    reared, slam = 1.1667, 1.25
    stomp = {
        "length": 2.0, "loop": "once", "sounds": [(0.8333, "stomp")],
        "bones": {
            "body": {"rotation": [(0, [0, 0, 0], None), (0.875, [-40, 0, 0], O), (reared, [-40, 0, 0], None),
                                  (slam, [7.5, 0, 0], None), (2.0, [0, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (0.875, [0, 3, 4.5], O), (reared, [0, 3, 4.5], None),
                                  (slam, [0, -1, 0], None), (2.0, [0, 0, 0], S)],
                     "scale": [(0, [1, 1, 1], None), (reared, [1, 1, 1], None), (slam, [1.08, 0.94, 1.08], None),
                               (1.3333, [1, 1, 1], S)]},
            "head": {"rotation": [(0, [0, 0, 0], None), (0.875, [30, 0, 0], O), (reared, [30, 0, 0], None),
                                  (slam, [15, 0, 0], None), (2.0, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (0.875, [15, 0, 0], O), (reared, [15, 0, 0], None),
                                 (slam, [40, 0, 0], None), (2.0, [0, 0, 0], S)]},
            "crown": {"rotation": [(0, [0, 0, 0], None), (reared, [0, 0, 0], None), (slam, [12, 0, 0], None),
                                   (1.4, [-8, 0, 0], S), (1.6, [0, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, 0], None), (0.875, [30, 0, 0], O), (reared, [30, 0, 0], None),
                                  (1.75, [0, 0, 0], S)]},
            "leg_front_left": {"rotation": [(0, [0, 0, 0], None), (0.7917, [-60, 0, 0], O), (0.95, [-40, 0, 0], S),
                                            (reared, [-60, 0, 0], S), (slam, [-10, 0, 0], None), (2.0, [0, 0, 0], S)]},
            "leg_front_right": {"rotation": [(0, [0, 0, 0], None), (0.6, [-35, 0, 0], O), (1.0417, [-60, 0, 0], S),
                                             (reared, [-60, 0, 0], None), (slam, [-10, 0, 0], None), (2.0, [0, 0, 0], S)]},
            "leg_back_left": {"rotation": [(0, [0, 0, 0], None), (0.875, [40, 0, 0], O), (reared, [40, 0, 0], None),
                                           (slam, [0, 0, 0], None), (2.0, [0, 0, 0], S)]},
            "leg_back_right": {"rotation": [(0, [0, 0, 0], None), (0.875, [40, 0, 0], O), (reared, [40, 0, 0], None),
                                            (slam, [0, 0, 0], None), (2.0, [0, 0, 0], S)]},
        },
    }
    return {"animation.model.idle": idle, "animation.model.walk": walk, "animation.model.charge_windup": windup,
            "animation.model.ram": ram, "animation.model.bump": bump, "animation.model.roar": roar,
            "animation.model.rock_throw": rock_throw, "animation.model.stomp": stomp}


def point_at(model, pose, bone_name, point):
    """Where a point of a bone (given without the offset) goes in a pose, in blocks in game: (forward, up)."""
    m, o = kit.bone_matrices(model, pose)[bone_name]
    p = m @ (np.array(point, dtype=float) + model.offset) + o
    return -p[2] / 16 * RENDER_SCALE, p[1] / 16 * RENDER_SCALE


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    args = parser.parse_args()

    model = build()
    texture = kit.pack_box_uv_and_paint(model, 128)
    anims = animations()
    anim_file = kit.animation_json(anims)
    print(f"{len(model.cubes())} cubes, texture {model.texture_size}")

    # where the effects of RoyalGobballEntity start, to keep its constants in sync
    poses = {name: anim_file["animations"][name] for name in anim_file["animations"]}
    roar = kit.pose_from_animation(poses["animation.model.roar"], 0.8)
    bump = kit.pose_from_animation(poses["animation.model.bump"], 0.6)
    print("MOUTH, mouth during the roar (forward, up): %.2f %.2f"
          % point_at(model, roar, "jaw", (0, 12.5, HEAD_FRONT - 1)))
    print("FACE, front of the jaw at rest (forward, up): %.2f %.2f" % point_at(model, {}, "jaw", (0, 12, HEAD_FRONT - 1)))
    print("HEAD/DIZZY, top of the crown while dazed (forward, up): %.2f %.2f"
          % point_at(model, bump, "head", (0, 31, HEAD_FRONT + 5)))

    if args.preview:
        out = Path(args.preview)
        out.mkdir(parents=True, exist_ok=True)
        idle = kit.pose_from_animation(poses["animation.model.idle"], 0)
        views = [kit.render(model, az, el, 7, idle) for az, el in ((150, 22), (210, 22), (35, 22), (90, 8))]
        kit.sheet(views, 4).save(out / "royal_gobball_views.png")
        shots = [kit.render(model, 130, 18, 6, kit.pose_from_animation(poses[name], t))
                 for name, t in (("animation.model.charge_windup", 1.0), ("animation.model.ram", 0.0),
                                 ("animation.model.ram", 0.25), ("animation.model.bump", 0.0833),
                                 ("animation.model.bump", 0.65), ("animation.model.roar", 0.9))]
        kit.sheet(shots, 3).save(out / "royal_gobball_poses.png")
        texture.resize((texture.width * 4, texture.height * 4), 0).save(out / "royal_gobball_texture.png")
    if args.no_export:
        return

    # LF line endings, like these files in the repository
    with open(ASSETS / "geckolib/models/royal_gobball.geo.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(kit.geo_json(model), indent="\t") + "\n")
    texture.save(ASSETS / "textures/entity/mob/royal_gobball.png")
    animation_path = ASSETS / "geckolib/animations/royal_gobball.animation.json"
    with open(animation_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(kit.blockbench_json(anim_file))
    models = Path(args.models)
    texture.save(models / "royal_gobball_v3.png")
    project = kit.bbmodel(model, str(models / "royal_gobball_v3.png").replace("/", "\\"),
                          kit.bbmodel_animations(anims, str(animation_path).replace("/", "\\")))
    project["name"] = "royal_gobball_v3"
    with open(models / "royal_gobball_v3.bbmodel", "w", encoding="utf-8", newline="\n") as f:
        json.dump(project, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote the geometry, the texture, the animations and", models / "royal_gobball_v3.bbmodel")


if __name__ == "__main__":
    main()
