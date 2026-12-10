"""
The miliboowolf (Milimulou of Dofus 3, monster 159, bone 4946, look 120 %), the werewolf of the forest of Astrub, made
after the Dofus 3 sprites (dofus-tools/monstres/foret_astrub/milimulou) in the style of the field plants
(field_plants.py): one texel per unit, box UV, flat planes with cut out textures for the thin parts.

The big one of the forest: a hunched werewolf on two short bent legs, its back a huge mane of leaf-shaped tufts in
layers (each one two planes folded along its middle, so that it has some thickness), its head thrust forward and low in
front of it: a beige face in a ruff of russet spikes, two very long ears like horns, white pupil-less eyes slanting in
black rings (they glow, see the glowmask), a black nose, big irregular fangs, a russet beard; long arms ending in huge
beige paws with black claws, an olive patch of belly, a bushy tail.

Its limbs are posed by points: the rotations of the shoulder, the elbow and the wrist (the hip, the knee and the
ankle) are computed from where the hand (the foot) must be, see Limb, reach() and stand().

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/miliboowolf.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/miliboowolf.png (and miliboowolf_glowmask.png, its eyes)
- src/client/resources/assets/dofuscraft/geckolib/animations/miliboowolf.animation.json: idle, walk, run, attack
  (Déboyautage: raises its right fist behind its head and pounds the ground in front of it) and howl (Flair: draws
  itself up, then lunges and roars, its arms thrown behind, its eyes red); see RELEASES for when they leave
- <models folder>/miliboowolf.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/miliboowolf.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as pc
import roarcher as roa
import sacarid as vil
from gobball_family import CLEAR, I, S, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/foret_astrub")

keys, swing = fp.keys, pc.swing


# --- palette (sampled on the sprite) ------------------------------------------------------------------------------

WOLF = {
    "fur_hi": rgb("#b86c3a"), "fur_light": rgb("#a75f31"), "fur": rgb("#8c4921"), "fur_shade": rgb("#632f12"),
    "fur_dark": rgb("#52220a"), "fur_deep": rgb("#3c1806"),
    "skin_hi": rgb("#ecd499"), "skin_light": rgb("#dbc38e"), "skin": rgb("#ad926b"), "skin_shade": rgb("#9c7d52"),
    "skin_dark": rgb("#866c44"),
    "belly_light": rgb("#8a6c2a"), "belly": rgb("#7a5e22"), "belly_dark": rgb("#5c4518"),
    "black": rgb("#17120e"), "ring": rgb("#4a4138"), "shine": rgb("#6a625a"), "hollow": rgb("#4b4234"),
    "tooth": rgb("#ffffff"), "tooth_shade": rgb("#d9cdb4"), "gum": rgb("#7c5f3c"),
    "mouth": rgb("#33100a"), "tongue": rgb("#7a2a1c"),
    "eye": rgb("#ffffff"), "rage": rgb("#c81e1e"), "rage_light": rgb("#ff9a8c"),
}
P = WOLF


# --- frames: building turned limbs in their own axes -------------------------------------------------------------

def unit(v):
    v = np.array(v, dtype=float)
    return v / np.linalg.norm(v)


def euler_of(R):
    """The rotation of a cube (degrees, about x then y then z) of a rotation matrix."""
    y = -math.asin(max(-1.0, min(1.0, R[2, 0])))
    x, z = math.atan2(R[2, 1], R[2, 2]), math.atan2(R[1, 0], R[0, 0])
    return tuple(round(math.degrees(a), 2) for a in (x, y, z))


class Frame:
    """The axes of a limb: its origin in the model, and the direction of its -y (down) and of its front (-z). Cubes are
    given in these axes, the origin at 0, and painted by them too (see loc())."""

    def __init__(self, origin, R=None):
        self.origin = np.array(origin, dtype=float)
        self.R = np.eye(3) if R is None else R

    @staticmethod
    def hanging(origin, end, front=(0, 0, -1)):
        """A limb hanging from the origin to `end`."""
        up = -unit(np.array(end, dtype=float) - np.array(origin, dtype=float))
        back = np.array(front, dtype=float) * -1
        back = unit(back - (back @ up) * up)
        return Frame(origin, np.column_stack([np.cross(up, back), up, back]))

    def at(self, point):
        return self.origin + self.R @ np.array(point, dtype=float)

    def _turned(self, about, turn):
        about = np.array(about, dtype=float)
        R = self.R if turn is None else self.R @ kit.euler_matrix(*turn)
        place = np.round(self.at(about), 3)
        return about, place, (0, 0, 0) if np.allclose(R, np.eye(3)) else euler_of(R)

    def cube(self, model, bone, frm, to, paint, turn=None, about=(0, 0, 0), name="cube", **params):
        about, place, rotation = self._turned(about, turn)
        return model.cube(bone, place + np.array(frm) - about, place + np.array(to) - about, paint, rotation=rotation,
                          origin=tuple(place), name=name, anchor=tuple(about), **params)

    def rounded(self, model, bone, center, size, paint, power=2.4, turn=None, about=(0, 0, 0), name="body", **params):
        about, place, rotation = self._turned(about, turn)
        before = len(bone.cubes)
        pc.rounded(model, bone, tuple(place + np.array(center) - about), size, paint, power=power, name=name,
                   rotation=rotation, origin=tuple(place), anchor=tuple(about), **params)
        # the boxes of a turned volume share planes: each a hair smaller than the one before
        for k, cube in enumerate(bone.cubes[before:]):
            cube.inflate = -0.012 * k

    def blob(self, model, bone, center, size, paint, cut=1, turn=None, about=(0, 0, 0), name="body", **params):
        """A small volume, its edges cut by `cut` texels: three boxes."""
        half, center = np.array(size) / 2, np.array(center, dtype=float)
        for axis in range(3):
            h = half - cut
            h[axis] = half[axis]
            c = self.cube(model, bone, center - h, center + h, paint, turn=turn, about=about, name=name, **params)
            c.inflate = -0.012 * axis


MODEL = Frame((0, 0, 0))


def loc(ctx):
    """The position of the texel in the axes of its frame."""
    return ctx.local - np.array(ctx.cube.origin) + np.array(ctx.cube.params.get("anchor", (0, 0, 0)))


# --- materials ----------------------------------------------------------------------------------------------------

def zig(a, period, phase=0.0):
    """A zigzag of this period along a, from 0 to 1 and back."""
    t = ((a + phase) / period) % 1.0
    return 1 - abs(2 * t - 1)


def around(ctx, q):
    """How far around a limb the texel is (along its front and its sides)."""
    return q[0] if abs(ctx.normal[2]) > abs(ctx.normal[0]) else q[2]


def muscle(p, spots=(), base="fur_shade", under="fur_dark", belly=0):
    """A muscle in flat tones: `base`, darker below, with round lit spots (center, radius, color) in the axes of its
    frame; its front olive up to `belly` texels from its middle."""

    def paint(ctx):
        q = loc(ctx)
        for center, radius, color in spots:
            if np.linalg.norm((q - np.array(center)) / np.array(radius)) <= 1:
                return p[color]
        if belly and ctx.normal[2] < -0.5 and abs(q[0]) < belly:
            return p["belly"]
        return p[under] if ctx.normal[1] < -0.4 else p[base]

    return paint


def forearm(p, wrist):
    """A forearm hanging to y = wrist: russet, the beige of the paw climbing on it in spikes edged with dark fur."""

    def paint(ctx):
        q = loc(ctx)
        row = int(math.floor(q[1] - wrist))
        column = int(math.floor(around(ctx, q))) % 3
        spike = (1, 3, 2)[column]
        if row < spike:
            return p["skin"]
        if row < (3, 4, 3)[column]:
            return p["fur_shade"]
        return p["fur_light"] if ctx.normal[1] > -0.75 else p["fur"]

    return paint


def paw(p, light=True):
    """The beige of the paws in flat tones: lit above, shaded below (the feet a tone darker)."""
    tones = ("skin_hi", "skin_light", "skin") if light else ("skin_light", "skin", "skin_shade")

    def paint(ctx):
        n = ctx.normal[1]
        return p[tones[0] if n > 0.5 else tones[1] if n > -0.5 else tones[2]]

    return paint


def claw(p):
    """Black, a shine at its root above."""

    def paint(ctx):
        return p["shine"] if ctx.face == "up" and ctx.j == ctx.h - 1 else p["black"]

    return paint


def leaf(p, light="fur_light", base="fur", root="fur_shade", belly=0.5, dark=0.16):
    """Half a leaf-shaped tuft on a plane (x across from its fold, y along): narrow at its root, widest at `belly`,
    ending in a point one texel wide. One half lighter than the other, the root dark."""

    def paint(ctx):
        c = ctx.cube
        q = ctx.local - np.array(c.origin)
        length = c.to[1] - c.frm[1]
        half = c.to[0] - c.frm[0]
        t = q[1] / length
        wide = 0.6 + 0.8 * t / belly if t < belly else (1 - t) / (1 - belly)
        # the last texel of the point on one half only
        a, edge = abs(q[0]) / half, min(1, wide) + (0.08 if q[0] > 0 else 0.0)
        if a > edge:
            return CLEAR
        # the shaded half is edged with dark, to stand out from the tufts under it
        if t < dark or (q[0] < 0 and a + 1 / half > edge and half > 2):
            return p[root]
        return p[light] if q[0] > 0 else p[base]

    return paint


def tuft(model, bone, root, direction, normal, length, half, paint, fold=28, name="tuft"):
    """A leaf-shaped tuft from `root` toward `direction`: two planes folded along its middle, falling away from
    `normal` (out of the fur)."""
    d = unit(direction)
    n = np.array(normal, dtype=float)
    n = unit(n - (n @ d) * d)
    # the painted side of a flat plane is its north one: it faces out
    R = np.column_stack([np.cross(d, -n), d, -n])
    root = tuple(np.round(np.array(root, dtype=float), 3))
    for side in (1, -1):
        turned = R @ kit.euler_matrix(0, -side * fold, 0)
        model.cube(bone, root, (root[0] + side * half, root[1] + length, root[2]), paint, rotation=euler_of(turned),
                   origin=root, name=name)


def pelt(p):
    """The fur under the tufts: dark, the gaps between them."""
    return lambda ctx: p["fur_shade"] if ctx.normal[1] > 0.5 else p["fur_dark"]


def torso(p):
    """The trunk, hanging from its chest to its hips: dark fur, the olive belly on its front."""

    def paint(ctx):
        q = loc(ctx)
        if ctx.normal[2] < 0.35 and q[2] < 0.5:
            r = math.hypot(q[0] / 4.2, (q[1] + 7) / 6.5)
            if r <= 1:
                if abs(q[0]) < 0.6 and -10 < q[1] < -3:
                    return p["belly_dark"]
                return p["belly_light"] if q[0] > 0 and r < 0.8 else p["belly"]
        return p["fur_dark"] if ctx.normal[1] < -0.4 or abs(q[0]) < 3 else p["fur_shade"]

    return paint


def skull(p):
    """The head: the beige face, darker between the eyes; russet behind, the beige ending in spikes on the cheeks."""

    def paint(ctx):
        x, y, z = loc(ctx)
        if ctx.normal[1] < -0.5:
            return p["skin_shade"]
        if ctx.normal[2] < -0.5:
            return p["skin_shade"] if abs(x) < 1 and y < 24 else p["skin"] if abs(x) < 2 or y < 19 else p["skin_light"]
        # the sides: the beige ends in spikes
        if z < -9.5 + 2.6 * zig(y, 3.0):
            return p["skin_light"]
        return p["fur_light"]

    return paint


def throat(p):
    """The neck: dark fur, the back of the mouth dark red on its front."""

    def paint(ctx):
        x, y, z = loc(ctx)
        if ctx.face == "north":
            return p["mouth"] if abs(x) < 2.5 and y > 14.5 else p["fur_shade"]
        return p["fur_shade"]

    return paint


def forehead(p, width, height):
    """The slanting forehead: a beige peak climbing between the ears, russet on both sides."""

    def paint(ctx):
        x, y, z = loc(ctx)
        if ctx.normal[2] < 0 and abs(ctx.normal[0]) < 0.5 and ctx.face in ("north", "up"):
            if abs(x) <= width / 2 * (1 - y / height) + 0.8 and ctx.face == "north":
                return p["skin"] if y < 1 and abs(x) < 2 else p["skin_hi"]
        return p["fur_light"] if ctx.face == "north" else p["fur"]

    return paint


def muzzle(p):
    """The muzzle: lit above, its cheeks in two tones, the lip shaded."""

    def paint(ctx):
        x, y, z = loc(ctx)
        if ctx.normal[1] < -0.5:
            return p["mouth"]
        if ctx.normal[1] > 0.5:
            return p["skin_hi"]
        if y < 17.5:
            return p["skin_shade"]
        return p["skin_light"] if z < -13 - (21 - y) * 0.6 else p["skin"]

    return paint


def nose(p):
    def paint(ctx):
        if ctx.face == "up" and ctx.i == ctx.w - 1 and ctx.j == 0:
            return p["skin"]
        if ctx.face == "north" and ctx.i == 1 and ctx.j == ctx.h - 2:
            return p["shine"]
        return p["black"]

    return paint


def teeth(p, rows, flip=False):
    """Teeth cut out of a flat plane, drawn by rows from the top: T a tooth, t its shaded side, g the gum, . nothing.
    flip reads the columns from the other end."""
    colors = {"T": p["tooth"], "t": p["tooth_shade"], "g": p["gum"]}

    def paint(ctx):
        i = ctx.w - 1 - ctx.i if flip else ctx.i
        key = rows[min(ctx.j, len(rows) - 1)]
        key = key[min(i, len(key) - 1)]
        return CLEAR if key == "." else colors[key]

    return paint


def fang(p):
    def paint(ctx):
        return p["tooth_shade"] if ctx.normal[0] * ctx.cube.params["side"] < -0.5 or ctx.face == "down" else p["tooth"]

    return paint


def jawbone(p):
    """The lower jaw: the mouth dark red with its tongue inside, the gum beige, the russet beard below."""

    def paint(ctx):
        x, y, z = loc(ctx)
        if ctx.face == "up":
            return p["tongue"] if abs(x) < 1.5 and z > -7 else p["mouth"]
        if ctx.face == "down":
            return p["fur_shade"]
        return p["skin_shade"] if ctx.j == 0 else p["fur"]

    return paint


def fringe(p, points, light="fur_light", base="fur"):
    """The beard: pointed locks hanging from a flat plane, each (position, length, half width)."""

    def paint(ctx):
        c = ctx.cube
        axis = 2 if abs(c.to[0] - c.frm[0]) < 1e-6 else 0
        a, d = ctx.local[axis] - c.frm[axis], c.to[1] - ctx.local[1]
        for k, (position, length, half) in enumerate(points):
            if d < length and abs(a - position) <= half * (1 - d / length) + 0.3:
                return p[light] if k % 2 else p[base]
        return p[base] if d < 1 else CLEAR

    return paint


def ear(p):
    """Half an ear, folded along its middle: a long blade, widest low. The outer half lit, the inner one shaded, the
    hollow of the ear dark along the fold."""

    def paint(ctx):
        c = ctx.cube
        q = ctx.local - np.array(c.origin)
        length, half = c.to[1] - c.frm[1], c.to[0] - c.frm[0]
        t, a = q[1] / length, abs(q[0])
        wide = 0.8 + 0.2 * t / 0.2 if t < 0.2 else ((1 - t) / 0.8) ** 0.8
        outer = c.params["outer"]
        if a / half > wide + 0.06 or (not outer and t > 0.8):
            return CLEAR
        if a < 1 and 0.12 < t < 0.55 and not outer:
            return p["hollow"]
        if outer:
            return p["skin_shade"] if t < 0.12 else p["skin_hi"] if a < 1 or t > 0.55 else p["skin_light"]
        return p["skin_shade"] if t < 0.75 else p["skin"]

    return paint


# the eye, four rows from the outer corner to the inner one: the ring, and the white glowing in it
EYE = ["KKK..", "KWWKK", "KWWWK", ".KKK."]


def eye_map(rows, colors, side, other=CLEAR):
    """A drawing on the front of an eye, in the axes of its frame (its columns from the outer corner to the inner one);
    the other faces painted `other`."""

    def paint(ctx):
        if ctx.face != "north":
            return other
        x, y, _ = loc(ctx)
        key = rows[int(math.floor(2 - y))][int(math.floor(2.5 - x * side))]
        return colors.get(key, other)

    return paint


def spikes(p):
    """Two beige spikes on a cheek, side by side, pointing out."""

    def paint(ctx):
        c = ctx.cube
        q = ctx.local - np.array(c.origin)
        a, row = abs(q[0]), int(math.floor(c.to[1] - ctx.local[1]))
        length = (3, 4, 3, 4, 2)[row]
        if a > length:
            return CLEAR
        return p["skin_hi"] if row in (1, 3) else p["skin_light"]

    return paint


def brush(p, center):
    """The tail: dark, with lighter strokes following it to its tip."""

    def paint(ctx):
        q = loc(ctx) - np.array(center)
        if ctx.normal[1] < -0.6:
            return p["fur_dark"]
        s = q[2] * 0.5 + abs(q[0] if abs(ctx.normal[0]) < 0.5 else q[1]) * 1.0
        return p["fur"] if 1.2 < (s + 20) % 4 < 2.9 else p["fur_shade"] if (s + 20) % 4 < 2 else p["fur_dark"]

    return paint


# --- the miliboowolf ----------------------------------------------------------------------------------------------

HIPS = (0, 12.5, 4)
SHOULDER, ELBOW, WRIST = (7.5, 22.0, -2.0), (10.0, 16.0, 1.5), (9.5, 11.5, -4.0)  # of its right arm, at +x
HIP, KNEE, ANKLE = (4.5, 12.0, 4.0), (5.5, 8.0, -2.4), (5.5, 3.0, 2.0)
HEAD = (0, 22, -6)
MANE, MANE_RADIUS, MANE_TILT = (0, 23, 1.5), (7.5, 6.5, 8.5), 14


def mirrored(point, side):
    return (point[0] * side, point[1], point[2])


def arm(model, body, p, name, side):
    shoulder, elbow, wrist = (mirrored(v, side) for v in (SHOULDER, ELBOW, WRIST))
    upper = model.bone(f"arm_{name}", shoulder, body)
    fore = model.bone(f"forearm_{name}", elbow, upper)
    hand = model.bone(f"hand_{name}", wrist, fore)
    f = Frame.hanging(shoulder, elbow)
    spots = muscle(p, [((side * 2.5, -1.5, -1), (3.2, 3.1, 3.2), "fur_light"), ((side * 2.5, -6.5, -1), (3, 1.7, 3.2), "fur_light")],
                   base="fur")
    f.blob(model, upper, (side * 0.5, -3.5, 0), (6, 9, 6), spots, name=f"arm_{name}")
    f = Frame.hanging(elbow, wrist)
    length = float(np.linalg.norm(np.subtract(wrist, elbow)))
    f.blob(model, fore, (0, -length / 2 + 0.25, 0), (6, 8, 6), forearm(p, -length / 2 - 3.75), name=f"forearm_{name}")
    # the paw: a big palm, three fingers and a thumb, hooked claws; the fingers fold under it into a fist
    f = Frame(wrist, kit.euler_matrix(-32, 0, 0))
    skin = paw(p)
    f.blob(model, hand, (0, 0, -2), (6, 5, 6), skin, name="paw")
    fingers = model.bone(f"fingers_{name}", tuple(f.at((0, -0.5, -4.5))), hand)
    for k, (x, yaw) in enumerate(((-2, 14), (0, 0), (2, -14))):
        reach = 1 if k == 1 else 0
        f.cube(model, fingers, (x - 1, -1.5, -7.5 - reach), (x + 1, 0.5, -4.5 - reach), skin, turn=(-28, yaw, 0),
               about=(x, 0, -4.5), name="finger")
        f.cube(model, fingers, (x - 0.5, -1.2, -9.5 - reach), (x + 0.5, -0.2, -7.5 - reach), claw(p), turn=(-40, yaw, 0),
               about=(x, 0, -4.5), name="claw")
    thumb = model.bone(f"thumb_{name}", tuple(f.at((-side * 3, 0, -2))), hand)
    f.cube(model, thumb, (-side * 3 - 1, -1.5, -5), (-side * 3 + 1, 0.5, -2), skin, turn=(-35, side * 25, 0),
           about=(-side * 3, 0, -2), name="thumb")
    f.cube(model, thumb, (-side * 3 - 0.5, -1.2, -7), (-side * 3 + 0.5, -0.2, -5), claw(p), turn=(-45, side * 25, 0),
           about=(-side * 3, 0, -2), name="claw")


def leg(model, root, p, name, side):
    hip, knee, ankle = (mirrored(v, side) for v in (HIP, KNEE, ANKLE))
    thigh = model.bone(f"leg_{name}", hip, root)
    shin = model.bone(f"shin_{name}", knee, thigh)
    foot = model.bone(f"foot_{name}", ankle, shin)
    f = Frame.hanging(hip, knee)
    f.blob(model, thigh, (0, -3.2, 0), (6, 9, 6), muscle(p, [((side * 2.5, -3.2, -1.5), (3, 2.9, 3), "fur_light"),
                                                             ((0, -7.5, -1), (2.4, 2, 2.6), "fur_hi")], base="fur_shade"),
           name=f"leg_{name}")
    f = Frame.hanging(knee, ankle)
    f.cube(model, shin, (-1.5, -6, -1.5), (1.5, -1, 1.5), muscle(p, base="fur_shade", under="fur_dark"), name=f"shin_{name}")
    # a long beige foot, flat on the ground: the heel, then three big toes
    f = Frame((ankle[0], 0, 0))
    skin = paw(p, light=False)
    f.cube(model, foot, (-1.5, 1.0, -1), (1.5, 4.0, 4), skin, turn=(14, 0, 0), about=(0, 1, 0), name="heel",
           inflate=-0.02)
    f.cube(model, foot, (-2.5, 0.02, -2), (2.5, 2.02, 2), skin, name="sole")
    for x, yaw, reach in ((-2, 16, 0), (0, 0, 1), (2, -16, 0)):
        f.cube(model, foot, (x - 1, 0.04, -4 - reach), (x + 1, 2.04 + reach, -1 - reach), skin, turn=(0, yaw, 0),
               about=(x, 0, -1), name="toe", inflate=-0.03 * (1 - reach))
        f.cube(model, foot, (x - 0.5, 0.06, -5.6 - reach), (x + 0.5, 1.06 + reach, -3.6 - reach), claw(p),
               turn=(0, yaw, 0), about=(x, 0, -1), name="claw")


def face(model, body, p):
    """Its head: the skull, the slanting forehead, the muzzle and its fangs, the jaw, the eyes, the ears, and the ruff
    behind them."""
    head = model.bone("head", HEAD, body)
    f = Frame((0, 1, 0))
    f.blob(model, head, (0, 21.5, -9.5), (10, 7, 6), skull(p), name="skull")
    f.cube(model, head, (-3.5, 13.5, -9.8), (3.5, 21.5, -2.8), throat(p), name="neck")
    slope = Frame((0, 25, -12.2), kit.euler_matrix(36, 0, 0))
    slope.cube(model, head, (-4, 0, 0), (4, 6, 4), forehead(p, 8, 6), name="forehead")
    f.blob(model, head, (0, 18.5, -14), (6, 4, 8), muzzle(p), name="muzzle")
    f.cube(model, head, (-1.5, 19.3, -16.5), (1.5, 21.3, -11.5), muzzle(p), name="bridge")
    f.cube(model, head, (-2, 19.6, -19), (2, 21.6, -16), nose(p), name="nose")
    f.cube(model, head, (-1, 18.6, -18.8), (1, 19.6, -16.8), nose(p), name="nose_tip")
    # two beige spikes of fur on each cheek
    for side in (1, -1):
        f.cube(model, head, (side * 4.9, 17, -10), (side * 8.9, 22, -10), spikes(p), turn=(0, -side * 52, side * 6),
               about=(side * 4.9, 19, -10), name="cheek")
    # the upper teeth, and the two long fangs in front
    for side in (1, -1):
        f.cube(model, head, (side * 2.7, 14.9, -16.5), (side * 2.7, 16.9, -10.5), teeth(p, ["TTgTgT", "T.gT.."], flip=side > 0),
               name="teeth")
        f.cube(model, head, (side * 2 - 1, 14, -17.8), (side * 2 + 1, 17, -16.8), fang(p), turn=(0, 0, side * 5),
               about=(side * 2, 17, -17.3), name="fang", side=side, inflate=-0.12)
        f.cube(model, head, (side * 2 - 0.5, 12, -17.7), (side * 2 + 0.5, 14, -16.7), fang(p), turn=(0, 0, side * 5),
               about=(side * 2, 17, -17.3), name="fang_tip", side=side)
    f.cube(model, head, (-1, 14.9, -17.4), (1, 16.9, -17.4), teeth(p, ["Tt", "T."]), name="teeth")
    # the jaw, hanging open
    jaw = model.bone("jaw", (0, 18.5, -8.5), head)
    j = Frame((0, 18.5, -8.5), kit.euler_matrix(-9, 0, 0))
    j.cube(model, jaw, (-3, -4, -7.5), (3, -2, 1.5), jawbone(p), name="jaw")
    for side in (1, -1):
        j.cube(model, jaw, (side * 2.6, -2.5, -7), (side * 2.6, -0.5, -1), teeth(p, ["T..T..", "T.TT.T"], flip=side > 0),
               name="teeth")
        j.cube(model, jaw, (side * 3.05, -7, -7), (side * 3.05, -3, 1),
               fringe(p, [(1.2, 2.8, 1.3), (3.6, 1.8, 1.3), (6.2, 2.6, 1.6)]), name="beard")
    j.cube(model, jaw, (-2, -2.5, -7.2), (2, -0.5, -7.2), teeth(p, ["T..T", "Tt.T"]), name="teeth")
    j.cube(model, jaw, (-3, -8, -7.55), (3, -3, -7.55), fringe(p, [(1.4, 2.6, 1.5), (3.4, 4.2, 1.6), (5.2, 2.2, 1)]), name="beard")
    # the eyes: black rings, the white slash slanting down to the nose glowing on them; the red eyes of its roar wait
    # inside the rings
    rage = model.bone("eyes_rage", (0, 23, -12), head)
    for side in (1, -1):
        e = Frame((side * 3.6, 23.4, -12.7), kit.euler_matrix(0, -side * 24, side * 10))
        ring = eye_map(EYE, {"K": p["black"]}, side, p["black"])
        # the ring is three boxes, to be round: its two middle rows, then the one above (outward) and the one below
        outer = (0, 2.5) if side > 0 else (-2.5, 0)
        for k, (x0, x1, y0, y1) in enumerate(((-2.5, 2.5, -1, 1), (outer[0] - 0.5 * (side > 0), outer[1] + 0.5 * (side < 0), 1, 2),
                                              (-1.5, 1.5, -2, -1))):
            e.cube(model, head, (x0, y0, -0.6), (x1, y1, 0.4), ring, name="eye_ring")
        e.cube(model, head, (-2.5, -1, -0.64), (2.5, 1, -0.64), eye_map(EYE, {"W": p["eye"]}, side), name="eye", glow=True)
        e.cube(model, rage, (-2.5, -1, -0.3), (2.5, 1, -0.3),
               eye_map([".RRR.", "RWWRR", "RRWWR", ".RRR."], {"R": p["rage"], "W": p["rage_light"]}, side), name="eye_rage",
               glow=True)
    # the ears: long blades folded along their middle, opening forward
    for name, side in (("ear_left", -1), ("ear_right", 1)):
        base = (side * 4.2, 24.2, -8.5)
        bone = model.bone(name, base, head)
        d = unit((side * 0.2, 1, 0.02))
        for half in (1, -1):
            n = unit(np.array((0, 0, -1)) - (np.array((0, 0, -1)) @ d) * d)
            R = np.column_stack([np.cross(d, -n), d, -n]) @ kit.euler_matrix(0, half * 38, 0)
            model.cube(bone, base, (base[0] + half * 2, base[1] + 13, base[2]), ear(p), rotation=euler_of(R), origin=base,
                       name=name, outer=half == side)
    # the ruff around its face: russet tufts spreading behind its cheeks
    light = leaf(p)
    for angle, length in ((38, 8), (74, 9), (110, 10), (146, 9)):
        for side in (1, -1):
            r = math.radians(angle) * side
            radial = np.array([math.sin(r), math.cos(r), 0])
            tuft(model, head, np.array([0, 21.5, -6.6 + 0.01 * angle]) + radial * 3.5, radial + (0, 0, 0.42), radial * 0.45 + (0, 0, -1), length, 3,
                 light, name="ruff")
    return head


def mane(model, body, p):
    """The mane: a dome of fur over its back, and rows of tufts lying on it like tiles, their tips lifted, flowing back
    from its head and falling behind."""
    bone = model.bone("mane", (0, 20, 3), body)
    center, radius = np.array(MANE, dtype=float), np.array(MANE_RADIUS, dtype=float)
    # the dome, lower behind
    dome = Frame(MANE, kit.euler_matrix(MANE_TILT, 0, 0))
    for k, size in enumerate(((13, 8, 9), (9, 11, 8), (10, 8, 12), (6, 9, 13))):
        half = np.array(size) / 2
        dome.cube(model, bone, -half, half, pelt(p), name="mane", inflate=-0.012 * k)
    light, deep = leaf(p), leaf(p, "fur_light", "fur", "fur_dark")
    # the rows, from the head to the back: where they are on the dome, the angles of their tufts from the top, how much
    # these are lifted, their length and half width
    rows = ((-42, (0, 42), 44, 7, 3, light), (-18, (0, 38, 78), 34, 9, 4, deep), (10, (20, 62, 104), 32, 10, 4, light),
            (36, (0, 46, 92), 32, 10, 4, deep), (60, (60, 125, 180), 26, 9, 4, light))
    for along, angles, lift, length, half, paint in rows:
        t, lift = math.radians(along), math.radians(lift)
        for angle in angles:
            for side in ((1, -1) if angle % 180 else (1,)):
                r = math.radians(angle) * side
                spot = np.array([math.sin(r) * math.cos(t), math.cos(r) * math.cos(t), math.sin(t)]) * radius
                n = unit(spot / radius ** 2)
                flow = np.array([0.15 * math.sin(r), -0.35, 1.0])
                flow = unit(flow - (flow @ n) * n)
                d = flow * math.cos(lift) + n * math.sin(lift)
                tuft(model, bone, dome.at(spot - n * 0.8), dome.R @ d, dome.R @ n, length, half, paint)
    return bone


def tail(model, body, p):
    bone = model.bone("tail", (0, 12, 7), body)
    f = Frame.hanging((0, 12, 6.5), (0, 6.5, 11.5))
    f.cube(model, bone, (-1.5, -7, -1.5), (1.5, 0, 1.5), muscle(p, base="fur"), name="tail")
    tip = model.bone("tail_tip", (0, 6.5, 11), bone)
    f = Frame((0, 6, 14), kit.euler_matrix(-22, 0, 0))
    f.blob(model, tip, (0, 0, 0), (6, 6, 8), brush(p, (0, 0, 0)), name="brush")
    end = f.at((0, 0, 0))
    for x, y, d, n in ((0, 2, (0, 0.75, 1), (0, 1, 0)), (2, 0, (0.4, 0.35, 1), (1, 0.4, 0)), (-2, 0, (-0.4, 0.35, 1), (-1, 0.4, 0)),
                       (0, -2, (0, 0.05, 1), (0, -1, 0))):
        tuft(model, tip, end + np.array([x, y, 0]), d, n, 9, 3, leaf(p, "fur_light", "fur", "fur_dark"), name="tail_tuft")


def miliboowolf():
    p = WOLF
    model, root = fp.frame("miliboowolf")
    for name, side in (("left", -1), ("right", 1)):
        leg(model, root, p, name, side)
    body = model.bone("body", HIPS, root)
    MODEL.blob(model, body, (0, 12, 4.5), (10, 7, 8), muscle(p, [((0, 12, 9), (5, 2.6, 3), "fur")], belly=3), name="hips")
    f = Frame.hanging((0, 22, -1.5), (0, 11, 3.5))
    f.blob(model, body, (0, -4.5, 0.5), (11, 14, 10), torso(p), cut=2, name="torso")
    mane(model, body, p)
    face(model, body, p)
    for name, side in (("left", -1), ("right", 1)):
        arm(model, body, p, name, side)
    tail(model, body, p)
    return model


# --- limbs posed by points ----------------------------------------------------------------------------------------

PAW_REST = kit.euler_matrix(-32, 0, 0)


class Limb:
    """An arm or a leg: its three bones, their pivots at rest, and its parent bone."""

    def __init__(self, names, pivots, parent):
        self.names, self.parent = names, parent
        self.a, self.b, self.c = (np.array(v, dtype=float) for v in pivots)
        self.upper, self.lower = np.linalg.norm(self.b - self.a), np.linalg.norm(self.c - self.b)
        self.hinge = np.cross(self.b - self.a, self.c - self.b)

    def solve(self, goal, end, pole, shift, before):
        """The animation rotations of the three bones so that the end pivot is at `goal`, turned by the rotation `end`,
        the elbow (the knee) toward the pole, all in the axes of the parent bone; shift: how far the first bone is
        moved by its own position keys; before: the rotations of the keyframe before, to turn the short way."""
        start = self.a + shift
        bend, reached = roa.bend(start, np.array(goal, dtype=float), self.upper, self.lower, np.array(pole, dtype=float))
        hinge = np.cross(bend - start, reached - bend)
        upper = roa.rotation_frame(self.b - self.a, self.hinge, bend - start, hinge)
        lower = roa.rotation_frame(self.c - self.b, self.hinge, reached - bend, hinge)
        turns = (upper, upper.T @ lower, lower.T @ end)
        return [roa.euler_anim(R, b) for R, b in zip(turns, before or (None, None, None))]


def limbs():
    result = {}
    for name, side in (("left", -1), ("right", 1)):
        result[f"arm_{name}"] = Limb((f"arm_{name}", f"forearm_{name}", f"hand_{name}"),
                                     [mirrored(v, side) for v in (SHOULDER, ELBOW, WRIST)], "body")
        result[f"leg_{name}"] = Limb((f"leg_{name}", f"shin_{name}", f"foot_{name}"),
                                     [mirrored(v, side) for v in (HIP, KNEE, ANKLE)], "miliboowolf")
    return result


LIMBS = limbs()


def pointing(direction, up):
    """The rotation of a paw whose fingers point to `direction`, its back turned to `up`."""
    return roa.rotation_frame(PAW_REST @ (0, 0, -1), PAW_REST @ (0, 1, 0), direction, up)


def reach(model, anim, name, frames):
    """Keyframes for an arm: frames of (time, where its wrist is, where its fingers point, where the back of its paw is
    turned, where its elbow goes, "body" or "ground", easing). Points and directions turn with the body, or are fixed
    on the ground. The keys of the body must already be in the animation."""
    limb = LIMBS[name]
    out, before = [[], [], []], None
    for t, wrist, direction, up, pole, space, easing in frames:
        wrist, end, pole = np.array(wrist, dtype=float), pointing(direction, up), np.array(pole, dtype=float)
        if space == "ground":
            m, o = roa.pose_at(model, anim, t)["body"]
            wrist, end, pole = m.T @ (wrist - o), m.T @ end, m.T @ pole
        before = limb.solve(wrist, end, pole, np.zeros(3), before)
        for channel, r in zip(out, before):
            channel.append((t, r, easing))
    for bone, channel in zip(limb.names, out):
        anim["bones"].setdefault(bone, {})["rotation"] = channel


def stand(model, anim, name, frames):
    """Keyframes for a leg: frames of (time, where its ankle is from its place at rest, how much its toes are lowered
    in degrees, easing), its hip following the body, whose keys must already be in the animation."""
    limb = LIMBS[name]
    out, position, before = [[], [], []], [], None
    for t, move, pitch, easing in frames:
        m, o = roa.pose_at(model, anim, t)["body"]
        shift = m @ limb.a + o - limb.a
        before = limb.solve(limb.c + np.array(move, dtype=float), kit.euler_matrix(-pitch, 0, 0),
                            (np.sign(limb.a[0]) * 0.25, 0, -1), shift, before)
        position.append((t, [round(-shift[0], 3), round(shift[1], 3), round(shift[2], 3)], easing))
        for channel, r in zip(out, before):
            channel.append((t, r, easing))
    for bone, channel in zip(limb.names, out):
        anim["bones"].setdefault(bone, {})["rotation"] = channel
    anim["bones"][limb.names[0]]["position"] = position


def baked(anim, bone="body", every=0.04):
    """The keys of a bone replaced by close ones following their easings: what is solved on it (the feet on the ground)
    then stays in place between the keys too."""
    eased = {S: lambda s: (1 - math.cos(math.pi * s)) / 2, I: lambda s: 1 - math.cos(math.pi * s / 2), None: lambda s: s}
    channels = anim["bones"][bone]
    times = sorted({t for c in channels.values() for t, _, _ in c})
    close = [times[0]]
    for a, b in zip(times, times[1:]):
        pieces = max(1, math.ceil((b - a) / every - 1e-6))
        close += [a + (b - a) * k / pieces for k in range(1, pieces + 1)]

    def value(channel, t):
        for (a, v, _), (b, w, easing) in zip(channel, channel[1:]):
            if t <= b:
                s = eased[easing](max(0.0, (t - a) / (b - a)))
                return [round(x + (y - x) * s, 3) for x, y in zip(v, w)]
        return list(channel[-1][1])

    for name, channel in channels.items():
        channels[name] = [(round(t, 4), value(channel, t), None) for t in close]


def planted(model, anim, moves=None):
    """Both feet on the ground at every keyframe of the body, or moved: leg -> [(time, move, pitch)] (held between)."""
    times = sorted({(t, e) for c in anim["bones"]["body"].values() for t, _, e in c}, key=lambda k: k[0])
    unique = {}
    for t, e in times:
        unique.setdefault(t, e)
    for name in ("leg_left", "leg_right"):
        steps = (moves or {}).get(name, [(0, (0, 0, 0), 0)])
        frames = []
        for t, easing in unique.items():
            ts = [s[0] for s in steps]
            move = [np.interp(t, ts, [s[1][k] for s in steps]) for k in range(3)]
            frames.append((t, move, float(np.interp(t, ts, [s[2] for s in steps])), easing))
        stand(model, anim, name, frames)


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone, +x on the fingers folds them; positions: -z forward

# its stance, as in Dofus: the right arm hanging low, the left one raised in front of it, its claws hanging. Wrist,
# fingers, back of the paw, elbow
RIGHT = ((10.2, 11.5, -4.5), (-0.15, -0.6, -0.8), (0.1, 0.8, -0.6), (0.45, 0.1, 1))
LEFT = ((-11, 19, -12.0), (0.1, -0.75, -0.65), (0, 0.65, -0.75), (-0.7, 1, 0.1))


FIST = 140  # how far the fingers fold under the paw to make a fist


def moved(arm_, by=(0, 0, 0)):
    return (tuple(np.array(arm_[0]) + np.array(by)),) + tuple(arm_[1:])


def at(t, arm_, space="body", easing=S):
    return (t,) + tuple(arm_) + (space, easing)


def idle(model, length=3.2):
    """Crouching, ready to leap: it pants, its jaw hanging, looks around; an ear twitches, its claws open and close,
    its tail sways."""
    L = length
    h = L / 2
    anim = {"length": L, "loop": "loop", "bones": {
        "body": {"position": keys((0, [0, 0, 0]), (h, [0, -0.6, 0]), (L, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (h, [1.5, 0, 0]), (L, [0, 0, 0]))},
        "mane": {"scale": keys((0, [1, 1, 1]), (h, [1.03, 1.02, 1.02]), (L, [1, 1, 1]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (L * 0.22, [-2, 10, 3]), (L * 0.42, [-2, 10, 3]), (L * 0.62, [3, -9, -3]),
                                  (L * 0.8, [3, -9, -3]), (L, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (L * 0.125, [5, 0, 0]), (L * 0.25, [0, 0, 0]), (L * 0.375, [5, 0, 0]),
                                 (L * 0.5, [0, 0, 0]), (L * 0.625, [5, 0, 0]), (L * 0.75, [0, 0, 0]), (L * 0.875, [5, 0, 0]),
                                 (L, [0, 0, 0]))},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (L * 0.3, [0, 0, 0]), (L * 0.34, [-14, 0, 8]), (L * 0.39, [4, 0, -2]),
                                      (L * 0.44, [0, 0, 0]), (L, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (L * 0.66, [0, 0, 0]), (L * 0.7, [-14, 0, -8]), (L * 0.75, [4, 0, 2]),
                                       (L * 0.8, [0, 0, 0]), (L, [0, 0, 0]))},
        "fingers_left": {"rotation": keys((0, [0, 0, 0]), (L * 0.3, [-10, 0, 0]), (L * 0.5, [22, 0, 0]), (L, [0, 0, 0]))},
        "fingers_right": {"rotation": keys((0, [0, 0, 0]), (L * 0.45, [20, 0, 0]), (L * 0.7, [-8, 0, 0]), (L, [0, 0, 0]))},
        "tail": {"rotation": swing(L, 8, axis=1)},
        "tail_tip": {"rotation": [(0, [0, 6, 0], None), (L * 0.25, [0, -8, 0], S), (L * 0.75, [0, 8, 0], S), (L, [0, 6, 0], S)]},
    }}
    baked(anim, every=0.1)
    planted(model, anim)
    reach(model, anim, "arm_right", [at(0, RIGHT, easing=None), at(h, moved(RIGHT, (0.3, 0.2, -0.6))), at(L, RIGHT)])
    reach(model, anim, "arm_left", [at(0, LEFT, easing=None), at(h, moved(LEFT, (-0.4, 0.9, 0.3))), at(L, LEFT)])
    return anim


def step(phase, stride, lift, planted_for, pitch):
    """The path of an ankle over a step (phase from 0 to 1, 0 when it lands in front): on the ground, going back, then
    lifted and swung forward, the toes trailing. Returns its move and the pitch of the foot."""
    phase %= 1.0
    if phase <= planted_for:
        s = phase / planted_for
        turn = 0 if s < 0.6 else pitch * ((s - 0.6) / 0.4) ** 1.5
        y, z = 0.0, -stride + 2 * stride * s
    else:
        s = (phase - planted_for) / (1 - planted_for)
        turn = pitch * (1 - s * 2.2) if s < 0.55 else -14 * math.sin(math.pi * (s - 0.55) / 0.45)
        y, z = lift * math.sin(math.pi * s), stride * math.cos(math.pi * s)
    r = math.radians(turn)
    # the ankle goes up as the foot turns about its toes (or its heel): nothing under the ground
    y += 3 * (math.cos(r) - 1) + (8.4 * math.sin(r) if r > 0 else -2.5 * math.sin(r))
    return (0, y, z), turn


def gait(model, length, stride, lift, planted_for, bounce, lean, sway, arm_swing, jaw, tail, ears, pitch, sound, beats=12):
    """A walk or a run on two legs, its feet really stepping: the body bobbing, rolling and turning with its steps,
    its arms swinging against them in their stance, the jaw flapping."""
    L = length
    times = [L * k / beats for k in range(beats + 1)]

    def wave(amount, beat=1, phase=0.0, base=0.0):
        return [base + amount * math.cos(2 * math.pi * (beat * k / beats + phase)) for k in range(beats + 1)]

    def channel(x, y, z):
        return [(round(t, 4), [round(v, 3) for v in xyz], None) for t, xyz in zip(times, zip(x, y, z))]

    none = [0.0] * (beats + 1)
    down = -0.6 - bounce
    anim = {"length": L, "loop": "loop", "sounds": [(0.0, sound), (L / 2, sound)], "bones": {
        # lowest when a foot lands (the right one at 0), highest in between
        "body": {"position": channel(none, wave(bounce, 2, 0.4, down + bounce), none),
                 "rotation": channel(wave(1.5, 2, 0.1, lean), wave(sway * 1.5, 1, 0.5), wave(sway, 1, 0.25))},
        "head": {"rotation": channel(wave(3, 2, 0.3, -lean * 0.75), wave(sway, 1, 0), none)},
        "mane": {"rotation": channel(wave(1.5, 2, 0.5), none, none)},
        "jaw": {"rotation": channel(wave(jaw, 2, 0.35, jaw), none, none)},
        "ear_left": {"rotation": channel(wave(5, 2, 0.3, ears), none, none)},
        "ear_right": {"rotation": channel(wave(5, 2, 0.4, ears), none, none)},
        "tail": {"rotation": channel(wave(5, 2, 0.2, tail), wave(10, 1, 0.25), none)},
        "tail_tip": {"rotation": channel(wave(6, 2, 0.45, tail * 0.4), wave(12, 1, 0.1), none)},
    }}
    for name, start in (("leg_right", 0.0), ("leg_left", 0.5)):
        stand(model, anim, name, [(t,) + step(k / beats + start, stride, lift, planted_for, pitch) + (None,)
                                  for k, t in enumerate(times)])
    a = arm_swing
    for name, arm_, sign in (("arm_right", RIGHT, 1), ("arm_left", LEFT, -1)):
        forward = wave(a, 1, 0.0 if sign > 0 else 0.5)
        reach(model, anim, name, [at(t, moved(arm_, (0, 0.45 * abs(z) + lean * 0.1 if sign > 0 else -0.25 * z, z)), easing=None)
                                  for t, z in zip(times, forward)])
    return anim


def pound(model, release, length):
    """Déboyautage, like its AnimAttaque0: straightens up, its right fist raised high behind its head, its left foot
    leaving the ground, holds it, then pounds the ground in front of it at `release` with all its weight, its left arm
    thrown out; stays bent on its fist, shaking with the blow, its mouth wide open, then straightens up."""
    up, hold, after, back = release * 0.55, release - 0.12, release + 0.45, length - 0.18
    shakes = [release + 0.05 * (k + 1) for k in range(6)]
    down = [20, -14, 0]
    anim = {"length": length, "loop": "once", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (up, [0, 1.0, 1.0], S), (hold, [0, 1.6, 1.5], S),
                              (release, [0, -3.4, -2.5], I), (after, [0, -3.1, -2.3], S), (back, [0, 0.3, 0], S),
                              (length, [0, 0, 0], S)],
                 "rotation": [(0, [0, 0, 0], None), (up, [-20, 14, 0], S), (hold, [-25, 20, 0], S), (release, down, I)]
                 + [(t, [down[0] - 1.5, down[1], (2.2 if k % 2 == 0 else -2.2) * (1 - k / 7)], S) for k, t in enumerate(shakes)]
                 + [(after, [18, -12, 0], S), (back, [-3, 0, 0], S), (length, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (up, [14, -10, 0], S), (hold, [17, -14, 0], S), (release, [-22, 6, 0], I)]
                 + fam.shiver([-22, 6, 0], shakes, 3) + [(after, [-20, 6, 0], S), (back, [2, 0, 0], S), (length, [0, 0, 0], S)]},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (up, [-6, 0, 0]), (hold, [-8, 0, 0]), (release, [26, 0, 0]),
                                 (after, [20, 0, 0]), (back, [2, 0, 0]), (length, [0, 0, 0]))},
        "mane": {"scale": keys((0, [1, 1, 1]), (hold, [1.03, 1.03, 1.03]), (release, [1.07, 1.05, 1.05]), (after, [1, 1, 1]))},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (hold, [10, 0, 0]), (release, [-24, 0, 6]), (release + 0.15, [8, 0, 0]),
                                      (release + 0.3, [0, 0, 0]), (length, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (hold, [10, 0, 0]), (release, [-24, 0, -6]), (release + 0.15, [8, 0, 0]),
                                       (release + 0.3, [0, 0, 0]), (length, [0, 0, 0]))},
        "fingers_right": {"rotation": keys((0, [0, 0, 0]), (up * 0.7, [FIST, 0, 0]), (after, [FIST, 0, 0]), (back, [10, 0, 0]),
                                           (length, [0, 0, 0]))},
        "fingers_left": {"rotation": keys((0, [0, 0, 0]), (hold, [15, 0, 0]), (release, [-15, 0, 0]), (after, [-12, 0, 0]),
                                          (length, [0, 0, 0]))},
        "tail": {"rotation": keys((0, [0, 0, 0]), (hold, [20, 0, 0]), (release, [8, 0, 0]), (release + 0.15, [34, 6, 0]),
                                  (release + 0.3, [24, -6, 0]), (after, [26, 4, 0]), (length, [0, 0, 0]))},
        "tail_tip": {"rotation": keys((0, [0, 0, 0]), (hold, [10, 0, 0]), (release, [5, 0, 0]), (release + 0.2, [28, 0, 0]),
                                      (after, [12, 0, 0]), (length, [0, 0, 0]))},
    }}
    baked(anim)
    planted(model, anim, {"leg_left": [(0, (0, 0, 0), 0), (up * 0.6, (0, 0, 0), 0), (hold, (0, 2.5, -2.5), -10),
                                       (release, (-1, 0, -3.5), 0), (after, (-1, 0, -3.5), 0), (back, (0, 0, 0), 0)],
                          "leg_right": [(0, (0, 0, 0), 0), (release, (0, 0, 0), 0)]})
    # the fist in the ground, straight down
    blow = ((6.0, 5.2, -16.0), (0, -1, -0.12), (0, 0.12, -1), (1, 0.4, 0.4))
    raised = ((14.5, 26.0, 2.5), (-0.35, 0.6, -0.5), (0.5, 0.5, 0.8), (1, -0.2, 0.3))
    reach(model, anim, "arm_right", [
        at(0, RIGHT, easing=None), at(up * 0.5, ((13, 17, -1), (-0.2, 0.3, -0.9), (0.3, 0.9, 0.2), (0.7, -0.3, 1))),
        at(up, raised), at(hold, moved(raised, (0.4, 0.8, 1.2))), at(release, blow, "ground", I),
        *[at(t, blow, "ground") for t in shakes], at(after, blow, "ground"),
        at(back, moved(RIGHT, (0, 1, -0.5))), at(length, RIGHT)])
    thrown = ((-18.5, 21.5, -3.5), (-0.8, -0.1, -0.6), (0, 1, 0), (-0.3, 0.6, 1))
    reach(model, anim, "arm_left", [
        at(0, LEFT, easing=None), at(up, ((-7, 13.5, -13), (0.1, -0.9, -0.4), (-0.2, 0.4, -0.9), (-1, 0, 0.3))),
        at(hold, ((-7, 13, -12.5), (0.1, -0.9, -0.4), (-0.2, 0.4, -0.9), (-1, 0, 0.3))), at(release, thrown, easing=I),
        at(after, moved(thrown, (0.5, -1, 0))), at(back, moved(LEFT, (0, -0.8, 0))), at(length, LEFT)])
    return anim


def howl(model, release, length, roar=0.6):
    """Flair, like its AnimAttaque1: draws itself up and breathes in, its fists tucked against its chest, its head
    back, then lunges at `release`, its arms thrown wide open behind it, its head forward and its mouth wide open, its
    eyes red, roaring for `roar` seconds, its head and its jaw trembling; then recovers."""
    up, full, end = release * 0.5, release - 0.12, release + roar
    back = length - 0.15
    shakes = [release + 0.06 * (k + 1) for k in range(int(round((roar - 0.06) / 0.06)))]
    anim = {"length": length, "loop": "once", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (up, [0, 1.0, 1.0], S), (full, [0, 1.8, 1.8], S),
                              (release, [0, -1.8, -3.0], I), (end, [0, -1.6, -2.8], S), (back, [0, 0, 0], S),
                              (length, [0, 0, 0], S)],
                 "rotation": [(0, [0, 0, 0], None), (up, [-18, 0, 0], S), (full, [-26, 0, 0], S), (release, [19, 0, 0], I)]
                 + fam.shiver([19, 0, 0], shakes, 0.8) + [(end, [18, 0, 0], S), (back, [0, 0, 0], S), (length, [0, 0, 0], S)]},
        "mane": {"scale": keys((0, [1, 1, 1]), (full, [1.07, 1.05, 1.07]), (release, [1.12, 1.12, 1.06]), (end, [1.1, 1.1, 1.05]),
                               (back, [1, 1, 1]))},
        "head": {"rotation": [(0, [0, 0, 0], None), (up, [2, 0, 0], S), (full, [-4, 0, 0], S), (release, [-20, 0, 0], I)]
                 + fam.shiver([-20, 0, 0], shakes, 3) + [(end, [-18, 0, 0], S), (back, [2, 0, 0], S), (length, [0, 0, 0], S)],
                 "position": keys((0, [0, 0, 0]), (full, [0, 0, 1]), (release, [0, -0.5, -1.5]), (end, [0, -0.5, -1.5]),
                                  (back, [0, 0, 0]))},
        "jaw": {"rotation": [(0, [0, 0, 0], None), (up, [-8, 0, 0], S), (full, [-9, 0, 0], S), (release, [34, 0, 0], I)]
                + fam.shiver([33, 0, 0], shakes, 4, axis=0) + [(end, [28, 0, 0], S), (back, [0, 0, 0], S)]},
        "eyes_rage": {"position": [(0, [0, 0, 0], None), (full, [0, 0, 0], None), (release, [0, 0, -0.55], S),
                                   (end, [0, 0, -0.55], None), (end + 0.1, [0, 0, 0], S), (length, [0, 0, 0], None)]},
        "ear_left": {"rotation": [(0, [0, 0, 0], None), (full, [12, 0, 0], S), (release, [-30, 0, 8], I)]
                     + fam.shiver([-30, 0, 8], shakes, 3, axis=0) + [(end, [-26, 0, 6], S), (back, [0, 0, 0], S)]},
        "ear_right": {"rotation": [(0, [0, 0, 0], None), (full, [12, 0, 0], S), (release, [-30, 0, -8], I)]
                      + fam.shiver([-30, 0, -8], shakes, -3, axis=0) + [(end, [-26, 0, -6], S), (back, [0, 0, 0], S)]},
        "fingers_left": {"rotation": keys((0, [0, 0, 0]), (up, [FIST, 0, 0]), (end, [FIST, 0, 0]), (back, [0, 0, 0]))},
        "fingers_right": {"rotation": keys((0, [0, 0, 0]), (up, [FIST, 0, 0]), (end, [FIST, 0, 0]), (back, [0, 0, 0]))},
        "tail": {"rotation": keys((0, [0, 0, 0]), (full, [22, 0, 0]), (release, [10, 0, 0]), (release + 0.15, [28, 6, 0]),
                                  (release + 0.35, [22, -6, 0]), (end, [24, 4, 0]), (back, [0, 0, 0]))},
        "tail_tip": {"rotation": keys((0, [0, 0, 0]), (full, [10, 0, 0]), (release, [5, 0, 0]), (release + 0.2, [22, 0, 0]),
                                      (end, [10, 0, 0]), (back, [0, 0, 0]))},
    }}
    baked(anim)
    planted(model, anim, {"leg_left": [(0, (0, 0, 0), 0), (full, (0, 0, 0), 0), (release, (-0.5, 0, -3), 0),
                                       (end, (-0.5, 0, -3), 0), (back, (0, 0, 0), 0)]})
    for name, arm_, side in (("arm_left", LEFT, -1), ("arm_right", RIGHT, 1)):
        tucked = ((side * 5.0, 14.2, -12.0), (-side * 0.7, 0.5, -0.5), (0, 0.5, -0.9), (side * 1, -0.8, 0.2))
        wide = ((side * 17.5, 23.5 if side < 0 else 18.0, 4.0), (side * 0.7, -0.3, 0.5), (side * 0.2, 1, 0.2), (side * 0.6, 0.5, -0.2))
        opening = ((side * 14.0, 17.0, -10.5), (side * 0.3, 0.2, -0.9), (side * 0.3, 0.9, 0.2), (side * 1, -0.3, 0.6))
        closing = ((side * 14.0, 15.5, -4.0), (side * 0.3, -0.6, -0.7), (side * 0.3, 0.8, -0.5), (side * 1, 0.4, 0.6))
        reach(model, anim, name, [
            at(0, arm_, easing=None), at(up, moved(tucked, (side, -1, 0))), at(full, tucked),
            at(release - 0.06, opening, easing=I), at(release, wide, easing=None),
            at(release + roar / 2, moved(wide, (0, 0.8, 0.5))), at(end, wide), at((end + back) / 2, closing),
            at(back, moved(arm_, (0, -0.5, 0))), at(length, arm_)])
    return anim


# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {"attack": (0.55, 1.5), "howl": (0.6, 1.7)}


def animations(model):
    attack_release, attack_length = RELEASES["attack"]
    howl_release, howl_length = RELEASES["howl"]
    anims = {
        "animation.model.idle": idle(model),
        "animation.model.walk": gait(model, 0.9, 4.0, 2.2, 0.55, 0.5, 2, 3, 2.2, 3, 5, -4, 26, "walk"),
        "animation.model.run": gait(model, 0.56, 6.5, 3.5, 0.4, 1.1, 12, 4, 3.5, 7, 14, -18, 36, "run"),
        "animation.model.attack": pound(model, attack_release, attack_length),
        "animation.model.howl": howl(model, howl_release, howl_length),
    }
    # the thumbs fold with the fingers
    for anim in anims.values():
        for side in ("left", "right"):
            if f"fingers_{side}" in anim["bones"]:
                anim["bones"][f"thumb_{side}"] = anim["bones"][f"fingers_{side}"]
    poses = [("animation.model.attack", attack_release * 0.55), ("animation.model.attack", attack_release - 0.12),
             ("animation.model.attack", attack_release), ("animation.model.attack", attack_release + 0.45),
             ("animation.model.howl", howl_release * 0.5), ("animation.model.howl", howl_release - 0.12),
             ("animation.model.howl", howl_release), ("animation.model.howl", howl_release + 0.6)]
    return anims, poses


def report(model, anims):
    release = RELEASES["attack"][0]
    x, y, z = vil.impact(model, anims, "animation.model.attack", release, "hand_right", "paw")
    print(f"  attack: the fist lands at x {x:+.2f}, y {y:+.2f}, z {z:+.2f} blocks from the feet")
    top = kit.bone_matrices(model, kit.pose_from_animation(kit.animation_json(anims)["animations"]["animation.model.howl"],
                                                           RELEASES["howl"][0]))["head"]
    mouth = top[0] @ np.array([0, 15.5, -15]) + top[1]
    print(f"  howl: the mouth at x {mouth[0] / 16:+.2f}, y {mouth[1] / 16:+.2f}, z {-mouth[2] / 16:+.2f} blocks from the feet")


def main():
    attack_release = RELEASES["attack"][0]
    howl_release = RELEASES["howl"][0]
    shots = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.14, "run"),
             ("animation.model.attack", attack_release - 0.12, "attack: fist raised"),
             ("animation.model.attack", attack_release, "attack: pound (release)"),
             ("animation.model.attack", attack_release + 0.45, "attack: bent on its fist"),
             ("animation.model.howl", howl_release - 0.12, "howl: breathes in"),
             ("animation.model.howl", howl_release, "howl: roar (release)"),
             ("animation.model.howl", howl_release + 0.9, "howl: recovering")]
    vil.run("miliboowolf", miliboowolf, animations, "milimulou", 9, shots, texture_width=256, report=report)


if __name__ == "__main__":
    main()
