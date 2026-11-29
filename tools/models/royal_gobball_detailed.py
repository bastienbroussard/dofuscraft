"""
The royal gobball model, after its Dofus 3 look: cloud of cream wool, big stone horns carved with a meander and
banded yellow/orange/red-brown, orange crown with gold balls on a collar of leaves, heavy-lidded eyes under a wool
fringe, spiky beard, a sapling with a wool tuft for a tail, brown legs with blue-black hooves.

First attempt, kept for reference (the mod uses royal_gobball.py): detailed, it keeps the bones (names and pivots)
of the original model of the mod, so the animations of the original royal_gobball.bbmodel work with it.

Writes <models folder>/royal_gobball_v2.bbmodel and .png, with the animations of the original royal_gobball.bbmodel,
and previews of the model at rest in --preview <folder>.

Run with: python tools/models/royal_gobball_detailed.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
Needs numpy and Pillow.
"""
import argparse
import json
import math
import random
from pathlib import Path

import numpy as np

import model_kit as kit

CX = 1  # the middle of the model, in Blockbench x


def mirror_x(x):
    return 2 * CX - x


# --- colors -------------------------------------------------------------------------------------------------------

def rgb(value, alpha=255):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) + (alpha,)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def shade(color, factor):
    return tuple(max(0, min(255, int(round(c * factor)))) for c in color[:3]) + (color[3],)


WOOL_HIGHLIGHT = rgb("#fffbe8")
WOOL_LIGHT = rgb("#fff5d6")
WOOL_MID = rgb("#f6e8bd")
WOOL_SHADOW = rgb("#e6d39d")
WOOL_LINE = rgb("#d2bb7c")
FACE = rgb("#f7eed2")
FACE_SHADOW = rgb("#e9dcb4")
STONE = rgb("#6f7d89")
STONE_LIGHT = rgb("#97abb9")
STONE_DARK = rgb("#4a555e")
STONE_GROOVE = rgb("#3a434a")
BAND_YELLOW = rgb("#fbd20f")
BAND_ORANGE = rgb("#c65f18")
BAND_RED = rgb("#a94b17")
BAND_DARK = rgb("#7f3313")
CROWN = rgb("#c65d18")
CROWN_LIGHT = rgb("#e47d2c")
CROWN_DARK = rgb("#8b2e15")
CROWN_RED = rgb("#c8281e")
CROWN_RIM = rgb("#f7c708")
CROWN_INSIDE = rgb("#3e6a12")
GOLD = rgb("#fcd52a")
GOLD_LIGHT = rgb("#fff3a6")
GOLD_DARK = rgb("#cf9606")
LEAF = rgb("#7d9a12")
LEAF_LIGHT = rgb("#a6bd16")
LEAF_DARK = rgb("#55700b")
STEM = rgb("#7f6137")
STEM_DARK = rgb("#5e4526")
LEG = rgb("#7a6a4e")
LEG_DARK = rgb("#57482f")
HOOF = rgb("#263741")
HOOF_LIGHT = rgb("#3d5669")
EYE_WHITE = rgb("#f6f5f2")
PUPIL = rgb("#1d1a16")
LID = rgb("#8a7656")
LID_LIGHT = rgb("#a48c66")
LID_LINE = rgb("#3d3122")
TOOTH = rgb("#fffdf0")
TOOTH_SHADOW = rgb("#d8d2bc")
MOUTH = rgb("#8b2e15")
TONGUE = rgb("#b5452a")


# --- noise --------------------------------------------------------------------------------------------------------

def hash3(x, y, z, seed=0):
    h = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (seed * 2654435761)
    return random.Random(h & 0xFFFFFFFF).random(), random.Random((h * 31 + 7) & 0xFFFFFFFF).random(), \
        random.Random((h * 17 + 3) & 0xFFFFFFFF).random()


_FEATURES = {}


