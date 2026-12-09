"""
The Vilinsekts of the Cache de Kankreblath (Dofus 3 dungeon 88, race 135), insects armed with attic junk, made after
the Dofus 3 sprites (dofus-tools/monstres/cache_de_kankreblath), in the style of the field plants (field_plants.py):
one texel per unit, box UV, thin rods (cubes with a negative inflate) for the legs, the arms, the antennae, the wire
and the toothpicks.

- roarcher (Cafarcher, bone 3048, 80 %): a cockroach archer, dark brown, a dark red helmet and wing cases, white slit
  eyes under the helmet, a cream belt around its waist; four thin arms: the left ones hold its bow (a bent paperclip,
  a cream band for its string), the right ones a toothpick like a spear; a quiver of toothpicks on its back.

This file also holds what the Vilinsekts share (pyrasite.py imports it): rods, domes, arms of two bones that reach a
point (inverse kinematics, solved for each keyframe), weapons placed by a point and a direction, previews, main().

Writes (with fam.export, like field_plants.py):
- src/client/resources/assets/dofuscraft/geckolib/models/roarcher.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/roarcher.png
- src/client/resources/assets/dofuscraft/geckolib/animations/roarcher.animation.json: idle, walk, run (little hops,
  like in Dofus), attack (Coup de cure-dent, a stab with its toothpick) and cast (Tir de cure-dent: the toothpick in
  its hands nocked, drawn and loosed, then a new one pulled out of the quiver); see RELEASES. The nocked toothpick is the bone "arrow", scaled 0 out of the
  cast between the nocking and the release (the entity shoots its own toothpick then).
- <models folder>/roarcher.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/roarcher.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import argparse
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as pc
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/cache_de_kankreblath")

keys, once, only, lit = fp.keys, fp.once, fp.only, fp.lit


# --- shapes -------------------------------------------------------------------------------------------------------

def rod(model, bone, p0, p1, material, width=1, inflate=0.0, name="rod", **params):
    """A thin stick from p0 to p1: a cube `width` thick, as long as the segment rounded to whole texels, turned (about
    x then z) from the vertical to the segment. inflate below 0 makes it thinner (0.6 thick with -0.2)."""
    p0, p1 = np.array(p0, dtype=float), np.array(p1, dtype=float)
    d = p1 - p0
    length = float(np.linalg.norm(d))
    u = d / length
    n = max(1, int(round(length)))
    mid = (p0 + p1) / 2
    alpha = round(math.degrees(math.asin(max(-1.0, min(1.0, u[2])))), 3)
    gamma = round(math.degrees(math.atan2(-u[0], u[1])), 3) if abs(u[2]) < 0.9999 else 0.0
    frm = (mid[0] - width / 2, mid[1] - n / 2, mid[2] - width / 2)
    to = (mid[0] + width / 2, mid[1] + n / 2, mid[2] + width / 2)
    return model.cube(bone, frm, to, material, rotation=(alpha + 0.0, 0, gamma + 0.0), origin=tuple(mid),
                      inflate=inflate, name=name, **params)


def chain(model, bone, points, material, inflate=-0.2, name="rod", joint=None, joint_inflate=0.0):
    """Rods through the points, a little knob at each joint (and at the end) with `joint`."""
    for k, (a, b) in enumerate(zip(points, points[1:])):
        rod(model, bone, a, b, material, inflate=inflate, name=name)
        if joint:
            x, y, z = b
            model.cube(bone, (x - 0.5, y - 0.5, z - 0.5), (x + 0.5, y + 0.5, z + 0.5), joint, inflate=joint_inflate,
                       name=f"{name}_joint")


def dome(model, bone, base, size, material, power=2.2, name="dome", **params):
    """The upper half of a superellipsoid, flat at the bottom: base (x, y, z) the middle of its bottom, size (width,
    height, depth) in whole texels. Made like pichons.rounded: the boxes reaching its corners."""
    w, h, d = size
    half = (w / 2, h, d / 2)

    def offsets(n):
        return [a - 0.5 if n % 2 == 0 else a - 1 for a in range(1, (n + 1) // 2 + 1)]

    lx, lz = offsets(w), offsets(d)
    ly = [b - 0.5 for b in range(1, h + 1)]

    def inside(a, b, c):
        point = (lx[a], ly[b], lz[c])
        return sum((abs(q) / hh) ** power for q, hh in zip(point, half)) <= 1.0

    top = {}
    for a in range(len(lx)):
        for c in range(len(lz)):
            b = len(ly) - 1
            while b >= 0 and not inside(a, b, c):
                b -= 1
            top[(a, c)] = b
    for (a, c), b in top.items():
        if b < 0 or top.get((a + 1, c), -1) >= b or top.get((a, c + 1), -1) >= b:
            continue
        ex, ez = lx[a] + 0.5, lz[c] + 0.5
        model.cube(bone, (base[0] - ex, base[1], base[2] - ez), (base[0] + ex, base[1] + ly[b] + 0.5, base[2] + ez),
                   material, name=name, **params)


def toothpick(model, bone, p0, p1, p, name="toothpick", **params):
    """A toothpick from p0 to p1: a light wooden stick, pointed at both ends (thinner tips, paler)."""
    p0, p1 = np.array(p0, dtype=float), np.array(p1, dtype=float)
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    rod(model, bone, p0 + 2 * u, p1 - 2 * u, stick(p), inflate=-0.1, name=name, **params)
    for end, inward in ((p0, u), (p1, -u)):
        rod(model, bone, end, end + 3 * inward, stick(p, tip=True), inflate=-0.3, name=f"{name}_tip", **params)


# --- materials ----------------------------------------------------------------------------------------------------

def chitin(p, seed=1):
    """The dark shell of an insect: lit on top, a few darker texels."""

    def paint(ctx):
        if ctx.normal[1] > 0.5:
            return p["chitin_light"]
        if ctx.normal[1] < -0.5:
            return p["chitin_dark"]
        return p["chitin"] if noise(*cell(ctx), seed) > 0.18 else p["chitin_dark"]

    return paint


def limb(p):
    """A thin limb: lit by the way its sides face, darker below."""

    def paint(ctx):
        if ctx.normal[1] > 0.45:
            return p["limb_light"]
        if ctx.normal[1] < -0.45:
            return p["chitin_dark"]
        return p["limb"]

    return paint


def stick(p, tip=False):
    """Light wood: lit on the sides facing up, a darker grain below, the end grain dark; paler at the tips."""

    def paint(ctx):
        if ctx.face in ("up", "down"):
            return p["wood_dark"]
        if tip:
            return p["wood_tip"] if ctx.normal[1] > -0.3 else p["wood"]
        if ctx.normal[1] > 0.3:
            return p["wood_light"]
        if ctx.normal[1] < -0.3:
            return p["wood_dark"]
        return p["wood"] if ctx.face in ("north", "west") else p["wood_light"]

    return paint


def metal(p):
    """The wire of the paperclip: grey, a bright line on its top."""

    def paint(ctx):
        if ctx.normal[1] > 0.3:
            return p["wire_light"]
        if ctx.normal[1] < -0.3:
            return p["wire_dark"]
        return p["wire"]

    return paint


def belted(p, base, y0, slope, half=1.0):
    """A cream belt painted around a body, tilted: its middle at y0 + slope * x."""

    def paint(ctx):
        x, y = ctx.model[0], ctx.model[1]
        d = y - (y0 + slope * x)
        if -half <= d < half and ctx.normal[1] > -0.5:
            if ctx.normal[1] > 0.5:
                return p["cream_light"]
            return p["cream"] if d >= -half + 0.9 else p["cream_dark"]
        return base(ctx)

    return paint


def plates(p, lines, colors=("red_shine", "red_light", "red", "red_dark", "red_line"), seed=4):
    """A shell of plates overlapping from the top down: a dark line at each height of `lines`, the plate under it
    shadowed for a texel, the top of each plate lit."""
    shine, light, base, dark, line = (p[c] for c in colors)

    def paint(ctx):
        x, y, z = cell(ctx)
        my = ctx.model[1]
        if ctx.normal[1] < -0.5:
            return dark
        if ctx.normal[1] > 0.5:
            return shine if noise(x, y, z, seed) > 0.7 else light
        for ly in lines:
            if ly - 0.5 <= my < ly + 0.5:
                return line
            if ly - 1.5 <= my < ly - 0.5:
                return dark
            if ly + 0.5 <= my < ly + 1.5:
                return base
        top = min((ly for ly in lines if ly > my), default=None)
        if top is not None and my > top - 3.5:
            return base
        return light if noise(x, y, z, seed + 1) > 0.25 else base

    return paint


def helmet(p, rim, colors=("red_shine", "red_light", "red", "red_dark", "red_line")):
    """A dome: its bottom row (below rim + 1) a dark rim, lit on top with a shine toward the front left."""
    shine, light, base, dark, line = (p[c] for c in colors)

    def paint(ctx):
        x, y, z = ctx.model
        if ctx.normal[1] < -0.5:
            return line
        if y < rim + 1:
            return dark
        if ctx.normal[1] > 0.5:
            c = ctx.cube
            middle = (np.array(c.frm) + np.array(c.to)) / 2
            return shine if (x - middle[0] + 1.5) ** 2 + (z - middle[2] + 1.5) ** 2 < 4.5 else light
        return base

    return paint


def painted(p, base, features):
    """Features painted on the front (north) of a head: features maps (x, y) of the model, rounded down, to a color
    name; the rest painted by base."""

    def paint(ctx):
        if ctx.normal[2] < -0.5:
            key = (int(math.floor(ctx.model[0])), int(math.floor(ctx.model[1])))
            if key in features:
                return p[features[key]]
        return base(ctx)

    return paint


def solid(color):
    return lambda ctx: color


# --- arms and weapons, posed by points -----------------------------------------------------------------------------

def rotation_between(a, b):
    """The smallest rotation turning the direction a into the direction b."""
    a = np.array(a, dtype=float) / np.linalg.norm(a)
    b = np.array(b, dtype=float) / np.linalg.norm(b)
    v = np.cross(a, b)
    c = float(a @ b)
    if c < -0.999999:
        axis = np.cross(a, [1, 0, 0])
        if np.linalg.norm(axis) < 1e-6:
            axis = np.cross(a, [0, 1, 0])
        axis /= np.linalg.norm(axis)
        return 2 * np.outer(axis, axis) - np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1 + c)


def rotation_frame(axis_rest, up_rest, axis, up):
    """The rotation turning axis_rest into axis, and up_rest (as far as it can) into up."""

    def basis(a, u):
        a = np.array(a, dtype=float) / np.linalg.norm(a)
        u = np.array(u, dtype=float) - (np.array(u, dtype=float) @ a) * a
        u /= np.linalg.norm(u)
        return np.column_stack([a, u, np.cross(a, u)])

    return basis(axis, up) @ basis(axis_rest, up_rest).T


def euler_anim(R, prev=None):
    """The animation rotation (degrees, as in Blockbench: x and y negated) of the rotation matrix R, the one of its two
    Euler solutions nearest to prev (unwrapped around it)."""
    y = -math.asin(max(-1.0, min(1.0, R[2, 0])))
    x = math.atan2(R[2, 1], R[2, 2])
    z = math.atan2(R[1, 0], R[0, 0])
    candidates = []
    for cx, cy, cz in ((x, y, z), (x + math.pi, math.pi - y, z + math.pi)):
        anim = np.array([-math.degrees(cx), -math.degrees(cy), math.degrees(cz)])
        if prev is not None:
            anim = anim - 360 * np.round((anim - np.array(prev)) / 360)
        else:
            anim = (anim + 180) % 360 - 180
        candidates.append(anim)
    best = min(candidates, key=lambda a: np.abs(a - (np.array(prev) if prev is not None else 0)).sum())
    assert np.allclose(kit.euler_matrix(*(best * [-1, -1, 1])), R, atol=1e-6)
    return [round(float(v), 2) for v in best]


def pose_at(model, anim, t):
    """The matrices of the bones at time t of an animation (linear between keyframes)."""
    data = kit.animation_json({"a": anim})["animations"]["a"]
    return kit.bone_matrices(model, kit.pose_from_animation(data, t))


def world(mats, bone, point):
    m, o = mats[bone]
    return m @ np.array(point, dtype=float) + o


def to_parent(model, mats, bone, point):
    """A point of the model, in the frame of the parent of `bone` at rest (where its pivot is given)."""
    parent = next(b for b in model.bones if b.name == bone).parent
    m, o = mats[parent.name]
    return np.linalg.solve(m, np.array(point, dtype=float) - o)


@dataclass
class Arm:
    upper: str
    fore: str
    shoulder: np.ndarray
    elbow: np.ndarray
    hand: np.ndarray
    a: float
    b: float
    pole: np.ndarray


def bend(shoulder, target, a, b, pole):
    """Two bones a and b long from the shoulder toward the target, the elbow toward the pole: (elbow, hand)."""
    d = target - shoulder
    dist = float(np.linalg.norm(d))
    dh = d / dist
    dist = min(max(dist, abs(a - b) + 0.05), a + b - 0.02)
    n = pole - (pole @ dh) * dh
    n /= np.linalg.norm(n)
    cos_a = (a * a + dist * dist - b * b) / (2 * a * dist)
    elbow = shoulder + a * (cos_a * dh + math.sqrt(max(0.0, 1 - cos_a * cos_a)) * n)
    return elbow, shoulder + dist * dh


def arm(model, parent, name, shoulder, hand, a, b, pole, p, claws=2):
    """A thin arm of two bones (`name` and its forearm `name`_fore) from the shoulder to the hand at rest, its elbow
    bent toward the pole; a knob for a hand and little claws."""
    shoulder, hand, pole = (np.array(v, dtype=float) for v in (shoulder, hand, pole))
    elbow, hand = bend(shoulder, hand, a, b, pole)
    upper = model.bone(name, tuple(shoulder), parent)
    fore = model.bone(f"{name}_fore", tuple(elbow), upper)
    paint = limb(p)
    rod(model, upper, shoulder, elbow, paint, inflate=-0.2, name=name)
    ex, ey, ez = elbow
    model.cube(upper, (ex - 0.5, ey - 0.5, ez - 0.5), (ex + 0.5, ey + 0.5, ez + 0.5), paint, name="elbow")
    rod(model, fore, elbow, hand, paint, inflate=-0.2, name=f"{name}_fore")
    hx, hy, hz = hand
    model.cube(fore, (hx - 0.5, hy - 0.5, hz - 0.5), (hx + 0.5, hy + 0.5, hz + 0.5), paint, inflate=0.15, name="hand")
    f = (hand - elbow) / np.linalg.norm(hand - elbow)
    side = np.cross(f, [0, 1, 0]) if abs(f[1]) < 0.9 else np.cross(f, [1, 0, 0])
    side /= np.linalg.norm(side)
    for k in range(claws):
        turn = (k - (claws - 1) / 2) * 70
        direction = math.cos(math.radians(turn)) * f + math.sin(math.radians(turn)) * side
        rod(model, fore, hand, hand + 1.8 * direction, solid(p["chitin_dark"]), inflate=-0.3, name="claw")
    return Arm(name, f"{name}_fore", shoulder, elbow, hand, a, b, pole)


def reach(model, anim, limb_, targets):
    """Rotation keyframes for the two bones of an arm so that its hand reaches each target: targets is a list of
    (time, target, easing), target a function of the bone matrices at that time giving a point of the model, or None
    for the arm at rest. The arm's parent must not move within the keys the targets are given for... it may: the
    pose of the parent at each time is read from the animation, which must already hold the keys of the other bones."""
    bones = anim["bones"]
    upper_keys, fore_keys = [], []
    prev_u = prev_f = None
    for t, target, easing in targets:
        if target is None:
            ru, rf = [0, 0, 0], [0, 0, 0]
        else:
            mats = pose_at(model, anim, t)
            goal = to_parent(model, mats, limb_.upper, target(mats))
            elbow, hand = bend(limb_.shoulder, goal, limb_.a, limb_.b, limb_.pole)
            Ru = rotation_between(limb_.elbow - limb_.shoulder, elbow - limb_.shoulder)
            Rf = rotation_between(limb_.hand - limb_.elbow, Ru.T @ (hand - elbow))
            ru, rf = euler_anim(Ru, prev_u), euler_anim(Rf, prev_f)
        prev_u, prev_f = ru, rf
        upper_keys.append((t, ru, easing))
        fore_keys.append((t, rf, easing))
    bones.setdefault(limb_.upper, {})["rotation"] = upper_keys
    bones.setdefault(limb_.fore, {})["rotation"] = fore_keys


def at(bone, point):
    """A target: a point of a bone, as it is posed."""
    return lambda mats: world(mats, bone, point)


def placed(pivot, axis_rest, frames, up_rest=None):
    """Rotation and position keyframes for a bone (a weapon, child of the body) from frames (time, point, direction[,
    up], easing): its pivot goes to the point, its axis_rest turns to the direction (both in the frame of the body at
    rest), its up_rest toward up if given. None for a point or a direction keeps the rest."""
    rotation, position = [], []
    prev = None
    pivot = np.array(pivot, dtype=float)
    for frame in frames:
        t, point, direction = frame[:3]
        easing = frame[-1]
        up = frame[3] if len(frame) > 4 else None
        if direction is None:
            r = [0, 0, 0]
        elif up is not None and up_rest is not None:
            r = euler_anim(rotation_frame(axis_rest, up_rest, direction, up), prev)
        else:
            r = euler_anim(rotation_between(axis_rest, direction), prev)
        prev = r
        offset = np.zeros(3) if point is None else np.array(point, dtype=float) - pivot
        rotation.append((t, r, easing))
        position.append((t, [round(-offset[0], 3), round(offset[1], 3), round(offset[2], 3)], easing))
    return {"rotation": rotation, "position": position}


def placed_in_world(model, anim, bone, pivot, axis_rest, frames, up_rest=None):
    """Like placed, the points and the directions given in the model (as the parent of the bone is posed by the keys
    already in the animation at each time), so that the bone keeps its place when the body turns."""
    converted = []
    for frame in frames:
        t, point, direction = frame[:3]
        if point is not None or direction is not None:
            mats = pose_at(model, anim, t)
            parent = next(b for b in model.bones if b.name == bone).parent
            m, o = mats[parent.name]
            if point is not None:
                point = np.linalg.solve(m, np.array(point, dtype=float) - o)
            if direction is not None:
                direction = np.linalg.solve(m, np.array(direction, dtype=float))
            if len(frame) > 4:
                frame = (t, point, direction, np.linalg.solve(m, np.array(frame[3], dtype=float))) + tuple(frame[4:])
            else:
                frame = (t, point, direction) + tuple(frame[3:])
        converted.append(frame)
    return placed(pivot, axis_rest, converted, up_rest)


def bounds(model, hidden_bones=()):
    """The size of the model at rest, in blocks, (height, width), without the bones only shown in spells."""
    hidden_ = {b.name for b in model.bones if b.name in hidden_bones}
    grown = True
    while grown:
        grown = False
        for b in model.bones:
            if b.parent and b.parent.name in hidden_ and b.name not in hidden_:
                hidden_.add(b.name)
                grown = True
    points = []
    for cube in model.cubes():
        if cube.bone.name in hidden_:
            continue
        rot = kit.euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            points.append(rot @ (corner - origin) + origin)
    points = np.array(points)
    size = points.max(0) - points.min(0)
    return points.max(0)[1] / 16, max(size[0], size[2]) / 16


def ease(frames):
    """The frames with an easing added at their end: none for the first, in and out for the others."""
    return [tuple(f) + (None if k == 0 else S,) for k, f in enumerate(frames)]


def hidden(model, bones, length):
    """Scale 0 for the whole animation, for the bones only shown in a spell."""
    return {b: {"scale": [(0, [0, 0, 0], None), (length, [0, 0, 0], None)]} for b in bones if pc.has(model, b)}


# --- the roarcher --------------------------------------------------------------------------------------------------

ROACH = {
    "chitin_light": rgb("#4d3f32"), "chitin": rgb("#2f271e"), "chitin_dark": rgb("#1c1712"),
    "limb_light": rgb("#4a3c30"), "limb": rgb("#2f271e"),
    "red_shine": rgb("#a63a26"), "red_light": rgb("#87281a"), "red": rgb("#681a11"), "red_dark": rgb("#47110b"),
    "red_line": rgb("#270a05"),
    "cream_light": rgb("#f8f0c4"), "cream": rgb("#ebe1aa"), "cream_dark": rgb("#c4b884"),
    "eye_white": rgb("#f6f3e6"), "eye_shade": rgb("#c9c2aa"),
    "wood_light": rgb("#e9b273"), "wood": rgb("#d39550"), "wood_dark": rgb("#a96d34"), "wood_tip": rgb("#f1cd9c"),
    "wire_light": rgb("#e2e2de"), "wire": rgb("#a6a6a2"), "wire_dark": rgb("#6a6c68"),
}

BOW_GRIP = (-12.5, 10.0, -1.5)  # the middle of the wire, held at rest on its left
BOW_STRING = 6.0  # from the wire to the string, toward the archer
BOW_HALF = 8.0  # from the grip to the knots
ARROW_LENGTH = 20
SPEAR_PIVOT = (9.5, 9.5, -2.5)
SPEAR_LENGTH = 22
QUIVER_TOP = (6.4, 20.0, 6.3)
# the first toothpick of the quiver (foot, top): the one pulled out of it after a shot
QUIVER_PICK = ((2.6, 3, 5.6), (7.5, 25, 6.5))


def bow(model, body, p):
    """Its bow, at rest on its left: a paperclip bent into a D, the wire away from the body, a cream band for its
    string toward it, tied to the ends of the wire; the string in two halves (drawn into a V), the arrow on it."""
    gx, gy, gz = BOW_GRIP
    bone = model.bone("bow", BOW_GRIP, body)
    wire = metal(p)
    sx = gx + BOW_STRING

    def q(dx, dy):
        return (gx + dx, gy + dy, gz)

    path = [q(BOW_STRING + 0.5, BOW_HALF + 2.5), q(BOW_STRING + 0.5, BOW_HALF), q(3, BOW_HALF), q(0, 5), q(0, -5),
            q(3, -BOW_HALF), q(BOW_STRING + 0.5, -BOW_HALF), q(BOW_STRING + 1.5, -BOW_HALF - 1)]
    chain(model, bone, path, wire, inflate=-0.2, name="wire", joint=wire, joint_inflate=-0.2)
    cream = lit(p["cream_light"], p["cream"], p["cream_dark"])
    for dy in (BOW_HALF, -BOW_HALF):
        model.cube(bone, (sx - 1, gy + dy - 1, gz - 1), (sx + 1, gy + dy + 1, gz + 1), cream, inflate=-0.15, name="knot")
    for name, dy in (("string_top", BOW_HALF), ("string_bottom", -BOW_HALF)):
        half = model.bone(name, (sx, gy + dy, gz), bone)
        rod(model, half, (sx, gy + dy, gz), (sx, gy, gz), cream, inflate=-0.1, name=name)
    arrow = model.bone("arrow", (sx, gy, gz), bone)
    toothpick(model, arrow, (sx + 1, gy, gz), (sx + 1 - ARROW_LENGTH, gy, gz), p, name="arrow")
    return bone


def roarcher():
    p = ROACH
    model = kit.Model("roarcher")
    root = model.bone("roarcher", (0, 0, 0))
    body = model.bone("body", (0, 4, 0.5), root)
    dark = chitin(p, 3)
    # stubby legs, clawed feet (children of the body: it hops)
    for name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 2.5
        leg = model.bone(name, (x, 4, 0.5), body)
        model.cube(leg, (x - 1, 1, -0.5), (x + 1, 4, 1.5), dark, name=name)
        model.cube(leg, (x - 1, 0, -2), (x + 1, 1, 2), dark, name="foot")
        for dx in (-0.5, 0.5):
            rod(model, leg, (x + dx, 0.5, -2), (x + dx * 2.5, 0.5, -3.8), solid(p["chitin_dark"]), inflate=-0.25,
                name="toe")
    # the round abdomen, the belt around it, the wing cases on its back
    pc.rounded(model, body, (0, 8, 0.5), (10, 9, 9), belted(p, chitin(p, 5), 6.6, 0.22), power=2.4, name="abdomen")
    pc.rounded(model, body, (0, 9, 3), (11, 9, 6), belted(p, plates(p, [8.5, 11.5]), 6.6, 0.22), power=2.6,
               name="wing_cases")
    # the head under its red helmet, white slit eyes peeking out under the brim
    head = model.bone("head", (0, 11.5, -0.5), body)
    # half moons cut flat by the brim, angry: the inner corner lower
    eyes = {}
    for side in (1, -1):
        for k in range(3):
            x = k + 1 if side == 1 else -k - 2
            eyes[(x, 12)] = "eye_white"
            if k == 1:
                eyes[(x, 11)] = "eye_shade"
    pc.rounded(model, head, (0, 12, -1.5), (9, 5, 7), painted(p, chitin(p, 7), eyes), power=3.0, name="face")
    dome(model, head, (0, 13, -0.5), (11, 4, 11), helmet(p, 13), power=2.3, name="helmet")
    # long antennae from the front of the helmet, a knob at their ends
    for name, side in (("antenna_left", -1), ("antenna_right", 1)):
        base = (side * 1.5, 16, -3.5)
        bone = model.bone(name, base, head)
        points = [base, (side * 2, 19.5, -4.5), (side * 3.5, 23, -4), (side * 5.5, 25, -2.5)]
        chain(model, bone, points, limb(p), inflate=-0.25, name=name, joint=limb(p), joint_inflate=-0.1)
        x, y, z = points[-1]
        model.cube(bone, (x - 0.5, y - 0.5, z - 0.5), (x + 0.5, y + 0.5, z + 0.5), solid(p["chitin_dark"]),
                   inflate=0.1, name="antenna_tip")
    # the quiver: a bundle of toothpicks tied on its back, on its right, leaning out
    quiver = model.bone("quiver", (4.5, 10, 6), body)
    tops = [QUIVER_PICK[1], (8.8, 24, 5.6), (6.3, 23.5, 7.6)]
    for k, (tx, ty, tz) in enumerate(tops):
        toothpick(model, quiver, (3.2 + 0.6 * k - 0.6, 3, 5.6 + 0.5 * (k % 2)), (tx, ty, tz), p, name="quiver_pick")
    cream = lit(p["cream_light"], p["cream"], p["cream_dark"])
    rod(model, quiver, (4.6, 10, 6.2), (4.9, 12, 6.4), cream, width=3, inflate=-0.25, name="quiver_strap")
    rod(model, quiver, (3.7, 5, 6.0), (3.9, 7, 6.2), cream, width=3, inflate=-0.35, name="quiver_strap")
    # the toothpick it holds like a spear on its right, its foot on the ground
    spear = model.bone("spear", SPEAR_PIVOT, body)
    sx, sy, sz = SPEAR_PIVOT
    toothpick(model, spear, (sx, 0, sz), (sx, SPEAR_LENGTH, sz), p, name="spear")
    bow(model, body, p)
    # four thin arms: the left ones on the wire of the bow, the right ones on the spear
    gx, gy, gz = BOW_GRIP
    arms = {
        "arm_left": arm(model, body, "arm_left", (-4, 11, -1.5), (gx, gy + 2.5, gz), 4.5, 5, (0, 1, 1.2), p),
        "arm_left_lower": arm(model, body, "arm_left_lower", (-4.5, 7.5, -1.5), (gx, gy - 3, gz), 4.5, 4.5,
                              (0, -1, 1.2), p),
        "arm_right": arm(model, body, "arm_right", (4, 11, -1.5), (sx, 13, sz), 4.5, 5, (0.3, 0.6, 1.2), p),
        "arm_right_lower": arm(model, body, "arm_right_lower", (4.5, 7.5, -1.5), (sx, 6.5, sz), 4, 4,
                               (0.2, -1, 1.2), p),
    }
    model.arms = arms
    return model


# --- its animations ------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone, -x raises it; positions: -z forward

RELEASES = {
    # the times the spells leave or land in their animations (the entity casts them 2 ticks later), and the lengths
    "roarcher": {"attack": (0.4, 1.0), "cast": (0.6, 1.5)},
}

ONLY_IN_SPELLS = ("arrow", "flame")


def hop(model, length, bounce, leg_swing, lean=0.0, sound="walk", sway=3.0, nod=3.0, free_arms=(), arm_swing=0.0):
    """A walk or a run in little hops, like the Vilinsekts in Dofus: the body bouncing twice a cycle, its legs
    swinging like a skip, the head nodding, the antennae waving; the arms holding nothing swinging."""
    h, q = length / 2, length / 4
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, bounce, 0], O), (length, [0, 0, 0], I)],
                 "rotation": [(0, [lean, 0, sway], None), (h, [lean, 0, -sway], S), (length, [lean, 0, sway], S)],
                 "scale": [(0, [1.06, 0.92, 1.06], None), (q, [0.97, 1.04, 0.97], O), (h, [1.06, 0.92, 1.06], I),
                           (3 * q, [0.97, 1.04, 0.97], O), (length, [1.06, 0.92, 1.06], I)]},
        "head": {"rotation": [(0, [nod, 0, 0], None), (q, [-nod, 0, 0], S), (h, [nod, 0, 0], S),
                              (3 * q, [-nod, 0, 0], S), (length, [nod, 0, 0], S)]},
        "leg_left": {"rotation": pc.swing(length, leg_swing, 0)},
        "leg_right": {"rotation": pc.swing(length, leg_swing, 0.5)},
        "antenna_left": {"rotation": pc.swing(length, 8, 0.5)},
        "antenna_right": {"rotation": pc.swing(length, 8, 0)},
        "quiver": {"rotation": pc.swing(length, 2, 0.5, axis=2)},
    }
    for k, name in enumerate(free_arms):
        bones[name] = {"rotation": pc.swing(length, arm_swing, 0.5 * (k % 2))}
    bones.update(hidden(model, ONLY_IN_SPELLS, length))
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, sound), (h, sound)], "bones": bones})


def idle(model, length=3.0, free_arms=()):
    L = length
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.3, 0], S), (L, [0, 0, 0], S)],
                 "scale": [(0, [1, 1, 1], None), (L / 2, [1.02, 0.98, 1.02], S), (L, [1, 1, 1], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.3, [-3, 10, 2], S), (L * 0.5, [-3, 10, 2], None),
                              (L * 0.8, [2, -8, -1], S), (L, [0, 0, 0], S)]},
        "antenna_left": {"rotation": [(0, [0, 0, 0], None), (L * 0.25, [-8, 0, 6], S), (L * 0.5, [4, 0, -3], S),
                                      (L * 0.75, [-5, 0, 2], S), (L, [0, 0, 0], S)]},
        "antenna_right": {"rotation": [(0, [0, 0, 0], None), (L * 0.2, [5, 0, 4], S), (L * 0.45, [-8, 0, -6], S),
                                       (L * 0.8, [3, 0, 2], S), (L, [0, 0, 0], S)]},
    }
    for k, name in enumerate(free_arms):
        bones[name] = {"rotation": pc.swing(L, 6, 0.5 * (k % 2), axis=2)}
    bones.update(hidden(model, ONLY_IN_SPELLS, L))
    return only(model, {"length": L, "loop": "loop", "bones": bones})


def stab(model, release, length):
    """Coup de cure-dent, like its AnimAttaque1: grabs its toothpick in both right hands, levels it, draws it back
    leaning back, then thrusts it forward and down at `release` (a flash of fire at its tip, from the entity), holds,
    and stands it up again."""
    grab, back, hold, retract = 0.14, release - 0.14, release + 0.18, release + 0.38
    anim = {"length": length, "loop": "once", "bones": {}}
    bones = anim["bones"]
    bones["body"] = {
        "rotation": ease([(0, [0, 0, 0]), (grab, [0, 8, 0]), (back, [-8, 22, 0]), (release, [10, -18, 0]),
                          (hold, [8, -14, 0]), (retract, [0, 4, 0]), (length, [0, 0, 0])]),
        "position": ease([(0, [0, 0, 0]), (back, [0, 0.4, 1.2]), (release, [0, -0.6, -2]), (hold, [0, -0.5, -1.8]),
                          (retract, [0, 0, 0]), (length, [0, 0, 0])])}
    bones["head"] = {"rotation": ease([(0, [0, 0, 0]), (back, [-6, -12, 0]), (release, [8, 10, 0]), (hold, [6, 8, 0]),
                                       (length, [0, 0, 0])])}
    bones["spear"] = placed(SPEAR_PIVOT, (0, 1, 0), ease([
        (0, None, None), (grab, (7.5, 9, -2), (0.1, 0.25, -1)), (back, (6.5, 9.5, 3.5), (-0.12, 0.08, -1)),
        (release, (3.5, 8, -6.5), (-0.2, -0.1, -1)), (hold, (3.5, 8, -6), (-0.2, -0.08, -1)),
        (retract, (8, 9.5, -2.5), (0.05, 1, -0.3)), (length, None, None)]))
    bones["antenna_left"] = {"rotation": ease([(0, [0, 0, 0]), (back, [-12, 0, 0]), (release, [18, 0, 0]),
                                               (release + 0.12, [-6, 0, 0]), (length, [0, 0, 0])])}
    bones["antenna_right"] = {"rotation": ease([(0, [0, 0, 0]), (back, [-12, 0, 0]), (release, [18, 0, 0]),
                                                (release + 0.12, [-6, 0, 0]), (length, [0, 0, 0])])}
    bones.update(hidden(model, ["arrow"], length))
    times = [0, grab, back, release, hold, retract, length]
    sx, sy, sz = SPEAR_PIVOT
    for name, point in (("arm_right", (sx, 13, sz)), ("arm_right_lower", (sx, 6.5, sz))):
        reach(model, anim, model.arms[name],
              ease([(t, None if t in (0, length) else at("spear", point)) for t in times]))
    return only(model, anim)


def shoot(model, release, length):
    """Tir de cure-dent, like its AnimAttaque0: raises its bow in front of it and brings the toothpick it holds like a
    spear onto it, its tip swung forward and down, nocks it on the string (the spear becomes the bone "arrow"), draws
    it back and looses it at `release` (the entity shoots its own toothpick then: the arrow vanishes), the string
    snapping back; then, its bow lowered, pulls a new toothpick out of its quiver over its right shoulder and stands it
    on the ground again, to always have one in hand."""
    lift, carry, nock, drawn = 0.14, 0.26, 0.34, release - 0.08
    after, lower = release + 0.16, release + 0.36
    fetch, pull, swing, plant = release + 0.32, release + 0.44, release + 0.58, release + 0.74
    draw = 4.0
    anim = {"length": length, "loop": "once", "bones": {}}
    bones = anim["bones"]
    gx, gy, gz = BOW_GRIP
    sx, sy, sz = SPEAR_PIVOT
    bones["body"] = {
        "rotation": ease([(0, [0, 0, 0]), (lift, [0, 4, 0]), (nock, [-2, 10, 0]), (drawn, [-5, 14, 0]),
                          (release, [-5, 14, 0]), (after, [-9, 12, 0]), (fetch, [0, -14, 0]), (pull, [-4, -16, 0]),
                          (swing, [0, -6, 0]), (plant, [0, 0, 0]), (length, [0, 0, 0])]),
        "position": ease([(0, [0, 0, 0]), (drawn, [0, 0, 0.6]), (release, [0, 0, 0.6]), (after, [0, 0, 1.2]),
                          (fetch, [0, 0, 0]), (length, [0, 0, 0])])}
    # the bow (placed in the model: straight ahead whatever the body does), the toothpick level at the release
    aim_grip = (-7, 11.5, -10)
    bones["bow"] = placed_in_world(model, anim, "bow", BOW_GRIP, (-1, 0, 0), ease([
        (0, None, None), (lift, (-10, 11, -6), (-0.7, 0, -0.7)), (nock, aim_grip, (0, 0, -1)),
        (drawn, aim_grip, (0, 0, -1)), (release, aim_grip, (0, 0, -1)), (after, (-7, 12, -9.5), (0, 0.12, -1)),
        (lower, (-9.5, 10.5, -6), (-0.6, -0.1, -0.8)), (fetch, None, None), (length, None, None)]))
    bones["head"] = {"rotation": ease([(0, [0, 0, 0]), (lift, [6, -10, 0]), (nock, [0, -8, 0]), (drawn, [4, -14, 4]),
                                       (release, [4, -14, 4]), (after, [-4, -10, 0]), (fetch, [-8, 30, 0]),
                                       (pull, [-10, 32, 0]), (swing, [-2, 10, 0]), (length, [0, 0, 0])])}
    # the string drawn into a V, the arrow back with it; both snap back at the release
    angle = math.degrees(math.atan2(draw, BOW_HALF))
    stretch = math.hypot(draw, BOW_HALF) / BOW_HALF
    for name, sign in (("string_top", 1), ("string_bottom", -1)):
        bones[name] = {
            "rotation": [(0, [0, 0, 0], None), (nock, [0, 0, 0], None), (drawn, [0, 0, sign * angle], S),
                         (release, [0, 0, sign * angle], None), (release + 0.04, [0, 0, -sign * angle * 0.35], O),
                         (release + 0.1, [0, 0, sign * angle * 0.15], S), (release + 0.16, [0, 0, 0], S)],
            "scale": [(0, [1, 1, 1], None), (nock, [1, 1, 1], None), (drawn, [1, stretch, 1], S),
                      (release, [1, stretch, 1], None), (release + 0.04, [1, 1, 1], O)]}
    # the spear nocked: the arrow in its place from then on, until the release
    bones["arrow"] = {
        "scale": [(0, [0, 0, 0], None), (nock, [0, 0, 0], None), (nock + 0.01, [1, 1, 1], None),
                  (release, [1, 1, 1], None), (release + 0.01, [0, 0, 0], None), (length, [0, 0, 0], None)],
        "position": [(0, [0, 0, 0], None), (nock, [0, 0, 0], None), (drawn, [-draw, 0, 0], S),
                     (release, [-draw, 0, 0], None), (release + 0.01, [0, 0, 0], None)]}
    # the quiver jolted as the new toothpick is pulled out of it
    bones["quiver"] = {"rotation": ease([(0, [0, 0, 0]), (fetch, [0, 0, 0]), (pull, [8, 0, -4]),
                                         (pull + 0.1, [-3, 0, 2]), (swing + 0.06, [0, 0, 0]), (length, [0, 0, 0])])}
    for name in ("antenna_left", "antenna_right"):
        bones[name] = {"rotation": ease([(0, [0, 0, 0]), (drawn, [-10, 0, 0]), (release, [-10, 0, 0]),
                                         (release + 0.08, [14, 0, 0]), (release + 0.2, [-5, 0, 0]), (length, [0, 0, 0])])}

    # the spear, in the model as it is posed: lying on the arrow as it is nocked (its middle on the middle of the
    # arrow), in the first toothpick of the quiver as the right hand gets there, pulled out of it along it
    def spear_on(mats, foot, top):
        foot, top = np.array(foot, dtype=float), np.array(top, dtype=float)
        u = (top - foot) / np.linalg.norm(top - foot)
        middle = (foot + top) / 2
        return middle + (sy - SPEAR_LENGTH / 2) * u, u

    # (where the arrow is in the bow at rest: it is scaled 0 until the nock)
    mats = pose_at(model, anim, nock)
    arrow_tail = world(mats, "bow", (gx + BOW_STRING + 1, gy, gz))
    arrow_tip = world(mats, "bow", (gx + BOW_STRING + 1 - ARROW_LENGTH, gy, gz))
    nocked, nocked_dir = spear_on(mats, arrow_tail, arrow_tip)
    mats = pose_at(model, anim, fetch)
    in_quiver, quiver_dir = spear_on(mats, world(mats, "quiver", QUIVER_PICK[0]), world(mats, "quiver", QUIVER_PICK[1]))
    # half way: the tip swung forward and down toward the bow, the foot still low on its right
    carried_dir = nocked_dir + np.array([0, 0.9, 0])
    carried = nocked + np.array([3, -1, 2])
    bones["spear"] = placed_in_world(model, anim, "spear", SPEAR_PIVOT, (0, 1, 0), ease([
        (0, None, None), (lift, (sx - 1, sy + 2, sz - 3), (-0.25, 0.9, -0.35)), (carry, carried, carried_dir),
        (nock, nocked, nocked_dir), (release, nocked, nocked_dir), (fetch, in_quiver, quiver_dir),
        (pull, in_quiver + 7 * quiver_dir, quiver_dir), (swing, (sx - 0.5, sy + 6, sz - 1.5), (-0.1, 1, -0.35)),
        (plant, None, None), (length, None, None)]))
    # shown in the right hands, then the arrow in its place; shown again as the hand pulls it out of the quiver
    bones["spear"]["scale"] = [(0, [1, 1, 1], None), (nock, [1, 1, 1], None), (nock + 0.01, [0, 0, 0], None),
                               (fetch - 0.01, [0, 0, 0], None), (fetch, [1, 1, 1], None), (length, [1, 1, 1], None)]

    nock_point = (gx + BOW_STRING, gy, gz)
    times = [0, lift, nock, drawn, release, after, lower, fetch, length]
    reach(model, anim, model.arms["arm_left"],
          ease([(t, None if t in (0, fetch, length) else at("bow", (gx, gy + 2.5, gz))) for t in times]))
    reach(model, anim, model.arms["arm_left_lower"],
          ease([(t, None if t in (0, fetch, length) else at("bow", (gx, gy - 3, gz))) for t in times]))
    # the right upper hand: the spear to the string, drawing it, letting go, to the quiver, the new one pulled out of
    # it, over its shoulder and down to its foot on the ground
    grip, top_grip = (sx, 13, sz), (sx, 18, sz)
    right = [(0, None), (lift, at("spear", grip)), (carry, at("spear", (sx, 5, sz))), (nock, at("arrow", nock_point)),
             (drawn, at("arrow", nock_point)), (release, at("arrow", nock_point)), (after, at("body", (5, 14, 4))),
             (fetch, at("spear", top_grip)), (pull, at("spear", top_grip)), (swing, at("spear", top_grip)),
             (plant, at("spear", grip)), (length, None)]
    reach(model, anim, model.arms["arm_right"], ease(right))
    # the right lower hand: lifting the spear with the upper one, free once it is on the bow, back on the new one
    lower_grip = (sx, 6.5, sz)
    reach(model, anim, model.arms["arm_right_lower"],
          ease([(0, None), (lift, at("spear", lower_grip)), (nock, None), (swing, None),
                (plant, at("spear", lower_grip)), (length, None)]))
    return only(model, anim)


def roarcher_animations(model):
    attack_release, attack_length = RELEASES["roarcher"]["attack"]
    cast_release, cast_length = RELEASES["roarcher"]["cast"]
    anims = {"animation.model.idle": idle(model),
             "animation.model.walk": hop(model, 0.5, 1.2, 25),
             "animation.model.run": hop(model, 0.34, 2.2, 40, lean=10, sound="run", sway=4, nod=5)}
    anims["animation.model.attack"] = stab(model, attack_release, attack_length)
    anims["animation.model.cast"] = shoot(model, cast_release, cast_length)
    poses = [("animation.model.attack", attack_release - 0.14), ("animation.model.attack", attack_release),
             ("animation.model.cast", 0.26), ("animation.model.cast", 0.34), ("animation.model.cast", cast_release),
             ("animation.model.cast", cast_release + 0.32), ("animation.model.cast", cast_release + 0.58)]
    return anims, poses


def release_points(model, anims):
    """Where the spells leave, in blocks from the feet: x to its right (+x in Blockbench), y up, z forward."""
    attack_release = RELEASES["roarcher"]["attack"][0]
    cast_release = RELEASES["roarcher"]["cast"][0]
    gx, gy, gz = BOW_GRIP
    sx, sy, sz = SPEAR_PIVOT
    attack = pose_at(model, anims["animation.model.attack"], attack_release)
    cast = pose_at(model, anims["animation.model.cast"], cast_release)
    return {
        "attack: tip of the toothpick": world(attack, "spear", (sx, 22, sz)),
        "cast: the bow (wire, where the toothpick leaves)": world(cast, "bow", (gx, gy, gz)),
        "cast: tip of the nocked toothpick": world(cast, "arrow", (gx + BOW_STRING + 1 - ARROW_LENGTH, gy, gz)),
    }


# --- previews and main ---------------------------------------------------------------------------------------------

def blocks(point):
    x, y, z = point
    return f"({x / 16:+.3f}, {y / 16:+.3f}, {-z / 16:+.3f})"


def final_sheet(model, anims, out, name, sprite_folder, scale, poses):
    """One picture: the model from the front three quarters (both sides) next to the Dofus sprite, and its key
    poses, labeled."""
    anim_file = kit.animation_json(anims)["animations"]
    rest = kit.pose_from_animation(anim_file["animation.model.idle"], 0)
    images = [kit.render(model, 210, 22, scale, rest), kit.render(model, 150, 22, scale, rest)]
    labels = ["front 3/4 (its left)", "front 3/4 (its right)"]
    ref = fam.sprite(sprite_folder, "1")
    factor = images[0].height / ref.height
    ref = ref.resize((max(1, int(ref.width * factor)), images[0].height), Image.LANCZOS)
    background = Image.new("RGBA", ref.size, (46, 52, 64, 255))
    background.alpha_composite(ref)
    images.append(background)
    labels.append("Dofus AnimStatique")
    images.append(kit.render(model, 35, 20, scale, rest))
    labels.append("back")
    for anim, t, azimuth in poses:
        images.append(kit.render(model, azimuth, 15, scale, kit.pose_from_animation(anim_file[anim], t)))
        labels.append(f"{anim.split('.')[-1]} {t:.2f}s")
    kit.sheet(images, 4, labels=labels).save(Path(out) / f"{name}_final.png")


def run(name, build, make_animations, sprite_folder, points=None, sheet_poses=(), preview_scale=12):
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    model = build()
    anims, poses = make_animations(model)
    height, width = bounds(model, ONLY_IN_SPELLS)
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, 128)
    mask = pc.glowmask(model)
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk, "
          f"{height:.2f} high, {width:.2f} wide" + (", glowmask" if mask else ""))
    if points:
        for label, point in points(model, anims).items():
            print(f"  {label}: {blocks(point)} blocks (x right, y up, z forward)")
    if args.preview:
        fam.preview(model, anims, args.preview, name, sprite_folder, preview_scale, attack_poses=poses)
        final_sheet(model, anims, args.preview, name, sprite_folder, preview_scale, sheet_poses)
    if args.no_export:
        return
    if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
        print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
    fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))
    glowmask = fam.ASSETS / f"textures/entity/mob/{name}_glowmask.png"
    if mask:
        mask.save(glowmask)


def main():
    attack_release = RELEASES["roarcher"]["attack"][0]
    cast_release = RELEASES["roarcher"]["cast"][0]
    run("roarcher", roarcher, roarcher_animations, "cafarcher", release_points, [
        ("animation.model.walk", 0.125, 210),
        ("animation.model.attack", attack_release - 0.14, 230), ("animation.model.attack", attack_release, 230),
        ("animation.model.cast", 0.14, 230), ("animation.model.cast", 0.26, 230), ("animation.model.cast", 0.34, 230),
        ("animation.model.cast", cast_release, 230), ("animation.model.cast", cast_release, 120),
        ("animation.model.cast", cast_release + 0.32, 120), ("animation.model.cast", cast_release + 0.44, 120),
        ("animation.model.cast", cast_release + 0.58, 230), ("animation.model.cast", cast_release + 0.74, 230),
    ])


if __name__ == "__main__":
    main()
