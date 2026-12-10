"""
The squirrol (Écurouille of Dofus 3, monster 4823, bone 4943), a mob of the forest of Astrub, made after the Dofus 3
sprites (dofus-tools/monstres/foret_astrub/ecurouille) in the style of the field plants (field_plants.py): one texel
per unit, box UV, smooth shapes in a few flat tones.

A small orange squirrel: a huge tail, as big as the rest of it, an egg standing high over its back on a thin curved
stalk and rolled like the shell of a snail (domed brown sides with a spiral drawn on them, a light cap ending in
points); a big round head with two tall pointed ears wide apart, dark inside, and big slanted eyes under a thick black
lid, angry and sly; a tiny nose; a very small body on small feet, its hands held together under its chin. Its acorn is
a bone of its own, hidden (scaled to 0) but in its attack.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/squirrol.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/squirrol.png
- src/client/resources/assets/dofuscraft/geckolib/animations/squirrol.animation.json: idle, walk, run, attack (Taie de
  Gland: tosses an acorn, jumps spinning and bats it forward with its tail) and gust (Rafale Venteuse: a somersault,
  its tail whipping the wind forward); see RELEASES for when their spells leave
- <models folder>/squirrol.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/squirrol.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as pc
import sacarid as sc
from gobball_family import CLEAR, I, O, S, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/foret_astrub")

keys, once, only = fp.keys, fp.once, fp.only


# --- palette ------------------------------------------------------------------------------------------------------

SQUIRROL = {
    # its fur, from the light cap of its tail to the stem
    "light": rgb("#fb9a2f"), "fur": rgb("#c86a1e"), "shade": rgb("#b45c1a"), "dark": rgb("#a35217"),
    "stalk": rgb("#b05a18"),
    # the sides of its tail, the spiral drawn on them
    "side": rgb("#a9551a"), "spiral": rgb("#743509"),
    # its body, the shadow under its chin, its thighs and feet
    "body": rgb("#a75218"), "body_dark": rgb("#6f2e04"), "thigh": rgb("#f0902b"), "foot": rgb("#a85617"),
    # around its eyes
    "mask": rgb("#bf6716"), "mask_dark": rgb("#93490c"),
    "lid": rgb("#1a0e08"), "white": rgb("#ffffff"), "beige": rgb("#b99c68"), "pupil": rgb("#1a0e08"),
    "nose": rgb("#1c0f09"),
    "ear": rgb("#70300a"), "ear_deep": rgb("#5a2304"),
    "nut": rgb("#a8682c"), "nut_light": rgb("#c98a4a"), "nut_dark": rgb("#7c4a1c"),
    "cup": rgb("#5c4a1a"), "cup_light": rgb("#7a6526"),
}

# the egg of its tail: its middle in z, its bottom and its top, its greatest width and depth; the height where its light
# cap ends
EGG_Z, EGG_BOTTOM, EGG_TOP, EGG_WIDTH, EGG_DEPTH = 5, 6.5, 17.5, 11, 12
EGG = (0, (EGG_BOTTOM + EGG_TOP) / 2, EGG_Z)
CAP = 11.5
# how it is domed: the size of its outline, seen from its side, at each texel from its middle to its sides
DOME = (1, 1, 0.95, 0.9, 0.82, 0.68)
# the line drawn on its sides, seen from its right (its front on the right of the rows), from the top of the egg
SPIRAL = ("............",
          "............",
          "............",
          "....####....",
          "...#....#...",
          "...#.....#..",
          "...#..#..#..",
          "...#..#.....",
          "....##......",
          "............",
          "............")
# its ears from their tip, their inner edge on the left: the front, dark inside, and the back
EAR = (".D..",
       ".LD.",
       "LJD.",
       "LJID",
       "LJID",
       "LJID",
       "LJID",
       "LID.",
       ".DD.")
EAR_BACK = (".D..",
            ".LD.",
            "LLD.",
            "LLLD",
            "LLLD",
            "LLLD",
            "LLDD",
            "DLD.",
            ".DD.")
# its eyes from the outer corner (left) to the one by its nose: K its lid, B the shadow of the lid, W white, P its
# pupil, M and D the fur around; then its lid, shut
EYE = ("KKKKMM",
       "BBBKKM",
       "WWWWKK",
       "WWWWPB",
       "MWWWPM")
EYE_COLORS = {"K": "lid", "B": "beige", "W": "white", "P": "pupil", "M": "mask", "D": "mask_dark"}
CLOSED = ("MMMMMM",
          "MMMMMM",
          "MMMMMM",
          "KKKMMM",
          "DDKKKK")


# --- materials ----------------------------------------------------------------------------------------------------

def solid(color):
    return lambda ctx: color


def even(color, ctx):
    """A color for this face of a ball made of steps, so that it looks smooth: the light of the game leaves the sides
    of the steps at about two thirds of their tops (and their undersides darker still), they are painted that much
    lighter, as far as the colors go, and the tops a little darker."""
    factor = 0.92 if ctx.normal[1] > 0.5 else 1.5 if ctx.normal[1] < -0.5 else 1.35
    scaled = [c * factor for c in color[:3]]
    most = max(scaled)
    if most > 255:
        # what does not fit turns it a little paler
        pale = min(0.12, 0.5 * (most / 255 - 1))
        scaled = [c * 255 / most * (1 - pale) + 255 * pale * share for c, share in zip(scaled, (1, 0.85, 0.5))]
    return tuple(int(round(c)) for c in scaled) + (255,)


def egg_radius(y):
    """The share of its greatest width the egg of the tail has at this height: wide on top, narrow at its stalk."""
    t = min(1.0, max(0.0, (y - EGG_BOTTOM) / (EGG_TOP - EGG_BOTTOM)))
    wide = 0.58
    if t >= wide:
        return (1 - ((t - wide) / (1 - wide)) ** 2.2) ** 0.45
    return (1 - ((wide - t) / wide) ** 1.7) ** 0.62


def egg_middle(y):
    """The middle of the egg in z at this height: its bottom a little forward, over the stalk."""
    return EGG_Z - 1 if y < EGG_BOTTOM + 2 else EGG_Z


def teeth(x):
    """How far down the points of the light cap go at x: two big points, like the ones of the sprite."""
    return max(0, 2 - int(abs(abs(x) - 2) + 0.01))


def tail_fur(p):
    """The egg of the tail: a light cap ending in points on its front and on its back, darker and darker below; its
    domed sides dark brown inside a light rim, down to the stalk, a spiral drawn on them."""

    def paint(ctx):
        x, y, z = ctx.model
        # the texels of a step: its tops belong to the row below them, its undersides to the row above
        row_y = y - 0.5 * ctx.normal[1]
        reach = EGG_DEPTH / 2 * egg_radius(row_y) - 1.2
        off = abs(z - 0.5 * ctx.normal[2] - egg_middle(row_y))
        if abs(x) > 2 and off <= reach and row_y < EGG_TOP - 2 or abs(ctx.normal[0]) > 0.5 and row_y < EGG_BOTTOM + 1:
            row = int(math.floor(EGG_TOP - row_y))
            column = int(math.floor(EGG_Z + EGG_DEPTH / 2 - (z - 0.5 * ctx.normal[2])))
            line = 0 <= row < len(SPIRAL) and 0 <= column < len(SPIRAL[0]) and SPIRAL[row][column] == "#"
            return even(p["spiral" if line else "side"], ctx)
        cap = CAP + 1 - teeth(x)
        tone = "light" if row_y >= cap else "fur" if row_y >= cap - 2 else "shade" if row_y >= cap - 4 else "dark"
        return even(p[tone], ctx)

    return paint


def even_solid(color):
    return lambda ctx: even(color, ctx)


def head_fur(p, eyes):
    """The round head: light on its top and its brow, darker toward its chin, darker around its eyes (their middles)."""

    def paint(ctx):
        x, y, z = ctx.model
        row_y = y - 0.5 * ctx.normal[1]
        if min(np.linalg.norm(ctx.model - np.array(e)) for e in eyes) < 3.1 and ctx.normal[1] < 0.5:
            return even(p["mask"], ctx)
        if row_y >= 7.5 or (ctx.normal[2] < -0.5 and row_y >= 6):
            return even(p["light"], ctx)
        return even(p["fur"] if row_y >= 6 else p["shade"] if row_y >= 4.5 else p["dark"], ctx)

    return paint


def eye(p, rows, side):
    """An eye drawn by rows on the front of a cube, from its outer corner; the fur around it on the other faces."""

    def paint(ctx):
        if ctx.face != "north":
            return p["mask"]
        c = ctx.cube
        row = int(math.floor(c.to[1] - ctx.local[1]))
        out = ctx.local[0] - c.frm[0] if side < 0 else c.to[0] - ctx.local[0]
        return p[EYE_COLORS[rows[min(row, len(rows) - 1)][min(int(math.floor(out)), len(rows[0]) - 1)]]]

    return paint


def ear_fur(p, rows, side):
    """An ear drawn by rows from its tip on a flat plane, from its inner edge to its outer one."""
    colors = {"L": p["light"], "D": p["dark"], "I": p["ear"], "J": p["ear_deep"], ".": CLEAR}

    def paint(ctx):
        c = ctx.cube
        row = int(math.floor(c.to[1] - ctx.local[1]))
        across = ctx.local[0] - c.frm[0] if side > 0 else c.to[0] - ctx.local[0]
        return colors[rows[row][int(math.floor(across))]]

    return paint


def acorn_skin(p):
    """The nut: a light stripe down each side, dark below."""

    def paint(ctx):
        if ctx.normal[1] < -0.5:
            return p["nut_dark"]
        return p["nut_light"] if ctx.i == 0 else p["nut"]

    return paint


# --- the squirrol -------------------------------------------------------------------------------------------------

def covered(model, bone, cells, middle, bottom, material, name):
    """The boxes reaching every texel of a shape alike on both sides: `cells` maps (row in y, column in z) to how many
    texels it reaches on each side of the middle one (x 0). `middle`: where the column 0 starts; `bottom`: the row 0.
    Each time, the box showing the most texels not covered yet."""
    rows = sorted({row for row, _ in cells})
    columns = sorted({column for _, column in cells})
    boxes = []
    for reach in sorted(set(cells.values())):
        for first in rows:
            # the columns reaching that far over the rows first to last
            for last in range(first, rows[-1] + 1):
                inside = [c for c in columns if all(cells.get((row, c), -1) >= reach for row in range(first, last + 1))]
                if not inside:
                    break
                boxes.append((reach, first, last, min(inside), max(inside)))

    def texels(box):
        reach, first, last, left, right = box
        return {(x, row, c) for x in range(reach + 1) for row in range(first, last + 1) for c in range(left, right + 1)}

    left = {(x, row, c) for (row, c), reach in cells.items() for x in range(reach + 1)}
    full = set(left)
    # only the texels at the surface are seen
    left = {(x, y, z) for x, y, z in left if not all(t in full for t in (
        (x + 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)))}
    sets = {box: texels(box) for box in set(boxes)}
    while left:
        best = max(sorted(sets), key=lambda box: (len(sets[box] & left), len(sets[box])))
        left -= sets[best]
        reach, first, last, start, end = best
        model.cube(bone, (-reach - 0.5, bottom + first, middle + start), (reach + 0.5, bottom + last + 1, middle + end + 1),
                   material, name=name)


def egg(model, bone, material):
    """The egg of the tail, round on every axis, wide on top, narrowing down to its stalk."""
    heart = EGG_BOTTOM + 0.55 * (EGG_TOP - EGG_BOTTOM)
    cells = {}
    for row in range(int(EGG_TOP - EGG_BOTTOM)):
        height = EGG_BOTTOM + row + 0.5
        for column in range(EGG_DEPTH + 2):
            for x, share in enumerate(DOME):
                if x > EGG_WIDTH / 2 * egg_radius(height) + 0.3:
                    break
                # the outline of the egg from its side, smaller and smaller toward the sides
                y = heart + (height - heart) / share
                z = (EGG_Z - EGG_DEPTH / 2 - 0.5 + column - egg_middle(height)) / share
                inside = EGG_BOTTOM < y < EGG_TOP and abs(z) <= EGG_DEPTH / 2 * egg_radius(y)
                # its lowest row, where the stalk enters, three texels wide
                if inside or row == 0 and x == 1 and abs(z) < 2:
                    cells[(row, column)] = x
    covered(model, bone, cells, EGG_Z - EGG_DEPTH / 2 - 1, EGG_BOTTOM, material, "egg")


def flush(cubes):
    """Shrinks overlapping cubes all alike: their faces in the same plane have the same texels, they cannot flicker,
    and none shows a hairline of its edge beyond another, as when only some of them are shrunk."""
    for cube in cubes:
        cube.inflate = -0.01


def squirrol():
    p = SQUIRROL
    model, root = fp.frame("squirrol")
    # all of it but its acorn, turning about its middle when it jumps
    whole = model.bone("whole", (0, 7, 0), root)
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 2
        bone = model.bone(bone_name, (x, 2.5, -2), whole)
        pc.rounded(model, bone, (side * 2, 2, -3), (1, 2, 3), solid(p["thigh"]), power=3, name="thigh")
        model.cube(bone, (side * 1.5, 0, -5), (side * 2.5, 1, -3), solid(p["foot"]), name="foot")
    # a tiny body under its head, darker in the shadow of its chin
    body = model.bone("body", (0, 2, -2), whole)
    chest = lambda ctx: p["body_dark"] if ctx.model[1] > 3 else p["body"]
    pc.rounded(model, body, (0, 2.8, -2.7), (3, 4, 4), chest, power=2.6, name="body")
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        shoulder = (side * 1.5, 3.4, -4)
        bone = model.bone(bone_name, shoulder, body)
        sc.rod(model, bone, shoulder, (side * 0.6, 2.7, -5.8), 1, solid(p["body"]), name="arm")
        model.cube(bone, (side * 0.02, 2.3, -6.6), (side * 1.02, 3.3, -5.6), solid(p["dark"]), name="hand")
    # its head: a ball, the eyes set slanted on its corners, a tiny nose low between them
    head = model.bone("head", (0, 4.5, -2.5), body)
    middles = [(side * 3.5, 7, -8.35) for side in (-1, 1)]
    pc.rounded(model, head, (0, 8, -4), (10, 9, 9), head_fur(p, middles), power=2.8, name="head")
    flush(head.cubes)
    model.cube(head, (-1.5, 5.6, -10.6), (1.5, 9.6, -6.6), even_solid(p["light"]), name="brow")
    model.cube(head, (-1, 4.7, -10.9), (1, 5.7, -8.9), solid(p["nose"]), name="nose")
    for name, side, middle in (("left", -1, middles[0]), ("right", 1, middles[1])):
        bone = model.bone(f"eye_{name}", middle, head, rotation=(0, -side * 34, side * 16))
        x, y, z = middle
        model.cube(bone, (x - 3, y - 2.5, z - 0.5), (x + 3, y + 2.5, z + 0.5), eye(p, EYE, side), inflate=0.01,
                   name="eye")
        # its lid hidden inside the eye, brought out in front of it to blink
        lid = model.bone(f"lid_{name}", middle, bone)
        model.cube(lid, (x - 3, y - 2.5, z), (x + 3, y + 2.5, z), eye(p, CLOSED, side), name="lid")
    # two tall pointed ears, leaning out and back: two flat planes, the inside and the back
    for bone_name, side in (("ear_left", -1), ("ear_right", 1)):
        x, y, z = side * 3.4, 9.5, -4.5
        bone = model.bone(bone_name, (x, y, z), head, rotation=(24, -side * 10, -side * 32))
        for rows, back in ((EAR, -0.2), (EAR_BACK, 0.2)):
            model.cube(bone, (x - 2, y, z + back), (x + 2, y + 9, z + back), ear_fur(p, rows, side), name="ear")
    # its tail: a thin stalk from its rump along the ground, curving up to the huge egg over its back
    tail = model.bone("tail", (0, 1.5, -1), body)
    stalk = even_solid(p["stalk"])
    model.cube(tail, (-1, 0.5, -1), (1, 2.5, 3), stalk, name="tail")
    stem = model.bone("stem", (0, 1.5, 3), tail)
    sc.rod(model, stem, (0, 4.3, 5), (0, 1.4, 2.9), 2, stalk, name="stem")
    sc.rod(model, stem, (0, 7.6, 4.1), (0, 3.4, 4.9), 2, stalk, name="stem")
    curl = model.bone("curl", (0, 7, 4.2), stem)
    egg(model, curl, tail_fur(p))
    flush(curl.cubes)
    # the acorn it tosses, in its hands at rest
    acorn = model.bone("acorn", (0, 3.5, -8), root)
    model.cube(acorn, (-1, 2, -9), (1, 4, -7), acorn_skin(p), name="nut")
    cup = fp.lit(p["cup_light"], p["cup"], p["cup"])
    model.cube(acorn, (-1.5, 4, -9.5), (1.5, 5, -6.5), cup, name="cup")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (its tail goes up, its stem leans forward over its head),
# -x leans the stem back; +y turns to its right, +z leans to its left; positions: -z forward

HIDDEN = {"scale": [(0, [0, 0, 0], None)]}


def blink(length, *times):
    """Closes its eyes (the lids come out of them) at each of the `times`, or over each (start, end)."""
    frames = [(0, [0, 0, 0], None)]
    for t in times:
        start, end = t if isinstance(t, tuple) else (t, t + 0.08)
        frames += [(start, [0, 0, 0], None), (start + 0.04, [0, 0, -0.56], None), (end + 0.04, [0, 0, -0.56], None),
                   (end + 0.08, [0, 0, 0], None)]
    return {"position": frames + [(length, [0, 0, 0], None)]}


def lowest(model, pose):
    """The height of the lowest point of its body in a pose, its acorn left out."""
    matrices = kit.bone_matrices(model, pose)
    low = math.inf
    for cube in model.cubes():
        if cube.bone.name == "acorn":
            continue
        m, o = matrices[cube.bone.name]
        turn, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            low = min(low, (m @ (turn @ (corner - origin) + origin) + o)[1])
    return low


def placed(model, animation, frames):
    """Sets the height of all of it, frames of (time, height, easing): None puts its lowest point on the ground, a
    number lifts it from its place at rest."""
    frames_json = kit.animation_json({"a": animation})["animations"]["a"]
    heights = []
    for t, height, easing in frames:
        if height is None:
            height = -lowest(model, kit.pose_from_animation(frames_json, t))
        heights.append((t, [0, round(height, 2), 0], easing))
    animation["bones"]["whole"] = {**animation["bones"].get("whole", {}), "position": heights}
    return animation


def idle(model, length=4.0):
    """Breathes, its tail swaying, looks around with the quick moves of a squirrel, rubs its hands, blinks."""
    L = length
    rub = [1.9 + 0.09 * k for k in range(9)]
    rest = [(0, [0, 0, 0], None), (1.8, [0, 0, 0], None)]
    return only(model, {"length": L, "loop": "loop", "bones": {
        "acorn": HIDDEN,
        "body": {"position": [(0, [0, 0, 0], None), (L / 4, [0, -0.25, 0], S), (L / 2, [0, 0, 0], S),
                              (L * 3 / 4, [0, -0.25, 0], S), (L, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (0.5, [0, 0, 0], None), (0.65, [-4, 22, 4], O),
                              (1.2, [-4, 22, 4], None), (1.35, [0, -16, -3], O), (1.7, [0, -16, -3], None),
                              (1.85, [8, 0, 0], O), (2.7, [8, 0, 0], None), (2.95, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (0.55, [0, 0, 0]), (0.63, [-14, 0, 8]), (0.75, [0, 0, 0]),
                                      (3.1, [0, 0, 0]), (3.18, [-16, 10, 10]), (3.28, [4, 0, 0]), (3.36, [-10, 0, 6]),
                                      (3.5, [0, 0, 0]), (L, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (1.25, [0, 0, 0]), (1.33, [-14, 0, -8]), (1.45, [0, 0, 0]),
                                       (3.3, [0, 0, 0]), (3.38, [-12, 0, -8]), (3.5, [0, 0, 0]), (L, [0, 0, 0]))},
        "arm_left": {"rotation": rest + fam.shiver([0, 0, 0], rub, 16, axis=0) + [(2.75, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "arm_right": {"rotation": rest + fam.shiver([0, 0, 0], rub, -16, axis=0) + [(2.75, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "stem": {"rotation": [(0, [0, 0, 0], None), (L / 4, [-4, 0, 3], S), (L / 2, [0, 0, 0], S),
                              (L * 3 / 4, [-4, 0, -3], S), (L, [0, 0, 0], S)]},
        "curl": {"rotation": [(0, [3, 0, -2], None), (L / 4, [-1, 0, 2], S), (L / 2, [3, 0, 2], S),
                              (L * 3 / 4, [-1, 0, -2], S), (L, [3, 0, -2], S)]},
        "lid_left": blink(L, 0.6, 2.75, 3.6), "lid_right": blink(L, 0.6, 2.75, 3.6),
    }})


def bound(model, length, lift, lean, step, stretch, pitch, ears, sound):
    """Its walk and its run, two bounds in a loop like the sprite: on its feet it gathers itself and pushes, then
    leaps stretched out, its legs behind, its tail trailing and whipped back up when it lands. lift: how high;
    lean: of its body; step: of its legs; stretch: of its tail; pitch: nose up leaping, down landing."""
    h = length / 2
    push, apex, down = 0.35 * h, 0.65 * h, 0.9 * h

    def twice(*frames):
        out = []
        for start in (0, h):
            out += [(start + t, list(v), S if start + t else None) for t, v in frames]
        return out + [(length, list(frames[0][1]), S)]

    bones = {
        "acorn": HIDDEN,
        "whole": {"rotation": twice((0, [pitch * 0.5, 0, 0]), (push, [-pitch, 0, 0]), (apex, [0, 0, 0]), (down, [pitch, 0, 0]))},
        "body": {"rotation": twice((0, [lean, 0, 0]), (push, [lean * 0.6, 0, 0]), (apex, [lean * 1.3, 0, 0])),
                 "position": twice((0, [0, -0.5, 0]), (push, [0, 0, 0]), (apex, [0, 0, 0]))},
        "head": {"rotation": twice((0, [-lean * 0.6, 0, 0]), (push, [-lean, 0, 0]), (apex, [-lean * 1.2, 0, 0]))},
        "stem": {"rotation": twice((0, [-lean * 0.7, 0, 0]), (push, [-stretch * 0.6, 0, 0]), (apex, [-stretch, 0, 0]),
                                   (down, [-stretch * 0.4, 0, 0]))},
        "curl": {"rotation": twice((0, [-8, 0, 0]), (push, [6, 0, 0]), (apex, [4, 0, 0]), (down, [-12, 0, 0]))},
    }
    for side, late in (("left", 0.0), ("right", 0.06 * h)):
        # one foot a little after the other
        bones[f"leg_{side}"] = {"rotation": [(t, v, e) for t, v, e in twice(
            (0, [-step * 0.6, 0, 0]), (push + late, [step, 0, 0]), (apex + late, [step * 1.2, 0, 0]),
            (down, [-step * 0.6, 0, 0]))]}
        bones[f"arm_{side}"] = {"rotation": twice((0, [10, 0, 0]), (apex, [-35, 0, 0]))}
        z = 1 if side == "left" else -1
        bones[f"ear_{side}"] = {"rotation": twice((0, [-ears * 0.3, 0, 0]), (push, [-ears, 0, z * 4]), (apex, [-ears * 0.7, 0, 0]))}
    anim = only(model, {"length": length, "loop": "loop", "sounds": [(0.0, sound), (h, sound)], "bones": bones})
    frames = []
    for start in (0, h):
        frames += [(start, None, I if start else None), (start + push * 0.5, None, None), (start + push, None, None),
                   (start + apex, lift, O)]
    return placed(model, anim, frames + [(length, None, I)])


# where its tail hits the acorn, from the pivot of the acorn (its hands)
HIT = (0, 4.5, -12.8)


def acorn_strike(model, release, length):
    """Taie de Gland, like its AnimAttaque0: tosses an acorn up in front of it, jumps, turns its back and bats the
    acorn forward with a swing of its huge tail at `release`, ends its turn and hangs in the air, its tail stretched
    behind, then lands, its tail whipped up. The acorn vanishes when it is hit: the real one leaves."""
    toss, jump, turned, hang, fall = 0.14, 0.22, release + 0.1, release + 0.36, release + 0.5
    end = turned + 0.001
    arms = lambda z: {"rotation": keys((0, [0, 0, 0]), (toss - 0.06, [25, 0, 0]), (toss + 0.04, [-95, 0, z * 10]),
                                       (release, [-30, 0, z * 35]), (turned, [20, 0, z * 10]), (hang, [10, 0, 0]),
                                       (fall, [-30, 0, z * 20]), (length, [0, 0, 0]))}
    legs = lambda late: {"rotation": keys((0, [0, 0, 0]), (toss, [0, 0, 0]), (jump + 0.06, [40 + late, 0, 0]),
                                          (release, [10 - late, 0, 0]), (turned, [45 + late, 0, 0]),
                                          (hang, [50 - late, 0, 0]), (fall, [0, 0, 0]))}
    anim = once(model, length, {
        "acorn": {"scale": [(0, [0, 0, 0], None), (0.03, [0, 0, 0], None), (0.05, [1, 1, 1], None),
                            (release, [1, 1, 1], None), (release + 0.001, [0, 0, 0], None), (length, [0, 0, 0], None)],
                  "position": [(0, [0, 0, 0], None), (toss - 0.06, [0, -0.6, 0], None),
                               (release - 0.19, [HIT[0], 14, HIT[2] * 0.4], O), (release, list(HIT), I),
                               (length, list(HIT), None)],
                  "rotation": [(0, [0, 0, 0], None), (toss - 0.06, [0, 0, 0], None), (release, [-400, 0, 60], None)]},
        "whole": {"rotation": [(0, [0, 0, 0], None), (toss, [0, 0, 0], None), (jump + 0.06, [0, -30, 0], S),
                               (release, [0, 180, 0], I), (turned, [0, 360, 0], O), (end, [0, 0, 0], None),
                               (length, [0, 0, 0], None)]},
        "body": {"rotation": keys((0, [0, 0, 0]), (toss - 0.06, [10, 0, 0]), (toss + 0.04, [-12, 0, 0]),
                                  (release - 0.1, [-5, 0, 10]), (release, [-10, 0, 0]), (turned, [38, 0, 0]),
                                  (hang, [42, 0, 0]), (fall, [14, 0, 0]), (fall + 0.1, [4, 0, 0]), (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (toss - 0.06, [0, -0.7, 0]), (toss + 0.04, [0, 0.3, 0]),
                                  (hang, [0, 0, 0]), (fall, [0, -0.6, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (toss - 0.06, [10, 0, 0]), (toss + 0.06, [-18, 0, 0]),
                                  (release - 0.1, [-6, 25, 0]), (release, [6, 12, 0]), (turned, [-34, 0, 0]),
                                  (hang, [-38, 0, 0]), (fall, [2, 0, 0]), (fall + 0.1, [-4, 0, 0]), (length, [0, 0, 0]))},
        "stem": {"rotation": keys((0, [0, 0, 0]), (toss - 0.06, [-8, 0, 0]), (toss + 0.06, [-20, 0, 0]),
                                  (release - 0.12, [-34, 0, 25]),
                                  (release, [-55, 0, 0]), (turned, [-122, 0, 0]), (hang - 0.1, [-116, 0, 0]),
                                  (hang, [-104, 0, 0]), (fall - 0.04, [-25, 0, 0]), (fall + 0.06, [2, 0, 0]),
                                  (fall + 0.16, [-7, 0, 0]), (length, [0, 0, 0]))},
        "curl": {"rotation": keys((0, [0, 0, 0]), (toss, [2, 0, 0]), (release - 0.12, [14, 0, 10]),
                                  (release, [-10, 0, 0]), (turned, [-4, 0, 0]), (hang, [6, 0, 0]),
                                  (fall - 0.04, [30, 0, 0]), (fall + 0.06, [-16, 0, 0]), (fall + 0.16, [5, 0, 0]),
                                  (length, [0, 0, 0]))},
        "arm_left": arms(1), "arm_right": arms(-1), "leg_left": legs(0), "leg_right": legs(12),
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (jump, [-10, 0, 0]), (release, [-20, 0, 12]), (turned, [10, 0, 0]),
                                      (hang, [0, 0, 0]), (fall, [14, 0, 0]), (fall + 0.08, [-12, 0, 0]), (length, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (jump, [-10, 0, 0]), (release, [-20, 0, -12]), (turned, [10, 0, 0]),
                                       (hang, [0, 0, 0]), (fall, [14, 0, 0]), (fall + 0.08, [-12, 0, 0]), (length, [0, 0, 0]))},
        "lid_left": blink(length, (fall + 0.04, fall + 0.1)),
        "lid_right": blink(length, (fall + 0.04, fall + 0.1)),
    })
    return placed(model, anim, [(0, None, None), (toss, None, None), (jump, None, None), (release - 0.1, 5.5, O),
                                (release, 6, S), (hang - 0.1, 5, S), (hang, 4.2, S), (fall, None, I),
                                (fall + 0.1, None, None), (length, None, None)])


def somersault(model, release, length):
    """Rafale Venteuse, like its AnimAttaque1: shuts its eyes, stands up tall on its feet, jumps and turns a forward
    somersault, its tail lagging then whipped over it, straight forward at `release` (a crescent of wind leaves),
    carried on around under it; lands and settles."""
    crouch, tall, leap, land = 0.12, 0.25, 0.3, release + 0.22
    end = land + 0.001
    stretch = {"scale": keys((0, [1, 1, 1]), (crouch, [1, 0.9, 1]), (tall, [0.9, 1.7, 0.9]), (leap + 0.08, [1, 1, 1]),
                             (length, [1, 1, 1])),
               "rotation": keys((0, [0, 0, 0]), (leap, [0, 0, 0]), (leap + 0.1, [35, 0, 0]), (release, [-40, 0, 0]),
                                (land - 0.06, [-35, 0, 0]), (land, [0, 0, 0]), (length, [0, 0, 0]))}
    arms = lambda z: {"rotation": keys((0, [0, 0, 0]), (crouch, [15, 0, 0]), (tall, [-70, 0, z * 25]),
                                       (release, [-20, 0, z * 50]), (land, [-20, 0, z * 20]), (length, [0, 0, 0]))}
    ears = lambda z: {"rotation": keys((0, [0, 0, 0]), (crouch, [-12, 0, 0]), (tall, [8, 0, 0]), (release, [-35, 0, z * 10]),
                                       (land, [-10, 0, 0]), (land + 0.08, [12, 0, 0]), (length, [0, 0, 0]))}
    anim = once(model, length, {
        "acorn": HIDDEN,
        "whole": {"rotation": [(0, [0, 0, 0], None), (leap, [0, 0, 0], None), (release - 0.1, [70, -14, 0], I),
                               (release, [165, -8, 0], None), (land - 0.08, [280, 6, 0], None), (land, [360, 0, 0], O),
                               (end, [0, 0, 0], None), (length, [0, 0, 0], None)]},
        "body": {"position": keys((0, [0, 0, 0]), (crouch, [0, -0.8, 0]), (tall, [0, 0.4, 0]), (leap, [0, 0, 0]),
                                  (land, [0, -0.8, 0]), (land + 0.14, [0, 0.2, 0]), (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (crouch, [10, 0, 0]), (tall, [-12, 0, 0]), (release - 0.1, [8, 0, 0]),
                                  (release, [14, 0, 0]), (land, [8, 0, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (crouch, [8, 0, 0]), (tall, [-4, 0, 0]), (release - 0.1, [18, 0, 0]),
                                  (release, [10, 0, 0]), (land, [6, 0, 0]), (land + 0.14, [-4, 0, 0]), (length, [0, 0, 0]))},
        "stem": {"rotation": keys((0, [0, 0, 0]), (crouch, [-7, 0, 0]), (tall, [-18, 0, 0]), (release - 0.1, [-62, 0, 0]),
                                  (release, [-14, 0, 0]), (release + 0.08, [-8, 0, 0]), (land - 0.04, [-10, 0, 0]),
                                  (land + 0.04, [-24, 0, 0]), (land + 0.16, [2, 0, 0]), (length, [0, 0, 0]))},
        "curl": {"rotation": keys((0, [0, 0, 0]), (crouch, [3, 0, 0]), (tall, [-4, 0, 0]), (release - 0.1, [-25, 0, 0]),
                                  (release, [-30, 0, 0]), (release + 0.08, [12, 0, 0]), (land, [-12, 0, 0]),
                                  (land + 0.12, [8, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": arms(1), "arm_right": arms(-1), "leg_left": stretch, "leg_right": stretch,
        "ear_left": ears(1), "ear_right": ears(-1),
        "lid_left": blink(length, (0.04, 0.12), (land + 0.1, land + 0.18)),
        "lid_right": blink(length, (0.04, 0.12), (land + 0.1, land + 0.18)),
    })
    return placed(model, anim, [(0, None, None), (crouch, None, None), (tall, None, None), (leap, 1.5, None),
                                (release - 0.1, 7, O), (release, 9, S), (release + 0.08, 8, S), (land, None, I),
                                (land + 0.14, None, None), (length, None, None)])


# the times the spells leave in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {"attack": (0.5, 1.25), "gust": (0.5, 1.15)}


def animations(model):
    anims = {"animation.model.idle": idle(model),
             "animation.model.walk": bound(model, 0.7, 2.2, 12, 28, 28, 5, 12, "walk"),
             "animation.model.run": bound(model, 0.56, 4.5, 20, 40, 50, 12, 26, "run")}
    anims["animation.model.attack"] = acorn_strike(model, *RELEASES["attack"])
    anims["animation.model.gust"] = somersault(model, *RELEASES["gust"])
    poses = [(f"animation.model.{name}", RELEASES[name][0] + dt) for name in ("attack", "gust") for dt in (-0.3, -0.1, 0, 0.2)]
    return anims, poses


def report(model, anims):
    """Where the acorn is when its tail hits it, where its tail is, and whether something goes under the ground."""
    data = kit.animation_json(anims)["animations"]
    release = RELEASES["attack"][0]
    pose = kit.pose_from_animation(data["animation.model.attack"], release)
    matrices = kit.bone_matrices(model, pose)
    m, o = matrices["acorn"]
    nut = m @ np.array([0, 3.5, -8]) + o
    m, o = matrices["curl"]
    roll = m @ np.array(EGG, dtype=float) + o
    for name, (x, y, z) in (("the acorn", nut), ("the middle of its tail", roll)):
        print(f"  attack: {name} at the release at x {x / 16:+.2f}, y {y / 16:+.2f}, {-z / 16:+.2f} forward (blocks)")
    for name, animation in data.items():
        low = min((lowest(model, kit.pose_from_animation(animation, t)), t)
                  for t in np.arange(0, animation["animation_length"] + 0.001, 0.02))
        print(f"  {name}: lowest point {low[0]:+.2f} units at {low[1]:.2f} s")


def main():
    attack, gust = RELEASES["attack"][0], RELEASES["gust"][0]
    shots = [("animation.model.walk", 0.22, "walk"), ("animation.model.run", 0.18, "run"),
             ("animation.model.attack", 0.2, "attack: toss"), ("animation.model.attack", attack, "attack: hit (release)"),
             ("animation.model.attack", attack + 0.25, "attack: hang"), ("animation.model.gust", 0.25, "gust: tall"),
             ("animation.model.gust", gust, "gust: whip (release)"), ("animation.model.gust", gust + 0.22, "gust: landing")]
    sc.run("squirrol", squirrol, animations, "ecurouille", 12, shots, report=report)


if __name__ == "__main__":
    main()
