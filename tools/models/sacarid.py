"""
The sacarid (Sakarien of Dofus 3, monster 3943, bone 3062, look 80 %), a Vilinsekt of the Cache de Kankreblath, made
after the Dofus 3 sprites (dofus-tools/monstres/cache_de_kankreblath/sakarien) in the style of the field plants
(field_plants.py): one texel per unit, box UV, flat planes with cut out textures for the thin parts.

A big gorilla-like dung beetle: a mossy olive-green carapace over its back, ragged moss hanging from its rim and green
plates down its back, a little helmet on its dark head (small angry eyes, a toothy grin, two antennae), a brown
segmented belly on two short clawed legs; four arms: the lower two thin sticks ending in huge dark fists resting on
their knuckles, the upper two raised, ending in clawed hands.

It also holds what the Vilinsekts share (dustmight.py imports it): the mob runner run() with --preview, --no-export,
--force and --models, the summary() preview sheet, pattern(), rod() and impact().

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/sacarid.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/sacarid.png
- src/client/resources/assets/dofuscraft/geckolib/animations/sacarid.animation.json: idle, walk, run, attack (Frappe
  circulaire: jumps and slams both fists into the ground) and summon (Invocation de Poupoussière: crouches, shakes,
  thrusts a fist to the ground in front); see RELEASES for when their spells leave
- <models folder>/sacarid.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/sacarid.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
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
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/cache_de_kankreblath")

lit, keys, once, only, swing = fp.lit, fp.keys, fp.once, fp.only, pc.swing


# --- shapes and materials the Vilinsekts share ----------------------------------------------------------------------

def rod(model, bone, a, b, thickness, paint, name="rod", **params):
    """A stick `thickness` texels thick from the point a toward the point b (its length rounded to whole texels): a
    cube hanging down from a, turned about a to point at b."""
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    d = b - a
    n = d / np.linalg.norm(d)
    length = max(1, int(round(np.linalg.norm(d))))
    rx = math.degrees(math.asin(-n[2]))
    rz = math.degrees(math.atan2(n[0], -n[1]))
    t = thickness / 2
    return model.cube(bone, (a[0] - t, a[1] - length, a[2] - t), (a[0] + t, a[1], a[2] + t), paint,
                      rotation=(round(rx, 2), 0, round(rz, 2)), origin=tuple(a), name=name, **params)


def pattern(colors, rows, around):
    """The front (north) face drawn by rows from the top, columns from -x (a key of `colors`, or . for nothing);
    `around` paints the other faces."""

    def paint(ctx):
        c = ctx.cube
        if ctx.face == "north":
            row = int(math.floor(c.to[1] - ctx.local[1]))
            column = int(math.floor(ctx.local[0] - c.frm[0]))
            key = rows[min(row, len(rows) - 1)][min(column, len(rows[0]) - 1)]
            return CLEAR if key == "." else colors[key]
        return around(ctx)

    return paint


def features(base, marks, colors):
    """`base`, with marks painted on its front faces: marks maps (x, y) of the model, rounded down, to a key of
    `colors`."""

    def paint(ctx):
        if ctx.normal[2] < -0.5:
            key = (int(math.floor(ctx.model[0])), int(math.floor(ctx.model[1])))
            if key in marks:
                return colors[marks[key]]
        return base(ctx)

    return paint


# --- palette ------------------------------------------------------------------------------------------------------

SACARID = {
    "shell_hi": rgb("#88a61e"), "shell_light": rgb("#66820e"), "shell": rgb("#4c6209"), "shell_shade": rgb("#394a07"),
    "shell_dark": rgb("#232d05"), "spot": rgb("#1a2205"),
    "moss_light": rgb("#485c10"), "moss": rgb("#35460b"), "moss_dark": rgb("#202b05"),
    "body_light": rgb("#6e5a4a"), "body": rgb("#4e4034"), "body_dark": rgb("#30271f"),
    "fist_light": rgb("#6a5648"), "fist": rgb("#4a3c33"), "fist_dark": rgb("#2c231d"), "pore": rgb("#1e1814"),
    "face_light": rgb("#4a3c32"), "face": rgb("#2e2620"), "face_dark": rgb("#1c1712"),
    "eye": rgb("#fff4d6"), "pupil": rgb("#1a120c"),
    "tooth": rgb("#fff4d6"), "mouth": rgb("#140c08"),
    "antenna_light": rgb("#7a6656"), "antenna": rgb("#56463a"), "knob": rgb("#2a201a"),
    "claw_light": rgb("#7a6454"), "claw": rgb("#4a3a30"), "claw_dark": rgb("#2a201a"),
}


# --- materials ----------------------------------------------------------------------------------------------------

def carapace(p, top=(0, 0), hi=3.5, plates=None, back=3, seed=3):
    """The green shell: a pale hexagon of `hi` texels around `top` (x, z) on its top, the rest of its top lit, dark
    hexagonal spots on its sides, plates three texels high on its back (z beyond `back`) below the height `plates`,
    dark below. Cube params: light_from, the height from which its sides are lit; hood, the height below which its
    front is dark (the hollow of the carapace, its head under it)."""

    def paint(ctx):
        x, y, z = cell(ctx)
        n = ctx.normal
        if n[1] < -0.5:
            return p["shell_dark"]
        if n[1] > 0.5:
            dx, dz = abs(ctx.model[0] - top[0]), abs(ctx.model[2] - top[1])
            if dz <= hi * 0.87 and dx + dz * 0.58 <= hi:
                return p["shell_hi"] if dz <= hi * 0.5 and dx + dz * 0.58 <= hi * 0.6 else p["shell_light"]
            return p["shell"] if noise(x // 2, y // 2, z // 2, seed + 4) > 0.3 else p["shell_light"]
        if n[2] < -0.5 and y < ctx.cube.params.get("hood", -99):
            return p["shell_dark"] if noise(x, y, z, seed + 3) > 0.2 else p["shell_shade"]
        if plates is not None and y < plates and ctx.model[2] > back:
            return (p["shell_shade"], p["shell"], p["shell_light"])[(y - plates) % 3]
        if noise(x // 2, y // 2, z // 2, seed) < 0.05 and noise(x, y, z, seed + 1) < 0.6:
            return p["spot"]
        patch = noise(x // 2, y // 2, z // 2, seed + 2)
        if y >= ctx.cube.params.get("light_from", 99):
            return p["shell"] if patch > 0.25 else p["shell_light"]
        return p["shell_shade"] if patch > 0.35 else p["shell"]

    return paint


def belly(p, back=3):
    """The segmented belly: brown bands in front, green plates on its back (z beyond `back`)."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] < -0.5:
            return p["body_dark"]
        if ctx.model[2] > back and ctx.normal[1] <= 0.5:
            return (p["shell_shade"], p["shell"], p["shell_light"])[y % 3]
        return (p["body_dark"], p["body"], p["body_light"])[y % 3]

    return paint


