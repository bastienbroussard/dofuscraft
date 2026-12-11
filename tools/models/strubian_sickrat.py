"""
The strubian sickrat (Scélérat Strubien of Dofus 3), the sick sneaky rat of the sewers of Astrub, made after its Dofus 3
sprites (dofus-tools/monstres/egouts_astrub/scelerat_strubien) in the Minecraft style of the gobball and of the piwi: few
big boxes, its eyes and its mouth painted flat, two or three close tones per material.

What tells it apart: its big pale green head slanting down into a snout that ends in a needle, its acid yellow eyes under
heavy dark green lids bulging on its sides, its two long flat ears lying over its back like leaves, its yellow pustules,
its thick ringed tail and its long grey-blue feet. Its milirat cousin (strubian_milirat.py) shares its runner and its steps.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/strubian_sickrat.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/strubian_sickrat.png
- src/client/resources/assets/dofuscraft/geckolib/animations/strubian_sickrat.animation.json: idle, walk, run (on all
  fours), nibble (Mordillage) and chomp (Coup de dents)
- <models folder>/strubian_sickrat.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/strubian_sickrat.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math

import numpy as np

import field_plants as fp
import model_kit as kit
import roarcher as roa
import strubian_milirat as mil
from gobball_family import I, O, S, cell, noise, rgb
from prespic import cast
from strubian_milirat import lit, patches, planted, ringed, step

NAME = "strubian_sickrat"
FUR = (rgb("#a39d72"), rgb("#949066"), rgb("#78724e"))  # light, base, dark
BELLY = (rgb("#cac4a2"), rgb("#bab490"), rgb("#a09a74"))
HEAD = (rgb("#d4e6a8"), rgb("#c6de96"), rgb("#b4c88a"))
PALE = (rgb("#fcfcf6"), rgb("#eef4dc"), rgb("#dce8c0"))
# its ears, lighter than in Dofus: this side of them faces the ground a little, where Minecraft darkens it
EAR = (rgb("#e6dabc"), rgb("#d8ccac"), rgb("#b0a486"))
VEIN = rgb("#c4b898")
BLUE = (rgb("#a6bab6"), rgb("#8fa39f"), rgb("#6f827f"))
DARK = (rgb("#2c2430"), rgb("#1e181e"), rgb("#1e181e"))
NEEDLE = (rgb("#eef6fa"), rgb("#c4d6e0"), rgb("#8ea6b4"))
PUSTULE = (rgb("#f4f4a0"), rgb("#e4ea84"), rgb("#c0c45a"))
LID, LID_LIGHT, RING = rgb("#184236"), rgb("#225646"), rgb("#123229")
EYE, EYE_DARK, SHINE, PUPIL = rgb("#dcec18"), rgb("#b4c20a"), rgb("#f6ecc8"), rgb("#0e100a")
RUMP = rgb("#565e48")
CLAW, MOUTH, GUM, TOOTH = rgb("#5a2a2c"), rgb("#4a1614"), rgb("#8a3a2c"), rgb("#f0e8c8")


# --- materials ----------------------------------------------------------------------------------------------------

def body(ctx):
    """Its beige fur, its round belly paler in front, the green locks of its rump over its tail."""
    x, y, _ = cell(ctx)
    if ctx.face == "south" and ctx.j >= ctx.h - 4 - (1, 0, 1, 0)[ctx.i % 4]:
        return RUMP
    if ctx.face == "north" and abs(x + 0.5) < 3 and 0 < ctx.j < ctx.h - 1:
        return BELLY[0] if noise(x // 2, y // 2, 0, 3) > 0.6 else BELLY[1]
    return patches(FUR, 2)(ctx)


def thigh(ctx):
    """A round thigh, pale in front."""
    front = ctx.local[2] - ctx.cube.frm[2] < 3 - abs(ctx.j - 2.5) / 1.5
    return patches(BELLY if ctx.face == "north" or ctx.face not in ("up", "down", "south") and front else FUR, 0)(ctx)


def arm(ctx):
    """A thin arm, its hand and its claws red brown."""
    low = ctx.local[1] - ctx.cube.frm[1]
    return CLAW if low < 1 or ctx.face == "down" else FUR[2] if low < 2 else FUR[1]


def head(ctx):
    """Pale green, white on top, going back to its fur behind."""
    x, _, z = cell(ctx)
    deep = ctx.local[2] - ctx.cube.frm[2]
    if ctx.face == "south" or ctx.face != "north" and deep > ctx.cube.to[2] - ctx.cube.frm[2] - 1:
        return patches(FUR, 0)(ctx)
    if ctx.face == "up" and abs(x + 0.5) < 3:
        return PALE[0] if noise(x // 2, 0, z // 2, 5) > 0.4 else PALE[1]
    return patches(HEAD)(ctx)


def snout(ctx):
    if ctx.face == "up":
        return PALE[1] if 0 < ctx.i < ctx.w - 1 and ctx.j > 1 else HEAD[0]
    return HEAD[2] if ctx.face == "down" else HEAD[1] if ctx.j < ctx.h - 1 else HEAD[2]


# an eye from its side, its front column first, and from the front, its outer column first: D its heavy lid, L the light
# on it, R the dark ring under it, Y the eye, A its shadow, P its pupil, W the light on it
SIDE = ["DLLDD",
        "DDDDD",
        "AADDD",
        "PYYAD",
        "PYYYR",
        "YWWYR",
        "RRRRR"]
FRONT = ["LLD",
         "DDD",
         "AAA",
         "PYY",
         "PYY",
         "YYR",
         "RRR"]
COLORS = {"D": LID, "L": LID_LIGHT, "R": RING, "Y": EYE, "A": EYE_DARK, "P": PUPIL, "W": SHINE}


def eye(side):
    def paint(ctx):
        c, row = ctx.cube, min(ctx.j, 6)
        if ctx.face in ("east", "west"):
            return COLORS[SIDE[row][int(ctx.local[2] - c.frm[2])]]
        if ctx.face == "north":
            out = c.to[0] - ctx.local[0] if side > 0 else ctx.local[0] - c.frm[0]
            return COLORS[FRONT[row][int(out)]]
        return RING if ctx.face == "down" else LID

    return paint


def jaw(ctx):
    """Its lower jaw: its red mouth on top, its teeth round it, a pale lip."""
    if ctx.face == "up":
        edge = ctx.j == 0 or ctx.i in (0, ctx.w - 1)
        return TOOTH if edge and (ctx.i + ctx.j) % 2 == 0 else GUM if edge else MOUTH
    return BELLY[1] if abs(ctx.normal[1]) < 0.5 else FUR[2]


def ear(side):
    """A leaf of an ear lying backward: beige outside with darker veins, its upper edge grey-blue, grey-blue inside."""
    outside = "east" if side > 0 else "west"

    def paint(ctx):
        along, down = int(ctx.local[2] + 40), int(ctx.cube.to[1] - ctx.local[1])
        if ctx.face == "up" or down == 0:
            return BLUE[0]
        if ctx.face == outside:
            if down == 1:
                return EAR[2]
            return VEIN if (along - down) % 7 < 2 and down < 5 else EAR[1] if down < 4 else EAR[0]
        if ctx.face == "down":
            return EAR[2]
        return DARK[0] if ctx.j == ctx.h - 1 else BLUE[1]

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

NEEDLE_TIP, MOUTH_AT = (0, 14, -19), (0, 8, -10)  # before the slope of its snout; in the head


def build():
    model, root = fp.frame(NAME)
    whole = model.bone("whole", (0, 5, 0), root)
    for name, side in (("left", -1), ("right", 1)):
        x = side * 3
        bone = model.bone(f"leg_{name}", (x, 4, 2), whole)
        model.cube(bone, (x - 1.5, 1, -1), (x + 1.5, 6, 4), thigh, name="thigh")
        model.cube(bone, (x - 1, 0, -4), (x + 1, 1, 2), lit(BLUE), name="foot")

    torso = model.bone("body", (0, 4, 2), whole)
    model.cube(torso, (-3.5, 2, -2), (3.5, 11, 4), body, name="body")
    for x, y, size in ((1.5, 8, 2), (-2, 6, 1)):
        model.cube(torso, (x - size / 2, y, 4), (x + size / 2, y + size, 5), lit(PUSTULE), name="pustule")
    for name, side in (("left", -1), ("right", 1)):
        x = side * 3.5
        bone = model.bone(f"arm_{name}", (x, 8, -1), torso, rotation=(62, side * 28, 0))
        model.cube(bone, (x - 1, 4, -2), (x + 1, 9, 0), arm, name="arm")

    # its head: the box of the skull, its eyes bulging on its sides, its snout slanting down to the needle of its nose
    skull = model.bone("head", (0, 9, -1), torso)
    model.cube(skull, (-4, 8, -8), (4, 15, -1), head, name="head")
    for side in (-1, 1):
        model.cube(skull, (side * 3, 7, -9), (side * 6, 14, -4), eye(side), name="eye")
    slope = {"rotation": (-46, 0, 0), "origin": (0, 15, -7)}
    model.cube(skull, (-2, 11, -14), (2, 15, -7), snout, **slope, name="snout")
    model.cube(skull, (-0.5, 13, -19), (0.5, 14, -13), lit(NEEDLE), **slope, name="needle")
    model.cube(skull, (-2.5, 15, -5), (-0.5, 16, -3), lit(PUSTULE), name="pustule")
    model.cube(skull, (1, 15, -7), (2, 16, -6), lit(PUSTULE), name="pustule")
    lower = model.bone("jaw", (0, 8, -6), skull)
    model.cube(lower, (-2, 7, -11), (2, 8, -6), jaw, name="jaw")
    for name, side in (("left", -1), ("right", 1)):
        x = side * 3.5
        bone = model.bone(f"ear_{name}", (x, 14, -3), skull, rotation=(-8, side * 14, -side * 7))
        for z0, z1, low in (-3, 4, 9), (4, 9, 10), (9, 13, 12):
            # an inflate so small that it is 0, for separate_touching_faces to leave them flush
            model.cube(bone, (x - 0.5, low, z0), (x + 0.5, 15, z1), ear(side), inflate=-1e-9, name="ear")

    tail = model.bone("tail", (0, 4, 4), torso, rotation=(14, 0, 0))
    model.cube(tail, (-1.5, 2.5, 3), (1.5, 5.5, 8), ringed(BLUE), name="tail")
    end = model.bone("tail_tip", (0, 4, 8), tail, rotation=(-16, 0, 0))
    model.cube(end, (-1, 3, 8), (1, 5, 14), ringed(BLUE), name="tail_tip")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (an arm or a leg swings back), -x raises it;
# positions: -z forward

# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {"nibble": (0.4, 1.1), "chomp": (0.55, 1.3)}
BITE = 0.15  # between the three bites of nibble


def both(name, rotation, **channels):
    """A pose of its two arms, legs or ears, mirrored, from the one of the right."""
    x, y, z = rotation
    return {f"{name}_right": {"rotation": [x, y, z], **channels}, f"{name}_left": {"rotation": [x, -y, -z], **channels}}


def idle(model, length=3.0):
    """Hunched and sneaky: it sniffs, its snout shaking a little, looks aside, rubs its hands, one ear then the other
    moving."""
    L, h = length, length / 2
    sniffs = [(0, [0, 0, 0], None)]
    for t, turn in (0.1, -12), (0.5, 14):  # two quick sniffs on each side
        sniffs += [(round(L * t + 0.12 * k, 3), [(-7, -2, -7, -3)[k], turn, 0], S) for k in range(4)]
    rub = [(round(L * k / 24, 4), [(-9 if k % 2 else 5) if 6 <= k <= 20 else 0, 0, 0],
            S if k else None) for k in range(25)]

    def flick(t, side):
        return [(0, [0, 0, 0], None), (h, [-4, 0, side * 5], S), (L * t, [0, 0, 0], S),
                (L * t + 0.1, [-14, 0, side * 14], S), (L * t + 0.22, [3, 0, 0], S), (L * t + 0.32, [0, 0, 0], S),
                (L, [0, 0, 0], None)]

    return {"length": L, "loop": "loop",
            "bones": {"body": {"position": [(0, [0, 0, 0], None), (h, [0, -0.5, 0], S), (L, [0, 0, 0], S)],
                               "rotation": [(0, [0, 0, 0], None), (h, [3, 0, 0], S), (L, [0, 0, 0], S)]},
                      "head": {"rotation": sniffs + [(round(L * 0.82, 3), [4, -12, 0], S), (L, [0, 0, 0], S)]},
                      "jaw": {"rotation": [(0, [0, 0, 0], None), (L * 0.3, [8, 0, 0], S), (L * 0.45, [0, 0, 0], S),
                                           (L * 0.85, [8, 0, 0], S), (L, [0, 0, 0], S)]},
                      "arm_right": {"rotation": rub},
                      "arm_left": {"rotation": [(t, [-x, y, z], e) for t, (x, y, z), e in rub]},
                      "ear_right": {"rotation": flick(0.62, 1)},
                      "ear_left": {"rotation": flick(0.8, -1)},
                      "tail": {"rotation": [(0, [0, -14, 0], None), (h, [0, 14, 0], S), (L, [0, -14, 0], S)]},
                      "tail_tip": {"rotation": [(0, [0, 14, 0], None), (h, [0, -18, 0], S), (L, [0, 14, 0], S)]}}}


def beats(model, length, sound, steps, pose_at, count=8):
    """A loop of `count` linear keyframes, from the pose at each phase of a step (0 to 1)."""
    frames = [(round(length * k / count, 4), pose_at(k / count), None) for k in range(count + 1)]
    return {**cast(model, length, frames), "loop": "loop",
            "sounds": [(round(length * k / steps, 4), sound) for k in range(steps)]}


def walk(model, length=0.6):
    """On its hind legs, its long feet flapping, its head swaying, its mouth half open."""
    def pose(p):
        turn = 2 * math.pi * p
        once, twice = math.cos(turn), math.cos(2 * turn - 1.0)
        moved = {"body": {"position": [0, round(0.5 + 0.5 * twice, 2), 0],
                          "rotation": [round(5 + 2 * twice, 2), round(4 * once, 2), round(4 * math.sin(turn), 2)]},
                 "head": {"rotation": [round(-4 - 3 * twice, 2), round(-6 * once, 2), 0]},
                 "jaw": {"rotation": [round(9 + 5 * twice, 2), 0, 0]},
                 "arm_right": {"rotation": [round(8 * once, 2), 0, 0]},
                 "arm_left": {"rotation": [round(-8 * once, 2), 0, 0]},
                 "tail": {"rotation": [round(5 + 4 * twice, 2), round(14 * math.sin(turn), 2), 0]},
                 "tail_tip": {"rotation": [0, round(16 * math.cos(turn - 0.6), 2), 0]},
                 **both("ear", (round(4 * math.cos(2 * turn - 1.8), 2), 0, round(5 * twice, 2)))}
        for name, start in (("right", 0.0), ("left", 0.5)):
            moved.update(planted(model, name, *step(p + start, 34, 2.2, 0.52)))
        return moved

    return beats(model, length, "walk", 2, pose)


def run(model, length=0.44):
    """As in Dofus, it drops on all fours and gallops in long bounds, its ears beating and its tail in the air."""
    def pose(p):
        turn = 2 * math.pi * p  # 0: gathered, its hind feet pushing; 0.5: stretched, falling on its hands
        height = round(0.8 + 2.4 * max(0.0, math.sin(turn)), 2)
        tilt = 46 - 13 * math.sin(turn + 0.5)
        moved = {"whole": {"position": [0, height, 0]},
                 "body": {"position": [0, 1.5, 1], "rotation": [round(tilt, 2), 0, 0]},
                 "head": {"rotation": [round(-tilt + 2 - 6 * math.sin(turn + 0.5), 2), 0, 0], "position": [0, 1, 0]},
                 "jaw": {"rotation": [round(12 + 8 * math.sin(turn), 2), 0, 0]},
                 "tail": {"rotation": [round(10 + 16 * math.cos(turn), 2), 0, 0]},
                 "tail_tip": {"rotation": [round(18 + 14 * math.cos(turn - 0.8), 2), 0, 0]},
                 **both("ear", (round(-16 * math.cos(turn) - 6, 2), 0, round(8 + 12 * math.cos(turn), 2)))}
        for name, late in (("right", 0.0), ("left", 0.09)):
            swing = math.cos(turn + 0.4 - late * 6)
            moved[f"arm_{name}"] = {"rotation": [round(10 + 42 * swing, 2), 0, 0]}
            moved.update(planted(model, name, *step(p + 0.62 - late, 50, 2.6, 0.45)))
            moved[f"leg_{name}"]["position"][1] = round(moved[f"leg_{name}"]["position"][1] - min(height, 1.6), 3)
        return moved

    return beats(model, length, "run", 1, pose)


def nibble(model, release, length):
    """Mordillage: shrinks back, then a short hop forward and three quick little bites, the first at `release`."""
    def lunge(z, gape, nod, lean):
        return {"whole": {"position": [0, 0, z]}, "body": {"position": [0, -0.6, 0], "rotation": [lean, 0, 0]},
                "head": {"rotation": [nod, 0, 0], "position": [0, 0, -2 if gape == 0 else 1]},
                "jaw": {"rotation": [gape, 0, 0]}, **both("arm", (-22, 0, 0)),
                **both("ear", (-10 if gape else 8, 0, 8)), "tail": {"rotation": [18, 0, 0]},
                **planted(model, "right", -16), **planted(model, "left", 20)}

    shrunk = {"whole": {"position": [0, 0, 1.5]}, "body": {"position": [0, -1.2, 0.6], "rotation": [-10, 0, 0]},
              "head": {"rotation": [14, 0, 0], "position": [0, -0.8, 1]}, **both("ear", (12, 0, 10)),
              **both("arm", (14, 0, 0)), "tail": {"rotation": [8, 0, 0]}, "tail_tip": {"rotation": [10, 0, 0]}}
    hop = {"whole": {"position": [0, 3.5, -2.5]}, "body": {"rotation": [14, 0, 0]}, "head": {"rotation": [-26, 0, 0]},
           "jaw": {"rotation": [34, 0, 0]}, **both("ear", (16, 0, -6)), **both("arm", (-30, 0, 0)),
           "tail": {"rotation": [30, 0, 0]}, "leg_left": {"rotation": [34, 0, 0]},
           "leg_right": {"rotation": [22, 0, 0]}}
    b = BITE
    frames = [(0, {}, None), (release - 0.24, shrunk, S), (release - 0.09, hop, O),
              (release, lunge(-6.5, 0, -10, 18), I)]
    for k in (1, 2):
        frames += [(release + b * k - 0.07, lunge(-6 - 0.5 * k, 32, -28, 8), O),
                   (release + b * k, lunge(-7 - 0.5 * k, 0, -10, 19), I)]
    frames += [(release + 2 * b + 0.08, lunge(-7.5, 3, -8, 15), S),
               (release + 2 * b + 0.2, {"whole": {"position": [0, 1.6, -3]}, "body": {"rotation": [-4, 0, 0]}}, S),
               (length, {}, S)]
    return cast(model, length, [(round(t, 4), pose, easing) for t, pose, easing in frames])


def chomp(model, release, length):
    """Coup de dents: shrinks back on itself, its head between its shoulders, then throws itself forward, stretched flat,
    nose first and its mouth wide open; its jaw snaps at `release`, and it bounces back."""
    shrunk = {"whole": {"position": [0, 0, 3.5], "scale": [1.08, 0.84, 1.06]},
              "body": {"position": [0, -1.4, 1.5], "rotation": [-16, 0, 0]},
              "head": {"rotation": [26, 0, 0], "position": [0, -2.4, 2.4]}, **both("ear", (10, 0, 16)),
              **both("arm", (16, 0, 0)), "tail": {"rotation": [22, 0, 0]}, "tail_tip": {"rotation": [24, 0, 0]}}
    tense = {**shrunk, "whole": {"position": [0, 0, 4.5], "scale": [1.12, 0.76, 1.08]}}
    flying = {"whole": {"position": [0, 4.5, -7], "scale": [0.96, 0.96, 1.08]},
              "body": {"position": [0, 0.5, 0], "rotation": [70, 0, 0]},
              "head": {"rotation": [-98, 0, 0], "position": [0, 1, 0.5]}, "jaw": {"rotation": [66, 0, 0]},
              **both("arm", (-70, 0, 12)), **both("ear", (6, 0, 0)), "tail": {"rotation": [-40, 0, 0]},
              "leg_left": {"rotation": [72, 0, 0]}, "leg_right": {"rotation": [58, 0, 0]}}
    snapped = {**flying, "whole": {"position": [0, 3, -14], "scale": [0.96, 0.96, 1.1]},
               "head": {"rotation": [-84, 0, 0], "position": [0, 1.5, -0.5]}, "jaw": {"rotation": [0, 0, 0]},
               **both("ear", (-14, 0, 6)), "tail": {"rotation": [-25, 0, 0]}}
    shaken = {**snapped, "whole": {"position": [0, 2.5, -13.5], "scale": [1, 1, 1]},
              "head": {"rotation": [-76, 0, 12], "position": [0, 1.5, -0.5]}}
    bounce = {"whole": {"position": [0, 6, -7], "scale": [1, 1, 1]}, "body": {"rotation": [8, 0, 0]},
              "head": {"rotation": [-16, 0, 0]}, "jaw": {"rotation": [10, 0, 0]}, **both("arm", (-30, 0, 20)),
              **both("ear", (-20, 0, 14)), "tail": {"rotation": [-20, 0, 0]}, "leg_left": {"rotation": [-30, 0, 0]},
              "leg_right": {"rotation": [-18, 0, 0]}}
    landing = {"whole": {"position": [0, 0, -2], "scale": [1.06, 0.9, 1.06]},
               "body": {"position": [0, -1, 0], "rotation": [10, 0, 0]}, "head": {"rotation": [4, 0, 0]},
               **both("ear", (12, 0, -4)), "tail": {"rotation": [12, 0, 0]}}
    frames = [(0, {}, None), (release - 0.28, shrunk, S), (release - 0.16, tense, S), (release - 0.06, flying, O),
              (release, snapped, I), (release + 0.08, shaken, S), (release + 0.24, bounce, O),
              (release + 0.4, landing, I), (length, {}, S)]
    return cast(model, length, [(round(t, 4), pose, easing) for t, pose, easing in frames])


def animations(model):
    anims = {"animation.model.idle": idle(model), "animation.model.walk": walk(model),
             "animation.model.run": run(model), "animation.model.nibble": nibble(model, *RELEASES["nibble"]),
             "animation.model.chomp": chomp(model, *RELEASES["chomp"])}
    return anims, [(animation, time) for animation, time, _ in SHOTS]


def report(model, anims):
    """Where its mouth and the tip of its nose are when the spells leave, in units from the feet: x to its right, y up, z
    forward."""
    needle = next(c for c in model.cubes() if c.name == "needle")
    tip = kit.euler_matrix(*needle.rotation) @ (np.array(NEEDLE_TIP, dtype=float) - needle.origin) + needle.origin
    for spell, (release, _) in RELEASES.items():
        m, o = roa.pose_at(model, anims[f"animation.model.{spell}"], release)["head"]
        for label, point in (("its mouth", MOUTH_AT), ("the tip of its nose", tip)):
            x, y, z = m @ np.array(point, dtype=float) + o
            print(f"  {spell}: {label} at the release: x {x:+.1f}, y {y:+.1f}, z {-z:+.1f}")


NIBBLE, CHOMP = RELEASES["nibble"][0], RELEASES["chomp"][0]
SHOTS = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.11, "run: the bound"),
         ("animation.model.run", 0.33, "run: on its hands"),
         ("animation.model.nibble", NIBBLE - 0.24, "nibble: shrinks back"),
         ("animation.model.nibble", NIBBLE - 0.09, "nibble: hop"),
         ("animation.model.nibble", NIBBLE, "nibble: first bite (release)"),
         ("animation.model.nibble", NIBBLE + 0.08, "nibble: between two bites"),
         ("animation.model.chomp", CHOMP - 0.16, "chomp: shrinks back"),
         ("animation.model.chomp", CHOMP - 0.06, "chomp: flies"),
         ("animation.model.chomp", CHOMP, "chomp: snap (release)"),
         ("animation.model.chomp", CHOMP + 0.24, "chomp: bounces back"),
         ("animation.model.chomp", CHOMP + 0.4, "chomp: landing")]


def main():
    mil.run(NAME, build, animations, "scelerat_strubien", (64, 64), 18, SHOTS, report)


if __name__ == "__main__":
    main()
