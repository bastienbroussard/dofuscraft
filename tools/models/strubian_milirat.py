"""
The strubian milirat (Milirat Strubien of Dofus 3), the soldier rat of the sewers of Astrub, made after its Dofus 3
sprites (dofus-tools/monstres/egouts_astrub/milirat_strubien) in the Minecraft style of the gobball and of the piwi: few
big boxes, its face painted flat, two or three close tones per material.

What tells it apart: its two huge pointed ears standing on its head, beige in front and black behind, each on one plane
cut out in the texture; its head, a wedge going down in one line from its swept back crown to its thin red nose; its big
sly orange eyes in their black mask; its orange armour in rows of plates; and its long lance, held in its left hand.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/strubian_milirat.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/strubian_milirat.png
- src/client/resources/assets/dofuscraft/geckolib/animations/strubian_milirat.animation.json: idle, walk, run, throw
  (Lancer de Lance) and slam (Air Empoisonné)
- <models folder>/strubian_milirat.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/strubian_milirat.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import miliboowolf as wolf
import model_kit as kit
import roarcher as roa
import sacarid as sc
from gobball_family import CLEAR, I, O, S, cell, noise, rgb
from prespic import cast

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/egouts_astrub")

NAME = "strubian_milirat"
FUR = (rgb("#8e885e"), rgb("#807a54"), rgb("#6c6646"))  # light, base, dark
PALE = (rgb("#c6c6a8"), rgb("#bab490"), rgb("#a49e7c"))
EAR = (rgb("#b4a88c"), rgb("#a69a7e"), rgb("#857b64"))
BLACK = (rgb("#241a26"), rgb("#140d16"), rgb("#0c070e"))
GLOVE = (rgb("#5a2806"), rgb("#4a1e02"), rgb("#341402"))
ORANGE = (rgb("#d67c42"), rgb("#b96a36"), rgb("#8c5029"))
STEEL = (rgb("#d2d2ca"), rgb("#a9aaa2"), rgb("#6a6c62"))
SHAFT = (rgb("#8a90a4"), rgb("#70778a"), rgb("#4c5260"))
GRIP = (rgb("#a05a32"), rgb("#8a4a26"), rgb("#5e3018"))
TAIL = (rgb("#7a4640"), rgb("#683c36"), rgb("#4a2824"))
NOSE = (rgb("#a05c5a"), rgb("#8a4a4a"), rgb("#683434"))
RUMP = rgb("#5a614f")
RED, RED_DARK = rgb("#a81010"), rgb("#800808")
MASK, LID, EYE, SHINE, PUPIL = rgb("#0c0a0e"), rgb("#12282a"), rgb("#ffe2b8"), rgb("#ffffff"), rgb("#1a0e0a")
WHITE = rgb("#f4f4f0")


# --- materials ----------------------------------------------------------------------------------------------------

def patches(tones, low=1, seed=7):
    """Two close tones in patches of two texels, the third one under the box and on its `low` lowest texels."""
    light, base, dark = tones

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down" or ctx.face != "up" and ctx.local[1] - ctx.cube.frm[1] < low:
            return dark
        return light if noise(x // 2, y // 2, z // 2, seed) > (0.3 if ctx.face == "up" else 0.6) else base

    return paint


def body(ctx):
    """Its fur, the darker green locks of its rump over its tail."""
    if ctx.face == "south" and ctx.j >= ctx.h - 3 - (1, 0, 1, 0)[ctx.i % 4]:
        return RUMP
    return patches(FUR)(ctx)


def plates(ctx):
    """Its armour: rows of plates two texels high, the edge of each one lit, darker and lighter bricks under it."""
    light, base, dark = ORANGE
    if ctx.face == "down":
        return dark
    row = int(ctx.cube.to[1] - ctx.local[1])
    if ctx.face == "up" or row % 2 == 0:
        return light
    return base if (ctx.i + row // 2 % 2 * 2) // 3 % 2 else fam.mix(base, dark, 0.5)


def leg(ctx):
    """Its thigh, pale in front, the red band round its ankle."""
    row = int(ctx.local[1] - ctx.cube.frm[1])
    if row == 2 and abs(ctx.normal[1]) < 0.5:
        return RED if noise(*cell(ctx), 2) > 0.3 else RED_DARK
    return patches(PALE if ctx.face == "north" or row < 2 else FUR, 0)(ctx)


def foot(ctx):
    """A pale foot, two dark lines between its toes."""
    if ctx.face == "north" and ctx.i % 2 == 1 and ctx.j == 1:
        return PALE[2]
    return PALE[0] if ctx.face == "up" else PALE[1]


# one of its eyes, unrolled round the corner of its box: its outer side from the back to the front, then its front to
# its nose. K its mask, L its eyelid, E its eye, W its white, like a grin, P its pupil
EYES = ["KKKKKK" "KKKK",
        "KLLLLL" "LLLK",
        "KEEELL" "LLLK",
        "KEEEEE" "EPLK",
        "KEEEEE" "EPEK",
        "KWEEEE" "EPEK",
        "KKWWWW" "WWKK",
        "KKKKKK" "KKKK"]
FACE = {"K": MASK, "L": LID, "E": EYE, "W": SHINE, "P": PUPIL}


def eye(side):
    def paint(ctx):
        c, row = ctx.cube, int(ctx.cube.to[1] - ctx.local[1])
        if ctx.face == ("east" if side > 0 else "west"):
            return FACE[EYES[row][5 - int(ctx.local[2] - c.frm[2])]]
        if ctx.face == "north":
            return FACE[EYES[row][6 + int(c.to[0] - ctx.local[0] if side > 0 else ctx.local[0] - c.frm[0])]]
        return LID if ctx.face == "up" and 0 < ctx.i < ctx.w - 1 and 0 < ctx.j < ctx.h - 1 else MASK

    return paint


def skull(ctx):
    """Its fur, its pale cheeks on each side of its beak."""
    return PALE[1] if ctx.face == "north" and ctx.j > 3 else patches(FUR)(ctx)


def crown(ctx):
    """The top of its head, a light ridge along its middle, its locks light at their ends."""
    front, back = ctx.local[2] - ctx.cube.frm[2], ctx.cube.to[2] - ctx.local[2]
    if ctx.face == "up":
        x = ctx.local[0] + 0.5
        if abs(x) < (1 if front > 4 else 2 if front > 2 else 3) and ctx.cube.name == "crown":
            return PALE[0]
        if back < 2 and int(ctx.local[0] + 9) % 3 == 0:
            return PALE[1]
    return patches(FUR, 0)(ctx)


def beak(ctx):
    """Its long muzzle, paler toward its nose, the light ridge of its crown going on along it."""
    front = ctx.local[2] - ctx.cube.frm[2]
    if ctx.face == "up":
        return PALE[0] if 0 < ctx.i < ctx.w - 1 else PALE[1] if front < 5 else FUR[0]
    if ctx.face == "down":
        return PALE[2]
    return PALE[1] if front < 4 - ctx.j else FUR[0] if front < 6 - ctx.j else FUR[1]


# an ear, from its front edge, over its head, to its back one, outside: K its black edge, E, e, d the light, the base and
# the dark of its beige, . nothing
EAR_SHAPE = ["........K.",
             ".......KK.",
             ".......KE.",
             "......KKE.",
             "......KKEE",
             ".....KKeEE",
             ".....KKeEE",
             "....KKeeEE",
             "....KKeEEE",
             "...KKKeEEE",
             "...KKeeEEE",
             "..KKKeeEEE",
             "..KKeedEEE",
             ".KKKeedEEE",
             ".KKeeedEE.",
             "KKeeedeEE.",
             "KKeeedeEE.",
             "KeeedeE.E.",
             "KeeedeE...",
             ".eeedeEE.."]


def ear(side):
    """Beige in front, black behind."""
    def paint(ctx):
        if ctx.face not in ("north", "south"):
            return CLEAR
        c = ctx.cube
        row = int(c.to[1] - ctx.local[1])
        key = EAR_SHAPE[row][int(ctx.local[0] - c.frm[0] if side > 0 else c.to[0] - ctx.local[0])]
        if key == ".":
            return CLEAR
        if ctx.face == "south":
            return BLACK[0] if key in "ed" and row > 4 else BLACK[1] if key == "E" else BLACK[2]
        return {"K": BLACK[1], "E": EAR[0], "e": EAR[1], "d": EAR[2]}[key]

    return paint


def ringed(tones):
    """A tail, a dark ring every three texels."""
    def paint(ctx):
        if abs(ctx.normal[2]) < 0.5 and int(ctx.local[2] - ctx.cube.frm[2]) % 3 == 2:
            return tones[2]
        return tones[0] if ctx.face == "up" else tones[1]

    return paint


def lit(tones):
    return lambda ctx: tones[0] if ctx.face == "up" else tones[2] if ctx.face == "down" else tones[1]


def grip(ctx):
    """The strap wound round the shaft."""
    turn = int(ctx.local[2] - ctx.cube.frm[2]) + (ctx.local[1] > ctx.cube.frm[1] + 1) * (abs(ctx.normal[0]) > 0.5)
    return GRIP[2] if abs(ctx.normal[2]) < 0.5 and turn % 3 == 2 else lit(GRIP)(ctx)


def ring(ctx):
    """The steel ring, a white stone on each of its sides."""
    middle = (np.array(ctx.cube.frm) + ctx.cube.to) / 2
    if abs(ctx.normal[2]) < 0.5 and np.abs((np.array(ctx.local) - middle) * (1 - np.abs(ctx.normal))).max() < 1:
        return WHITE
    return STEEL[1] if ctx.face == "up" else STEEL[2]


def blade(ctx):
    """The head of its lance, its two halves of two tones split by its ridge."""
    if abs(ctx.normal[1]) > 0.5:
        return STEEL[0] if ctx.normal[1] > 0 else STEEL[2]
    up = ctx.local[1] - (ctx.cube.frm[1] + ctx.cube.to[1]) / 2
    return STEEL[0] if up > 0.6 else STEEL[1] if up > -0.6 else STEEL[2]


# --- the model ----------------------------------------------------------------------------------------------------

HAND = (-9, 5, -1)  # the middle of its left hand, where it holds its lance
CENTER = (0, 13, 0)  # it somersaults around it
CARRIED = (-7, -2, 0)  # the slope of its lance at rest
TIP = 24  # from its hand to the tip of its lance


def build():
    model, root = fp.frame(NAME)
    whole = model.bone("whole", CENTER, root)
    for name, side in (("left", -1), ("right", 1)):
        x = side * 3
        bone = model.bone(f"leg_{name}", (x, 8, 1), whole)
        model.cube(bone, (x - 2, 0, -1), (x + 2, 8, 3), leg, name="leg")
        model.cube(bone, (x - 2, 0, -4), (x + 2, 2, -1), foot, name="foot")

    torso = model.bone("body", (0, 8, 1), whole)
    model.cube(torso, (-5, 7, -3), (5, 16, 5), body, name="body")
    model.cube(torso, (-5.5, 6, -4), (5.5, 13, 3), plates, name="armour")

    # its head: a wedge, its crown and its beak on one slope, over a skull with a box for each eye
    top = model.bone("head", (0, 14, -2), torso)
    model.cube(top, (-5, 12, -7), (5, 19, 1), skull, name="skull")
    model.cube(top, (-3.5, 13, -1), (3.5, 23, 3), patches(FUR), name="nape")
    slope = {"rotation": (-30, 0, 0), "origin": (0, 20, -8)}
    model.cube(top, (-5.5, 17, -8), (5.5, 20, -1), crown, **slope, name="crown")
    model.cube(top, (-4, 17, -1), (4, 20, 3), crown, **slope, name="crown_back")
    model.cube(top, (-2.5, 18, 3), (1.5, 20, 6), crown, **slope, name="tuft")
    model.cube(top, (-2, 16, -15), (2, 20, -8), beak, **slope, name="beak")
    droop = {"rotation": (-50, 0, 0), "origin": (0, 16, -13.5)}
    model.cube(top, (-1, 14, -17), (1, 16, -12), lit(NOSE), **droop, name="nose")
    model.cube(top, (-0.5, 14.5, -19), (0.5, 15.5, -17), lit(NOSE), **droop, name="nose_tip")
    for name, side in (("left", -1), ("right", 1)):
        x = side * 4.5
        model.cube(top, (x - 2, 11.1, -9.5), (x + 2, 19.1, -3.5), eye(side), name="eye")
        x = side * 5
        bone = model.bone(f"ear_{name}", (x, 18, -1), top, rotation=(16, -side * 20, -side * 14))
        model.cube(bone, (min(x - side, x + side * 9), 17, -1.5), (max(x - side, x + side * 9), 37, -0.5), ear(side),
                   inflate=-0.45, name="ear")

    # its arms, a big plate on each shoulder; its lance in its left hand
    for name, side in (("left", -1), ("right", 1)):
        x = side * 9
        bone = model.bone(f"arm_{name}", (side * 7, 14, 0), torso)
        model.cube(bone, (x - 1.5, 5, -1.5), (x + 1.5, 14, 1.5), patches(FUR), name="arm")
        model.cube(bone, (x - 2, 3, -3), (x + 2, 7, 1), patches(GLOVE), name="glove")
        model.cube(bone, (x - 2.5, 9, -3.5), (x + 2.5, 15, 3.5), plates, name="shoulder_plate",
                   rotation=(0, 0, side * 12), origin=(x - 2 * side, 15, 0))
        if side < 0:
            hx, hy, hz = HAND
            spear = model.bone("spear", HAND, bone, rotation=CARRIED)
            for wide, tall, z0, z1, material, label in (
                    (1, 1, -5, 15, lit(SHAFT), "shaft"), (2, 2, -10, -4, grip, "grip"), (3, 4, -13, -10, ring, "ring"),
                    (3, 5, -18, -13, blade, "blade"), (2, 3, -22, -18, blade, "blade"),
                    (1, 1, -TIP, -22, blade, "blade_tip")):
                model.cube(spear, (hx - wide / 2, hy - tall / 2, hz + z0), (hx + wide / 2, hy + tall / 2, hz + z1),
                           material, name=label)

    tail = model.bone("tail", (0, 8, 4), torso, rotation=(-12, 0, 0))
    model.cube(tail, (-1, 7, 4), (1, 9, 11), ringed(TAIL), name="tail")
    end = model.bone("tail_tip", (0, 8, 11), tail, rotation=(18, 0, 0))
    model.cube(end, (-0.5, 7.5, 11), (0.5, 8.5, 18), ringed(TAIL), name="tail_tip")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (an arm or a leg swings back), -x raises it;
# positions: -z forward

# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {"throw": (0.6, 1.45), "slam": (0.7, 1.5)}

FORWARD = tuple(kit.euler_matrix(*CARRIED) @ [0, 0, -1])  # where its lance points at rest, then held level
LEVEL = (0, -0.04, -1)


def posed(model, pose):
    """The matrices of its bones in a pose."""
    return kit.bone_matrices(model, {bone: {channel: np.array(v, dtype=float) for channel, v in channels.items()}
                                     for bone, channels in pose.items()})


def aim(model, pose, direction=None, tip=None, slide=0.0, before=None):
    """The pose with its lance turned toward a direction of the world, slid forward in its hand by `slide`, or with its
    tip on a point of the world. `before`: the same of the keyframe before, to turn the short way from it."""
    m, o = posed(model, pose)["arm_left"]
    if tip is not None:
        way = np.array(tip, dtype=float) - (m @ np.array(HAND) + o)
        slide, direction = np.linalg.norm(way) - TIP, way / np.linalg.norm(way)
    way = m.T @ (np.array(direction, dtype=float) / np.linalg.norm(direction))
    turn = roa.rotation_frame((0, 0, -1), (0, 1, 0), way, m.T @ np.array([0.0, 1.0, 0.0]))
    rest = np.array(next(b for b in model.bones if b.name == "spear").rotation) * [-1, -1, 1]
    previous = None if before is None else np.array(before["spear"]["rotation"]) + rest
    x, y, z = way * slide
    return {**pose,
            "spear": {**pose.get("spear", {}), "position": [round(-x, 2), round(y, 2), round(z, 2)],
                      "rotation": [round(float(v), 2) for v in roa.euler_anim(turn, previous) - rest]}}


def armed(model, frames):
    """The keyframes of `cast` from frames (time, pose, easing, how its lance is held: the arguments of `aim`)."""
    result = []
    for t, pose, easing, held in frames:
        result.append((t, aim(model, pose, **held, before=result[-1][1] if result else None), easing))
    return result


def pinned(left=0.0, right=0.0):
    """Its ears turned back, the left one flat along its head, out of the way of its lance, the right one halfway."""
    return {"ear_left": {"rotation": [left, -58, -14]}, "ear_right": {"rotation": [right, 18, 4]}}


def planted(model, name, angle, lift=0.0):
    """The pose of a leg swung back by `angle`, the lowest corner of its foot `lift` above the ground."""
    bone = next(b for b in model.bones if b.name == f"leg_{name}")
    corners = np.array([(0, y, z) for c in bone.cubes for y in (c.frm[1], c.to[1]) for z in (c.frm[2], c.to[2])])
    low = ((corners - bone.pivot) @ kit.euler_matrix(-angle, 0, 0).T)[:, 1].min() + bone.pivot[1]
    return {f"leg_{name}": {"rotation": [round(angle, 2), 0, 0], "position": [0, round(lift - low, 3), 0]}}


def step(phase, swing, lift, ground):
    """Where a leg is at `phase` of its step: (how far it swings back, how high), on the ground for `ground` of it."""
    phase %= 1.0
    if phase <= ground:
        return swing * (2 * phase / ground - 1), 0.0
    s = (phase - ground) / (1 - ground)
    return swing * math.cos(math.pi * s), lift * math.sin(math.pi * s)


def idle(model, length=3.2):
    """It breathes, looks around with its sly eyes, an ear twitching then the other, its lance moving a little."""
    L, h = length, length / 2

    def twitch(t, side):
        return [(0, [0, 0, 0], None), (t, [0, 0, 0], None), (t + 0.08, [-10, side * 8, side * 7], S),
                (t + 0.16, [3, 0, 0], S), (t + 0.24, [-7, side * 5, side * 4], S), (t + 0.36, [0, 0, 0], S),
                (L, [0, 0, 0], None)]

    return {"length": L, "loop": "loop",
            "bones": {"body": {"position": [(0, [0, 0, 0], None), (h, [0, -0.5, 0], S), (L, [0, 0, 0], S)],
                               "rotation": [(0, [0, 0, 0], None), (h, [2, 0, 0], S), (L, [0, 0, 0], S)]},
                      "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.2, [-3, 16, 3], S),
                                            (L * 0.42, [-3, 16, 3], None), (L * 0.56, [3, -14, -2], S),
                                            (L * 0.78, [3, -14, -2], None), (L, [0, 0, 0], S)]},
                      "ear_left": {"rotation": twitch(L * 0.28, -1)},
                      "ear_right": {"rotation": twitch(L * 0.64, 1)},
                      "arm_left": {"rotation": [(0, [0, 0, 0], None), (h, [-5, 0, 0], S), (L, [0, 0, 0], S)]},
                      "spear": {"rotation": [(0, [0, 0, 0], None), (h, [1, 0, 0], S), (L, [0, 0, 0], S)]},
                      "arm_right": {"rotation": [(0, [0, 0, 0], None), (h, [4, 0, 3], S), (L, [0, 0, 0], S)]},
                      "tail": {"rotation": [(0, [0, -12, 0], None), (h, [0, 12, 0], S), (L, [0, -12, 0], S)]},
                      "tail_tip": {"rotation": [(0, [0, 10, 0], None), (h, [0, -14, 0], S), (L, [0, 10, 0], S)]}}}


def gait(model, length, swing, lift, ground, bounce, lean, sway, arms, ears, tail, direction, sound, beats=8):
    """A walk or a run, its lance carried straight forward: `arms` is how far back its left and its right arms are held
    and how much they swing."""
    frames = []
    for k in range(beats + 1):
        turn = 2 * math.pi * k / beats
        once, twice = math.cos(turn), math.cos(2 * turn - 1.0)
        pose = {"body": {"position": [0, round(bounce * (twice + 1) / 2, 2), 0],
                         "rotation": [round(lean + 1.5 * twice, 2), round(sway * once, 2),
                                      round(sway * 0.6 * math.sin(turn), 2)]},
                "head": {"rotation": [round(-lean * 0.8 - 2.5 * twice, 2), round(-sway * once, 2), 0]},
                "ear_left": {"rotation": [round(ears + 4 * twice, 2), 0, 0]},
                "ear_right": {"rotation": [round(ears + 4 * math.cos(2 * turn - 1.6), 2), 0, 0]},
                "arm_left": {"rotation": [round(arms[0] - arms[2] * 0.4 * once, 2), 0, 0]},
                "arm_right": {"rotation": [round(arms[1] + arms[2] * once, 2), 0, 4]},
                "tail": {"rotation": [round(tail + 4 * twice, 2), round(12 * math.sin(turn), 2), 0]},
                "tail_tip": {"rotation": [round(5 * twice, 2), round(14 * math.cos(turn - 0.6), 2), 0]}}
        for name, start in (("right", 0.0), ("left", 0.5)):
            pose.update(planted(model, name, *step(k / beats + start, swing, lift, ground)))
        frames.append((round(length * k / beats, 4), pose, None, {"direction": direction}))
    return {**cast(model, length, armed(model, frames)), "loop": "loop", "sounds": [(0.0, sound), (length / 2, sound)]}


def throw(model, release, length):
    """Lancer de Lance: brings its lance up and back beside its head, turning its shoulder away, its other arm forward,
    waits an instant, then throws it overarm at `release`, all its body leaning into it. It stays bent, its hand empty,
    then draws another lance from behind its back."""
    lifted = {"body": {"position": [0, -0.6, 0], "rotation": [2, -10, 0]}, "head": {"rotation": [0, 8, 0]},
              "arm_left": {"rotation": [50, 50, 0]}, "arm_right": {"rotation": [-25, 0, 0]}}
    cocked = {"body": {"position": [0, 0.4, 1.2], "rotation": [-10, -14, 0]}, "head": {"rotation": [8, 12, 0]},
              **pinned(8, 8),
              "arm_left": {"rotation": [138, 52, 0]}, "arm_right": {"rotation": [-78, -8, 0]},
              "tail": {"rotation": [-6, 10, 0]}, **planted(model, "right", -18, 0.6), **planted(model, "left", 8)}
    ready = {**cocked, "body": {"position": [0, 0.6, 1.8], "rotation": [-14, -20, 0]},
             "head": {"rotation": [11, 17, 0]}, "arm_left": {"rotation": [144, 56, 0]}}
    thrown = {"body": {"position": [0, -0.6, -2.5], "rotation": [24, 18, 0]}, "head": {"rotation": [-14, -14, 0]},
              **pinned(-14, -14),
              "arm_left": {"rotation": [238, 0, 0]}, "arm_right": {"rotation": [40, 0, 14]},
              "tail": {"rotation": [30, -10, 0]}, **planted(model, "right", -24), **planted(model, "left", 28)}
    bent = {**thrown, "body": {"position": [0, -1.6, -3], "rotation": [34, 26, 0]},
            "head": {"rotation": [-24, -20, 0]},
            **pinned(6, 6),
            "arm_left": {"rotation": [322, 0, 0]}, "arm_right": {"rotation": [58, 0, 16]},
            "tail": {"rotation": [40, 0, 0]}}
    held = {**bent, "body": {"position": [0, -1.4, -3], "rotation": [32, 24, 0]}}
    drawing = {"body": {"position": [0, 0, 0], "rotation": [-4, -14, 0]}, "head": {"rotation": [4, 12, 0]},
               "arm_left": {"rotation": [62, 50, 0]}, "arm_right": {"rotation": [-12, 0, 6]},
               "tail": {"rotation": [8, 6, 0]}}
    again = length - 0.31  # another lance in its hand
    anim = cast(model, length, armed(model, [
        (0, {}, None, {"direction": FORWARD}), (0.14, lifted, S, {"direction": LEVEL}),
        (release - 0.24, cocked, S, {"direction": (0.04, 0.14, -1), "slide": 4}),
        (release - 0.12, ready, S, {"direction": (0.04, 0.24, -1), "slide": 4}),
        (release, thrown, I, {"direction": (0.02, 0.02, -1)}), (release + 0.1, bent, O, {"direction": (0, -0.3, -1)}),
        (release + 0.36, held, S, {"direction": (0, -0.3, -1)}), (again, drawing, S, {"direction": (0, 0.1, -1)}),
        (length, {}, S, {"direction": FORWARD})]))
    anim["bones"]["spear"]["scale"] = [(0, [1, 1, 1], None), (release, [1, 1, 1], None),
                                       (release + 0.01, [0, 0, 0], None), (again - 0.06, [0, 0, 0], None),
                                       (again + 0.04, [1, 1, 1], O), (length, [1, 1, 1], None)]
    return unwound(anim, ("arm_left", "spear"), release + 0.36)


def unwound(anim, bones, time):
    """Drops the whole turn made by these bones at `time`, at once, so that they do not make it again backward."""
    for bone in bones:
        keys = anim["bones"][bone]["rotation"]
        k = next(k for k, key in enumerate(keys) if key[0] >= time - 1e-6)
        made = [360 * round(v / 360) for v in keys[k][1]]
        left = [360 * round(v / 360) for v in keys[-1][1]]
        keys[k + 1:] = [(round(keys[k][0] + 0.001, 4), [round(v - d, 2) for v, d in zip(keys[k][1], made)], None)] + \
            [(t, [round(v - d, 2) for v, d in zip(value, left)], easing) for t, value, easing in keys[k + 1:]]
    return anim


PLANTED = (-8, -1.5, -25)  # where the tip of its lance goes into the ground


def slam(model, release, length):
    """Air Empoisonné: crouches, leaps a block up, somersaults forward once, raises its lance and comes down planting it
    in the ground in front of it at `release`. It stays crouched over it, pulls it out and stands up."""
    crouch = {"body": {"position": [0, -2.2, 0], "rotation": [16, -8, 0]}, "head": {"rotation": [-8, 6, 0]},
              "arm_left": {"rotation": [48, 50, 0]}, "arm_right": {"rotation": [30, 0, 12]},
              **pinned(14, 14),
              "tail": {"rotation": [14, 0, 0]}}
    leap = {"whole": {"position": [0, 11, 0]}, "body": {"position": [0, 0.5, 0], "rotation": [-6, 0, 0]},
            "arm_left": {"rotation": [-20, 0, -14]}, "arm_right": {"rotation": [-30, 0, 45]},
            "tail": {"rotation": [-30, 0, 0]}, "leg_left": {"rotation": [25, 0, 0]},
            "leg_right": {"rotation": [10, 0, 0]}}
    tucked = {"whole": {"position": [0, 17, -1]}, **pinned(-10, -10), "body": {"rotation": [14, 0, 0]},
              "head": {"rotation": [14, 0, 0]},
              "arm_left": {"rotation": [-35, 0, -10]}, "arm_right": {"rotation": [-30, 0, 40]},
              "leg_left": {"rotation": [-45, 0, 0], "position": [0, 2, 0]},
              "leg_right": {"rotation": [-35, 0, 0], "position": [0, 2, 0]}, "tail": {"rotation": [10, 0, 0]}}
    raised = {"whole": {"position": [0, 14, -2]}, **pinned(-6, -6), "body": {"rotation": [-16, 0, 0]},
              "head": {"rotation": [14, 0, 0]},
              "arm_left": {"rotation": [-125, -22, -14]}, "arm_right": {"rotation": [-70, 0, 20]},
              "leg_left": {"rotation": [20, 0, 0]}, "leg_right": {"rotation": [-15, 0, 0], "position": [0, 1, 0]},
              "tail": {"rotation": [-20, 0, 0]}}
    landed = {"whole": {"position": [0, 0, -2]}, "body": {"position": [0, -1, -1.5], "rotation": [24, -6, 0]},
              "head": {"rotation": [-34, 8, 0]}, "arm_left": {"rotation": [-105, -30, -30]},
              "arm_right": {"rotation": [-66, -34, 0]}, **pinned(-18, -18), "tail": {"rotation": [58, 0, 0]},
              **planted(model, "right", -14),
              **planted(model, "left", 16)}
    squashed = {**landed, "body": {"position": [0, -2, -1.5], "rotation": [30, -6, 0]},
                "head": {"rotation": [-42, 8, 0]}, **pinned(10, 10), "tail": {"rotation": [66, 0, 0]}}
    pulled = {"whole": {"position": [0, 0, -1]}, "body": {"position": [0, 0.3, 0], "rotation": [-8, 0, 0]},
              "head": {"rotation": [6, 0, 0]}, "arm_left": {"rotation": [-30, -22, 0]},
              "arm_right": {"rotation": [10, 0, 10]}, "tail": {"rotation": [-6, 0, 0]}}
    top, down = {"tip": PLANTED}, {"direction": (0.1, -0.5, -1)}
    anim = cast(model, length, armed(model, [
        (0, {}, None, {"direction": FORWARD}), (0.16, crouch, S, {"direction": LEVEL}),
        (0.26, leap, O, {"direction": LEVEL}), (0.36, tucked, O, {"direction": LEVEL}),
        (release - 0.18, tucked, None, {"direction": LEVEL}), (release - 0.1, raised, S, {"direction": (0, 0.6, -1)}),
        (release, landed, I, top), (release + 0.08, squashed, O, top), (release + 0.38, squashed, None, top),
        (release + 0.54, pulled, S, down), (length, {}, S, {"direction": FORWARD})]))
    # one turn in the air, dropped at once when it opens up
    anim["bones"]["whole"]["rotation"] = [(0, [0, 0, 0], None), (0.24, [0, 0, 0], None),
                                          (release - 0.15, [360, 0, 0], None),
                                          (round(release - 0.149, 3), [0, 0, 0], None), (length, [0, 0, 0], None)]
    return anim


def animations(model):
    anims = {"animation.model.idle": idle(model),
             "animation.model.walk": gait(model, 0.64, 26, 1.6, 0.56, 0.5, 3, 4, (4, 4, 16), -3, 4, (0.06, -0.12, -1),
                                          "walk"),
             "animation.model.run": gait(model, 0.44, 48, 3.2, 0.42, 1.6, 26, 5, (6, 64, 10), -14, 26, (0.04, -0.06, -1),
                                         "run"),
             "animation.model.throw": throw(model, *RELEASES["throw"]),
             "animation.model.slam": slam(model, *RELEASES["slam"])}
    return anims, [(animation, time) for animation, time, _ in SHOTS]


def report(model, anims):
    """Where the spells leave, in units from the feet: x to its right, y up, z forward."""
    for label, spell, z in (("throw: its left hand", "throw", 0), ("throw: the tip of its lance", "throw", -TIP),
                            ("slam: the tip of its lance", "slam", -TIP)):
        m, o = roa.pose_at(model, anims[f"animation.model.{spell}"], RELEASES[spell][0])["spear"]
        x, y, z = m @ (np.array(HAND) + [0, 0, z]) + o
        print(f"  {label} at the release: x {x:+.1f}, y {y:+.1f}, z {-z:+.1f}")


THROW, SLAM = RELEASES["throw"][0], RELEASES["slam"][0]
SHOTS = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.0, "run"),
         ("animation.model.throw", THROW - 0.12, "throw: cocked"), ("animation.model.throw", THROW, "throw: release"),
         ("animation.model.throw", THROW + 0.2, "throw: its hand empty"),
         ("animation.model.throw", THROW + 0.58, "throw: another lance"),
         ("animation.model.slam", 0.16, "slam: crouch"), ("animation.model.slam", 0.38, "slam: somersault"),
         ("animation.model.slam", SLAM - 0.1, "slam: lance raised"),
         ("animation.model.slam", SLAM, "slam: planted (release)"),
         ("animation.model.slam", SLAM + 0.3, "slam: crouched over it"),
         ("animation.model.slam", SLAM + 0.54, "slam: pulls it out")]


def run(name, build, animations, sprite_folder, size, scale, shots, report):
    """The runner of the Vilinsekts (sacarid.run), with the texture packed tight in `size`: builds a mob, prints its size,
    previews it in --preview and exports it (the .bbmodel not overwritten without --force)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    model = build()
    anims, poses = animations(model)
    height, width = fp.bounds(model)
    kit.separate_touching_faces(model)
    wolf.pack(model, *size)
    print(f"{name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {model.texture_size}, "
          f"{height:.2f} high, {width:.2f} wide")
    report(model, anims)
    if args.preview:
        fam.preview(model, anims, args.preview, name, sprite_folder, scale, attack_poses=poses)
        sc.summary(model, anims, args.preview, name, shots, scale)
    if args.no_export:
        return
    if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
        print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
    fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))


def main():
    run(NAME, build, animations, "milirat_strubien", (128, 64), 14, SHOTS, report)


if __name__ == "__main__":
    main()
