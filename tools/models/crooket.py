"""
The crooket (Mirgrillon of Dofus 3, monster 3942, bone 3052, look 80 %), a Vilinsekt of the Cache de Kankreblath,
made after the Dofus 3 sprites (dofus-tools/monstres/cache_de_kankreblath/mirgrillon) in the style of the field plants
(field_plants.py): one texel per unit, box UV, restrained colors lit from above.

A black armored beetle: a dark blue-grey plated helmet over its face and a domed shell on its back, each with a pale
blue-green hexagon on its top, layered plates down its back; a black segmented belly on two short clawed legs; a toothy
grin and angry cream eyes under the brim; two antennae. Four thin arms: on its left the two of them hold a long pencil
upright as a spear (orange wood, sharpened at both ends, pale blue bands), on its right the lower one holds a round
brown sewing button as a shield (four holes, a yellow cross of thread), the upper one raised, its claw open.

It also holds what the gluwax (gluwax.py) shares with it: dome(), limb(), fist(), claw(), the shell and belly paints,
the gait, the idle and the runner run() with --preview, --no-export, --force and --models.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/crooket.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/crooket.png
- src/client/resources/assets/dofuscraft/geckolib/animations/crooket.animation.json: idle, walk, run, attack (Mini
  empalement: lowers its pencil like a lance, draws it back and thrusts it far forward) and cast (Coup de boutonclier:
  a bash with its button); see RELEASES for when their spells leave
- <models folder>/crooket.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/crooket.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as pc
from gobball_family import CLEAR, I, O, S, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/cache_de_kankreblath")

lit, keys, once, only, swing = fp.lit, fp.keys, fp.once, fp.only, pc.swing


# --- shapes the Vilinsekts share --------------------------------------------------------------------------------------

def _levels(n):
    """The distance of the outer texel of each level from the middle, like pichons.rounded: level a covers a texels on
    each side."""
    return [a - 0.5 if n % 2 == 0 else a - 1 for a in range(1, (n + 1) // 2 + 1)]


def dome(model, bone, base, size, material, power=2.0, name="dome", **params):
    """A dome: the upper half of a superellipsoid (power 2 an ellipsoid, higher is boxier), its flat bottom at `base`
    (the middle of it), size (width, height, depth) in whole texels; made of the centered boxes reaching its steps,
    overlapping, the widest at the bottom. Its cubes get the params bottom and top, the heights of its bottom and top.
    Returns the boxes as (from, to)."""
    w, h, d = size
    lx, lz = _levels(w), _levels(d)

    def inside(a, b, c):
        return (abs(lx[a]) / (w / 2)) ** power + ((b + 0.5) / h) ** power + (abs(lz[c]) / (d / 2)) ** power <= 1.0

    top = {}
    for a in range(len(lx)):
        for c in range(len(lz)):
            b = h - 1
            while b >= 0 and not inside(a, b, c):
                b -= 1
            top[(a, c)] = b
    boxes = []
    bx, by, bz = base
    for (a, c), b in top.items():
        if b < 0 or top.get((a + 1, c), -1) >= b or top.get((a, c + 1), -1) >= b:
            continue
        frm = (bx - lx[a] - 0.5, by, bz - lz[c] - 0.5)
        to = (bx + lx[a] + 0.5, by + b + 1, bz + lz[c] + 0.5)
        model.cube(bone, frm, to, material, name=name, **{"bottom": by, "top": by + h, **params})
        boxes.append((frm, to))
    return boxes


def slab(model, bone, center, size, material, power=2.0, name="slab", **params):
    """A plate with straight sides: a rounded shape in x z (a superellipse, power 2 an ellipse), size (width, height,
    depth) in whole texels, centered at `center`; the centered boxes reaching the steps of its edge. Its cubes get the
    params bottom and top."""
    w, h, d = size
    lx, lz = _levels(w), _levels(d)
    top = []
    for a in lx:
        c = len(lz) - 1
        while c >= 0 and (abs(a) / (w / 2)) ** power + (abs(lz[c]) / (d / 2)) ** power > 1.0:
            c -= 1
        top.append(c)
    cx, cy, cz = center
    for a, c in enumerate(top):
        if c < 0 or (a + 1 < len(top) and top[a + 1] >= c):
            continue
        ex, ez = lx[a] + 0.5, lz[c] + 0.5
        model.cube(bone, (cx - ex, cy - h / 2, cz - ez), (cx + ex, cy + h / 2, cz + ez), material, name=name,
                   **{"bottom": cy - h / 2, "top": cy + h / 2, **params})


def disc(model, bone, center, diameter, thickness, material, name="disc", **params):
    """A round flat disc in x y, `thickness` texels thick along z, centered at `center`: the centered boxes reaching
    the steps of its edge."""
    levels = _levels(diameter)
    radius = diameter / 2
    top = []
    for a in levels:
        b = len(levels) - 1
        while b >= 0 and a * a + levels[b] * levels[b] > radius * radius:
            b -= 1
        top.append(b)
    cx, cy, cz = center
    for a, b in enumerate(top):
        if b < 0 or (a + 1 < len(top) and top[a + 1] >= b):
            continue
        ex, ey = levels[a] + 0.5, levels[b] + 0.5
        model.cube(bone, (cx - ex, cy - ey, cz - thickness / 2), (cx + ex, cy + ey, cz + thickness / 2), material,
                   name=name, **params)


def aim(direction):
    """The rotation (x, 0, z) turning a cube standing along +y to point along `direction`."""
    u = np.array(direction, dtype=float)
    u /= np.linalg.norm(u)
    return math.degrees(math.asin(max(-1.0, min(1.0, u[2])))), 0.0, math.degrees(math.atan2(-u[0], u[1]))


def limb(model, bone, points, paint, name="arm", joints=True, thickness=1):
    """A thin limb through `points`: a stick one texel thick from each point toward the next (its length rounded to
    whole texels), turned about the point, and a knob at each joint. Returns the last point."""
    pts = [np.array(p, dtype=float) for p in points]
    t = thickness / 2
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        length = max(1, int(round(np.linalg.norm(b - a))))
        rx, ry, rz = aim(b - a)
        model.cube(bone, (a[0] - t, a[1], a[2] - t), (a[0] + t, a[1] + length, a[2] + t), paint,
                   rotation=(round(rx, 2), ry, round(rz, 2)), origin=tuple(a), name=name)
        if joints and 0 < k:
            model.cube(bone, tuple(a - t), tuple(a + t), paint, name=f"{name}_joint")
    return pts[-1]


def fist(model, bone, center, paint, size=(3, 2, 3), name="hand"):
    """A claw closed around a shaft: a block around `center`."""
    c = np.array(center, dtype=float)
    half = np.array(size) / 2
    return model.cube(bone, tuple(c - half), tuple(c + half), paint, name=name)


def claw(model, bone, wrist, paint, tip_paint, up=(0, 1, 0), spread=30, name="claw"):
    """An open claw at `wrist`: a little hand and two hooked fingers leaving it along `up`, spread apart."""
    w = np.array(wrist, dtype=float)
    model.cube(bone, tuple(w - (1, 0, 1)), tuple(w + (1, 2, 1)), paint, name=f"{name}_hand")
    rx, ry, rz = aim(up)
    for side in (-1, 1):
        base = w + (side * 0.5, 2, 0)
        model.cube(bone, (base[0] - 0.5, base[1], base[2] - 0.5), (base[0] + 0.5, base[1] + 2, base[2] + 0.5), tip_paint,
                   rotation=(round(rx, 2), ry, round(rz - side * spread, 2)), origin=tuple(base), name=name)


# --- materials the Vilinsekts share -----------------------------------------------------------------------------------

def shell(p, hexagon=None, radius=2.5, dents=(), rim=True, crest=1.6, light_from=0.6):
    """Armor plates lit from above, on cubes with the params bottom and top (the heights of the plate): lighter on
    their sides above `light_from` of their height (None: not), a lighter rim along their bottom edge (if rim), darker
    behind and underneath; the tops of the steps lower than `crest` under the top painted like the sides (the plate
    reads smooth), a pale hexagonal facet on its top around `hexagon` (x, z), ringed; dark dents at `dents` ((x, y, z)
    of the model)."""

    def paint(ctx):
        x, y, z = ctx.model
        n = ctx.normal
        params = ctx.cube.params
        bottom, top = params.get("bottom", y - 1), params.get("top", y + 1)
        f = (y - bottom) / max(1e-6, top - bottom)
        if n[1] < -0.5:
            return p["shell_under"]
        if n[1] > 0.5:
            if hexagon is not None:
                dx, dz = x - hexagon[0], z - hexagon[1]
                d = max(abs(dz), abs(dx) * 0.866 + abs(dz) * 0.5)
                if d < radius:
                    return p["hex_light"] if dx < 0 and dz < 0.5 else p["hex"]
                if d < radius + 1.1:
                    return p["hex_rim"]
            if y > top - crest:
                return p["shell_top"]
        for dent in dents:
            if np.linalg.norm(np.array(dent) - ctx.model) < 0.9:
                return p["dent"]
        if params.get("rim", rim) and y < bottom + 1 and n[1] < 0.5:
            return p["shell_rim"]
        if light_from is not None and f > light_from and n[2] < 0.5:
            return p["shell_light"]
        if n[2] > 0.5:
            return p["shell_back"]
        return p["shell"]

    return paint


def belly(p, period=3, start=0.0):
    """A black belly in bands: each band lit on its top row, a dark line under it."""

    def paint(ctx):
        n = ctx.normal
        if n[1] < -0.5:
            return p["body_dark"]
        if n[1] > 0.5:
            return p["body_light"]
        k = int(math.floor(ctx.model[1] - start)) % period
        if k == period - 1:
            return p["body_edge"]
        if k == 0:
            return p["body_line"]
        return p["body"]

    return paint


def features(base, marks, colors):
    """`base`, with marks painted on its front faces: marks maps (x, y) of the model, rounded down, to a color name."""

    def paint(ctx):
        if ctx.normal[2] < -0.5:
            key = (int(math.floor(ctx.model[0])), int(math.floor(ctx.model[1])))
            if key in marks:
                return colors[marks[key]]
        return base(ctx)

    return paint


def mirrored(marks):
    """Marks given for the left side (x < 0), and their mirror on the right."""
    return {**marks, **{(-1 - x, y): color for (x, y), color in marks.items()}}


def pattern(colors, rows, around):
    """The front face of a cube drawn by rows from the top (one character per texel, a key of `colors`, . for nothing);
    its other faces painted by `around`."""

    def paint(ctx):
        c = ctx.cube
        if ctx.face == "north":
            row = int(math.floor(c.to[1] - ctx.local[1]))
            column = int(math.floor(ctx.local[0] - c.frm[0]))
            key = rows[min(row, len(rows) - 1)][min(column, len(rows[0]) - 1)]
            return CLEAR if key == "." else colors[key]
        return around(ctx)

    return paint


def solid(color):
    return lambda ctx: color


def limb_paint(p):
    return lit(p["limb_light"], p["limb"], p["limb_dark"])


# --- the crooket ------------------------------------------------------------------------------------------------------

EYE_FACE = {"eye": rgb("#f3e9bd"), "eye_light": rgb("#fffbe8"), "tooth": rgb("#efe3b4"),
            "tooth_shadow": rgb("#b9a877"), "mouth": rgb("#0b0809")}

CROOKET = {**EYE_FACE, **{
    "hex_light": rgb("#c3e0d3"), "hex": rgb("#9cc6b7"), "hex_rim": rgb("#5e7579"),
    "shell_top": rgb("#587078"), "shell_light": rgb("#4b5f66"), "shell": rgb("#3d4d53"), "shell_back": rgb("#2f3b40"),
    "shell_under": rgb("#161b1d"), "shell_rim": rgb("#647d84"), "dent": rgb("#0f1112"),
    "body_light": rgb("#4a4036"), "body": rgb("#28241c"), "body_edge": rgb("#3e362e"), "body_line": rgb("#100d0b"),
    "body_dark": rgb("#0e0c0d"),
    "face": rgb("#1d1916"), "face_light": rgb("#2e2721"), "face_dark": rgb("#0f0d0c"),
    "limb_light": rgb("#5c4f41"), "limb": rgb("#3e362e"), "limb_dark": rgb("#231e18"), "claw": rgb("#6e5c47"),
    "button_light": rgb("#9a876a"), "button_rim": rgb("#7a684f"), "button": rgb("#5d5144"),
    "button_groove": rgb("#3e362e"), "button_inner": rgb("#51473b"), "button_dark": rgb("#352e26"),
    "hole": rgb("#15110e"),
    "thread_light": rgb("#f2e392"), "thread": rgb("#d8c66a"), "thread_dark": rgb("#a8963e"),
    "wood_light": rgb("#e0a560"), "wood": rgb("#c88946"), "wood_dark": rgb("#a8662a"), "wood_cut": rgb("#efc795"),
    "wood_cut_dark": rgb("#d6a06c"), "band": rgb("#b5ebf7"), "band_dark": rgb("#82c2d2"),
}}


def button(p, center, radius):
    """A sewing button seen from its front (-z): a raised rim lit on its top left, a groove, the dished middle, four
    holes; its edge and back plain."""
    cx, cy = center

    def paint(ctx):
        x, y = ctx.model[0] - cx, ctx.model[1] - cy
        r = math.hypot(x, y)
        if ctx.normal[2] < -0.5:
            if r > radius - 1.3:
                return p["button_light"] if (y - x) > radius * 0.9 else p["button_rim"]
            if r > radius - 2.1:
                return p["button_groove"]
            if abs(abs(x) - 2) < 0.5 and abs(abs(y) - 2) < 0.5:
                return p["hole"]
            return p["button"]
        if ctx.normal[2] > 0.5:
            return p["button_dark"] if r < radius - 1.5 else p["button_groove"]
        return p["button_rim"] if ctx.normal[1] > -0.3 else p["button_dark"]

    return paint


def pencil(p, bands):
    """The shaft of a pencil standing along y: orange wood, a light and a dark texel on each face (its facets), darker
    behind, pale blue bands at the heights `bands`, its cut ends pale."""

    def paint(ctx):
        n = ctx.normal
        if abs(n[1]) > 0.5:
            return p["wood_cut"]
        y = ctx.model[1]
        if any(b <= y < b + 1 for b in bands):
            return p["band"] if ctx.i == 0 else p["band_dark"]
        if n[2] > 0.5 or n[0] > 0.5:
            return p["wood_dark"] if ctx.i == 0 else p["wood"]
        return p["wood_light"] if ctx.i == 0 else p["wood"]

    return paint


GRIN = ["TTTTTTTT", "DTDTDTDT", "sTTTTTTs"]


def crooket():
    p = CROOKET
    model = kit.Model("crooket")
    root = model.bone("crooket", (0, 0, 0))
    limbs = limb_paint(p)
    tips = lit(p["claw"], p["limb"], p["limb_dark"])
    # two short legs ending in clawed feet
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 2.5
        bone = model.bone(bone_name, (x, 3, 0), root)
        model.cube(bone, (x - 1, 1, -1), (x + 1, 3, 1), limbs, name=bone_name)
        model.cube(bone, (x - 1.5, 0, -2.5), (x + 1.5, 1, 0.5), pattern(
            {"c": p["claw"], "l": p["limb"]}, ["clc"], lit(p["limb_light"], p["limb"], p["limb_dark"])), name="foot")

    body = model.bone("body", (0, 3, 0), root)
    pc.rounded(model, body, (0, 5.5, -0.5), (9, 7, 8), belly(p, 3, 2), power=2.3, name="belly")
    # the plates down its back, and the domed shell over it, a hexagon on its top
    plates = shell(p, crest=0, light_from=None)
    slab(model, body, (0, 5, 2), (10, 3, 8), plates, power=2.4, name="plate")
    slab(model, body, (0, 8, 2), (11, 3, 9), plates, power=2.4, name="plate")
    dome(model, body, (0, 9.5, 2.5), (12, 8, 10), shell(p, (0, 3.5), 2.0, dents=((-5.5, 12.5, 1.5), (4.5, 11.5, 5))),
         power=2.8, name="back_shell")

    head = model.bone("head", (0, 9.5, -1.5), body)
    eyes = mirrored({(-4, 10): "eye", (-3, 10): "eye", (-3, 9): "eye_light", (-2, 9): "eye"})
    face = lit(p["face_light"], p["face"], p["face_dark"])
    pc.rounded(model, head, (0, 8.5, -2.5), (8, 6, 6), features(face, eyes, p), power=2.6, name="face")
    mouth = model.bone("mouth", (0, 7, -5.5), head)
    model.cube(mouth, (-4, 5.5, -6), (4, 8.5, -5), pattern(
        {"T": p["tooth"], "t": p["tooth_shadow"], "D": p["mouth"], "s": p["face"]}, GRIN, solid(p["mouth"])),
        name="grin")
    helmet = shell(p, (0, -2), 2.0, dents=((-5.5, 13, -3.5),))
    pc.rounded(model, head, (0, 11, -1), (13, 1, 11), helmet, power=2.6, name="brim", bottom=10.5, top=11.5)
    dome(model, head, (0, 11.5, -1.5), (11, 5, 9), helmet, power=2.8, name="helmet", rim=False)
    for bone_name, side in (("antenna_left", -1), ("antenna_right", 1)):
        base = (side * 1.5, 15.5, -4)
        bone = model.bone(bone_name, base, head)
        end = limb(model, bone, [base, (side * 2.5, 19.5, -5.5), (side * 4, 23, -5)], limbs, name=bone_name)
        model.cube(bone, tuple(end - (0.5, 0.5, 0.5)), tuple(end + (0.5, 0.5, 0.5)), tips, name="antenna_tip")

    # its left: two arms holding the pencil upright
    arm_left = model.bone("arm_left", (-4.5, 9, -1.5), body)
    limb(model, arm_left, [(-4.5, 10, -0.5), (-6.5, 13.5, -1), (-8, 12.5, -2.5)], limbs, name="arm")
    limb(model, arm_left, [(-4, 6.5, -2.5), (-6.5, 5.5, -3.5), (-8, 7.5, -2.5)], limbs, name="arm")
    fist(model, arm_left, (-8, 12.5, -2.5), tips)
    fist(model, arm_left, (-8, 7.5, -2.5), tips)
    stick = model.bone("pencil", (-8.5, 10, -2.5), arm_left)
    model.cube(stick, (-9.5, 5, -3.5), (-7.5, 28, -1.5), pencil(p, (7, 9, 23, 25)), name="pencil")
    cut = lit(p["wood_cut"], p["wood_cut"], p["wood_cut_dark"])
    model.cube(stick, (-9.5, 28, -3.5), (-7.5, 30, -1.5), cut, name="pencil_cut")
    model.cube(stick, (-9, 30, -3), (-8, 33, -2), cut, name="pencil_point")
    model.cube(stick, (-9, 2, -3), (-8, 5, -2), lit(p["wood_light"], p["wood"], p["wood_dark"]), name="pencil_end")

    # its right: the lower arm holding the button, the upper one raised, its claw open
    arm_right = model.bone("arm_right", (4.5, 7, -1.5), body)
    limb(model, arm_right, [(4, 7, -2), (7, 5.5, -2), (8, 5.5, -3)], limbs, name="arm")
    fist(model, arm_right, (8, 5.5, -3), tips, size=(2, 2, 2))
    shield = model.bone("shield", (8, 5.5, -4.5), arm_right, rotation=(0, -35, 0))
    disc(model, shield, (8, 5.5, -4.5), 11, 2, button(p, (8, 5.5), 5.5), name="button")
    thread = lit(p["thread_light"], p["thread"], p["thread_dark"])
    for angle in (45, -45):
        model.cube(shield, (7.5, 3, -6), (8.5, 8, -5), thread, rotation=(0, 0, angle), origin=(8, 5.5, -5.5),
                   name="thread")
    upper = model.bone("arm_right_upper", (4.5, 10, 0.5), body)
    wrist = limb(model, upper, [(4.5, 10, 0.5), (7.5, 12, 1), (8, 15, 0)], limbs, name="arm")
    claw(model, upper, wrist, limbs, tips, up=(0.2, 1, -0.3), spread=28)
    return model


# --- animations the Vilinsekts share ----------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back, a raised stick falls forward), -x
# raises it; +y turns its left side back; +z raises a limb on its right; positions: -z forward, +x to its left

def gait(model, length, leg_swing, bounce, arm_swing, lean=0.0, sound="walk", sway=3.0, nod=3.0, still=()):
    """A walk or a run on two short legs: legs swinging, the body bobbing and swaying, the head nodding, the antennae
    bouncing, the free arms swinging (the ones in `still` hold a weapon and barely move)."""
    h, q = length / 2, length / 4
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, bounce, 0], O), (length, [0, 0, 0], I)],
                 "rotation": [(0, [lean, 0, sway], None), (h, [lean, 0, -sway], S), (length, [lean, 0, sway], S)]},
        "head": {"rotation": [(0, [nod, 0, 0], None), (q, [-nod, 0, 0], S), (h, [nod, 0, 0], S),
                              (3 * q, [-nod, 0, 0], S), (length, [nod, 0, 0], S)]},
        "leg_left": {"rotation": swing(length, leg_swing, 0)},
        "leg_right": {"rotation": swing(length, leg_swing, 0.5)},
        "antenna_left": {"rotation": swing(length, 8 + nod, 0.5)},
        "antenna_right": {"rotation": swing(length, 8 + nod, 0)},
    }
    for bone, phase in (("arm_left", 0.5), ("arm_right", 0), ("arm_right_upper", 0.5), ("arm_left_upper", 0)):
        amount = arm_swing * (0.25 if bone in still else 1)
        if amount:
            bones[bone] = {"rotation": swing(length, amount, phase)}
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, sound), (h, sound)], "bones": bones})


def idle(model, length=3.0, extra=None):
    """Breathes, looks around, the antennae feeling the air, the free claw flexing."""
    L = length
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.3, 0], S), (L, [0, 0, 0], S)],
                 "scale": [(0, [1, 1, 1], None), (L / 2, [1.02, 0.98, 1.02], S), (L, [1, 1, 1], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.3, [-3, 10, 2], S), (L * 0.5, [-3, 10, 2], None),
                              (L * 0.8, [2, -8, -1], S), (L, [0, 0, 0], S)]},
        "antenna_left": {"rotation": [(0, [0, 0, 0], None), (L * 0.2, [-12, 0, -8], S), (L * 0.35, [6, 0, 4], S),
                                      (L * 0.6, [-6, 0, -4], S), (L, [0, 0, 0], S)]},
        "antenna_right": {"rotation": [(0, [0, 0, 0], None), (L * 0.25, [8, 0, 6], S), (L * 0.45, [-10, 0, -4], S),
                                       (L * 0.7, [4, 0, 8], S), (L, [0, 0, 0], S)]},
        "arm_right_upper": {"rotation": [(0, [0, 0, 0], None), (L * 0.4, [0, 0, 0], None), (L * 0.5, [-10, 0, 12], S),
                                         (L * 0.6, [0, 0, 0], S), (L * 0.7, [-10, 0, 12], S), (L * 0.8, [0, 0, 0], S)]},
        "arm_left": {"rotation": swing(L, 2, axis=2)},
        "arm_right": {"rotation": swing(L, 3, 0.5, axis=2)},
        "mouth": {"scale": [(0, [1, 1, 1], None), (L * 0.6, [1, 1, 1], None), (L * 0.66, [1.08, 1.2, 1], S),
                            (L * 0.75, [1, 1, 1], S)]},
    }
    if extra:
        bones.update(extra)
    return only(model, {"length": L, "loop": "loop", "bones": bones})


# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {"crooket": {"attack": (0.45, 1.0), "cast": (0.45, 0.9)}}


def impalement(model, release, length):
    """Mini empalement, like its AnimAttaque0 in Dofus: lowers its pencil forward like a lance and draws it back, then
    thrusts it far forward at `release` (a line of two cells), the pencil sliding through its claws, and pulls it
    back up."""
    back, hold = release - 0.2, release + 0.15
    return once(model, length, {
        # lowered to level (the body leaning) and aimed straight ahead (the body turning)
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (back - 0.1, [70, 10, 0]), (back, [96, 18, 0]),
                                      (release, [78, -22, 0]), (hold, [80, -18, 0]), (length - 0.2, [20, 0, 0]),
                                      (length, [0, 0, 0])),
                     "position": [(0, [0, 0, 0], None), (back, [0, 0.5, 3.5], O), (release, [0, -0.5, -6], I),
                                  (hold, [0, -0.5, -5], S), (length, [0, 0, 0], S)]},
        "pencil": {"position": [(0, [0, 0, 0], None), (back, [0, -2, 0], O), (release, [0, 6, 0], I),
                                (hold, [0, 5, 0], S), (length, [0, 0, 0], S)]},
        "body": {"rotation": keys((0, [0, 0, 0]), (back, [-8, -18, 0]), (release, [12, 22, 0]), (hold, [10, 18, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (back, [0, 0.3, 1]), (release, [0, -0.6, -2]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (back, [-8, 10, 0]), (release, [6, -12, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (back, [10, 0, 0]), (release, [-28, 0, 0]), (hold, [-25, 0, 0]),
                                      (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (back, [-8, 0, 0]), (release, [22, 0, 0]), (hold, [20, 0, 0]),
                                       (length, [0, 0, 0]))},
        "arm_right_upper": {"rotation": keys((0, [0, 0, 0]), (back, [-20, 0, 25]), (release, [10, 0, -10]),
                                             (length, [0, 0, 0]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (back, [-15, 0, 0]), (release, [25, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (back, [-15, 0, 0]), (release, [25, 0, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (back, [0.9, 0.8, 1]), (release, [1.1, 1.3, 1]), (length, [1, 1, 1]))},
    })


def shield_bash(model, release, length):
    """Coup de boutonclier, like its AnimAttaque1 in Dofus: turns its button side back, crouched behind it, then
    lunges and slams the button forward at `release` (its target pushed back a cell), and recovers."""
    back, hold = release - 0.22, release + 0.12
    return once(model, length, {
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (back, [10, -25, 10]), (release, [-25, 20, 0]),
                                       (hold, [-20, 15, 0]), (length, [0, 0, 0])),
                      "position": [(0, [0, 0, 0], None), (back, [0, 0, 2], O), (release, [1.5, 1, -5], I),
                                   (hold, [1.5, 1, -4.5], S), (length, [0, 0, 0], S)]},
        "shield": {"rotation": keys((0, [0, 0, 0]), (back, [0, -10, 0]), (release, [0, 25, 0]), (hold, [0, 22, 0]),
                                    (length, [0, 0, 0])),
                   "scale": keys((0, [1, 1, 1]), (release - 0.04, [1, 1, 1]), (release, [1.15, 1.15, 1.15]),
                                 (hold, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (back, [-6, 25, 0]), (release, [14, -25, 0]), (hold, [12, -20, 0]),
                                  (length, [0, 0, 0])),
                 "position": [(0, [0, 0, 0], None), (back, [0, -0.6, 1.5], O), (release, [0, -0.3, -3], I),
                              (hold, [0, -0.3, -2.5], S), (length, [0, 0, 0], S)]},
        "head": {"rotation": keys((0, [0, 0, 0]), (back, [8, -12, 0]), (release, [2, 15, 0]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (back, [12, 0, 0]), (release, [-30, 0, 0]), (hold, [-28, 0, 0]),
                                       (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (back, [-10, 0, 0]), (release, [20, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (back, [-6, 0, 0]), (release, [8, 0, -6]), (length, [0, 0, 0]))},
        "arm_right_upper": {"rotation": keys((0, [0, 0, 0]), (back, [10, 0, -20]), (release, [-35, 0, 30]),
                                             (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (back, [0.9, 0.8, 1]), (release, [1.12, 1.35, 1]), (length, [1, 1, 1]))},
    })


def animations(model):
    attack_release, attack_length = RELEASES["crooket"]["attack"]
    cast_release, cast_length = RELEASES["crooket"]["cast"]
    anims = {
        "animation.model.idle": idle(model, extra={"pencil": {"rotation": swing(3.0, 1.5, axis=2)}}),
        "animation.model.walk": gait(model, 0.5, 30, 0.5, 10, still=("arm_left", "arm_right")),
        "animation.model.run": gait(model, 0.32, 45, 1.0, 16, lean=10, sound="run", sway=4, nod=5,
                                    still=("arm_left", "arm_right")),
        "animation.model.attack": impalement(model, attack_release, attack_length),
        "animation.model.cast": shield_bash(model, cast_release, cast_length),
    }
    shots = [("animation.model.walk", 0.0, "walk"),
             ("animation.model.attack", attack_release - 0.2, "attack: drawn back"),
             ("animation.model.attack", attack_release, "attack: release"),
             ("animation.model.cast", cast_release - 0.22, "cast: wound up"),
             ("animation.model.cast", cast_release, "cast: release")]
    return anims, shots


# --- measures, previews, export ---------------------------------------------------------------------------------------

def world_points(model, pose=None, cubes=None):
    """The corners of the cubes (all, or the given ones) in the model, in the pose, as an array."""
    mats = kit.bone_matrices(model, pose)
    points = []
    for cube in cubes or model.cubes():
        m, o = mats[cube.bone.name]
        rot = kit.euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        frm, to = np.array(cube.frm), np.array(cube.to)
        for corner in np.array(np.meshgrid(*zip(frm, to))).T.reshape(-1, 3):
            points.append(m @ (rot @ (corner - origin) + origin) + o)
    return np.array(points)


def bounds(model):
    """The size of the model at rest, in blocks: (height, width, depth)."""
    points = world_points(model)
    size = points.max(0) - points.min(0)
    return points.max(0)[1] / 16, size[0] / 16, size[2] / 16


def tip(model, anims, animation, time, cube_names, far=(0, 1, 0)):
    """Where the end of a weapon is at `time` in an animation, in blocks from the feet: (x to its right, y up, z
    forward). The end is the corner of the named cubes furthest along `far`, a direction in the cubes' own bone at rest
    (their bone turns it in the pose)."""
    poses = kit.animation_json(anims)["animations"]
    pose = kit.pose_from_animation(poses[animation], time)
    cubes = [c for c in model.cubes() if c.name in cube_names]
    mats = kit.bone_matrices(model, pose)
    m, _ = mats[cubes[0].bone.name]
    direction = m @ np.array(far, dtype=float)
    points = world_points(model, pose, cubes)
    best = points[np.argmax(points @ direction)]
    return best[0] / 16, best[1] / 16, -best[2] / 16


def summary(model, anims, out, name, sprite_folder, shots, scale):
    """One sheet: the model from the front 3/4 (like the Dofus sprite next to it) and from behind, then its key poses."""
    poses = kit.animation_json(anims)["animations"]
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    views = [kit.render(model, 150, 22, scale, rest), kit.render(model, 330, 22, scale, rest)]
    height = max(v.height for v in views)
    sprite = fam.sprite(sprite_folder, "1")
    factor = height / sprite.height
    sprite = sprite.resize((max(1, int(sprite.width * factor)), height), Image.LANCZOS)
    reference = Image.new("RGBA", sprite.size, (46, 52, 64, 255))
    reference.alpha_composite(sprite)
    images = [views[0], reference, views[1]]
    labels = ["front 3/4", "Dofus 3", "back 3/4"]
    for animation, time, label in shots:
        images.append(kit.render(model, 120, 15, scale, kit.pose_from_animation(poses[animation], time)))
        labels.append(f"{label} ({time:.2f} s)")
    columns = 3 if len(images) <= 9 else 4
    path = Path(out) / f"{name}_summary.png"
    kit.sheet(images, columns, labels=labels).save(path)
    return path


def run(name, build, make_animations, sprite_folder, scale, texture_width=128, report=None):
    """Builds a mob, then previews and exports it as the arguments ask (like field_plants.main)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    model = build()
    anims, shots = make_animations(model)
    height, width, depth = bounds(model)
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, texture_width)
    mask = pc.glowmask(model)
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk, "
          f"{height:.2f} high, {width:.2f} wide, {depth:.2f} deep" + (", glowmask" if mask else ""))
    if report:
        report(model, anims)
    if args.preview:
        attack_poses = [(animation, time) for animation, time, _ in shots if animation != "animation.model.walk"]
        fam.preview(model, anims, args.preview, name, sprite_folder, scale, attack_poses=attack_poses)
        print("  preview", summary(model, anims, args.preview, name, sprite_folder, shots, scale))
    if args.no_export:
        return
    if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
        print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    box = (max(1.5, max(width, depth) + 0.5), height + 0.5, (0, height / 2, 0))
    fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))
    if mask:
        mask.save(fam.ASSETS / f"textures/entity/mob/{name}_glowmask.png")


def report_pencil(model, anims):
    release = RELEASES["crooket"]["attack"][0]
    x, y, z = tip(model, anims, "animation.model.attack", release, ("pencil_point",))
    print(f"  pencil tip at the attack release ({release} s): x {x:.2f}, y {y:.2f}, z {z:.2f} blocks "
          "(x to its right, y up, z forward, from its feet)")


def main():
    run("crooket", crooket, animations, "mirgrillon", 12, report=report_pencil)


if __name__ == "__main__":
    main()