def fist(p, bottom=0, seed=11):
    """A huge fist: lit on top, dark below, a few dark pores, its knuckles (fingers one texel wide) on its front, the
    two rows above `bottom`."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] < -0.5:
            return p["fist_dark"]
        if ctx.normal[2] < -0.5 and y < bottom + 2:
            return p["fist_light"] if x % 2 == 0 else p["fist"]
        if ctx.normal[1] > 0.5:
            return p["fist_light"]
        if noise(x, y, z, seed) < 0.035:
            return p["pore"]
        return p["fist"] if noise(x // 2, y // 2, z // 2, seed + 1) > 0.2 else p["fist_dark"]

    return paint


def fringe(p, seed=5):
    """Ragged moss hanging from the top of a flat plane (vertical, flat in x or in z): each column of its own length."""

    def paint(ctx):
        c = ctx.cube
        across = 2 if abs(c.to[0] - c.frm[0]) < 1e-6 else 0
        a = int(math.floor(ctx.local[across] - c.frm[across]))
        height = c.to[1] - c.frm[1]
        depth = c.to[1] - ctx.local[1]
        length = 1 + noise(a, 0, 0, seed) * (height - 1)
        if noise(a // 2, 1, 0, seed + 1) < 0.25:
            length = min(length, 1.5)
        if depth > length:
            return CLEAR
        if depth < 1:
            return p["moss_dark"]
        return p["moss_light"] if (a + int(depth)) % 3 == 0 else p["moss"] if a % 2 else p["moss_dark"]

    return paint


def claw(p):
    """A hooked claw: dark, its top lit, its tip lighter."""

    def paint(ctx):
        if ctx.cube.params.get("t1", 0) > 0.99:
            return p["claw_light"] if ctx.normal[1] > -0.5 else p["claw"]
        if ctx.normal[1] > 0.5:
            return p["claw_light"]
        return p["claw"] if ctx.normal[1] > -0.5 else p["claw_dark"]

    return paint


# --- the sacarid --------------------------------------------------------------------------------------------------

def sacarid():
    p = SACARID
    model, root = fp.frame("sacarid")
    brown = lit(p["body_light"], p["body"], p["body_dark"], p["body_dark"], 0.15, 4)
    dark = lit(p["fist"], p["fist_dark"], p["pore"])
    hooks = claw(p)
    # two short legs under its belly, banded thighs, two hooked toes on each foot
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 3
        bone = model.bone(bone_name, (x, 7, 3.5), root)
        model.cube(bone, (x - 1.5, 4, 2), (x + 1.5, 8, 5), belly(p, back=99), name=bone_name)
        model.cube(bone, (x - 1, 1, 2.5), (x + 1, 4, 4.5), brown, name="shin")
        model.cube(bone, (x - 1.5, 0, 2), (x + 1.5, 1, 5), dark, name="foot")
        for dx in (-1, 1):
            model.cube(bone, (x + dx - 0.5, 0, 0), (x + dx + 0.5, 1, 2), hooks, name="toe")
            model.cube(bone, (x + dx - 0.5, 1, 0), (x + dx + 0.5, 2, 1), hooks, name="toe_tip", t1=1)
    body = model.bone("body", (0, 7, 3), root)
    pc.rounded(model, body, (0, 9, 3), (10, 8, 10), belly(p), power=2.2, name="belly")
    # the carapace: a dome over its back, its front dark over its head, its rim flared, plates down its back, moss
    # hanging from the rim
    pc.rounded(model, body, (0, 16.5, 3), (12, 13, 14), carapace(p, top=(0, 3), hi=3.2, plates=16, back=4),
               power=2.0, name="shell", light_from=20, hood=18)
    pc.rounded(model, body, (0, 11, 4), (14, 2, 14), carapace(p, top=(0, 4), hi=0, plates=12, back=4), power=2.6,
               name="rim", hood=12)
    moss = fringe(p)
    for frm, to, rot, origin in (((-7, 5, -1), (-7, 10, 9), (0, 0, -12), (-7, 10, 4)),
                                 ((7, 5, -1), (7, 10, 9), (0, 0, 12), (7, 10, 4)),
                                 ((-6, 4, 11), (6, 10, 11), (-12, 0, 0), (0, 10, 11))):
        model.cube(body, frm, to, moss, rotation=rot, origin=origin, name="moss")
    # its head thrust forward under the carapace: dark, small angry eyes, a toothy grin, a little helmet with a brim
    head = model.bone("head", (0, 12, -3), body)
    face = lit(p["face_light"], p["face"], p["face_dark"])
    eyes = {}
    for side in (1, -1):
        for x, y, color in ((1, 12, "eye"), (2, 12, "pupil"), (2, 13, "eye"), (3, 13, "eye")):
            eyes[(x if side == 1 else -1 - x, y)] = color
    pc.rounded(model, head, (0, 12, -7), (8, 6, 6), features(face, eyes, p), power=3, name="face")
    mouth = model.bone("mouth", (0, 10.5, -10), head)
    model.cube(mouth, (-3.5, 9.5, -10.5), (3.5, 11.5, -9.5),
               pattern({"T": p["tooth"], "D": p["mouth"]}, ["TDTDTDT", "DDDDDDD"], face), name="mouth")
    helmet = carapace(p, top=(0, -6), hi=2.6, seed=8)
    pc.rounded(model, head, (0, 16.5, -6), (10, 5, 9), helmet, power=2.3, name="helmet", light_from=17)
    pc.rounded(model, head, (0, 14.5, -6), (12, 1, 10), helmet, power=2.6, name="brim")
    stalk = lit(p["antenna_light"], p["antenna"], p["knob"])
    for bone_name, side in (("antenna_left", -1), ("antenna_right", 1)):
        start = (side * 1.5, 18.5, -6)
        bone = model.bone(bone_name, start, head)
        model.cube(bone, (start[0] - 1, 18, -7), (start[0] + 1, 19, -5), solid(p["knob"]), name="knob")
        end = fam.chain(model, bone, start, [(1, 3, 1, (20, 0, -side * 15), 0), (1, 3, 1, (-5, 0, -side * 5), 0)],
                        stalk, bone_name)
        model.cube(bone, tuple(np.round(end, 3) - 0.5), tuple(np.round(end, 3) + 0.5), solid(p["knob"]), name="tip")
    # the lower arms: thin sticks from under the rim to huge fists resting on their knuckles, a thumb inside
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        shoulder = (side * 5, 12, -1)
        bone = model.bone(bone_name, shoulder, body)
        model.cube(bone, (shoulder[0] - 1, 11, -2), (shoulder[0] + 1, 13, 0), dark, name="joint")
        rod(model, bone, shoulder, (side * 8, 8.5, -4), 2, brown, name="stick")
        pc.rounded(model, bone, (side * 8, 4.5, -4.5), (6, 9, 7), fist(p), power=2.5, name="fist")
        model.cube(bone, (side * 5 - 1, 3, -7.5), (side * 5 + 1, 6, -5.5), fist(p, bottom=-9), name="thumb")
    # the upper arms: raised, thin sticks up to clawed hands, three hooked claws curling out of each
    for bone_name, side in (("claw_left", -1), ("claw_right", 1)):
        shoulder = (side * 5.5, 18, 4)
        bone = model.bone(bone_name, shoulder, body)
        wrist = (side * 9, 21, 3.5)
        rod(model, bone, wrist, shoulder, 2, brown, name="stick")
        hand = model.bone(bone_name.replace("claw", "hand"), wrist, bone, rotation=(0, 0, -side * 30))
        hx = side * 9
        pc.rounded(model, hand, (hx, 24, 3.5), (6, 6, 5), fist(p, bottom=-9, seed=13), power=2.5, name="hand")
        for dx, dz in ((-1.5, 0), (0, -1.5), (1.5, 0)):
            fam.chain(model, hand, (hx + dx, 26.5, 3.5 + dz),
                      [(1, 2, 1, (dz * 10, 0, -dx * 12), 0), (1, 2, 1, (dz * 35, 0, -dx * 30 - side * 50), 0),
                       (1, 1, 1, (dz * 60, 0, -dx * 45 - side * 110), 0)], hooks, "claw")
    return model


def solid(color):
    return lambda ctx: color


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a hanging fist swings back, a raised claw tips
# forward), -x raises it; +z moves a hanging fist on the right out to +x, a raised claw on the left out to -x;
# positions: -z forward

def idle(model, length=3.0):
    L = length
    return only(model, {"length": L, "loop": "loop", "bones": {
        # it breathes, its fists staying on the ground
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.4, 0], S), (L, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.3, [-4, 10, 2], S), (L * 0.5, [-4, 10, 2], None),
                              (L * 0.8, [3, -8, -1], S), (L, [0, 0, 0], S)]},
        "arm_left": {"rotation": swing(L, 2, axis=0, base=(-2, 0, 0)),
                     "position": [(0, [0, 0, 0], None), (L / 2, [0, 0.4, 0], S), (L, [0, 0, 0], S)]},
        "arm_right": {"rotation": swing(L, 2, 0.5, axis=0, base=(-2, 0, 0)),
                      "position": [(0, [0, 0, 0], None), (L / 2, [0, 0.4, 0], S), (L, [0, 0, 0], S)]},
        "claw_left": {"rotation": swing(L, 6, axis=2)},
        "claw_right": {"rotation": swing(L, 6, 0.5, axis=2)},
        # the clawed hands clench now and then
        "hand_left": {"rotation": [(0, [0, 0, 0], None), (L * 0.4, [0, 0, 0], None), (L * 0.47, [25, 0, -10], S),
                                   (L * 0.6, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "hand_right": {"rotation": [(0, [0, 0, 0], None), (L * 0.45, [0, 0, 0], None), (L * 0.52, [25, 0, 10], S),
                                    (L * 0.65, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "antenna_left": {"rotation": [(0, [0, 0, 0], None), (L * 0.2, [-15, 0, 5], S), (L * 0.3, [5, 0, -5], S),
                                      (L * 0.5, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "antenna_right": {"rotation": [(0, [0, 0, 0], None), (L * 0.25, [-15, 0, -5], S), (L * 0.35, [5, 0, 5], S),
                                       (L * 0.55, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "mouth": {"scale": [(0, [1, 1, 1], None), (L * 0.6, [1, 1, 1], None), (L * 0.66, [1.05, 1.25, 1], S),
                            (L * 0.75, [1, 1, 1], S)]},
    }})


def knuckles(length, amount, lean, lift, phase, base=-10):
    """A fist (or a foot) swinging from forward to back and back around `base` (against the lean of the body), lifted
    by `lift` when back so that its front stays above the ground. Phase 0 starts forward."""
    base = base - lean
    first, second = (base - amount, 0), (base + amount, lift)
    if phase:
        first, second = second, first
    h = length / 2
    return {"rotation": [(0, [first[0], 0, 0], None), (h, [second[0], 0, 0], S), (length, [first[0], 0, 0], S)],
            "position": [(0, [0, first[1], 0], None), (h, [0, second[1], 0], S), (length, [0, first[1], 0], S)]}


def gait(model, length, leg_swing, bounce, arm_swing, lift, lean=0.0, sound="walk", sway=3.0, nod=3.0):
    """A heavy gorilla walk or run: the field plants' gait (legs, the body bobbing and swaying), its fists swinging on
    their knuckles against the legs, its raised claws swaying and its antennae trailing."""
    anim = fp.gait(model, length, leg_swing, bounce, arm_swing, sway=sway, nod=nod, lean=lean, sound=sound)
    anim["bones"].update(only(model, {"bones": {
        "arm_left": knuckles(length, arm_swing, lean, lift, 0.5),
        "arm_right": knuckles(length, arm_swing, lean, lift, 0),
        "leg_left": knuckles(length, leg_swing, 0, 0.8, 0, base=0),
        "leg_right": knuckles(length, leg_swing, 0, 0.8, 0.5, base=0),
        "claw_left": {"rotation": swing(length, 8, 0, axis=0)},
        "claw_right": {"rotation": swing(length, 8, 0.5, axis=0)},
        "antenna_left": {"rotation": swing(length, 8, 0.5, axis=0, base=(lean * 1.5, 0, 0))},
        "antenna_right": {"rotation": swing(length, 8, 0.5, axis=0, base=(lean * 1.5, 0, 0))},
    }})["bones"])
    return anim


def circular_strike(model, release, length):
    """Frappe circulaire, like its AnimAttaque1: crouches, jumps up with both huge fists raised over its head, and
    comes down slamming them into the ground on both sides of it at `release` (a shockwave ring all around), its
    claws spread; it shakes with the blow, then stands up."""
    root = model.name
    crouch, apex, after = release - 0.35, release - 0.17, release + 0.25
    return once(model, length, {
        root: {"position": [(0, [0, 0, 0], None), (crouch, [0, 0, 0], None), (apex, [0, 7, 0], O),
                            (release, [0, 0, 0], I), (length, [0, 0, 0], None)],
               "rotation": [(0, [0, 0, 0], None), (release, [0, 0, 0], None)]
               + fam.shiver([0, 0, 0], [release + 0.05, release + 0.1, release + 0.15], 2.5)
               + [(release + 0.2, [0, 0, 0], S)]},
        "body": {"position": keys((0, [0, 0, 0]), (crouch, [0, -2, 0]), (apex, [0, 0.5, 0]), (release, [0, -2, 0]),
                                  (after, [0, -1.6, 0]), (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (crouch, [12, 0, 0]), (apex, [-12, 0, 0]), (release, [16, 0, 0]),
                                  (after, [12, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (crouch, [-25, 0, 6]), (apex, [-165, 0, -15]),
                                      (release, [-30, 0, -32]), (after, [-28, 0, -30]), (length, [0, 0, 0])),
                     "position": keys((0, [0, 0, 0]), (crouch, [0, 2.6, 0]), (apex, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (crouch, [-25, 0, -6]), (apex, [-165, 0, 15]),
                                       (release, [-30, 0, 32]), (after, [-28, 0, 30]), (length, [0, 0, 0])),
                      "position": keys((0, [0, 0, 0]), (crouch, [0, 2.6, 0]), (apex, [0, 0, 0]))},
        "claw_left": {"rotation": keys((0, [0, 0, 0]), (crouch, [-10, 0, 10]), (apex, [-20, 0, -10]),
                                       (release, [20, 0, 55]), (after, [15, 0, 50]), (length, [0, 0, 0]))},
        "claw_right": {"rotation": keys((0, [0, 0, 0]), (crouch, [-10, 0, -10]), (apex, [-20, 0, 10]),
                                        (release, [20, 0, -55]), (after, [15, 0, -50]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (crouch, [-20, 0, 0]), (apex, [-45, 0, -10]),
                                      (release, [-25, 0, -12]), (after, [-20, 0, -10]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (crouch, [-20, 0, 0]), (apex, [-45, 0, 10]),
                                       (release, [-25, 0, 12]), (after, [-20, 0, 10]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (crouch, [10, 0, 0]), (apex, [-20, 0, 0]), (release, [14, 0, 0]),
                                  (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (apex, [1.05, 1.2, 1]), (release, [1.05, 1.25, 1]), (after, [1, 1, 1]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (apex, [35, 0, 0]), (release, [-30, 0, 10]),
                                          (release + 0.1, [15, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (apex, [35, 0, 0]), (release, [-30, 0, -10]),
                                           (release + 0.1, [15, 0, 0]), (length, [0, 0, 0]))},
    })


def summon_dust(model, release, length):
    """Invocation de Poupoussière, like its AnimAttaque0: crouches with its fists clenched together in front, shakes
    as if charging its power (the green aura), rears up raising its right fist and thrusts it down to the ground in
    front of it at `release`, where a dustmight appears; then stands up."""
    crouch, charged, up, after = 0.25, release - 0.18, release - 0.12, release + 0.25
    shakes = [crouch + 0.05 * (k + 1) for k in range(int(round((charged - crouch) / 0.05)) - 1)]
    return once(model, length, {
        "body": {"position": keys((0, [0, 0, 0]), (crouch, [0, -1.5, 0]), (charged, [0, -1.5, 0]), (up, [0, 0.5, 0]),
                                  (release, [0, -1.5, 0]), (after, [0, -1.2, 0]), (length, [0, 0, 0])),
                 "rotation": [(0, [0, 0, 0], None), (crouch, [14, 0, 0], S)] + fam.shiver([14, 0, 0], shakes, 3)
                 + [(charged, [14, 0, 0], S), (up, [-6, -12, 0], S), (release, [22, 12, 0], I),
                    (after, [18, 10, 0], S), (length, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (crouch, [12, 0, 0], S)] + fam.shiver([12, 0, 0], shakes, 4, axis=1)
                 + [(charged, [12, 0, 0], S), (up, [-12, 0, 0], S), (release, [10, 0, 0], I), (length, [0, 0, 0], S)]},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (crouch, [-40, 0, 22]), (charged, [-42, 0, 22]),
                                      (up, [-20, 0, 5]), (release, [-42, 0, -8]), (after, [-38, 0, -8]),
                                      (length, [0, 0, 0])),
                     "position": keys((0, [0, 0, 0]), (crouch, [0, 2.2, 0]), (charged, [0, 2.2, 0]), (up, [0, 0, 0]),
                                      (release, [0, 2.2, 0]), (after, [0, 1.8, 0]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (crouch, [-40, 0, -22]), (charged, [-42, 0, -22]),
                                       (up, [-125, 0, -5]), (release, [-62, 0, -22]), (after, [-58, 0, -20]),
                                       (length, [0, 0, 0])),
                      "position": keys((0, [0, 0, 0]), (crouch, [0, 2.2, 0]), (charged, [0, 2.2, 0]), (up, [0, 0, 0]))},
        "claw_left": {"rotation": keys((0, [0, 0, 0]), (crouch, [30, 0, -20]), (charged, [30, 0, -20]),
                                       (up, [-10, 0, 20]), (release, [10, 0, 15]), (length, [0, 0, 0]))},
        "claw_right": {"rotation": keys((0, [0, 0, 0]), (crouch, [30, 0, 20]), (charged, [30, 0, 20]),
                                        (up, [-10, 0, -20]), (release, [10, 0, -15]), (length, [0, 0, 0]))},
        "hand_left": {"rotation": keys((0, [0, 0, 0]), (crouch, [35, 0, -15]), (charged, [35, 0, -15]),
                                       (up, [0, 0, 0]), (length, [0, 0, 0]))},
        "hand_right": {"rotation": keys((0, [0, 0, 0]), (crouch, [35, 0, 15]), (charged, [35, 0, 15]),
                                        (up, [0, 0, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (crouch, [-15, 0, -8]), (release, [-15, 0, -8]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (crouch, [-15, 0, 8]), (release, [-20, 0, 8]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (crouch, [0.9, 0.8, 1]), (up, [1.05, 1.2, 1]), (release, [1.05, 1.25, 1]),
                                (after, [1, 1, 1]))},
        "antenna_left": {"rotation": [(0, [0, 0, 0], None)] + fam.shiver([-10, 0, 0], shakes, 10, axis=0)
                         + [(release, [20, 0, 0], S), (length, [0, 0, 0], S)]},
        "antenna_right": {"rotation": [(0, [0, 0, 0], None)] + fam.shiver([-10, 0, 0], shakes, -10, axis=0)
                          + [(release, [20, 0, 0], S), (length, [0, 0, 0], S)]},
    })


# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {"attack": (0.5, 1.1), "summon": (0.7, 1.4)}


def animations(model):
    anims = {"animation.model.idle": idle(model),
             "animation.model.walk": gait(model, 0.8, 24, 0.6, 20, 1.4),
             "animation.model.run": gait(model, 0.5, 38, 1.4, 32, 2.8, lean=10, sound="run", sway=4, nod=5)}
    attack_release, attack_length = RELEASES["attack"]
    summon_release, summon_length = RELEASES["summon"]
    anims["animation.model.attack"] = circular_strike(model, attack_release, attack_length)
    anims["animation.model.summon"] = summon_dust(model, summon_release, summon_length)
    poses = [("animation.model.attack", attack_release - 0.35), ("animation.model.attack", attack_release - 0.17),
             ("animation.model.attack", attack_release), ("animation.model.summon", 0.4),
             ("animation.model.summon", summon_release - 0.12), ("animation.model.summon", summon_release)]
    return anims, poses


# --- what the Vilinsekts share: impact points, previews, the runner -------------------------------------------------

def impact(model, anims, animation, time, bone, cube_name):
    """Where the cubes `cube_name` of `bone` touch down at `time` of the animation: the middle of their lowest corners,
    in blocks from the feet (x to its right, y up, z forward)."""
    pose = kit.pose_from_animation(kit.animation_json(anims)["animations"][animation], time)
    m, o = kit.bone_matrices(model, pose)[bone]
    points = []
    for cube in model.cubes():
        if cube.bone.name != bone or cube.name != cube_name:
            continue
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            points.append(m @ (rot @ (corner - origin) + origin) + o)
    points = np.array(points)
    low = points[points[:, 1] < points[:, 1].min() + 1.0]
    x, y, z = low.mean(0)
    return np.array([x, points[:, 1].min(), -z]) / 16


def summary(model, anims, out, name, shots, scale):
    """One sheet: the model at rest from the front three quarters, and the key poses (animation, time, label)."""
    poses = kit.animation_json(anims)["animations"]
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    front = kit.render(model, 150, 22, scale * 1.6, rest)
    images = [kit.render(model, 135, 16, scale, kit.pose_from_animation(poses[a], t)) for a, t, _ in shots]
    grid = kit.sheet(images, 4, labels=[label for _, _, label in shots])
    sheet = Image.new("RGBA", (front.width + grid.width, max(front.height, grid.height)), (46, 52, 64, 255))
    sheet.alpha_composite(front, (0, (sheet.height - front.height) // 2))
    sheet.alpha_composite(grid, (front.width, (sheet.height - grid.height) // 2))
    sheet.save(Path(out) / f"{name}_summary.png")


def run(name, build, make_animations, sprite_folder, scale, shots, texture_width=128, report=None):
    """Builds a mob, prints its size, previews it in --preview and exports it (the .bbmodel not overwritten without
    --force)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    model = build()
    anims, poses = make_animations(model)
    height, width = fp.bounds(model)
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, texture_width)
    mask = pc.glowmask(model)
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk, "
          f"{height:.2f} high, {width:.2f} wide" + (", glowmask" if mask else ""))
    if report:
        report(model, anims)
    if args.preview:
        fam.preview(model, anims, args.preview, name, sprite_folder, scale, attack_poses=poses)
        summary(model, anims, args.preview, name, shots, scale)
    if args.no_export:
        return
    if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
        print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
    fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))
    if mask:
        mask.save(fam.ASSETS / f"textures/entity/mob/{name}_glowmask.png")


