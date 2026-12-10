"""
The kickroach (Kankreblath of Dofus 3, monster 3945, bone 3053 at 90 %), the boss of the Cache de Kankreblath and the
chief of the Vilinsekts, made after the Dofus 3 sprites (dofus-tools/monstres/cache_de_kankreblath/kankreblath) in
the style of the field plants (field_plants.py): one texel per unit, box UV, flat cut out planes for the antennae, the
claws and the spikes. Built at its Dofus size, a bit bigger than a mob: the game draws it KickroachEntity.SIZE times
bigger (the entity then shrinks it to an eighth).

A big cockroach standing up: two domed glossy plates, orange on top and red-brown below (the head plate in front, its
brim over the face; the back plate behind and lower, scratched with an X), a black body ringed with brown under the
waist, a black face under the brim with white angry eyes and a wide toothy grin over a pink lip, four long thin dark
arms with knobby elbows and three claws (the upper pair spread out, the lower pair holding the ring), short dark legs,
two long thin antennae. Around its waist like a hula hoop, a big golden finger ring, tilted, its back higher; set on it
at its back in a gold bezel, a big white-blue diamond (its shine glows a little).

Bones: kickroach (the root), leg_left/right, body, shell (the back plate), head (its plate, the face), jaw,
antenna_left/right, arm_left/right and forearm_left/right (the upper arms), arm_low_left/right and
forearm_low_left/right (the lower arms), ring (its pivot at the middle of the waist: it spins about its own axis) and
diamond (a child of the ring, its pivot at the middle of the stone, on the rim of the bezel).

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/kickroach.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/kickroach.png and kickroach_glowmask.png (the diamond)
- src/client/resources/assets/dofuscraft/geckolib/animations/kickroach.animation.json: idle, walk, run, laser,
  laser_charge, laser_fire and laser_end (Blathération, after its AnimAttaque1: it whirls its ring round its waist and
  catches it, the diamond in front of it; holds it as it charges; holds it as the beam comes out of it; lets it go),
  glass, glass_hold and glass_end (Effet Loupe, not in Dofus: it throws its ring in the air, laughs without it, gets it
  back around its waist), cast (Kankroulahoup: spins its ring like a hula hoop), curse (Sfvc%$*$R ?: swears shaking its
  fists, curls up, pops back) and spawn (its entrance: its ring falls from above and spins on the ground like a coin,
  it drops into it, whirls it round its waist and shouts); see RELEASES
- its ring alone, its diamond hanging under it, the burning glass of Effet Loupe: geckolib/models/spell/
  burning_glass.geo.json, textures/entity/spell/burning_glass.png and its glowmask, geckolib/animations/spell/
  burning_glass.animation.json (turning slowly on itself)
- <models folder>/kickroach.bbmodel and burning_glass.bbmodel, with their .png, to edit them in Blockbench (not
  overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/kickroach.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import argparse
import copy
import math
from pathlib import Path

import numpy as np
from PIL import Image

import gobball_family as fam
import model_kit as kit
import pichons as pc
import spell_fx
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/cache_de_kankreblath")
NAME = "kickroach"
GLASS = "burning_glass"
SPRITE_FOLDER = "kankreblath"

# --- palette ------------------------------------------------------------------------------------------------------

P = {
    # the plates: orange on top, a glossy light patch, red-brown down their sides, a red-orange rim on their brims
    "shell_hi": rgb("#f7a83e"), "shell_top": rgb("#e27c10"), "shell": rgb("#c35c0c"), "shell_mid": rgb("#93340a"),
    "shell_dark": rgb("#6a1e07"), "shell_deep": rgb("#481206"), "shell_rim": rgb("#c84e18"), "hole": rgb("#1c0e06"),
    "dot": rgb("#7a280c"), "scratch": rgb("#2a0c05"),
    # the black body, its belly ringed with brown
    "black_light": rgb("#3a3229"), "black": rgb("#221d17"), "black_dark": rgb("#15120e"), "band": rgb("#4c3d2f"),
    "band_light": rgb("#64503d"),
    # the arms, the legs and the antennae
    "limb_light": rgb("#4e4236"), "limb": rgb("#2f281f"), "limb_dark": rgb("#1b1712"), "claw": rgb("#2b241c"),
    "claw_tip": rgb("#80705a"),
    # the face
    "skin_face": rgb("#1d1915"), "eye": rgb("#f7f1d4"), "eye_shade": rgb("#d8cca6"), "tooth": rgb("#f5eac6"),
    "tooth_shade": rgb("#d6c99e"), "mouth": rgb("#130707"), "throat": rgb("#5c1a16"), "lip": rgb("#c25e9c"),
    "lip_light": rgb("#de8aba"),
    # the ring and its bezel
    "gold_hi": rgb("#fed65a"), "gold_light": rgb("#fcbd26"), "gold": rgb("#eaa20e"), "gold_mid": rgb("#c98908"),
    "gold_dark": rgb("#8e5e05"), "gold_line": rgb("#fdeaa8"), "bezel_band": rgb("#a6541a"),
    # the diamond: white-blue, lighter on top, a white shine
    "stone_hi": rgb("#ffffff"), "stone_light": rgb("#d4eaf2"), "stone": rgb("#9fc3d6"), "stone_mid": rgb("#7aa0b8"),
    "stone_dark": rgb("#58788e"), "stone_deep": rgb("#3e5666"),
}

# where things are (texels, Blockbench space, the face toward -z, +x its right)
RING_CENTER = (0, 13.5, 0)  # the middle of the waist
RING_TILT = -20  # the ring at rest, turned about x: its back up, its front down, as in Dofus
RING_OUTER, RING_INNER, RING_HALF_HEIGHT = 11, 8, 1.5
BEZEL_Z = (10, 14)  # the bezel at the back of the ring, from the band to its rim (before the tilt)
BEZEL_DIAMETER = 15
STONE_CENTER = (0, 13.5, 14)  # the middle of the diamond, on the rim of the bezel (before the tilt)
SHELL_BASE = 15.5  # the bottom of the back plate dome, its brim under it
HEAD_BASE = 21.5  # the bottom of the head plate dome, its brim under it


# --- shapes -------------------------------------------------------------------------------------------------------

def _levels(n):
    """The distance of the outer texel of each level from the middle, as in pichons.rounded."""
    return [a - 0.5 if n % 2 == 0 else a - 1 for a in range(1, (n + 1) // 2 + 1)]


def dome(model, bone, base, size, material, power=2.2, name="dome", **params):
    """The upper half of a superellipsoid standing on the plane y = base[1], centered on base in x and z: size (width,
    height, depth) in whole texels. Made of the boxes reaching its steps, overlapping."""
    bx, by, bz = base
    sx, h, sz = size
    xl, zl = _levels(sx), _levels(sz)
    top = {}
    for a in range(len(xl)):
        for c in range(len(zl)):
            k = h - 1
            while k >= 0 and (xl[a] / (sx / 2)) ** power + ((k + 0.5) / h) ** power + (zl[c] / (sz / 2)) ** power > 1:
                k -= 1
            top[(a, c)] = k
    for (a, c), k in top.items():
        if k < 0 or top.get((a + 1, c), -1) >= k or top.get((a, c + 1), -1) >= k:
            continue
        ex, ez = xl[a] + 0.5, zl[c] + 0.5
        model.cube(bone, (bx - ex, by, bz - ez), (bx + ex, by + k + 1, bz + ez), material, name=name, **params)


def disc(diameter, slack=0.3):
    """The half sizes (hx, hy) of the boxes making a round disc of whole texels, the widest first."""
    r = diameter / 2 + slack
    levels = _levels(diameter)
    boxes, highest = [], -1
    for a in reversed(levels):
        b = max(l for l in levels if a * a + l * l <= r * r)
        if b > highest:
            boxes.append((a + 0.5, b + 0.5))
            highest = b
    return boxes


def slab(model, bone, center, y0, y1, size, material, name, corner=2):
    """A flat slab with cut corners (a brim): a cross of boxes, its corners cut by `corner` texels."""
    cx, cz = center
    sx, sz = size
    for dx, dz in ((0, corner), (corner / 2, corner / 2), (corner, 0)):
        model.cube(bone, (cx - sx / 2 + dx, y0, cz - sz / 2 + dz), (cx + sx / 2 - dx, y1, cz + sz / 2 - dz), material,
                   name=name)


def cylinder_z(model, bone, center, z0, z1, diameter, material, name, **params):
    """A round cylinder of whole texels along z: a cross of boxes reaching its edge."""
    cx, cy = center
    for hx, hy in disc(diameter):
        model.cube(bone, (cx - hx, cy - hy, z0), (cx + hx, cy + hy, z1), material, name=name, **params)


def aim(direction, parent=None):
    """The rotation (Blockbench degrees) turning a segment hanging down from its pivot toward `direction`, given in
    the frame of the parent bone (`parent`, the matrix of its turn)."""
    d = np.array(direction, dtype=float)
    d /= np.linalg.norm(d)
    if parent is not None:
        d = parent.T @ d
    rx = -math.degrees(math.asin(max(-1.0, min(1.0, d[2]))))
    rz = math.degrees(math.atan2(d[0], -d[1]))
    return round(rx, 2), 0.0, round(rz, 2)


# --- materials ----------------------------------------------------------------------------------------------------

def lit(light, base, dark):
    def paint(ctx):
        if ctx.normal[1] > 0.5:
            return light
        if ctx.normal[1] < -0.5:
            return dark
        return base

    return paint


def shell(center, half, top=0.55, spots=(), scratch=None, highlight=None, seed=1):
    """A plate of the shell, a dome on `center` (its base) with these half sizes: colored by where the texel is on
    the dome (the slope of the smooth dome there, not of its steps): orange on its top with a glossy patch around
    `highlight` (x, z, radius), red-brown down its sides; dark holes at `spots` (x, y, z, radius), an X scratched at
    `scratch` (side, z, y) on the side facing that way."""
    cx, cy, cz = center
    ax, ay, az = half

    def paint(ctx):
        x, y, z = ctx.model
        n = ctx.normal
        for sx, sy, sz, r in spots:
            if abs(x - sx) < r and abs(y - sy) < r and abs(z - sz) < r:
                return P["hole"]
        if scratch and abs(n[0]) > 0.5 and np.sign(n[0]) == scratch[0]:
            u, v = int(math.floor(z - scratch[1])), int(math.floor(y - scratch[2]))
            if -2 <= u <= 1 and -2 <= v <= 1 and (u == v or u == -v - 1):
                return P["scratch"]
        if n[1] < -0.5:
            return P["shell_deep"]
        # one color for the tops and the sides of the steps in each band, or they would stripe the dome
        g = np.array([(x - cx) / ax ** 2, max(0.0, y - cy) / ay ** 2, (z - cz) / az ** 2])
        slope = g[1] / max(1e-6, np.linalg.norm(g))
        if slope > top:
            if n[1] > 0.5 and highlight and math.hypot(x - highlight[0], z - highlight[1]) < highlight[2]:
                return P["shell_hi"]
            return P["shell_top"] if noise(*cell(ctx), seed) > 0.04 else P["shell"]
        if slope > top * 0.5:
            return P["shell"] if noise(*cell(ctx), seed + 2) > 0.04 else P["dot"]
        if slope > top * 0.2:
            return P["shell_mid"]
        return P["shell_dark"] if noise(*cell(ctx), seed + 1) > 0.05 else P["dot"]

    return paint


def brim(ctx):
    """The brim of a plate: its edge red-orange, dark under it."""
    if ctx.normal[1] > 0.5:
        return P["shell_mid"]
    if ctx.normal[1] < -0.5:
        return P["shell_deep"]
    return P["shell_rim"]


def body_paint(ctx):
    """The black body: a bit lighter on its top, brown rings on its belly under the waist."""
    x, y, z = ctx.model
    if ctx.normal[1] < -0.5:
        return P["black_dark"]
    if y < 11 and ctx.normal[1] < 0.5 and int(math.floor(y)) % 2 == 0:
        return P["band_light"] if ctx.normal[2] < -0.5 else P["band"]
    if ctx.normal[1] > 0.5:
        return P["black_light"]
    return P["black"] if noise(*cell(ctx), 5) > 0.12 else P["black_dark"]


def limb(ctx):
    """An arm or a leg: dark, lit a little on its front and its left."""
    if ctx.normal[1] < -0.5:
        return P["limb_dark"]
    if ctx.normal[0] < -0.5 or ctx.normal[2] < -0.5:
        return P["limb_light"]
    return P["limb"]


def grid(rows, colors, along=0, height=1, flip=False):
    """A flat plane painted from a grid of characters (colors maps them, '.' is clear), its first row at the top
    (high y: the root of a part hanging down), its first column at the low end of the `along` axis (the high end with
    flip)."""

    def paint(ctx):
        c = ctx.cube
        u = int(math.floor(ctx.local[along] - c.frm[along]))
        if flip:
            u = int(math.floor(c.to[along] - ctx.local[along]))
        v = int(math.floor(c.to[height] - ctx.local[height]))
        ch = rows[min(v, len(rows) - 1)][min(u, len(rows[0]) - 1)]
        return CLEAR if ch == "." else colors[ch]

    return paint


FACE_COLORS = {"k": P["skin_face"], "W": P["eye"], "w": P["eye_shade"], "T": P["tooth"], "t": P["tooth_shade"],
               "D": P["mouth"], "R": P["throat"], "P": P["lip"], "p": P["lip_light"]}
CLAW_COLORS = {"X": P["claw"], "t": P["claw_tip"], "k": P["limb_dark"]}
ANTENNA_COLORS = {"X": P["limb"], "j": P["limb_light"], "k": P["black_dark"]}
SPIKE_COLORS = {"X": P["skin_face"], "k": P["black_dark"]}


def face_front(rows, x_left, y_top, base):
    """Features painted on the front faces of a cube: `rows` from y_top down, their first column at x_left (the left
    of the face seen from the front: the high x), each character a texel (FACE_COLORS); its other faces `base`."""

    def paint(ctx):
        if ctx.normal[2] < -0.5:
            row = int(math.floor(y_top - ctx.model[1]))
            column = int(math.floor(x_left - ctx.model[0]))
            if 0 <= row < len(rows) and 0 <= column < len(rows[0]):
                return FACE_COLORS[rows[row][column]]
        return base(ctx)

    return paint


def gold_band(ctx):
    """The ring: gold, lighter on top, darker inside and under; light lines across it here and there."""
    pos = np.array(ctx.model) - RING_CENTER
    n = ctx.normal
    angle = math.degrees(math.atan2(pos[0], -pos[2]))
    line = abs((angle + 20) % 60 - 30) < 2.4
    if n[1] > 0.5:
        return P["gold_line"] if line else P["gold_light"]
    if n[1] < -0.5:
        return P["gold_dark"]
    radial = np.array([pos[0], 0, pos[2]])
    radial /= max(1e-6, np.linalg.norm(radial))
    if float(n @ radial) < -0.5:
        return P["gold_mid"] if pos[1] > 0 else P["gold_dark"]
    if line:
        return P["gold_line"]
    if pos[1] > 0.5:
        return P["gold_hi"]
    if pos[1] < -0.5:
        return P["gold_mid"]
    return P["gold"]


def bezel(ctx):
    """The bezel holding the diamond: gold, a brown-orange band around it near the ring, its rim light."""
    x, y, z = ctx.model
    n = ctx.normal
    if n[2] > 0.5:
        return P["gold_hi"]
    if n[2] < -0.5:
        return P["gold_mid"]
    if z > BEZEL_Z[1] - 1:
        return P["gold_hi"] if n[1] > -0.5 else P["gold"]
    if z < BEZEL_Z[0] + 2:
        return P["bezel_band"] if n[1] > -0.5 else P["gold_dark"]
    if n[1] > 0.5:
        return P["gold_light"]
    if n[1] < -0.5:
        return P["gold_dark"]
    return P["gold"]


def stone(ctx):
    """The diamond, a dome toward +z: white-blue, lighter on its top, a white shine across its upper left, darker
    below."""
    x, y, z = np.array(ctx.model) - STONE_CENTER
    n = ctx.normal
    if n[2] < -0.5:
        return P["stone_deep"]
    if n[1] < -0.5:
        return P["stone_dark"]
    # the shine, seen from behind (where +x is on the right)
    if 0.5 < y < 5.5 and -5.5 < x < 0.5 and abs((x + 2.5) + (y - 3)) < 1.3:
        return P["stone_hi"]
    if n[1] > 0.5:
        return P["stone_light"]
    if y > 2:
        return P["stone_light"] if n[2] > 0.5 else P["stone"]
    if y > -2:
        return P["stone"] if n[2] > 0.5 else P["stone_mid"]
    return P["stone_mid"] if y > -4.5 else P["stone_dark"]


def stone_glow(ctx):
    """What of the diamond glows: its shine and its lighter part, light caught."""
    color = stone(ctx)
    return color if color in (P["stone_hi"], P["stone_light"]) else CLEAR


# --- the model ----------------------------------------------------------------------------------------------------

REST = {}  # the rest rotations of the bones of the arms and the antennae
POSE = {}  # the rest directions of the right arms, (upper, forearm) in the frame of the body: "arm", "arm_low"


def arm(model, parent, side, name, shoulder, upper, upper_dir, fore_dir=None, fore=None, hand_at=None):
    """An arm from `shoulder` (+x side, mirrored for the left one): a thin segment `upper` long toward upper_dir, a
    knob at the elbow, the forearm toward fore_dir `fore` long (or reaching to put its hand at hand_at), a hand and
    three claws (crossed planes). Built hanging down, its two bones turned at rest."""
    s = "left" if side < 0 else "right"
    sx, sy, sz = shoulder[0] * side, shoulder[1], shoulder[2]
    upper_dir = np.array(upper_dir, dtype=float) * (side, 1, 1)
    rot_upper = aim(upper_dir)
    bone = model.bone(f"{name}_{s}", (sx, sy, sz), parent, rotation=rot_upper)
    REST[bone.name] = rot_upper
    model.cube(bone, (sx - 1, sy - 1, sz - 1), (sx + 1, sy + 1, sz + 1), limb, name="shoulder")
    model.cube(bone, (sx - 0.5, sy - upper + 1, sz - 0.5), (sx + 0.5, sy - 1, sz + 0.5), limb, name=bone.name)
    if hand_at is not None:
        elbow_at = np.array((sx, sy, sz)) + upper * upper_dir / np.linalg.norm(upper_dir)
        reach = np.array(hand_at, dtype=float) * (side, 1, 1) - elbow_at
        fore = int(round(np.linalg.norm(reach) - 1))
        fore_dir = reach * (side, 1, 1)
    fore_dir = np.array(fore_dir, dtype=float) * (side, 1, 1)
    if side > 0:
        POSE[name] = (tuple(upper_dir), tuple(fore_dir))
    rot_fore = aim(fore_dir, kit.euler_matrix(*rot_upper))
    ex, ey, ez = sx, sy - upper, sz
    forearm = model.bone(("forearm_" if name == "arm" else "forearm_low_") + s, (ex, ey, ez), bone, rotation=rot_fore)
    REST[forearm.name] = rot_fore
    model.cube(forearm, (ex - 1, ey - 1, ez - 1), (ex + 1, ey + 1, ez + 1), limb, name="elbow")
    model.cube(forearm, (ex - 0.5, ey - fore, ez - 0.5), (ex + 0.5, ey - 1, ez + 0.5), limb, name=forearm.name)
    hy = ey - fore
    model.cube(forearm, (ex - 1, hy - 2, ez - 1), (ex + 1, hy, ez + 1), limb, name="hand")
    # three hooked claws across the hand, two seen from the side
    model.cube(forearm, (ex - 2, hy - 6, ez), (ex + 2, hy - 2, ez),
               grid(["X..X", "X..X", "X..X", ".tt."], CLAW_COLORS), name="claw")
    model.cube(forearm, (ex, hy - 6, ez - 1.5), (ex, hy - 2, ez + 1.5), grid([".X.", ".X.", ".X.", ".t."], CLAW_COLORS, 2),
               name="claw")
    return bone, forearm


def leg(model, root, side):
    """A short dark leg: a round thigh, a shin, a foot with two claws."""
    s = "left" if side < 0 else "right"
    x = side * 3.5
    bone = model.bone(f"leg_{s}", (x, 8.5, 0.5), root)
    model.cube(bone, (x - 2.5, 5, -2), (x + 2.5, 8, 3), lit(P["limb_light"], P["limb"], P["limb_dark"]), name="thigh")
    model.cube(bone, (x - 2, 4, -1.5), (x + 2, 9, 2.5), lit(P["limb_light"], P["limb"], P["limb_dark"]), name="thigh")
    model.cube(bone, (x - 1, 2, -0.5), (x + 1, 5, 1.5), limb, name="shin")
    model.cube(bone, (x - 2, 0, -3), (x + 2, 2, 2), lit(P["limb_light"], P["limb"], P["limb_dark"]), name="foot")
    for dx in (-1.5, 1.5):
        model.cube(bone, (x + dx - 0.5, 0, -5), (x + dx + 0.5, 1, -3), lit(P["claw_tip"], P["claw"], P["limb_dark"]),
                   name="toe")


def add_ring(model, ring, at=lambda material: material):
    """The ring on this bone: a band of 16 boxes turned around its middle (every other one a hair bigger: their tops
    would flicker where they overlap), the bezel and, on a bone of its own, the diamond; each material through `at`."""
    cy = RING_CENTER[1]
    for k in range(16):
        model.cube(ring, (-2.5, cy - RING_HALF_HEIGHT, -RING_OUTER), (2.5, cy + RING_HALF_HEIGHT, -RING_INNER),
                   at(gold_band), rotation=(0, k * 22.5, 0), origin=RING_CENTER, inflate=0.02 if k % 2 else 0, name="band")
    cylinder_z(model, ring, (0, cy), BEZEL_Z[0], BEZEL_Z[1], BEZEL_DIAMETER, at(bezel), name="bezel")
    diamond = model.bone("diamond", STONE_CENTER, ring)
    pc.rounded(model, diamond, STONE_CENTER, (13, 13, 9), at(stone), power=2.2, name="diamond", glow=True)


def burning_glass():
    """The ring alone, upright, its diamond hanging under it (a burning glass): the middle of the diamond at the
    origin."""
    offset = -np.array(STONE_CENTER, dtype=float)

    def at(material):
        # the materials paint by where a texel is on the kickroach
        def paint(ctx):
            there = copy.copy(ctx)
            there.model = tuple(np.array(ctx.model) - offset)
            return material(there)

        return paint

    model = kit.Model(GLASS, offset=offset)
    root = model.bone(GLASS, STONE_CENTER)
    # turned so that the diamond, at the back of the ring, comes under it
    ring = model.bone("ring", STONE_CENTER, root, rotation=(90, 0, 0))
    add_ring(model, ring, at)
    return model


def kickroach():
    REST.clear()
    POSE.clear()
    model = kit.Model(NAME)
    root = model.bone(NAME, (0, 0, 0))
    for side in (-1, 1):
        leg(model, root, side)
    body = model.bone("body", (0, 8.5, 0), root)
    pc.rounded(model, body, (0, 15, 0), (12, 14, 11), body_paint, power=2.3, name="body")

    # the ring around the waist, the bezel at its back and the diamond in it
    ring = model.bone("ring", RING_CENTER, body, rotation=(RING_TILT, 0, 0))
    add_ring(model, ring)

    # the back plate, behind the head plate and lower, an X scratched on its right
    shell_bone = model.bone("shell", (0, SHELL_BASE, 3), body)
    slab(model, shell_bone, (0, 2.5), SHELL_BASE - 1, SHELL_BASE, (17, 13), brim, "shell_brim")
    dome(model, shell_bone, (0, SHELL_BASE, 2.5), (16, 9, 12),
         shell((0, SHELL_BASE, 2.5), (8, 9, 6), top=0.7, spots=((-6, 20, 5.5, 0.8),), scratch=(1, 3.5, 19),
               highlight=(-2, 4, 2.2), seed=3), power=3.0, name="shell")

    # the head: its plate with a brim over the face, the face, the jaw, the antennae
    head = model.bone("head", (0, 18, -1), body)
    slab(model, head, (0, -1.5), HEAD_BASE - 1, HEAD_BASE, (17, 15), brim, "head_brim")
    dome(model, head, (0, HEAD_BASE, -1), (16, 8, 14),
         shell((0, HEAD_BASE, -1), (8, 8, 7), top=0.62, spots=((-4.5, 26, -6.5, 0.8), (-6.5, 24, -3, 0.7), (5.5, 25.5, 2, 0.6)),
               highlight=(1, -3, 2.6), seed=7), power=3.0, name="head_plate")
    black = lit(P["black_light"], P["skin_face"], P["black_dark"])
    model.cube(head, (-5, 16.5, -7.5), (5, 20.5, -2.5),
               face_front(["kWWkkkkWWk",
                           "kkWwkkwWkk",
                           "kkkkkkkkkk",
                           "PTTTTTTTTP"], 5, 20.5, black), name="face")
    # the tips of the upper teeth, just in front of the jaw (they stay when it drops): with the row above, pointed
    model.cube(head, (-4, 15.5, -7.75), (4, 16.5, -7.75), grid([".T.TT.T."], FACE_COLORS, flip=True), name="teeth")
    # the inside of the mouth, seen when the jaw drops
    model.cube(head, (-3.5, 13.5, -6.5), (3.5, 16.5, -3.5), lit(P["throat"], P["mouth"], P["mouth"]), name="throat")
    jaw = model.bone("jaw", (0, 16.5, -3.5), head)
    model.cube(jaw, (-4, 13.5, -7.5), (4, 16.5, -3.5),
               face_front(["DDDDDDDD",
                           "DtDTTDtD",
                           "pPPPPPPp"], 4, 16.5, lit(P["mouth"], P["skin_face"], P["black_dark"])), name="jaw")
    # spikes on its chin and its cheeks
    model.cube(jaw, (-4, 11.5, -7.5), (4, 13.5, -7.5), grid(["XXXXXXXX", "X.X..X.X"], SPIKE_COLORS), name="chin")
    for side in (-1, 1):
        model.cube(head, (side * 5, 15.5, -7), (side * 5, 18.5, -4), grid(["X..", "XX.", "XXX"], SPIKE_COLORS, 2),
                   rotation=(0, -side * 25, 0), origin=(side * 5, 17, -4), name="cheek_spikes")
    # the antennae: crossed planes rising from the front of the head plate, leaning back and out a little; a thin
    # stalk, darker joints, a pointed tip
    rows = [".X.", ".X.", ".k.", ".X.", ".j.", ".k.", ".X.", ".j.", ".k.", ".X.", ".j.", "XkX"]
    for side in (-1, 1):
        s = "left" if side < 0 else "right"
        base = (side * 2.5, 25.5, -7)
        rot = (12, 0, -side * 8)
        antenna = model.bone(f"antenna_{s}", base, head, rotation=rot)
        REST[antenna.name] = rot
        bx, by, bz = base
        model.cube(antenna, (bx - 0.5, by - 1, bz - 0.5), (bx + 0.5, by, bz + 0.5), lit(P["limb"], P["black_dark"], P["black_dark"]),
                   name="antenna_base")
        model.cube(antenna, (bx - 1.5, by, bz), (bx + 1.5, by + len(rows), bz), grid(rows, ANTENNA_COLORS), name="antenna")
        model.cube(antenna, (bx, by, bz - 1.5), (bx, by + len(rows), bz + 1.5), grid(rows, ANTENNA_COLORS, 2),
                   name="antenna")

    # four arms: the upper pair spread out, claws forward; the lower pair holding the ring at its front
    tilt = kit.euler_matrix(RING_TILT, 0, 0)
    grip = tilt @ np.array([9.5 * math.sin(math.radians(50)), RING_HALF_HEIGHT + 1, -9.5 * math.cos(math.radians(50))])
    grip = grip + RING_CENTER
    for side in (-1, 1):
        arm(model, body, side, "arm", (5.5, 19, -1.5), 6, (1, 0.6, 0.15), (0.45, -0.3, -0.85), fore=6)
        arm(model, body, side, "arm_low", (5.5, 15.5, -2), 4, (1, 0.35, -0.3), hand_at=tuple(grip))
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back, the body leans forward), -x raises
# it; positions: -z forward. The arms are posed by the directions of their two segments (see arms()).

swing = pc.swing


def keys(*frames):
    """Keyframes from (time, vector) pairs, eased in and out, the first without easing."""
    return [(t, list(v), None if k == 0 else S) for k, (t, v) in enumerate(frames)]


def once(length, bones):
    return {"length": length, "loop": "once", "bones": bones}


def merge(*parts):
    out = {}
    for part in parts:
        for bone, channels in part.items():
            out.setdefault(bone, {}).update(channels)
    return out


def arm_pose(side, upper_dir, fore_dir, low=False):
    """The animation rotations turning an arm so that its upper segment points toward upper_dir and its forearm
    toward fore_dir, both in the frame of the body: {bone: rotation}."""
    s = "left" if side < 0 else "right"
    up, fo = (f"arm_low_{s}", f"forearm_low_{s}") if low else (f"arm_{s}", f"forearm_{s}")
    want_up = aim(upper_dir)
    want_fo = aim(fore_dir, kit.euler_matrix(*want_up))
    rotations = {}
    for bone, want in ((up, want_up), (fo, want_fo)):
        rest = REST[bone]
        rotations[bone] = [-(want[0] - rest[0]), 0, want[2] - rest[2]]
    return rotations


def arms(poses, low=False):
    """Keyframes of a pair of arms (the upper one, or the lower one with low) from [(time, upper_dir, fore_dir)], the
    directions of the right arm (+x) in the frame of the body, mirrored for the left one; "rest" for the rest pose."""
    rest = POSE["arm_low" if low else "arm"]
    out = {}
    for k, (t, *dirs) in enumerate(poses):
        upper_dir, fore_dir = rest if dirs == ["rest"] else dirs
        for side in (-1, 1):
            u = (side * upper_dir[0], upper_dir[1], upper_dir[2])
            f = (side * fore_dir[0], fore_dir[1], fore_dir[2])
            for bone, rot in arm_pose(side, u, f, low=low).items():
                out.setdefault(bone, {"rotation": []})["rotation"].append((t, rot, None if k == 0 else S))
    return out


def gait(length, leg_swing, bounce, arm_swing, sway, nod, lean=0.0, sound="walk"):
    """A walk or a run on its two short legs: legs swinging, the body bobbing and swaying, the head nodding, the
    upper arms swinging against the legs, the ring bobbing and rocking a moment after the body, the antennae
    wagging."""
    h, q = length / 2, length / 4
    late = 0.06 * length
    return {"length": length, "loop": "loop", "sounds": [(0.0, sound), (h, sound)], "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, bounce, 0], O), (length, [0, 0, 0], I)],
                 "rotation": [(0, [lean, 0, sway], None), (h, [lean, 0, -sway], S), (length, [lean, 0, sway], S)]},
        "head": {"rotation": [(0, [nod, 0, 0], None), (q, [-nod, 0, 0], S), (h, [nod, 0, 0], S),
                              (3 * q, [-nod, 0, 0], S), (length, [nod, 0, 0], S)]},
        "leg_left": {"rotation": swing(length, leg_swing, 0)},
        "leg_right": {"rotation": swing(length, leg_swing, 0.5)},
        "arm_left": {"rotation": swing(length, arm_swing, 0.5)},
        "arm_right": {"rotation": swing(length, arm_swing, 0)},
        "forearm_left": {"rotation": swing(length, arm_swing * 0.6, 0.5)},
        "forearm_right": {"rotation": swing(length, arm_swing * 0.6, 0)},
        "ring": {"position": [(0, [0, -bounce * 0.4, 0], None), (q + late, [0, bounce * 0.6, 0], O),
                              (h, [0, -bounce * 0.4, 0], I), (3 * q + late, [0, bounce * 0.6, 0], O),
                              (length, [0, -bounce * 0.4, 0], I)],
                 "rotation": [(0, [0, 0, -sway * 1.3], None), (h, [0, 0, sway * 1.3], S), (length, [0, 0, -sway * 1.3], S)]},
        "antenna_left": {"rotation": swing(length, 8, 0.5)},
        "antenna_right": {"rotation": swing(length, 8, 0)},
    }}


def idle(length=3.0):
    """Breathing, looking about, a chatter of its jaw, the antennae twitching, the ring rocking a little round its
    waist, the claws flexing."""
    L = length
    return {"length": L, "loop": "loop", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.3, 0], S), (L, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.3, [-3, 8, 2], S), (L * 0.5, [-3, 8, 2], None),
                              (L * 0.8, [2, -6, -1], S), (L, [0, 0, 0], S)]},
        "jaw": {"rotation": [(0, [0, 0, 0], None), (L * 0.55, [0, 0, 0], None), (L * 0.6, [14, 0, 0], S),
                             (L * 0.65, [2, 0, 0], S), (L * 0.7, [14, 0, 0], S), (L * 0.78, [0, 0, 0], S)]},
        "antenna_left": {"rotation": [(0, [0, 0, 0], None), (L * 0.2, [-6, 0, -4], S), (L * 0.25, [2, 0, 2], S),
                                      (L * 0.6, [-4, 0, 0], S), (L, [0, 0, 0], S)]},
        "antenna_right": {"rotation": [(0, [0, 0, 0], None), (L * 0.35, [-6, 0, 4], S), (L * 0.4, [2, 0, -2], S),
                                       (L * 0.7, [-4, 0, 0], S), (L, [0, 0, 0], S)]},
        "ring": {"rotation": [(0, [0, 0, 0], None), (L * 0.25, [0, 8, 2], S), (L * 0.75, [0, -8, -2], S), (L, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (L * 0.5, [0, 0.4, 0], S), (L, [0, 0, 0], S)]},
        "forearm_left": {"rotation": swing(L, 5, 0, axis=2)},
        "forearm_right": {"rotation": swing(L, 5, 0.5, axis=2)},
        "arm_left": {"rotation": swing(L, 4, 0.5, axis=2)},
        "arm_right": {"rotation": swing(L, 4, 0, axis=2)},
    }}


# the ring level and half a turn round, the diamond in front of it (its tilt at rest taken off)
AIMED = [RING_TILT, 180, 0]
# the hands of the right arms on the bezel then, and where their shoulders are, how long their upper segments are
GRIP_UP = ((7, 18.5, -11), (5.5, 19, -1.5), 6, (1, 0.25, -0.8))
GRIP_LOW = ((8, 10.5, -11), (5.5, 15.5, -2), 4, (1, -0.2, -0.6))


def grip(hand, shoulder, upper, upper_dir):
    """The directions of the two segments of an arm putting its hand there, its elbow out toward upper_dir."""
    upper_dir = np.array(upper_dir, dtype=float)
    elbow = np.array(shoulder) + upper * upper_dir / np.linalg.norm(upper_dir)
    return tuple(upper_dir), tuple(np.array(hand) - elbow)


def spun(keyframes, end, cut):
    """Keyframes of a ring turned several times: at `end` it goes from its last turn to the same angle without the
    turns (`cut`), or it would unwind them all in the next animation."""
    return keyframes + [(round(end + 0.001, 3), list(cut), None)]


def laser(grab, length):
    """The start of Blathération, after its AnimAttaque1 (frames 0 to 25): crouches as its ring gleams, winds it up a
    little the other way, lets it go and throws its arms out, its mouth wide open, the ring whirling round its waist two
    turns and a half; catches it at `grab`, the diamond in front of it, and braces behind it."""
    crouch, wind, go = 0.14, 0.56, 0.62
    out_up = ((1, 1.0, 0.2), (0.8, 0.9, -0.2))
    out_low = ((1, 0.1, 0.1), (1, 0.1, -0.5))
    return once(length, merge({
        "ring": {"rotation": spun([(0, [0, 0, 0], None), (0.2, [0, 0, 0], None), (wind, [0, -55, 0], S), (go, [-6, -45, 0], I),
                                   (grab - 0.06, [RING_TILT, 800, 0], None), (grab, [RING_TILT, 908, 0], O),
                                   (length - 0.02, [RING_TILT, 900, 0], S)], length - 0.02, AIMED),
                 "position": keys((0, [0, 0, 0]), (crouch, [0, -0.8, 0]), (wind, [0, 0.3, 0]), ((go + grab) / 2, [0, 1, 0]),
                                  (grab, [0, 0.3, 0]), (length, [0, 1, 0]))},
        "diamond": {"scale": keys((0, [1, 1, 1]), (crouch, [1.15, 1.15, 1.15]), (0.25, [1, 1, 1]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (crouch, [8, 0, 0]), (0.25, [0, 4, 0]), (wind, [5, 16, 0]), (go + 0.06, [-10, -8, 0]),
                                  ((go + grab) / 2 + 0.05, [-8, 6, 3]), (grab, [10, 0, 0]), (length, [3, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (crouch, [0, -1.2, 0]), (wind, [0, -0.4, 0]), (go + 0.06, [0, 1, 0]),
                                  (grab, [0, -0.6, -0.8]), (length, [0, 0.6, 0.4]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (crouch, [6, 0, 0]), (wind, [2, 12, 0]), (go + 0.06, [-22, 0, 0]),
                                  (grab - 0.1, [-18, 0, 0]), (grab, [8, 0, 0]), (length, [-6, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (grab, [0, 0, 0]), (length, [0, 1, 0.5]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (wind, [6, 0, 0]), (go + 0.06, [38, 0, 0]), (grab - 0.1, [30, 0, 0]),
                                 (grab, [2, 0, 0]), (length, [4, 0, 0]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (wind, [-10, 0, -6]), (go + 0.1, [-40, 0, -14]), (grab, [18, 0, 0]),
                                          (length, [-12, 0, -4]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (wind, [-10, 0, 6]), (go + 0.1, [-40, 0, 14]), (grab, [18, 0, 0]),
                                           (length, [-12, 0, 4]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (go, [0, 0, -4]), (grab, [-14, 0, -12]), (length, [-12, 0, -12]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (go, [0, 0, 4]), (grab, [14, 0, 12]), (length, [12, 0, 12]))},
    }, arms([(0, "rest"), (wind, (1, 0.5, 0.4), (0.6, 0.3, -0.9)), (go + 0.06, *out_up), (grab - 0.1, *out_up),
             (grab, *grip(*GRIP_UP)), (length, *grip(*GRIP_UP))]),
        arms([(0, "rest"), (wind, "rest"), (go + 0.06, *out_low), (grab - 0.1, *out_low), (grab, *grip(*GRIP_LOW)),
              (length, *grip(*GRIP_LOW))], low=True)))


def braced(length, lean, back, rise, head, gape, swell, shake):
    """Holding its ring, the diamond in front of it, as in the end of laser(): leaning by `lean`, pushed `back`, its
    mouth open by `gape`, the diamond swollen between `swell` times; trembling by `shake`. A loop."""
    n = 4
    times = [length * k / n for k in range(n + 1)]
    sign = [0, 1, -0.6, 0.7, 0]
    low, high = swell

    def shaking(base, amounts, smooth=S):
        return [(t, [b + a * sign[k] * shake for b, a in zip(base, amounts)], None if k == 0 else smooth)
                for k, t in enumerate(times)]

    hold_up, hold_low = grip(*GRIP_UP), grip(*GRIP_LOW)
    return {"length": length, "loop": "loop", "bones": merge({
        "ring": {"rotation": shaking(AIMED, (1, 0.8, 1.2)), "position": shaking((0, 1, back), (0.25, 0.3, 0.3))},
        "diamond": {"scale": [(0, [low] * 3, None), (length / 2, [high] * 3, S), (length, [low] * 3, S)]},
        "body": {"rotation": shaking((lean, 0, 0), (0.6, 0.4, 0.8)), "position": shaking((0, rise, back + 0.4), (0.15, 0.15, 0.2))},
        "head": {"rotation": shaking((head, 0, 0), (1.5, 1, 1.5)), "position": [(0, [0, 1, 0.5], None), (length, [0, 1, 0.5], None)]},
        "jaw": {"rotation": shaking((gape, 0, 0), (4, 0, 0))},
        "antenna_left": {"rotation": shaking((-12 + head, 0, -4), (4, 0, 5))},
        "antenna_right": {"rotation": shaking((-12 + head, 0, 4), (4, 0, -5))},
        "leg_left": {"rotation": [(0, [-12, 0, -12], None), (length, [-12, 0, -12], None)]},
        "leg_right": {"rotation": [(0, [12, 0, 12], None), (length, [12, 0, 12], None)]},
    }, arms([(0, *hold_up), (length, *hold_up)]), arms([(0, *hold_low), (length, *hold_low)], low=True))}


def laser_end(length):
    """The end of Blathération (frames 43 to 60): the diamond cools, it lets its ring go, which whirls back to its
    place behind it, and gets its breath back."""
    go, caught = 0.18, length - 0.18
    out_up = ((1, 1.0, 0.2), (0.8, 0.9, -0.2))
    out_low = ((1, 0.1, 0.1), (1, 0.1, -0.5))
    return once(length, merge({
        "ring": {"rotation": spun([(0, AIMED, None), (go, AIMED, None), (caught, [0, 740, 0], O), (length - 0.02, [0, 720, 0], S)],
                                  length - 0.02, (0, 0, 0)),
                 "position": keys((0, [0, 1, 0]), (go, [0, 0.4, 0]), (caught, [0, 0.8, 0]), (length, [0, 0, 0]))},
        "diamond": {"scale": keys((0, [1.15, 1.15, 1.15]), (go, [1, 1, 1]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [3, 0, 0]), (go, [8, 0, 0]), (go + 0.12, [-8, 0, 3]), (caught, [4, 0, -2]), (length, [0, 0, 0])),
                 "position": keys((0, [0, 0.6, 0.4]), (go, [0, -0.8, 0]), (go + 0.12, [0, 0.8, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [-6, 0, 0]), (go, [10, 0, 0]), (go + 0.12, [-14, 0, 0]), (length, [0, 0, 0])),
                 "position": keys((0, [0, 1, 0.5]), (go, [0, 0, 0]), (length, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [4, 0, 0]), (go + 0.12, [26, 0, 0]), (caught, [10, 0, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [-12, 0, -12]), (go, [-6, 0, -8]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [12, 0, 12]), (go, [6, 0, 8]), (length, [0, 0, 0]))},
    }, arms([(0, *grip(*GRIP_UP)), (go, *grip(*GRIP_UP)), (go + 0.12, *out_up), (caught, *out_up), (length, "rest")]),
        arms([(0, *grip(*GRIP_LOW)), (go, *grip(*GRIP_LOW)), (go + 0.12, *out_low), (caught, *out_low), (length, "rest")],
             low=True)))


# the ring away (a scale of 0 would break its normals)
GONE = [0.001, 0.001, 0.001]
# how high over its head it throws its ring, in texels above its waist: its burning glass appears there
THROW_HEIGHT = 26
# without its ring: an arm conducting the light in the air, the lower hands on its hips
CONDUCT_UP, CONDUCT_DOWN = ((0.8, 1.2, -0.1), (0.1, 1, -0.5)), ((0.8, 1.2, -0.1), (0.5, 0.7, -1))
ON_HIPS = ((1, -0.5, 0.3), (-0.9, -0.5, -0.5))


def glass(release, length):
    """The start of Effet Loupe: crouches and grabs its ring, heaves it up over its head and throws it in the air at
    `release`, then laughs, its arms still up."""
    down = release - 0.2
    heave = ((0.5, 1.5, -0.3), (-0.1, 1, -0.1))
    return once(length, merge({
        "ring": {"position": keys((0, [0, 0, 0]), (down, [0, -2, 0]), (release - 0.06, [0, 15, 0]), (release, [0, THROW_HEIGHT, 0])),
                 "rotation": keys((0, [0, 0, 0]), (down, [10, 0, 0]), (release, [-60, 40, 0])),
                 "scale": [(0, [1, 1, 1], None), (release, [1, 1, 1], None), (release + 0.01, GONE, None), (length, GONE, None)]},
        "body": {"rotation": keys((0, [0, 0, 0]), (down, [18, 0, 0]), (release, [-16, 0, 0]), (release + 0.15, [-10, 0, 0]),
                                  (length, [-6, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (down, [0, -2.2, 0]), (release, [0, 1.6, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (down, [14, 0, 0]), (release, [-30, 0, 0]), (length, [-18, 0, 0]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (down, [2, 0, 0]), (release, [32, 0, 0]), (length, [20, 0, 0]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (down, [14, 0, 0]), (release, [-40, 0, -10]), (length, [-10, 0, -4]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (down, [14, 0, 0]), (release, [-40, 0, 10]), (length, [-10, 0, 4]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (down, [-12, 0, -8]), (release, [0, 0, -4]), (length, [0, 0, -4]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (down, [-12, 0, 8]), (release, [0, 0, 4]), (length, [0, 0, 4]))},
    }, arms([(0, "rest"), (down, (1, -0.4, -0.5), (0.2, -0.7, -0.9)), (release - 0.06, *heave), (release + 0.1, (0.6, 1.6, 0), (0.3, 1, -0.1)),
             (length, *CONDUCT_UP)]),
        arms([(0, "rest"), (down, (1, -0.2, -0.4), (0.2, -0.6, -0.8)), (release - 0.06, (1, 1, -0.3), (0.1, 1, -0.2)),
              (release + 0.1, (1, 0.6, 0), (0.6, 0.6, -0.3)), (length, *ON_HIPS)], low=True)))


def glass_hold(length):
    """Effet Loupe: its ring in the air over its target, it leads the light with its upper claws and laughs at it, its
    head thrown back, its lower hands on its hips. A loop."""
    q = length / 4
    laugh = [length * k / 12 for k in range(13)]
    up = arms([(0, *CONDUCT_UP), (length / 2, *CONDUCT_DOWN), (length, *CONDUCT_UP)])
    # the other arm against it
    for bone, channels in arms([(0, *CONDUCT_DOWN), (length / 2, *CONDUCT_UP), (length, *CONDUCT_DOWN)]).items():
        if bone.endswith("left"):
            up[bone] = channels
    return {"length": length, "loop": "loop", "bones": merge({
        "ring": {"scale": [(0, GONE, None), (length, GONE, None)]},
        "body": {"rotation": [(0, [-6, 0, 2], None), (2 * q, [-6, 0, -2], S), (length, [-6, 0, 2], S)],
                 "position": [(t, [0, 0.5 if k % 2 else 0, 0], None if k == 0 else S) for k, t in enumerate(laugh)]},
        "head": {"rotation": [(0, [-18, 6, 0], None), (q, [-22, 0, 0], S), (2 * q, [-18, -6, 0], S), (3 * q, [-22, 0, 0], S),
                              (length, [-18, 6, 0], S)]},
        "jaw": {"rotation": [(t, [34 if k % 2 else 14, 0, 0], None if k == 0 else S) for k, t in enumerate(laugh)]},
        "antenna_left": {"rotation": [(0, [-10, 0, -4], None), (2 * q, [-16, 0, 4], S), (length, [-10, 0, -4], S)]},
        "antenna_right": {"rotation": [(0, [-10, 0, 4], None), (2 * q, [-16, 0, -4], S), (length, [-10, 0, 4], S)]},
        "leg_left": {"rotation": [(0, [0, 0, -4], None), (length, [0, 0, -4], None)]},
        "leg_right": {"rotation": [(0, [0, 0, 4], None), (length, [0, 0, 4], None)]},
    }, up, arms([(0, *ON_HIPS), (length, *ON_HIPS)], low=True))}


def glass_end(catch, length):
    """The end of Effet Loupe: it raises its arms, its ring falls back around its waist at `catch`, whirling, and it
    holds it again."""
    raised = ((0.6, 1.6, 0), (0.3, 1, -0.1))
    return once(length, merge({
        "ring": {"scale": [(0, GONE, None), (0.1, GONE, None), (0.11, [1, 1, 1], None), (length, [1, 1, 1], None)],
                 "position": keys((0, [0, THROW_HEIGHT, 0]), (0.11, [0, THROW_HEIGHT, 0]), (catch, [0, -1.5, 0]),
                                  (catch + 0.12, [0, 1, 0]), (length, [0, 0, 0])),
                 "rotation": spun([(0, [0, -300, 0], None), (0.11, [-30, -300, 0], None), (catch, [0, 0, 0], None),
                                   (length - 0.1, [0, 360, 0], O)], length - 0.1, (0, 0, 0))},
        "body": {"rotation": keys((0, [-6, 0, 0]), (0.15, [-12, 0, 0]), (catch, [8, 0, 0]), (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (0.15, [0, 0.8, 0]), (catch, [0, -1.6, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [-18, 0, 0]), (0.15, [-30, 0, 0]), (catch, [10, 0, 0]), (length, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [20, 0, 0]), (0.15, [10, 0, 0]), (catch, [2, 0, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, -4]), (catch, [-10, 0, -8]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 4]), (catch, [-10, 0, 8]), (length, [0, 0, 0]))},
    }, arms([(0, *CONDUCT_UP), (0.15, *raised), (catch, (1, 0.9, 0.1), (0.8, 0.5, -0.4)), (length, "rest")]),
        arms([(0, *ON_HIPS), (0.15, (1, 0.8, 0), (0.7, 0.7, -0.3)), (catch, (1, 0.7, 0), (0.8, 0.4, -0.4)), (length, "rest")],
             low=True)))


def hula_hoop(hit, length):
    """Kankroulahoup, after its AnimAttaque2: raises its upper arms, lets go of the ring and spins it around its
    waist like a hula hoop, faster and faster, swaying its hips against it; the ring at its fastest and widest at
    `hit`, then it slows down and is caught again."""
    # the spin of the ring (degrees), its speed growing to the hit then falling: 6 turns, the same as none
    spin = [(0, 0), (0.25, 60), (0.45, 300), (0.65, 720), (hit, 1080), (0.95, 1440), (1.15, 1800), (1.4, 2160)]
    ring_rot = [(t, [0, a, 0], I if k == 1 else None) for k, (t, a) in enumerate(spin)] + [(1.401, [0, 0, 0], None)]
    # the hips sway one way and the hoop the other, wider as it speeds up
    sways = [0.25 + 0.15 * k for k in range(8)]
    hips, hoop, body_rot = [(0, [0, 0, 0], None)], [(0, [0, 0, 0], None)], [(0, [0, 0, 0], None)]
    for k, t in enumerate(sways):
        a = 1 if k % 2 == 0 else -1
        grow = min(1.0, (t - 0.1) / (hit - 0.1)) if t <= hit else max(0.3, 1 - (t - hit) / 0.8)
        hips.append((t, [a * 1.0 * grow, 0, 0], S))
        hoop.append((t, [-a * 1.6 * grow, 0.6 * grow, a * 0.8 * grow], S))
        body_rot.append((t, [0, 0, a * 5 * grow], S))
    for channel in (hips, hoop, body_rot):
        channel.append((length, [0, 0, 0], S))
    return once(length, merge({
        "body": {"position": hips, "rotation": body_rot},
        "ring": {"rotation": ring_rot, "position": hoop,
                 "scale": keys((0, [1, 1, 1]), (hit - 0.1, [1.05, 1, 1.05]), (hit, [1.2, 1.1, 1.2]),
                               (hit + 0.15, [1.08, 1, 1.08]), (1.4, [1, 1, 1]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (0.3, [-12, 0, 0]), (hit, [-20, 0, 0]), (1.2, [-10, 0, 0]), (length, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (0.3, [10, 0, 0]), (hit, [30, 0, 0]), (hit + 0.1, [15, 0, 0]),
                                 (hit + 0.2, [28, 0, 0]), (hit + 0.3, [12, 0, 0]), (length, [0, 0, 0]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (hit, [-25, 0, -10]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (hit, [-25, 0, 10]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (0.25, [0, 0, -10]), (1.3, [0, 0, -10]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (0.25, [0, 0, 10]), (1.3, [0, 0, 10]), (length, [0, 0, 0]))},
    }, arms([(0, "rest"), (0.3, (1, 1.3, 0.1), (0.5, 1, -0.2)), (hit, (1, 1.5, 0), (0.3, 1, 0.1)),
             (1.3, (1, 1.3, 0.1), (0.5, 1, -0.2)), (length, "rest")]),
        arms([(0, "rest"), (0.25, (1, 0.6, 0.2), (1, 0.2, -0.3)), (1.35, (1, 0.6, 0.2), (1, 0.2, -0.3)),
              (length, "rest")], low=True)))


def swear(release, length):
    """Sfvc%$*$R ?, after its AnimAttaque0: shakes its fists in the air and swears (its jaw chattering, its head
    shaking), curls up in a ball at `release` (its bubble: it teleports, vanishes or calls a Vilinsekt), then pops
    back out."""
    shake = [0.1 + 0.06 * k for k in range(5)]
    curl0, pop = release - 0.15, release + 0.18
    fists = [(0, "rest"), (0.1, (1, 1.2, -0.2), (0.2, 1, -0.5))]
    for k, t in enumerate(shake[1:]):
        fists.append((t, (1, 1.2, -0.2), (0.35 if k % 2 == 0 else 0.05, 1, -0.5)))
    fists += [(curl0, (1, 1.1, -0.2), (0.2, 1, -0.5)), (release, (0.5, -0.2, -0.8), (-1, 0.1, -0.4)),
              (pop, (1, 1, 0), (0.8, 0.8, -0.2)), (length, "rest")]
    return once(length, merge({
        NAME: {"scale": keys((0, [1, 1, 1]), (curl0, [1, 1, 1]), (release, [1.1, 0.72, 1.1]), (pop, [0.92, 1.12, 0.92]),
                             (pop + 0.15, [1.04, 0.97, 1.04]), (length, [1, 1, 1]))},
        "body": {"rotation": [(0, [0, 0, 0], None)] + fam.shiver([0, 0, 0], shake, 4, axis=2)
                 + [(curl0, [-5, 0, 0], S), (release, [28, 0, 0], S), (pop, [-10, 0, 0], S), (length, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None)] + fam.shiver([-8, 0, 0], shake, 12, axis=1)
                 + [(curl0, [-10, 0, 0], S), (release, [30, 0, 0], S), (pop, [-15, 0, 0], S), (length, [0, 0, 0], S)]},
        "jaw": {"rotation": [(0, [0, 0, 0], None)] + [(t, [25 if k % 2 == 0 else 4, 0, 0], S) for k, t in enumerate(shake)]
                + [(curl0, [10, 0, 0], S), (release, [0, 0, 0], S), (pop, [25, 0, 0], S), (length, [0, 0, 0], S)]},
        "antenna_left": {"rotation": [(0, [0, 0, 0], None)] + fam.shiver([-10, 0, 0], shake, 10, axis=2)
                         + [(release, [-50, 0, -10], S), (pop, [10, 0, 0], S), (length, [0, 0, 0], S)]},
        "antenna_right": {"rotation": [(0, [0, 0, 0], None)] + fam.shiver([-10, 0, 0], shake, 10, axis=2)
                          + [(release, [-50, 0, 10], S), (pop, [10, 0, 0], S), (length, [0, 0, 0], S)]},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (curl0, [0, 0, 0]), (release, [-35, 0, -10]), (pop, [5, 0, 0]),
                                      (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (curl0, [0, 0, 0]), (release, [-35, 0, 10]), (pop, [5, 0, 0]),
                                       (length, [0, 0, 0]))},
        "ring": {"rotation": keys((0, [0, 0, 0]), (curl0, [0, 0, 0]), (release, [-12, 0, 0]), (pop, [6, 0, 0]),
                                  (length, [0, 0, 0]))},
    }, arms(fists), arms([(0, "rest"), (curl0, "rest"), (release, (0.8, -0.3, -0.6), (-1, 0.2, -0.3)),
                          (pop, (1, -0.1, 0.1), (1, -0.4, -0.3)), (length, "rest")], low=True)))


# its entrance: the ring hits the ground, it lands in it, it whirls it round its waist until it catches it, it shouts
RING_FALL, LANDING, WHIRL, CAUGHT, SHOUT = 0.45, 1.75, 2.05, 3.3, 3.45
# how high it falls from, and its ring, in texels
SKY, RING_SKY = 400, 300


def ring_tilt(tilt):
    """The animation rotation about x turning the ring to this tilt, its back up: 0 level, 90 on its edge, the diamond
    on top."""
    return RING_TILT + tilt


def ring_height(tilt):
    """How high its middle is over its place on the waist, standing on the ground at this tilt."""
    t = math.radians(tilt)
    return RING_OUTER * math.sin(t) + RING_HALF_HEIGHT * math.cos(t) - RING_CENTER[1]


def sky_entrance(length):
    """Its entrance: its ring falls alone from above, bounces, spins on its edge like a coin, the diamond on top, then
    wobbles down, faster and faster; it drops right into it, curled up, squats as it lands, the ring thrown up by the
    shock falling round its waist, which it whirls, its arms out, roaring with laughter (its AnimAttaque3, only in the
    sprites: a spell it never casts); it catches it, and bends toward the players to shout at them."""
    start = LANDING - 0.45
    # the ring hangs from the body, which is in the sky until it lands: its position makes up for it
    quick, slow = "easeInQuad", "easeOutQuad"
    edge, low = ring_height(90), ring_height(16)
    half = ring_height(52)
    ring_at = [(0, RING_SKY, None), (RING_FALL, edge, quick), (0.6, edge + 12, slow), (0.75, edge, quick), (0.82, edge + 2.5, slow),
               (0.89, edge, quick), (start - 0.15, edge, None), (start, half, S)]
    ring_pos = [(t, [0, y - SKY, 0], e) for t, y, e in ring_at]
    ring_pos += [(LANDING, [0, low + 3, 0], quick), (LANDING + 0.2, [0, 8, 0], slow), (LANDING + 0.36, [0, 0.5, 0], quick)]
    hula = [WHIRL + 0.16 * k for k in range(1, 8)]
    ring_pos += [(t, [(-1.5 if k % 2 else 1.5), 1.2 if k % 2 else 0.4, 0.8 if k % 2 else -0.8], S) for k, t in enumerate(hula)]
    ring_pos += [(CAUGHT, [0, 0.6, 0], S), (SHOUT, [0, 1.2, -0.6], S), (length - 0.2, [0, 1, -0.4], S), (length, [0, 0, 0], S)]
    turns = [(0, 0, 90), (RING_FALL, 420, 90), (0.89, 900, 90), (start - 0.15, 1150, 90), (start, 1350, 52), (LANDING, 2050, 16),
             (LANDING + 0.2, 2200, 30), (LANDING + 0.36, 2340, 4), (CAUGHT - 0.1, 4120, 2), (CAUGHT, 4320, 20)]
    ring_rot = spun([(t, [ring_tilt(tilt), turn, 0], None if t < CAUGHT else O) for t, turn, tilt in turns], CAUGHT, (0, 0, 0))
    ring_rot += [(SHOUT, [0, 0, 0], None)] + fam.shiver([0, 0, 0], [SHOUT + 0.07 * (k + 1) for k in range(5)], 4, axis=2) \
        + [(length, [0, 0, 0], S)]
    sways = [(t, 1 if k % 2 else -1) for k, t in enumerate(hula)]
    laughs = [WHIRL + 0.08 * k for k in range(1, 15)]
    trembles = [SHOUT + 0.07 * (k + 1) for k in range(5)]
    end = length - 0.2

    def in_the_sky(*after):
        return [(0, [0, SKY, 0], None), (start, [0, SKY, 0], None), (LANDING, list(after[0]), quick)] + [(t, list(v), S) for t, v in after[1:]]

    def leg(side):
        return {"position": in_the_sky((0, 0, 0)),
                "rotation": [(0, [-70, 0, side * 8], None), (LANDING - 0.12, [-70, 0, side * 8], None), (LANDING, [-15, 0, side * 8], O),
                             (LANDING + 0.08, [-20, 0, side * 24], S), (WHIRL, [0, 0, side * 10], S), (CAUGHT, [0, 0, side * 10], S),
                             (SHOUT, [0, 0, side * 14], S), (end, [0, 0, side * 14], S), (length, [0, 0, 0], S)]}

    def antenna(side):
        return {"rotation": [(0, [-25, 0, side * 4], None), (LANDING - 0.05, [-25, 0, side * 4], None), (LANDING + 0.1, [45, 0, side * 10], O),
                             (WHIRL, [-20, 0, side * 6], S)]
                + [(t, [-12, 0, side * (14 if k % 2 else 2)], S) for k, t in enumerate(hula)]
                + [(SHOUT, [-35, 0, side * 16], S)] + fam.shiver([-35, 0, side * 16], trembles, 7, axis=2) + [(length, [0, 0, 0], S)]}

    curled_up, curled_low = ((0.5, -0.2, -0.8), (-1, 0.1, -0.4)), ((0.8, -0.3, -0.6), (-1, 0.2, -0.3))
    squat_up, squat_low = ((1, -0.5, -0.5), (0.2, -1, -0.3)), ((1, -0.3, -0.2), (0.3, -1, -0.2))
    out_up = [((1, 0.35, 0.1), (0.8, 0.6, -0.1)), ((1, 0.1, 0.1), (0.9, 0.2, -0.2))]
    out_low = ((1, 0.5, 0.3), (1, 0.7, -0.3))
    claws_up, claws_low = ((1, 0.6, -0.5), (0.3, 0.5, -1)), ((1, 0.1, -0.5), (0.6, 0.1, -1))
    return once(length, merge({
        NAME: {"scale": keys((0, [1, 1, 1]), (LANDING, [1, 1, 1]), (LANDING + 0.06, [1.16, 0.8, 1.16]), (LANDING + 0.2, [0.96, 1.05, 0.96]),
                             (WHIRL, [1, 1, 1]), (length, [1, 1, 1]))},
        "body": {"position": in_the_sky((0, -3, 0), (LANDING + 0.1, (0, -4, 0)), (WHIRL, (0, 0.5, 0)),
                                        *((t, (a * 1.2, 0.4, 0)) for t, a in sways), (CAUGHT, (0, -1, 0.6)), (SHOUT, (0, 0.8, -1)),
                                        (end, (0, 0.6, -0.8)), (length, (0, 0, 0))),
                 # upright until it landed: its ring turns with it
                 "rotation": [(0, [0, 0, 0], None), (LANDING, [0, 0, 0], None), (LANDING + 0.1, [16, 0, 0], O), (WHIRL, [-8, 0, 0], S)]
                 + [(t, [-8, 0, a * 5], S) for t, a in sways] + [(CAUGHT, [-12, 0, 0], S), (SHOUT, [16, 0, 0], S)]
                 + fam.shiver([15, 0, 0], trembles, 2.5, axis=2) + [(length, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [24, 0, 0], None), (LANDING, [24, 0, 0], None), (LANDING + 0.1, [34, 0, 0], O), (WHIRL, [-22, 0, 0], S)]
                 + [(t, [-20 if k % 2 else -26, a * 5, 0], S) for k, (t, a) in enumerate(sways)]
                 + [(CAUGHT, [-18, 0, 0], S), (SHOUT, [-20, 0, 0], S)] + fam.shiver([-20, 0, 0], trembles, 3, axis=1)
                 + [(length, [0, 0, 0], S)]},
        "jaw": {"rotation": [(0, [0, 0, 0], None), (LANDING + 0.1, [0, 0, 0], None), (WHIRL, [32, 0, 0], S)]
                + [(t, [18 if k % 2 else 38, 0, 0], S) for k, t in enumerate(laughs)]
                + [(CAUGHT, [6, 0, 0], S), (SHOUT, [42, 0, 0], O)] + fam.shiver([39, 0, 0], trembles, 3, axis=0)
                + [(end, [30, 0, 0], S), (length, [0, 0, 0], S)]},
        "diamond": {"scale": keys((0, [1, 1, 1]), (CAUGHT, [1, 1, 1]), (SHOUT, [1.25, 1.25, 1.25]), (length, [1, 1, 1]))},
        "antenna_left": antenna(-1), "antenna_right": antenna(1), "leg_left": leg(-1), "leg_right": leg(1),
        "ring": {"rotation": ring_rot, "position": ring_pos},
    }, arms([(0, *curled_up), (LANDING - 0.1, *curled_up), (LANDING + 0.05, *squat_up), (WHIRL - 0.1, *squat_up), (WHIRL + 0.08, *out_up[0])]
            + [(t, *out_up[k % 2]) for k, t in enumerate(hula)]
            + [(CAUGHT, *out_up[0]), (SHOUT, *claws_up), (end, *claws_up), (length, "rest")]),
        arms([(0, *curled_low), (LANDING - 0.1, *curled_low), (LANDING + 0.05, *squat_low), (WHIRL - 0.1, *squat_low),
              (WHIRL + 0.08, *out_low), (CAUGHT - 0.05, *out_low), (SHOUT, *claws_low), (end, *claws_low), (length, "rest")], low=True)))


GLASS_TURN = 6.0


def turning(length):
    """The burning glass in the air: turning slowly on itself, bobbing. A loop."""
    q = length / 4
    return {"length": length, "loop": "loop", "bones": {
        GLASS: {"rotation": [(0, [0, 0, 0], None), (length, [0, 360, 0], None)],
                "position": [(0, [0, 0, 0], None), (q, [0, 0.6, 0], S), (2 * q, [0, 0, 0], S), (3 * q, [0, 0.6, 0], S),
                             (length, [0, 0, 0], S)]}}}


# the times the spells leave in their animations (the entity casts them 2 ticks later) and their lengths: for the laser,
# when it catches its ring; for the spawn, when it shouts
RELEASES = {NAME: {"laser": (0.95, 1.1), "laser_end": (0, 0.8), "glass": (0.5, 0.9), "glass_end": (0.42, 0.8),
                   "cast": (0.8, 1.6), "curse": (0.6, 1.2), "spawn": (SHOUT, 4.0)}}
# its loops
LOOPS = {"laser_charge": 0.24, "laser_fire": 0.16, "glass_hold": 1.6}


def animations():
    """The animations (after kickroach(): they pose the arms from its rest), and the poses to preview."""
    r = RELEASES[NAME]
    anims = {"animation.model.idle": idle(),
             "animation.model.walk": gait(0.8, 25, 0.6, 12, 3, 3),
             "animation.model.run": gait(0.52, 38, 1.2, 22, 4, 5, lean=10, sound="run"),
             "animation.model.laser": laser(*r["laser"]),
             "animation.model.laser_charge": braced(LOOPS["laser_charge"], 3, 0, 0.6, -6, 4, (1.0, 1.08), 0.7),
             "animation.model.laser_fire": braced(LOOPS["laser_fire"], -4, 1, 0.8, -16, 28, (1.12, 1.22), 1.6),
             "animation.model.laser_end": laser_end(r["laser_end"][1]),
             "animation.model.glass": glass(*r["glass"]),
             "animation.model.glass_hold": glass_hold(LOOPS["glass_hold"]),
             "animation.model.glass_end": glass_end(*r["glass_end"]),
             "animation.model.cast": hula_hoop(*r["cast"]),
             "animation.model.curse": swear(*r["curse"]),
             "animation.model.spawn": sky_entrance(r["spawn"][1])}
    poses = [("animation.model.laser", 0.14), ("animation.model.laser", 0.56), ("animation.model.laser", 0.75),
             ("animation.model.laser", 1.07), ("animation.model.laser_charge", 0.06), ("animation.model.laser_fire", 0.04),
             ("animation.model.laser_end", 0.4), ("animation.model.glass", 0.3), ("animation.model.glass", 0.49),
             ("animation.model.glass", 0.85), ("animation.model.glass_hold", 0.13), ("animation.model.glass_end", 0.2),
             ("animation.model.glass_end", 0.45),
             ("animation.model.cast", 0.55), ("animation.model.cast", r["cast"][0]),
             ("animation.model.curse", 0.25), ("animation.model.curse", r["curse"][0]),
             ("animation.model.spawn", LANDING + 0.06), ("animation.model.spawn", 2.6), ("animation.model.spawn", 3.6)]
    return anims, poses


# --- checks, previews and export -----------------------------------------------------------------------------------

def points(model, pose=None):
    """The corners of every cube, posed (at rest without a pose)."""
    mats = kit.bone_matrices(model, pose)
    out = []
    for cube in model.cubes():
        m, o = mats[cube.bone.name]
        rot = kit.euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            out.append(m @ (rot @ (corner - origin) + origin) + o)
    return np.array(out)


def bounds(model):
    """The size of the model at rest, in blocks: (height, width, size along x, size along z)."""
    pts = points(model)
    size = pts.max(0) - pts.min(0)
    return pts.max(0)[1] / 16, max(size[0], size[2]) / 16, size[0] / 16, size[2] / 16


def bone_at(model, anims, name, t, bone, point):
    """Where this point of a bone is at `t` of an animation, in blocks from the feet: (x right, y up, z forward)."""
    anim = kit.animation_json(anims)["animations"][f"animation.model.{name}"]
    m, o = kit.bone_matrices(model, kit.pose_from_animation(anim, t))[bone]
    p = m @ np.array(point, dtype=float) + o
    # it faces -z, +x on its right
    return p[0] / 16, p[1] / 16, -p[2] / 16


def glowmask(model):
    """The texture with only what glows: the shine and the light part of the diamond."""
    width, height = model.texture.size
    image = np.zeros((height, width, 4), dtype=np.uint8)
    for cube in model.cubes():
        if cube.params.get("glow"):
            material, cube.material = cube.material, stone_glow
            for face in kit.FACES:
                kit._paint_face(image, cube, face)
            cube.material = material
    return Image.fromarray(image, "RGBA")


def overview(model, anims, poses, out, scale=7):
    """One sheet: the front 3/4 view at rest next to the Dofus sprite, then the key poses."""
    anim_file = kit.animation_json(anims)["animations"]
    rest = kit.pose_from_animation(anim_file["animation.model.idle"], 0)
    shots = [kit.render(model, 150, 25, scale, rest)]
    image = fam.sprite(SPRITE_FOLDER, "1")
    factor = shots[0].height / image.height
    image = image.resize((max(1, int(image.width * factor)), shots[0].height), Image.LANCZOS)
    background = Image.new("RGBA", image.size, (46, 52, 64, 255))
    background.alpha_composite(image)
    shots.append(background)
    labels = ["rest", "Dofus"]
    for anim, t in poses:
        shots.append(kit.render(model, 150, 20, scale, kit.pose_from_animation(anim_file[anim], t)))
        labels.append(f"{anim.split('.')[-1]} {t:.2f}s")
    kit.sheet(shots, 4, labels=labels).save(Path(out) / f"{NAME}_overview.png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    model = kickroach()
    anims, poses = animations()
    height, width, along_x, along_z = bounds(model)
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, 256)
    mask = glowmask(model)
    front = (0, STONE_CENTER[1], STONE_CENTER[2] + 4.5)
    dx, dy, dz = bone_at(model, anims, "laser_fire", 0, "diamond", front)
    gx, gy, gz = bone_at(model, anims, "glass", RELEASES[NAME]["glass"][0], "diamond", STONE_CENTER)
    print(f"{NAME}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk, "
          f"{height:.2f} high, {width:.2f} wide ({along_x:.2f} across, {along_z:.2f} deep), glowmask")
    print(f"  the front of the diamond as the beam leaves it: x {dx:.2f}, y {dy:.2f}, z {dz:.2f} blocks from the feet "
          f"(x right, z forward); its middle as the ring is thrown: x {gx:.2f}, y {gy:.2f}, z {gz:.2f}")
    if args.preview:
        fam.preview(model, anims, args.preview, NAME, SPRITE_FOLDER, 8, attack_poses=poses)
        overview(model, anims, poses, args.preview)
    if args.no_export:
        return
    if (Path(args.models) / f"{NAME}.bbmodel").exists() and not args.force:
        print(f"  {NAME}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
    fam.export(model, anims, NAME, args.models, box, (box[0], box[1], height / 2))
    mask.save(fam.ASSETS / f"textures/entity/mob/{NAME}_glowmask.png")
    spell_fx.finish(args, burning_glass(), {"animation.model.play": turning(GLASS_TURN)}, GLASS, 128, (3, 3, (0, 0, 0)),
                    (3, 3, 0))


if __name__ == "__main__":
    main()