def worley(p, cell=3.0, seed=1):
    """Distances to the closest and second closest feature points (one per cell of a jittered grid)."""
    gx, gy, gz = (int(math.floor(c / cell)) for c in p)
    d1 = d2 = 1e9
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                key = (gx + dx, gy + dy, gz + dz, seed)
                if key not in _FEATURES:
                    r = hash3(*key)
                    _FEATURES[key] = ((key[0] + 0.15 + 0.7 * r[0]) * cell, (key[1] + 0.15 + 0.7 * r[1]) * cell,
                                      (key[2] + 0.15 + 0.7 * r[2]) * cell)
                fx, fy, fz = _FEATURES[key]
                d = math.sqrt((p[0] - fx) ** 2 + (p[1] - fy) ** 2 + (p[2] - fz) ** 2)
                if d < d1:
                    d1, d2 = d, d1
                elif d < d2:
                    d2 = d
    return d1, d2


def jitter(ctx, amount=0.04, seed=0):
    r = hash3(int(ctx.model[0] * 2 + 1000), int(ctx.model[1] * 2 + 1000), int(ctx.model[2] * 2 + 1000), seed)[0]
    return 1 + (r - 0.5) * 2 * amount


# --- materials ----------------------------------------------------------------------------------------------------

def wool(dark=0.0, cell=3.4):
    """Cloud wool: soft round puffs (worley cells), light in their middle, a little darker where they meet."""
    levels = [WOOL_HIGHLIGHT, WOOL_LIGHT, WOOL_MID, WOOL_SHADOW]

    def paint(ctx):
        p = ctx.model
        d1, d2 = worley(p, cell)
        t = d1 / cell
        level = 0 if t < 0.3 else 1 if t < 0.52 else 2
        if d2 - d1 < 0.22:
            level = 3 if t > 0.45 else 2
        # a bit darker under the belly, lighter on top
        if ctx.normal[1] < -0.5 or p[1] < 9:
            level = min(3, level + 1)
        elif ctx.normal[1] > 0.5:
            level = max(0, level - 1)
        color = mix(levels[level], WOOL_SHADOW, dark)
        return shade(color, jitter(ctx, 0.015))

    return paint


def tuft(ctx):
    """Spiky lock of wool: darker at its root, light at its tip (the cube's params give where it starts and ends)."""
    t = ctx.cube.params.get("t0", 0) + (ctx.local[1] - ctx.cube.frm[1]) / max(1e-6, ctx.cube.to[1] - ctx.cube.frm[1]) \
        * (ctx.cube.params.get("t1", 1) - ctx.cube.params.get("t0", 0))
    color = mix(WOOL_SHADOW, WOOL_LIGHT, t)
    if ctx.i == 0 or ctx.i == ctx.w - 1:
        color = mix(color, WOOL_LINE, 0.5)
    return shade(color, jitter(ctx, 0.03, 3))


def face_skin(ctx):
    color = mix(FACE, FACE_SHADOW, max(0.0, (13 - ctx.model[1]) / 3) + (0.4 if ctx.normal[1] < -0.5 else 0))
    return shade(color, jitter(ctx, 0.02, 5))


MEANDER = [
    "11111110",
    "00000010",
    "01111010",
    "01000010",
    "01011110",
    "01000000",
    "01111111",
    "00000000",
]


def stone_base(ctx):
    n = ctx.normal
    color = STONE_LIGHT if n[1] > 0.6 else STONE_DARK if n[1] < -0.6 else STONE
    # carved meander on the large faces
    if ctx.w >= 8 and ctx.h >= 8:
        gi, gj = (ctx.i + ctx.cube.params.get("offset", 0)) % 8, ctx.j % 8
        if MEANDER[gj][gi] == "1":
            return shade(STONE_GROOVE, jitter(ctx, 0.03, 9))
        above = MEANDER[(gj - 1) % 8][gi] == "1"
        if above:
            color = mix(color, STONE_LIGHT, 0.5)
    # lit upper edge, darker lower edge
    if ctx.face not in ("up", "down"):
        if ctx.j == 0:
            color = mix(color, STONE_LIGHT, 0.6)
        elif ctx.j == ctx.h - 1:
            color = mix(color, STONE_DARK, 0.6)
    return shade(color, jitter(ctx, 0.05, 7))


BANDS = [(0.27, 0.315, BAND_DARK), (0.315, 0.37, BAND_ORANGE), (0.37, 0.425, BAND_YELLOW),
         (0.55, 0.60, BAND_ORANGE), (0.60, 0.645, BAND_YELLOW)]