def report_fists(model, anims):
    release = RELEASES["attack"][0]
    for bone in ("arm_left", "arm_right"):
        x, y, z = impact(model, anims, "animation.model.attack", release, bone, "fist")
        print(f"  attack: {bone} fist lands at x {x:+.2f}, y {y:+.2f}, z {z:+.2f} blocks from the feet")
    x, y, z = impact(model, anims, "animation.model.summon", RELEASES["summon"][0], "arm_right", "fist")
    print(f"  summon: right fist lands at x {x:+.2f}, y {y:+.2f}, z {z:+.2f} blocks from the feet")


def main():
    attack_release = RELEASES["attack"][0]
    summon_release = RELEASES["summon"][0]
    shots = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.25, "run"),
             ("animation.model.attack", attack_release - 0.35, "attack: crouch"),
             ("animation.model.attack", attack_release - 0.17, "attack: jump"),
             ("animation.model.attack", attack_release, "attack: slam (release)"),
             ("animation.model.summon", 0.4, "summon: charging"),
             ("animation.model.summon", summon_release - 0.12, "summon: fist up"),
             ("animation.model.summon", summon_release, "summon: thrust (release)")]
    run("sacarid", sacarid, animations, "sakarien", 8, shots, report=report_fists)


if __name__ == "__main__":
    main()
