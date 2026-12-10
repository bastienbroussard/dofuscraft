"""The animations of the squirrol (Écurouille of Dofus 3, monster 4823, bone 4943), made after the Dofus 3 sprites: its
model is the one of squirrol_simple.py, which plays them. See RELEASES for when the spells leave.

Its first model, much more detailed, was built here until the commit 720d1ff, where it can still be looked at.

Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
from gobball_family import I, O, S

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/foret_astrub")

keys, once, only = fp.keys, fp.once, fp.only


# --- materials ----------------------------------------------------------------------------------------------------

def solid(color):
    return lambda ctx: color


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
