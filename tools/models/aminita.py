"""
The aminita (Aminite of Dofus 3, monster 4107, bone 3251), the walking mushroom of the mine of Incarnam, made after its
Dofus 3 sprites (dofus-tools/monstres/incarnam/aminita) in the simple style of the gobball: a box for its body, its face
painted on it, four for its cap, one per leg, one texel per unit.

What tells it apart: a pleated green cap twice as wide as its body, almost white at its top, light green, then darker
and darker to its edge, with a few blue-green spots; right under it two round eyes, a green crescent below them; a white
and pale blue body, a few spots on its flanks, two short thick legs, green claws.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/aminita.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/aminita.png
- src/client/resources/assets/dofuscraft/geckolib/animations/aminita.animation.json: idle, walk, run, attack (Coup de
  Piléus) and cast (Spore Tensia)
- <models folder>/aminita.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- in <preview folder>/aminita: the views, front.png, and comparaison.png, the model under the frames of the sprites

Run with: python tools/models/aminita.py [--models E:/Desktop/dofuscraft_models] [--preview build/incarnam]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math

import numpy as np

import field_plants as fp
import flowers_simple as flowers
import incarnam_plants as plants
import prespic as pr
from gobball_family import I, O, S, rgb
from incarnam_plants import grounded, looped, merged, mirrored, wave

PALETTE = {
    "top": rgb("#f3fdf3"), "top_edge": rgb("#ccfbd2"), "light": rgb("#a6fdb5"), "cap": rgb("#84f3a9"),
    "edge": rgb("#4bee84"), "deep": rgb("#17d65b"), "under": rgb("#12b24e"), "gill": rgb("#3fdc78"),
    "spot": rgb("#46b699"),
    "belly": rgb("#f1f7f6"), "body": rgb("#d3ecf3"), "shade": rgb("#b9dfea"), "low": rgb("#9ad3e1"),
    "eye": rgb("#ffffff"), "pupil": rgb("#0d120e"), "ring": rgb("#1fcf60"),
    "leg_light": rgb("#f6fbfc"), "claw": rgb("#23cf65"), "sole": rgb("#a9d3df"),
}
CAP_Y = 12  # the height of the edge of its cap
# the spots of its cap: the middle and the radius of each
SPOTS = (((7.5, 15.5, -4), 2.7), ((-4, 18.5, -5), 2.4), ((-7.5, 14, 5), 2.3), ((3, 18.5, 5), 2.2),
         ((-3, 13.5, -8), 1.6), ((3, 14, 8), 2.3))
# the left half of the front of its body, rows from its top (in its cap), from its outer side to the nose: W white,
# P pupil, G the green crescent under its eyes
FACE = ("....",
        ".WW.",
        "WWWW",
        "GWPW",
        "GWPW",
        ".GG.",
        "....",
        "....",
        "....",
        "....",
        "....")


# --- materials ----------------------------------------------------------------------------------------------------

def voxel(ctx):
    """The middle of the block of one unit behind a texel."""
    return ctx.model - ctx.normal * 0.5


def cap(p):
    """Its cap: the tones from the top down to its edge, their limits a step higher on every other pleat, the spots over
    them."""

    def paint(ctx):
        v = voxel(ctx)
        row = int(round(v[1] - CAP_Y - 0.5))  # 0 at its edge
        # along the side it lies on, in pleats of two
        pleat = int(math.floor((v[2] if abs(v[0]) > abs(v[2]) else v[0]) / 2)) % 2
        if ctx.face == "down":
            return p["gill" if pleat else "under"]
        if row >= 7:
            return p["top_edge" if row == 7 and ctx.face != "up" else "top"]
        if any(np.linalg.norm(v - np.array(middle)) < radius for middle, radius in SPOTS):
            return p["spot"]
        if ctx.face == "up":
            return p["light" if row < 4 or pleat else "top_edge"]
        return p[("deep", "edge", "cap", "light", "cap", "light", "light", "light")[row + pleat]]

    return paint


def skin(p):
    """Its body: its eyes over a white belly on its front, pale blue on its sides, bluer low down, a few green spots on
    its flanks."""

    def around(ctx):
        x, y, z = voxel(ctx)
        if ctx.face in ("east", "west") and (6 < y < 8 and abs(z) < 1 or 4 < y < 6 and 1 < z < 3):
            return p["spot"]
        if ctx.face == "down" or y < 3:
            return p["low"]
        if ctx.face in ("north", "south") and abs(x) < 3 and y < 7:
            return p["belly"]
        return p["shade"] if y < 5 or y > 11 else p["body"]

    return flowers.drawn(mirrored(FACE), {"W": p["eye"], "P": p["pupil"], "G": p["ring"]}, around)


def leg(p):
    """A leg: white, two green claws on its front."""

    def paint(ctx):
        if ctx.face == "down":
            return p["sole"]
        if ctx.local[1] < 1:
            return p["claw"] if ctx.face == "north" and ctx.i != 1 else p["low"]
        return p["leg_light"] if ctx.face in ("up", "north") else p["shade"]

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

def build():
    """Its bones: body, all that is over its legs, which bends; trunk, what is under its cap, which stretches; cap."""
    p = PALETTE
    model, root = fp.frame("aminita")
    whole = model.bone("mushroom", (0, 0, 0), root)
    for name, x in (("leg_left", -2), ("leg_right", 2)):
        model.cube(model.bone(name, (x, 4, 0), whole), (x - 1.5, 0, -3), (x + 1.5, 4, 2), leg(p), name="leg")
    body = model.bone("body", (0, 3, 0), whole)
    trunk = model.bone("trunk", (0, 2, 0), body)
    model.cube(trunk, (-4, 2, -4), (4, 13, 4), skin(p), name="trunk")
    hat = model.bone("cap", (0, CAP_Y, 0), body)
    # its edge is two boxes crossed, rounder than one
    for x, z, low, high in ((6, 8, 0, 4), (8, 6, 0, 3), (5, 5, 4, 7), (2.5, 2.5, 7, 9)):
        model.cube(hat, (-x, CAP_Y + low, -z), (x, CAP_Y + high, z), cap(p), name="cap")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (the whole rolls forward), -x raises it; positions: -z
# forward

# the times the spells leave in their animations, and their lengths, in seconds
RELEASES = {"attack": (0.65, 1.4), "cast": (0.5, 1.7)}


def stretch(amount, drop=0.0, wide=None, tilt=(0, 0, 0)):
    """Its body `amount` times as tall, its cap on top of it, `drop` units lower (over its eyes)."""
    side = round(1 / math.sqrt(amount), 3) if wide is None else wide
    return {"trunk": {"scale": [side, amount, side]},
            "cap": {"position": [0, round((amount - 1) * (CAP_Y - 2) - drop, 2), 0], "rotation": list(tilt)}}


def stance(left, right=None, up=(0, 0)):
    """Its legs, by their rotations around x, each `up` units higher."""
    return {"leg_left": {"rotation": [left, 0, 0], "position": [0, up[0], 0]},
            "leg_right": {"rotation": [left if right is None else right, 0, 0], "position": [0, up[1], 0]}}


def idle(model, length=3.2):
    """Sways under its cap: AnimStatique, all it does in Dofus."""
    frames = [(0, {}), (0.8, merged(stretch(0.97, 0.2, tilt=(0, 0, 2)), {"body": {"rotation": [0, 0, 1.5]}})),
              (1.6, {}), (2.4, merged(stretch(1.02, 0, tilt=(0, 0, -2)), {"body": {"rotation": [0, 0, -1.5]}})),
              (length, {})]
    return looped(model, length, [(t, pose, S) for t, pose in frames])


def gait(model, length, swing, jump, lean, sound):
    """AnimMarche and AnimCourse: it leaps from one foot to the other, its legs wide apart in the air and its body
    stretched, its cap falling over its eyes at each landing."""
    frames = []
    for k in range(9):
        phase = k / 8
        turn = 2 * math.pi * phase
        air = abs(math.sin(turn))  # 1 in the middle of each leap
        pose = merged(stretch(round(0.9 + 0.16 * air, 3), round(1.2 * (1 - air), 2),
                              tilt=(wave(phase, -4, 0.07, 2), 0, 0)),
                      {"mushroom": {"position": [0, round(jump * air, 2), 0]},
                       "body": {"rotation": [lean, 0, round(5 * math.cos(turn), 2)]}})
        for bone, shift in (("leg_left", 0), ("leg_right", math.pi)):
            # landing on the one in front, the other one folded under it
            pose[bone] = {"rotation": [round(-swing * math.sin(turn + shift), 2), 0, 0],
                          "position": [0, round(1.0 * max(0.0, -math.cos(turn + shift)), 2), 0]}
        frames.append((round(length * phase, 4), pose, S if k else None))
    return grounded(model, looped(model, length, frames, sound))


def attack(model, release, length):
    """AnimAttaque0 (Coup de Piléus), frame by frame: crouches under its cap, leans far back, a leg up, then throws
    itself forward, bent in two, and strikes with the top of its cap (at `release`), stays stuck there a moment, and
    stands up again."""
    crouch = merged(stretch(0.86, 1.2, tilt=(4, 0, 0)), {"body": {"rotation": [5, 0, 0]}})
    back = merged(stretch(1.14, -0.4, tilt=(-14, 0, 0)), stance(-8, -52, (0, 1)),
                  {"mushroom": {"position": [0, 0, 2.5]}, "body": {"rotation": [-24, 0, 0], "position": [0, 0, 1]}})
    further = merged(back, stretch(1.18, -0.6, tilt=(-18, 0, 0)),
                     {"mushroom": {"position": [0, 0, 3.5]}, "body": {"rotation": [-29, 0, 0], "position": [0, 0, 1]}})
    # its feet stay on the ground, behind: its body bends, its cap more than it, its edge just over the ground
    strike = merged(stretch(1.25, 0, tilt=(34, 0, 0)), stance(30, 44, (0, 0.3)),
                    {"mushroom": {"position": [0, 0, -5]}, "body": {"rotation": [50, 0, 0], "position": [0, 1.4, -1]}})
    stuck = merged(stretch(1.06, 0.4, tilt=(36, 0, 0)), stance(10, 18),
                   {"mushroom": {"position": [0, 0, -3]}, "body": {"rotation": [44, 0, 0], "position": [0, 1, -1]}})
    sinking = merged(stretch(1.08, 0.2, tilt=(34, 0, 0)), stance(4, 8),
                     {"mushroom": {"position": [0, 0, -1.8]},
                      "body": {"rotation": [38, 0, 0], "position": [0, 0.4, -1]}})
    frames = [(0, {}, None), (0.2, crouch, S), (0.3, merged(stretch(0.97, 0.3), {"body": {"rotation": [1, 0, 0]}}), S),
              (0.4, back, O), (release - 0.08, further, S), (release, strike, I), (release + 0.04, strike, None),
              (release + 0.16, stuck, O), (release + 0.45, sinking, S),
              (release + 0.57, merged(stretch(1.06, -0.6, tilt=(-6, 0, 0)), {"body": {"rotation": [-5, 0, 0]}}), S),
              (release + 0.66, stretch(0.96, 0.5, tilt=(3, 0, 0)), S), (length, {}, S)]
    return grounded(model, pr.cast(model, length, frames))


def spores(model, release, length):
    """AnimAttaque1 (Spore Tensia), frame by frame: sits down under its cap, then shoots up straight on its legs, its
    body twice as long, the cap high (the spores come out at `release`), holds it, shaking, until 1.3, drops back."""
    crouch = merged(stretch(0.66, 1.6, 1.14, tilt=(3, 0, 0)), {"body": {"position": [0, -0.8, 0]}})
    frames = [(0, {}, None), (0.12, stretch(1.04, -0.2), S), (release - 0.14, crouch, S),
              (release - 0.08, crouch, None)]
    long_leg = {"scale": [0.92, 1.5, 0.92], "position": [0, 2, 0]}
    up = {"body": {"position": [0, 2, 0]}, "leg_left": long_leg, "leg_right": long_leg}
    frames.append((release, merged(stretch(1.85, 0, 0.84, tilt=(-3, 0, 0)), up), O))
    steps = 8
    for k in range(1, steps + 1):
        side = 1 if k % 2 else -1
        frames.append((round(release + (1.3 - release) * k / steps, 4),
                       merged(stretch(1.72 + 0.04 * side, 0, 0.86, tilt=(0, 0, 3 * side)), up), S))
    frames += [(1.4, merged(stretch(0.72, 1.4, 1.1), {"body": {"position": [0, -0.6, 0]}}), I),
               (1.5, merged(stretch(0.8, 1.2, 1.06), {"body": {"position": [0, -0.4, 0]}}), S),
               (1.6, stretch(1.04, -0.2), S), (length, {}, S)]
    return pr.cast(model, length, frames)


def animations(model):
    return {"idle": idle(model), "walk": gait(model, 0.8, 58, 2.8, 1, "walk"),
            "run": gait(model, 0.56, 70, 3.6, 5, "run"),
            "attack": attack(model, *RELEASES["attack"]), "cast": spores(model, *RELEASES["cast"])}


ROWS = [("attack", "AnimAttaque0", [(0.2, 5), (0.48, 12), (0.65, 16), (0.85, 21), (1.08, 27), (1.24, 31)]),
        ("cast", "AnimAttaque1", [(0.12, 2), (0.4, 6), (0.5, 8), (0.9, 20), (1.4, 35), (1.6, 40)]),
        ("walk", "AnimMarche", [(0.0, 0), (0.12, 3), (0.24, 6), (0.4, 10), (0.52, 13), (0.68, 17)]),
        ("run", "AnimCourse", [(0.0, 0), (0.08, 2), (0.16, 4), (0.28, 7), (0.36, 9), (0.48, 12)])]


def main():
    args = plants.arguments(["aminita"])
    model = build()
    plants.write("aminita", model, animations(model), ROWS, args, texture_width=128)


if __name__ == "__main__":
    main()