def horn(ctx):
    """Stone with colored bands, placed along the horn by the segment's t0..t1."""
    c = ctx.cube
    t0, t1 = c.params.get("t0", 0), c.params.get("t1", 0)
    height = c.to[1] - c.frm[1]
    t = t0 + (ctx.local[1] - c.frm[1]) / height * (t1 - t0)
    # stepped edges, like the drawn bands
    t += 0.012 * ((ctx.i // 2) % 2) - 0.006
    if ctx.face not in ("up", "down"):
        for lo, hi, color in BANDS:
            if lo <= t < hi:
                return shade(color, (1.12 if ctx.j == 0 else 1.0) * jitter(ctx, 0.04, 11))
    return stone_base(ctx)


def crown(ctx):
    c = ctx.cube
    if c.params.get("inside"):
        return shade(CROWN_INSIDE, jitter(ctx, 0.05, 13))
    if ctx.face == "up":
        return CROWN_RIM
    if ctx.face == "down":
        return CROWN_DARK
    rows = ctx.h
    if ctx.j == 0:
        return CROWN_RIM
    if ctx.j == rows - 1:
        return CROWN_DARK
    if ctx.j == rows - 2:
        return CROWN_RED
    # the side facing the inside of the crown is in its shadow
    inward = np.dot(ctx.normal[[0, 2]], np.array([CX, -9.0]) - ctx.model[[0, 2]]) > 0
    color = CROWN_LIGHT if (ctx.i % 4 == 0 and not inward) else CROWN
    return shade(color, 0.7 if inward else 1.0)


def gold(ctx):
    n = ctx.normal
    if n[1] > 0.5:
        return GOLD_LIGHT if (ctx.i + ctx.j) < ctx.w else GOLD
    if n[1] < -0.5:
        return GOLD_DARK
    return GOLD_LIGHT if ctx.j == 0 else GOLD_DARK if ctx.j == ctx.h - 1 else GOLD


def leaf(ctx):
    c = ctx.cube
    if ctx.face in ("up", "down"):
        # midrib along the leaf (its long side is along z)
        length_axis_i = ctx.w >= ctx.h
        mid = (ctx.w // 2) if not length_axis_i else (ctx.h // 2)
        on_rib = (ctx.i == mid) if not length_axis_i else (ctx.j == mid)
        color = LEAF_DARK if on_rib else LEAF_LIGHT if ctx.face == "up" else LEAF
        return shade(color, jitter(ctx, 0.06, 17))
    return LEAF_DARK


def stem(ctx):
    return shade(STEM_DARK if (ctx.j + ctx.i) % 4 == 0 else STEM, jitter(ctx, 0.05, 19))


def leg(ctx):
    y = ctx.model[1]
    if y < 2:
        return HOOF_LIGHT if (ctx.face not in ("up", "down") and ctx.j == 0) else HOOF
    color = mix(LEG, LEG_DARK, max(0.0, (y - 3) / 6))
    return shade(color, jitter(ctx, 0.05, 23))


def hoof(ctx):
    if ctx.face == "up" or (ctx.face not in ("down",) and ctx.j == 0):
        return HOOF_LIGHT
    return shade(HOOF, jitter(ctx, 0.05, 29))


def eye(ctx):
    """Heavy-lidded eye on the front face: lid on top, white below, pupil at the bottom towards the nose."""
    if ctx.face != "north":
        return LID
    fx = (ctx.i + 0.5) / ctx.w
    fy = 1 - (ctx.j + 0.5) / ctx.h  # 0 at the bottom
    inner = fx if ctx.cube.params["side"] == "left" else 1 - fx  # 1 next to the nose
    lid_edge = 0.42 + 0.14 * inner
    if fy > lid_edge + 0.17:
        return LID_LIGHT if fy > 0.85 else LID
    if fy > lid_edge:
        return LID_LINE
    if fy < 0.36 and 0.42 < inner < 0.82:
        return PUPIL
    return EYE_WHITE


def tooth(ctx):
    return TOOTH_SHADOW if (ctx.face not in ("up", "down") and ctx.j == ctx.h - 1) else TOOTH


def jaw(ctx):
    if ctx.face == "up":
        return TONGUE if abs(ctx.model[0] - CX) < 2.5 and ctx.model[2] > -11 else MOUTH
    return face_skin(ctx)


# --- shapes -------------------------------------------------------------------------------------------------------

def chain(model, bone, start, segments, material, **params):
    """Cubes put end to end, each one rotated (degrees, Blockbench) around the middle of its base, starting where
    the previous one ends. segments: (width, height, depth, rotation, overlap)."""
    origin = np.array(start, dtype=float)
    total = sum(s[1] for s in segments)
    done = 0.0
    cubes = []
    for width, height, depth, rotation, overlap in segments:
        frm = (origin[0] - width / 2, origin[1], origin[2] - depth / 2)
        to = (origin[0] + width / 2, origin[1] + height, origin[2] + depth / 2)
        cube = model.cube(bone, frm, to, material, rotation=rotation, origin=tuple(origin),
                          t0=done / total, t1=(done + height) / total, **params)
        cubes.append(cube)
        done += height
        top = origin + kit.euler_matrix(*rotation) @ np.array([0, height - overlap, 0])
        origin = top
    return cubes


def blob(model, bone, center, size, chamfer, material, name="blob", **params):
    """Box with chamfered edges, made of 3 crossed boxes."""
    (cx, cy, cz), (sx, sy, sz), c = center, size, chamfer
    for dx, dy, dz in ((sx, sy - 2 * c, sz - 2 * c), (sx - 2 * c, sy, sz - 2 * c), (sx - 2 * c, sy - 2 * c, sz)):
        model.cube(bone, (cx - dx / 2, cy - dy / 2, cz - dz / 2), (cx + dx / 2, cy + dy / 2, cz + dz / 2), material,
                   name=name, **params)


def spike(model, bone, base, rotation, length, width, material=tuft):
    """Pointed lock of wool from base, along the rotated +y, in 3 tapering cubes."""
    return chain(model, bone, base, [
        (width, length * 0.45, width, rotation, 0.3),
        (width * 0.7, length * 0.35, width * 0.7, rotation, 0.25),
        (width * 0.4, length * 0.3, width * 0.4, rotation, 0),
    ], material)


def build():
    model = kit.Model("royal_gobball")
    root = model.bone("royal_gobball", (1, 15, 6))
    body = model.bone("body", (0.85714, 16, 6.5), root)
    head = model.bone("head", (1, 14, -8), body)
    jaw_bone = model.bone("jaw", (1, 14, -8), head, rotation=(-5, 0, 0))
    right_horn = model.bone("right_horn", (1, 14, -8), head)
    left_horn = model.bone("left_horn", (2, -2, 0), head)
    crown_bone = model.bone("crown", (1, 14, -8), head)
    legs = model.bone("legs", (0, 0, 0), body)
    leg_bones = {}
    for name, pivot in (("left_front", (-4, 5, 1)), ("right_front", (5, 5, 1)),
                        ("left_back", (-4, 5, 12)), ("right_back", (5, 5, 12))):
        leg_bones[name + "_upper"] = model.bone(name + "_upper", pivot, legs)
        leg_bones[name + "_lower"] = model.bone(name + "_lower", pivot, legs)
    tail = model.bone("tail", (1, 14, 18.5), body, rotation=(-17.5, 0, 0))

    # body: a core rounded by thinner slabs, then puffs breaking the outline
    # a cloud of rounded lumps of wool around a big rounded body
    w = wool()
    blob(model, body, (1, 16.5, 6.5), (21, 17, 22), 2.5, w, name="wool_body")
    blob(model, body, (1, 8.5, 6.5), (16, 3, 17), 1, wool(0.1), name="wool_belly")
    for center, size, chamfer in (
            ((-2.25, 24.75, 2.75), (10, 4.5, 9), 1.5), ((4.75, 25.25, 8.25), (10, 4.5, 9.5), 1.5),
            ((-0.25, 24.25, 13.75), (11, 4, 8), 1.5),
            ((-9.25, 17.25, 1.75), (4, 10, 9), 1.5), ((-9.75, 13.75, 11.25), (4, 9, 9), 1.5),
            ((11.25, 16.25, 3.25), (4, 10, 9), 1.5), ((11.75, 13.25, 12.25), (4, 9, 8), 1.5),
            ((-2.25, 14.75, 17.25), (9, 10, 4), 1.5), ((4.25, 18.25, 17.75), (8, 8, 4), 1.5),
            ((-5.75, 18.25, -4.25), (7, 9, 4), 1.5), ((7.75, 18.25, -4.25), (7, 9, 4), 1.5),
            ((1, 22.75, -3.75), (13, 4.5, 5), 1.5)):
        blob(model, body, center, size, chamfer, w, name="wool_lump")

    # head
    model.cube(head, (-4, 11, -13), (6, 19, -4), face_skin, name="face")
    for side, x0 in (("left", -3), ("right", 2)):
        model.cube(head, (x0, 14, -13.5), (x0 + 3, 17, -13), eye, name="eye_" + side, side=side)
    model.cube(head, (-5, 18, -14), (7, 21, -6), wool(), name="fringe")
    for x, rot in ((-3, (25, 0, -12)), (1, (28, 0, 0)), (5, (25, 0, 12))):
        spike(model, head, (x, 19, -13.2), (180 + rot[0], rot[1], rot[2]), 4, 2.2)
    # cheeks below the horn coils
    for x, rot in ((-4.5, (170, 0, -25)), (6.5, (170, 0, 25))):
        spike(model, head, (x, 12, -10), rot, 4, 2.5)

    # jaw, teeth and beard
    model.cube(jaw_bone, (-4, 9, -14), (6, 11, -3), jaw, name="jaw", inflate=-0.001)
    for x in (-3.5, 0.25, 4):
        model.cube(jaw_bone, (x, 11, -14), (x + 1.5, 12.5, -13), tooth, name="tooth")
    model.cube(jaw_bone, (-3, 6.5, -14), (5, 9, -8), wool(), name="beard")
    for x, z, rot, length in ((-2.5, -11, (180 + 15, 0, -22), 5), (-0.5, -12, (180 + 10, 0, -8), 6),
                              (1, -12.5, (180 + 12, 0, 0), 6.5), (2.5, -12, (180 + 10, 0, 8), 6),
                              (4.5, -11, (180 + 15, 0, 22), 5)):
        spike(model, jaw_bone, (x, 7.5, z), rot, length, 2.6)

    # horns: a carved coil at the cheek, then a banded spike rising up and back to a point
    for bone, side in ((right_horn, 1), (left_horn, -1)):
        def X(x):
            return x if side == 1 else mirror_x(x)

        def box(frm, to, material=horn, **params):
            a, b = X(frm[0]), X(to[0])
            return model.cube(bone, (min(a, b), frm[1], frm[2]), (max(a, b), to[1], to[2]), material, **params)

        blob(model, bone, (X(8.75), 13.25, -9.75), (6, 8.5, 8.5), 1.25, stone_base, name="horn_coil",
             offset=0 if side == 1 else 3)
        tilt = -1 if side == 1 else 1
        # a crescent: leaving the coil outwards, the tip curling back in
        chain(model, bone, (X(9.25), 16.5, -9.5), [
            (5, 3.5, 5.2, (6, 0, 28 * tilt), 1),
            (4.5, 3, 4.6, (10, 0, 18 * tilt), 0.9),
            (4, 3, 4, (14, 0, 8 * tilt), 0.8),
            (3.4, 2.8, 3.4, (18, 0, -2 * tilt), 0.7),
            (2.8, 2.5, 2.8, (24, 0, -12 * tilt), 0.6),
            (2, 2.2, 2, (30, 0, -22 * tilt), 0.5),
            (1.2, 2, 1.2, (36, 0, -32 * tilt), 0),
        ], horn, name="horn")

    # crown on the fringe, on a collar of leaves
    cz = -9.5
    lo, hi = CX - 2.5, CX + 2.5
    for frm, to in (((lo, 21, cz - 2.5), (hi, 24, cz - 1.5)), ((lo, 21, cz + 1.5), (hi, 24, cz + 2.5)),
                    ((lo, 21, cz - 1.5), (lo + 1, 24, cz + 1.5)), ((hi - 1, 21, cz - 1.5), (hi, 24, cz + 1.5))):
        model.cube(crown_bone, frm, to, crown, name="crown_side")
    model.cube(crown_bone, (lo + 1, 21, cz - 1.5), (hi - 1, 21.5, cz + 1.5), crown, name="crown_inside", inside=True)
    for x, z, high in ((lo, cz - 2.5, 0), (hi - 1, cz - 2.5, 0), (lo, cz + 1.5, 0), (hi - 1, cz + 1.5, 0),
                       (CX - 0.5, cz - 2.5, 1)):
        model.cube(crown_bone, (x, 24, z), (x + 1, 25.5 + high, z + 1), crown, name="crown_prong")
        model.cube(crown_bone, (x - 0.25, 25.5 + high, z - 0.25), (x + 1.25, 27 + high, z + 1.25), gold,
                   name="crown_ball")
    for k in range(8):
        model.cube(crown_bone, (CX - 1.2, 20.9, cz - 5.5), (CX + 1.2, 21.5, cz - 2.6), leaf, name="crown_leaf",
                   rotation=(-6, k * 45 + 22.5, 0), origin=(CX, 21.2, cz))

    # tail: a sapling with leaves and a tuft of wool
    stem_cubes = chain(model, tail, (CX, 22, 19), [
        (1.5, 4, 1.5, (38, 0, 0), 0.4),
        (1.3, 4, 1.3, (28, 0, 4), 0.4),
        (1.1, 3.5, 1.1, (12, 0, 6), 0.3),
    ], stem, name="tail_stem")
    tip = np.array(stem_cubes[-1].origin) + kit.euler_matrix(*stem_cubes[-1].rotation) @ np.array([0, 3.2, 0])
    middle = np.array(stem_cubes[1].origin)
    for angle, base, tilt in ((60, middle, -25), (-70, middle + [0, 1.5, 0], -20), (150, tip - [0, 1, 0], -10),
                              (20, tip - [0, 0.5, 0], -15), (-120, tip - [0, 0.8, 0], -12)):
        model.cube(tail, (base[0] - 1.2, base[1] - 0.3, base[2] - 4), (base[0] + 1.2, base[1] + 0.3, base[2]), leaf,
                   name="tail_leaf", rotation=(tilt, angle, 0), origin=tuple(base))
    for rot, length in (((0, 0, 0), 6), ((-30, 0, 22), 5), ((-30, 0, -22), 5), ((32, 0, 18), 5), ((32, 0, -18), 5),
                        ((-8, 0, 45), 4), ((-8, 0, -45), 4), ((50, 0, 0), 4), ((-50, 0, 0), 4)):
        spike(model, tail, tuple(tip - [0, 0.8, 0]), rot, length, 2.8)

    # legs
    for name, x in (("left_front", -4), ("right_front", 6), ("left_back", -4), ("right_back", 6)):
        z = 1 if "front" in name else 12
        model.cube(leg_bones[name + "_upper"], (x - 2, 4, z - 2), (x + 2, 10, z + 2), leg, name="leg_upper")
        model.cube(leg_bones[name + "_lower"], (x - 2, 0, z - 2), (x + 2, 5, z + 2), leg, name="leg_lower",
                   inflate=-0.001)
        model.cube(leg_bones[name + "_lower"], (x - 2, 0.25, z - 2), (x + 2, 1.75, z + 2), hoof, name="hoof",
                   inflate=0.25)
    return model


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    args = parser.parse_args()

    model = build()
    texture = kit.pack_and_paint(model, 256)
    print(f"{len(model.cubes())} cubes, texture {model.texture_size}")
    if args.preview:
        out = Path(args.preview)
        out.mkdir(parents=True, exist_ok=True)
        # the original animations scale the model by 1.5 and lift it by 8 pixels
        rest = {"royal_gobball": {"position": np.array([0, 8, 0]), "scale": np.array([1.5, 1.5, 1.5])}}
        views = [kit.render(model, az, el, 7, rest) for az, el in ((150, 25), (215, 20), (35, 25), (90, 10))]
        kit.sheet(views, 4).save(out / "royal_gobball_detailed.png")

    models = Path(args.models)
    original = json.load(open(models / "royal_gobball.bbmodel", encoding="utf-8"))
    texture_path = str(models / "royal_gobball_v2.png").replace("/", "\\")
    texture.save(models / "royal_gobball_v2.png")
    project = kit.bbmodel(model, texture_path, original.get("animations"), original.get("geckoSettings"))
    project["name"] = "royal_gobball_v2"
    with open(models / "royal_gobball_v2.bbmodel", "w", encoding="utf-8", newline="\n") as f:
        json.dump(project, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", models / "royal_gobball_v2.bbmodel")


if __name__ == "__main__":
    main()
