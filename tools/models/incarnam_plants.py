"""
The three plants of the fields of Incarnam, made after their Dofus 3 sprites (dofus-tools/monstres/incarnam) in the
simple style of the gobball: few big boxes, a face painted flat, petals cut out of planes, one texel per unit. They are
the pale cousins of the plants of Astrub (field_plants_simple.py, flowers_simple.py). The three of them stand on the
same two tiny grey-green feet, under a thin stem.
- frightened_dandelion (Pissenlit Miroitant, monster 979): a pale grey ball of fluff, a glow in the middle of its sides;
  two big staring eyes ringed with grey and purple, a small mouth turned down.
- fragile_rose (Rose Vaporeuse, monster 980): a mint white bud wider than high, the points of its petals around a small
  rosette, four white petals falling from its lower corners, a thorny stem; two big sulky eyes in its middle under heavy
  turquoise lids.
- small_sunflower (Tournesol Nébuleux, monster 981): a daisy, a crown of white petals on two planes around a green-black
  ball which sticks out of it, its staring eyes on their purple bags, its big grimacing mouth full of teeth.

Writes, for each (all of them, or the ones named):
- src/client/resources/assets/dofuscraft/geckolib/models/<name>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>.animation.json: idle, walk, run, attack and, but for
  the dandelion, cast (see RELEASES for when their spells leave)
- <models folder>/<name>.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- in <preview folder>/<name>: the views, front.png, and comparaison.png, the model under the frames of the sprites

Run with: python tools/models/incarnam_plants.py [names] [--models E:/Desktop/dofuscraft_models]
[--preview build/incarnam] [--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import field_plants as fp
import flowers_simple as flowers
import gobball_family as fam
import incarnam_halo
import model_kit as kit
import prespic as pr
from gobball_family import CLEAR, I, O, S, cell, noise, rgb
from incarnam_gobballs import front
from sick_tofu import lowest

SPRITES = Path("E:/Desktop/dofus-tools/monstres/incarnam")
FRAMES = 25  # a second, in the sprites

soft = flowers.soft

# their feet and their stem
GREEN = {"stem_light": rgb("#95b6b7"), "stem": rgb("#7c9a9b"), "hip": rgb("#5f7c7d"), "leg": rgb("#4c6464"),
         "leg_dark": rgb("#37494a"), "claw": rgb("#7c9a9b")}
DANDELION = {**GREEN, **{
    "light": rgb("#fbfcfa"), "puff": rgb("#e4edf0"), "shade": rgb("#cbdde4"), "low": rgb("#b5cbd5"),
    "ring": rgb("#6c6975"), "bag": rgb("#957a9b"), "white": rgb("#fffdf8"), "gold": rgb("#f1d9a2"),
    "pupil": rgb("#17120f"), "mouth": rgb("#5d6468"),
}}
ROSE = {**GREEN, **{
    "white": rgb("#fafefe"), "light": rgb("#d9fcf8"), "mint": rgb("#b9f6ee"), "mint_dark": rgb("#9feee2"),
    "deep": rgb("#82e9da"), "teal": rgb("#5fd2c3"), "lid": rgb("#3fb9ab"), "lid_dark": rgb("#238a80"),
    "ring": rgb("#6c7f7c"), "eye": rgb("#fffaf0"), "gold": rgb("#f1dcae"), "pupil": rgb("#17120f"),
}}
SUNFLOWER = {**GREEN, **{
    "petal": rgb("#fdfefe"), "petal_shade": rgb("#e2f7f8"), "petal_base": rgb("#a5e6e4"),
    "back": rgb("#d2f1f3"), "back_shade": rgb("#bde6ea"), "back_base": rgb("#86d0cf"),
    "disc": rgb("#1b3024"), "disc_light": rgb("#294235"), "disc_dark": rgb("#13231a"),
    "eye": rgb("#fff8ec"), "gold": rgb("#ecd9b0"), "pupil": rgb("#0c0d0a"), "bag": rgb("#5c2552"),
    "lip": rgb("#648777"), "lip_dark": rgb("#48655a"), "mouth": rgb("#0b0d08"), "tooth": rgb("#f7efe2"),
    "sepal": rgb("#455b5b"), "sepal_dark": rgb("#384c4c"),
}}


# --- what they share ----------------------------------------------------------------------------------------------

def stand(p, name):
    """The frame of a plant: its bones plant (the whole of it), leg_left and leg_right, body, and stem, which goes up
    into its head."""
    model, root = fp.frame(name)
    plant = model.bone("plant", (0, 0, 0), root)

    def foot(ctx):
        if ctx.face == "down" or ctx.face == "north" and ctx.local[1] < 1:
            return p["leg_dark"] if ctx.face == "down" else p["claw"]
        return p["hip"] if ctx.face == "up" else p["leg"]

    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 1.5
        bone = model.bone(bone_name, (x, 2.5, 0), plant)
        model.cube(bone, (x - 1, 0, -2), (x + 1, 2, 1), foot, name="foot")
    body = model.bone("body", (0, 2.5, 0), plant)
    stem = model.bone("stem", (0, 1, 0), body)
    model.cube(stem, (-1, 1, -1), (1, 1 + STEM, 1), soft(p["stem_light"], p["stem"], p["hip"], seed=5, below=3),
               name="stem")
    return model, body


STEM = 7  # its length


def stretched(up):
    """The scale of the stem under a head `up` units higher."""
    return [1, round(max(0.3, 1 + up / STEM), 3), 1]


def mirrored(rows):
    """A face from its left half, rows from the top, from its outer side to the nose."""
    return [row + row[::-1] for row in rows]


def poses(*frames):
    """(time, pose, easing) from (frame of the sprite, pose[, easing])."""
    return [(round(f[0] / FRAMES, 4), f[1], f[2] if len(f) > 2 else S if k else None) for k, f in enumerate(frames)]


def merged(*several):
    """One pose of several, the later ones over the first, channel by channel."""
    result = {}
    for pose in several:
        for bone, channels in pose.items():
            result[bone] = {**result.get(bone, {}), **channels}
    return result


def looped(model, length, frames, sound=None):
    """A loop from key poses (see prespic.cast), without the bones that stay at rest; a step `sound` at its start and in
    its middle."""
    anim = pr.cast(model, length, frames)
    bones = {bone: {c: keys for c, keys in channels.items() if len(keys) > 1}
             for bone, channels in anim["bones"].items()}
    result = {"length": length, "loop": "loop",
              "bones": {bone: channels for bone, channels in bones.items() if channels}}
    if sound:
        result["sounds"] = [(0.0, sound), (round(length / 2, 4), sound)]
    return result


def stride(model, length, swing, lift, body, bounce, sway, sound, head=None, extra=None):
    """A walk or a run from the sprites: the legs swinging by `swing` degrees, the foot that comes forward `lift` units
    up; the body leaning by `body` degrees, rising by `bounce` between the steps and swaying; `head` and `extra` (phase
    -> pose) on top of it."""
    frames = []
    for k in range(9):
        phase = k / 8
        turn = 2 * math.pi * phase
        pose = {"plant": {"position": [0, round(bounce * abs(math.sin(turn)), 2), 0]},
                "body": {"rotation": [body, 0, round(sway * math.cos(turn), 2)]}}
        for bone, shift in (("leg_left", 0), ("leg_right", math.pi)):
            # in front at the start, going back on the ground, then forward in the air
            angle, up = -swing * math.cos(turn + shift), max(0.0, -math.sin(turn + shift))
            pose[bone] = {"rotation": [round(angle, 2), 0, 0], "position": [0, round(lift * up, 2), 0]}
        if head:
            pose["head"] = head(phase)
        frames.append((round(length * phase, 4), merged(pose, extra(phase) if extra else {}), S if k else None))
    return grounded(model, looped(model, length, frames, sound))


def grounded(model, animation):
    """Lifts each leg at each of its keys by as much as its foot goes under the ground."""
    data = kit.animation_json({"a": animation})["animations"]["a"]
    for name in ("leg_left", "leg_right"):
        keys = animation["bones"][name].get("position", [])
        if len(keys) < 2:
            keys = [(t, [0, 0, 0], easing) for t, _, easing in animation["bones"][name]["rotation"]]
        lifted = []
        for t, (x, y, z), easing in keys:
            transform = kit.bone_matrices(model, kit.pose_from_animation(data, t))[name]
            low = min((transform[0] @ corner + transform[1])[1] for cube in model.cubes() if cube.bone.name == name
                      for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to)), dtype=float).T.reshape(-1, 3))
            lifted.append((t, [x, round(y + max(0.0, -low), 2), z], easing))
        animation["bones"][name]["position"] = lifted
    return animation


def wave(phase, amount, shift=0.0, times=1):
    return round(amount * math.sin(2 * math.pi * (phase * times + shift)), 2)


def scaled(x, y, z=None):
    return [x, y, x if z is None else z]


# --- the frightened dandelion -------------------------------------------------------------------------------------

# the front of its ball, from above: K the ring of its eyes, V the purple under them, W white, G gold, P pupil, M its
# mouth
SCARED = (".........",
          ".KK...KK.",
          "KWWK.KWWK",
          "KWWK.KWWK",
          "KWPK.KPWK",
          "KGPK.KPGK",
          ".VV...VV.",
          "....M....",
          "...M.M...")


def fluff(p):
    """Its fluff: white above, bluer low down, in patches of two texels, a glow in the middle of its big sides."""
    tones = ("light", "puff", "shade", "low")

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.w == ctx.h == 9 and max(abs(ctx.i - 4), abs(ctx.j - 4)) < 3 and abs(ctx.i - 4) + abs(ctx.j - 4) < 4:
            return p["light"]
        if ctx.face in ("up", "down"):
            tone = 1 if ctx.face == "up" else 3
        else:
            tone = (y < 13) + (y < 8) + 1
        return p[tones[min(3, tone - (noise(x // 2, y // 2, z // 2, 11) < 0.35))]]

    return paint


def frightened_dandelion():
    p = DANDELION
    model, body = stand(p, "frightened_dandelion")
    head = model.bone("head", (0, 5.5, 0), body)
    puff = fluff(p)
    colors = {"K": p["ring"], "V": p["bag"], "W": p["white"], "G": p["gold"], "P": p["pupil"], "M": p["mouth"]}
    # a ball: three boxes crossed, each longer along one axis
    for x, y, z, paint in ((4.5, 4.5, 5.5, flowers.drawn(SCARED, colors, puff)), (5.5, 4.5, 4.5, puff),
                           (4.5, 5.5, 4.5, puff)):
        model.cube(head, (-x, 11 - y, -z), (x, 11 + y, z), paint, name="fluff")
    return model


def dandelion_head(up=0.0, wide=1.0, tall=1.0, lean=0.0, turn=0.0, roll=0.0, forward=0.0):
    """Its head `up` units higher, its stem stretched as much, swollen by `wide` and `tall`."""
    return {"head": {"position": [0, up, -forward], "scale": scaled(wide, tall), "rotation": [lean, turn, roll]},
            "stem": {"scale": stretched(up), "rotation": [0, 0, 0]}}


def dandelion_idle(model, length=4.8):
    """Breathes as in AnimStatique; every so often something frightens it: it springs up on its stem, looks on both
    sides, and sinks back, trembling."""
    h = dandelion_head
    frames = [(0, {}), (0.7, h(-0.4, 1.02, 0.98, 1, 0, 1)), (1.5, h(0.1, 1, 1, 0, 0, -1)),
              (2.1, h(-0.5, 1.03, 0.96, 2, 0, 0)),
              (2.25, h(3.2, 0.95, 1.08, -4), O), (2.45, h(2.4, 1, 1, -2, 28, 2)), (2.85, h(2.5, 1, 1, -2, 28, 2)),
              (3.05, h(2.4, 1, 1, -2, -28, -2)), (3.45, h(2.5, 1, 1, -2, -28, -2)), (3.65, h(-1, 1.06, 0.9, 4)),
              (3.73, h(-0.9, 1.05, 0.92, 4, 0, 2.5)), (3.81, h(-1, 1.05, 0.92, 4, 0, -2.5)),
              (3.89, h(-0.9, 1.04, 0.93, 4, 0, 2.5)),
              (3.97, h(-0.9, 1.04, 0.94, 3, 0, -2)), (4.1, h(-0.7, 1.03, 0.96, 2, 0, 1)), (length, {})]
    return looped(model, length, [(f[0], f[1], f[2] if len(f) > 2 else S) for f in frames])


def dandelion_attack(model, release, length):
    """AnimAttaque1 (Herbe Sauvage), frame by frame: springs up on its stem, drops stretched over its legs, squashes,
    then pushes, trembling, swelling (the grass comes out at `release`), until it pops."""
    h = dandelion_head
    frames = [(0, {}), (3, h(4.2, 0.96, 1.04, -3), O), (4.2, h(-2.6, 0.82, 1.26), I), (5.3, h(-2.6, 1.18, 0.78, 4)),
              (7, h(0.2, 1.02, 0.96, 3), O)]
    for k, frame in enumerate(range(8, 18)):
        push, side = k / 9, 1 if k % 2 else -1
        frames.append((frame, h(-0.3 - 1.2 * push, 1 + 0.08 * push, 0.97 - 0.02 * push, 4 + 5 * push, 0,
                                side * (1 + 2 * push))))
    frames += [(18.8, h(-1.6, 1.15, 0.92, 9)), (21, h(-2.7, 1.22, 0.72, 6), I), (22, h(-2.2, 0.84, 1.26)),
               (23.2, h(3.6, 0.97, 1.05, -3), O), (25, h(1.2, 1, 1)), (length * FRAMES, {})]
    return pr.cast(model, length, poses(*frames))


def dandelion_animations(model):
    walk = stride(model, 0.68, 38, 1.2, -4, 0.4, 3, "walk",
                  lambda t: {"rotation": [-5 + wave(t, 4, 0.1, 2), 0, wave(t, 4, 0.25)],
                             "position": [0, wave(t, 0.4, 0, 2), 0.6]})
    run = stride(model, 0.44, 62, 2.0, -14, 1.0, 4, "run",
                 lambda t: {"rotation": [-18 + wave(t, 4, 0.1, 2), 0, wave(t, 5, 0.25)],
                            "position": [0, 0.6 + wave(t, 0.5, 0, 2), 2]},
                 lambda t: {"stem": {"rotation": [-12, 0, 0], "scale": [1, 1.2, 1]}})
    return {"idle": dandelion_idle(model), "walk": walk, "run": run,
            "attack": dandelion_attack(model, *RELEASES["frightened_dandelion"]["attack"])}


# --- the fragile rose ---------------------------------------------------------------------------------------------

# the left half of the front of its bud, from above, from its outer side to the nose: L, l its heavy frowning eyelid,
# K the grey ring of its eye, W white, G gold, P pupil
GLARE = ("......",
         "......",
         "LLLLL.",
         "KllLLL",
         "KWWllL",
         "KWWPPl",
         "KGWPP.",
         ".KKKK.",
         "......")


def bud(p):
    """The sides of its bud: white above, mint low down, the edge of a big petal across each."""
    def paint(ctx):
        low = int(ctx.local[1] - ctx.cube.frm[1])
        across = abs(ctx.i + 0.5 - ctx.w / 2)
        return p["deep"] if low == 0 or ctx.face == "down" else p["mint"] if low < 1.5 + across * 0.7 else p["light"]

    return paint


def curled(p):
    """A box of its rosette: white petals, seen from above curled around a teal middle."""
    def paint(ctx):
        if ctx.face == "up":
            edge = min(ctx.i, ctx.w - 1 - ctx.i, ctx.j, ctx.h - 1 - ctx.j)
            return p[("white", "teal", "mint_dark", "deep")[min(3, edge)]]
        return p["white"] if ctx.j == 0 else p["mint_dark"] if ctx.j == 1 else p["deep"]

    return paint


def petal(p):
    """A petal lying forward (-z) out of the bud, cut out of a flat plane: white, mint near the bud, its end a point."""
    def paint(ctx):
        out = int(ctx.local[2] - ctx.cube.frm[2])
        if abs(ctx.i + 0.5 - ctx.w / 2) > (0.5, 1.5, 2.5, 2.5)[out]:
            return CLEAR
        return p[("white", "white", "light", "mint")[out]]

    return paint


def thorns(p):
    """The thorns on both sides of its stem, cut out of an upright plane."""
    rows = ("X....X",
            "XX..XX",
            ".X..X.")
    return lambda ctx: p["stem_light"] if rows[ctx.j][ctx.i] == "X" else CLEAR


# the falling petals: their bones and the corners of the bud they come out of
PETALS = (("petal_front_left", -1, -1), ("petal_front_right", 1, -1), ("petal_back_left", -1, 1),
          ("petal_back_right", 1, 1))


def fragile_rose():
    p = ROSE
    model, body = stand(p, "fragile_rose")
    stem = next(bone for bone in model.bones if bone.name == "stem")
    model.cube(stem, (-3, 3, 0), (3, 6, 0), thorns(p), name="thorns")
    head = model.bone("head", (0, 7, 0), body)
    colors = {"L": p["lid"], "l": p["lid_dark"], "K": p["ring"], "W": p["eye"], "G": p["gold"], "P": p["pupil"]}
    # its bud, open on top, the point of a petal up the middle of each side, around its rosette
    model.cube(head, (-6, 7, -4.5), (6, 16, 4.5),
               flowers.saw(flowers.drawn(mirrored(GLARE), colors, bud(p)), 3, 12, p["white"], True), name="bud")
    rosette = model.bone("rosette", (0, 12, 0), head)
    model.cube(rosette, (-5, 11, -4), (5, 14, 4), curled(p), name="rosette")
    model.cube(rosette, (-2.5, 13, -2.5), (2.5, 17, 2.5), curled(p), rotation=(0, 45, 0), origin=(0, 13, 0),
               name="rosette_core")
    # four petals falling from its lower corners
    for name, sx, sz in PETALS:
        origin = (sx * 4.25, 7.5, sz * 3.25)
        bone = model.bone(name, origin, head)
        model.cube(bone, (origin[0] - 3, 7.5, origin[2] - 4), (origin[0] + 3, 7.5, origin[2]), petal(p),
                   rotation=(-36, math.degrees(math.atan2(-sx, -sz)), 0), origin=origin, name="petal")
    return model


def rose_petals(open_by):
    """The petals under it raised by `open_by` degrees (lowered if negative)."""
    angle = round(open_by * 0.7, 2)
    return {name: {"rotation": [sz * angle, 0, sx * angle]} for name, sx, sz in PETALS}


def rose_idle(model, length=5.2):
    """Breathes as in AnimStatique, then glares on one side and on the other as in AnimAttaque9."""
    h = dandelion_head
    frames = [(0, {}), (0.8, merged(h(-0.35, 1.02, 0.98, 1), rose_petals(-5))), (1.6, {}),
              (1.95, merged(h(-0.6, 1.03, 0.95, 4, -38), rose_petals(-8))),
              (2.5, merged(h(-0.6, 1.02, 0.96, 4, -38), rose_petals(-6))),
              (3.1, merged(h(-0.5, 1.02, 0.97, 4, -36), rose_petals(-6))),
              (3.35, merged(h(0.6, 0.99, 1.03, -2, 30), rose_petals(6))),
              (4.2, merged(h(0.3, 1, 1.01, 0, 32), rose_petals(0))), (4.6, h(-0.4, 1.02, 0.97, 2)), (length, {})]
    return looped(model, length, [(t, pose, S) for t, pose in frames])


def rose_attack(model, release, length):
    """AnimAttaque0 (Effleurement): drops, straightens up, then dives head first at its target, its
    petals forward and spread (at `release`), the legs left behind, and is pulled back on its feet."""
    h = dandelion_head
    dive = merged({"body": {"rotation": [66, 0, 0]}, "plant": {"position": [0, 3, -2]},
                   "head": {"position": [0, 1.5, 0]},
                   "stem": {"scale": [1, 1.4, 1]}, "leg_left": {"rotation": [25, 0, 0]},
                   "leg_right": {"rotation": [45, 0, 0]}},
                  rose_petals(30))
    stretched = merged(dive, {"body": {"rotation": [82, 0, 0]}, "plant": {"position": [0, 4.7, -5]},
                              "head": {"position": [0, 4, 0], "scale": [1.04, 1.1, 1.04]},
                              "stem": {"scale": [1, 2.1, 1]},
                              "leg_left": {"rotation": [50, 0, 0]}, "leg_right": {"rotation": [75, 0, 0]}},
                       rose_petals(50))
    frames = [(0, {}, None), (0.1, merged(h(-1.6, 1.08, 0.88, 8), rose_petals(-12)), S),
              (0.22, merged(h(0.6, 0.97, 1.05, -12), rose_petals(10)), S),
              (0.32, dive, I), (release, stretched, O), (release + 0.08, stretched, None),
              (0.56, merged(h(0.4), {"body": {"rotation": [26, 0, 0]}, "plant": {"position": [0, 0.8, -1]}},
                            rose_petals(20)), S),
              (0.62, merged(h(-0.6, 1.04, 0.95, -4), rose_petals(0)), S),
              (0.7, merged(h(-1, 1.05, 0.92, 4), rose_petals(-10)), S), (length, {}, S)]
    return pr.cast(model, length, frames)


def rose_cast(model, release, length):
    """AnimAttaque1 (Empoisonnement): drops, sits up, then pushes, trembling, its petals spreading (the poison leaves at
    `release`), squashes, and springs up on its stem."""
    h = dandelion_head
    frames = [(0, {}), (2, merged(h(-1.8, 1.08, 0.86, 8, 0, 4), rose_petals(-14))),
              (4.5, merged(h(0.2, 1, 1.02, -4), rose_petals(6))), (8, merged(h(0.4, 1, 1.03, -5), rose_petals(8)))]
    for k, frame in enumerate(range(9, 19)):
        push, side = k / 9, 1 if k % 2 else -1
        frames.append((frame, merged(h(-0.2 - 0.9 * push, 1.02 + 0.06 * push, 1 - 0.05 * push, 2 + 6 * push, 0,
                                       side * (1 + 2 * push)), rose_petals(8 + 22 * push))))
    frames += [(20.5, merged(h(-2, 1.16, 0.8, 8), rose_petals(34)), I),
               (21.3, merged(h(-1.9, 1.06, 0.88, 4), rose_petals(-10))),
               (23.2, merged(h(2.8, 0.95, 1.07, -5), rose_petals(-20)), O), (25.2, h(0.8)), (length * FRAMES, {})]
    return pr.cast(model, length, poses(*frames))


def rose_animations(model):
    walk = stride(model, 0.68, 38, 1.2, -2, 0.4, 3, "walk",
                  lambda t: {"rotation": [-2 + wave(t, 4, 0.1, 2), 0, wave(t, 4, 0.25)],
                             "position": [0, wave(t, 0.4, 0, 2), 0]},
                  lambda t: rose_petals(wave(t, 7, 0.4, 2)))
    run = stride(model, 0.44, 62, 2.0, -12, 1.0, 4, "run",
                 lambda t: {"rotation": [-14 + wave(t, 4, 0.1, 2), 0, wave(t, 5, 0.25)],
                            "position": [0, 0.5 + wave(t, 0.5, 0, 2), 1.5]},
                 lambda t: merged(rose_petals(wave(t, 10, 0.4, 2) - 4),
                                  {"stem": {"rotation": [-10, 0, 0], "scale": [1, 1.2, 1]}}))
    times = RELEASES["fragile_rose"]
    return {"idle": rose_idle(model), "walk": walk, "run": run, "attack": rose_attack(model, *times["attack"]),
            "cast": rose_cast(model, *times["cast"])}


# --- the small sunflower ------------------------------------------------------------------------------------------

# the left half of the front of its ball, from above, from its outer side to the nose: W the white of its eye, G gold,
# P pupil, V its purple bag
STARE = (".WW.",
         "WWW.",
         "WWP.",
         "GWP.",
         "VVV.",
         "....",
         "....",
         "....")
# its mouth: L its lip, l the lower one, D the dark inside, T its teeth, nothing on its corners
GRIMACE = (".LLLL.",
           "LDDDDL",
           "LTTTTL",
           ".llll.")
# the star of its sepals on the back of its ball
SEPALS = ("........",
          "...ss...",
          ".s.ss.s.",
          "..ssss..",
          ".ssssss.",
          "..ssss..",
          ".s.ss.s.",
          "...ss...")
DISC_Y = 12  # the height of the middle of its flower


def ball(p):
    """The green-black ball of its face, its sepals behind."""
    dark = soft(p["disc_light"], p["disc"], p["disc_dark"], seed=3, share=0.6, below=DISC_Y - 2)
    front = flowers.drawn(mirrored(STARE), {"W": p["eye"], "G": p["gold"], "P": p["pupil"], "V": p["bag"]}, dark)
    return lambda ctx: p["sepal"] if ctx.face == "south" and SEPALS[ctx.j][ctx.i] == "s" else front(ctx)


def grimace(p):
    colors = {"L": p["lip"], "l": p["lip_dark"], "D": p["mouth"], "T": p["tooth"]}
    around = lambda ctx: CLEAR if ctx.face == "north" or ctx.face in ("up", "down") and ctx.i in (0, 5) or \
        ctx.face in ("east", "west") and ctx.j in (0, 3) else p["lip_dark" if ctx.face == "down" else "lip"]
    return flowers.drawn(GRIMACE, colors, around)


def small_sunflower():
    p = SUNFLOWER
    model, body = stand(p, "small_sunflower")
    head = model.bone("head", (0, 6, 0), body)
    disc = model.bone("disc", (0, DISC_Y, 0), head)
    model.cube(disc, (-4, DISC_Y - 4, -4), (4, DISC_Y + 4, 2), ball(p), name="ball")
    mouth = model.bone("mouth", (0, DISC_Y - 3, -4), disc)
    model.cube(mouth, (-3, DISC_Y - 5, -5), (3, DISC_Y - 1, -4), grimace(p), name="mouth")

    # its crown: the petals in front, then the ones between them behind, bluer, the top ones longer
    crown = model.bone("petals", (0, DISC_Y, 0), head)
    for z, name, ring, tones in ((-0.5, "petals", ((17, 10), (72, 9), (125, 8.5), (180, 8)),
                                  ("petal", "petal_shade", "petal_base")),
                                 (0.25, "petals_back", ((0, 9), (45, 9.5), (99, 9), (152, 8.5)),
                                  ("back", "back_shade", "back_base"))):
        model.cube(crown, (-9, DISC_Y - 9, z), (9, DISC_Y + 10, z),
                   flowers.petals((0, DISC_Y), [([(angle, length, 2.2) for angle, length in ring],
                                                 tuple(p[tone] for tone in tones), 0)]), name=name)
    # its stalk, up to its sepals behind it
    model.cube(head, (-1, 5, 2), (1, DISC_Y, 3), soft(p["sepal"], p["sepal"], p["sepal_dark"]), name="stalk")
    return model


def flower(up=0.0, wide=1.0, tall=1.0, lean=0.0, turn=0.0, roll=0.0):
    """Its head `up` units higher, its stem stretched as much, its petals spread by `wide` and `tall`."""
    return {"head": {"position": [0, up, 0], "rotation": [lean, turn, roll]},
            "petals": {"scale": [wide, tall, 1]}, "stem": {"scale": stretched(up)}}


def mouth(wide=1.0, tall=1.0):
    """Its mouth: a round "o" when narrow."""
    return {"mouth": {"scale": [wide, tall, 1]}}


def sunflower_idle(model, length=4.8):
    """Sways as in AnimStatique, then leans its head on one side and back up, as in AnimAttaque5."""
    f = flower
    tilted = merged(f(-0.4, 1.02, 0.98, 4, -10, 18), mouth(0.7, 0.9))
    frames = [(0, {}), (0.8, f(-0.4, 1.02, 0.98, 2, 0, -2)), (1.7, f(0.1, 1, 1, -1, 0, 2)),
              (2.2, merged(f(-0.2, 1, 1, 1), mouth(0.8))), (2.5, tilted), (3.16, tilted),
              (3.6, merged(f(-0.4, 1.02, 0.98, 4, -10, 16), mouth(0.8))),
              (3.95, f(0.5, 0.99, 1.02, -2, 0, -4)), (4.3, f(-0.2, 1, 1, 0, 0, 1)), (length, {})]
    return looped(model, length, [(t, pose, S) for t, pose in frames])


def sunflower_attack(model, release, length):
    """AnimAttaque0 (Racine Barbelée): sinks on its legs, its petals spreading, its face clenched, then springs up
    straight as its root strikes (at `release`), its mouth an "o", its petals drawn together, and comes back down."""
    f = flower
    squat = merged(f(-2.2, 1.06, 0.95, 5), {"plant": {"scale": [1.04, 0.96, 1.04]}})
    spring = merged(f(3.2, 0.84, 1.1, -7), mouth(0.5, 1.2), {"plant": {"scale": [0.96, 1.05, 0.96]}})
    frames = [(0, {}, None), (0.14, f(-1.3, 1.03, 0.98, 3), S), (0.27, squat, S),
              (0.33, merged(squat, mouth(0.6)), None),
              (release, spring, O), (release + 0.06, merged(f(3.6, 0.88, 1.08, -6), mouth(0.5, 1.2)), S),
              (release + 0.17, merged(f(2.2, 0.95, 1.04, -3), mouth(0.5, 1.1)), S),
              (release + 0.27, merged(f(0.5, 1, 1), mouth(0.8)), S), (length, {}, S)]
    return pr.cast(model, length, frames)


def sunflower_cast(model, release, length):
    """AnimAttaque1 (Poison Sauvage): sinks, its mouth a small "o", bows its swollen face as the
    poison leaves (at `release`), stays bent, then springs back up, its mouth wide open."""
    f = flower
    bowed = merged(f(-1.8, 1.07, 1, 10), mouth(0.4, 0.7),
                   {"disc": {"rotation": [14, 0, 0], "position": [0, -0.8, -0.6], "scale": [1.08, 1.08, 1.08]}})
    frames = [(0, {}, None), (0.15, f(-1.5, 1.03, 0.98, 3), S),
              (0.28, merged(f(-1.8, 1.04, 0.97, 4), mouth(0.45, 0.8)), S),
              (release - 0.06, merged(f(-1.2, 1.02, 1, -3), mouth(0.4, 0.7)), S),
              (release, bowed, I), (release + 0.14, merged(bowed, {"head": {"rotation": [16, 0, 0]},
                                                                   "disc": {"rotation": [18, 0, 0]}}), S),
              (release + 0.22, merged(f(3.4, 0.86, 1.1, -10), mouth(0.55, 1.6)), O),
              (release + 0.3, merged(f(2.8, 0.92, 1.06, -6), mouth(0.55, 1.5)), S), (length, {}, S)]
    return pr.cast(model, length, frames)


def sunflower_animations(model):
    def walking(t):
        # its mouth closes into an "o" and opens again, as in AnimMarche
        return merged(mouth(round(0.8 + 0.2 * math.cos(2 * math.pi * t), 3)),
                      {"petals": {"rotation": [0, 0, wave(t, 4)]}})

    walk = stride(model, 0.88, 36, 1.2, -3, 0.5, 4, "walk",
                  lambda t: {"rotation": [wave(t, 4, 0.1, 2), 0, wave(t, 7, 0.25)],
                             "position": [0, wave(t, 0.4, 0, 2), 0]}, walking)
    run = stride(model, 0.44, 62, 2.0, -10, 1.0, 4, "run",
                 lambda t: {"rotation": [-14 + wave(t, 4, 0.1, 2), 0, wave(t, 5, 0.25)],
                            "position": [0, 0.5 + wave(t, 0.5, 0, 2), 1]},
                 lambda t: merged(mouth(0.5, 1.1), {"petals": {"rotation": [-12, 0, wave(t, 5)],
                                                               "scale": [0.94, 1.08, 1]},
                                                    "stem": {"scale": [1, 1.2, 1]}}))
    times = RELEASES["small_sunflower"]
    return {"idle": sunflower_idle(model), "walk": walk, "run": run,
            "attack": sunflower_attack(model, *times["attack"]),
            "cast": sunflower_cast(model, *times["cast"])}


# --- the three of them --------------------------------------------------------------------------------------------

# the times the spells leave in their animations, and their lengths, in seconds
RELEASES = {
    "frightened_dandelion": {"attack": (0.55, 1.1)},
    "fragile_rose": {"attack": (0.4, 0.8), "cast": (0.55, 1.1)},
    "small_sunflower": {"attack": (0.4, 0.75), "cast": (0.45, 0.9)},
}

PLANTS = {
    # name: (build, animations, its rows in the comparison: animation, sprite animation, (time, frame) of six moments)
    "frightened_dandelion": (frightened_dandelion, dandelion_animations, [
        ("attack", "AnimAttaque1", [(0.12, 3), (0.17, 4), (0.21, 5), (0.55, 14), (0.76, 19), (0.93, 23)]),
        ("walk", "AnimMarche", [(0.0, 0), (0.12, 3), (0.24, 6), (0.36, 9), (0.48, 12), (0.6, 15)]),
        ("run", "AnimCourse", [(0.0, 0), (0.08, 2), (0.16, 4), (0.24, 6), (0.32, 8), (0.4, 10)])]),
    "fragile_rose": (fragile_rose, rose_animations, [
        ("attack", "AnimAttaque0", [(0.1, 2), (0.22, 4), (0.32, 6), (0.4, 9), (0.56, 13), (0.7, 17)]),
        ("cast", "AnimAttaque1", [(0.08, 2), (0.3, 7), (0.55, 13), (0.72, 18), (0.84, 21), (0.93, 23)]),
        ("walk", "AnimMarche", [(0.0, 0), (0.12, 3), (0.24, 6), (0.36, 9), (0.48, 12), (0.6, 15)]),
        ("run", "AnimCourse", [(0.0, 0), (0.08, 2), (0.16, 4), (0.24, 6), (0.32, 8), (0.4, 10)])]),
    "small_sunflower": (small_sunflower, sunflower_animations, [
        ("attack", "AnimAttaque0", [(0.14, 2), (0.3, 5), (0.4, 7), (0.5, 9), (0.6, 12), (0.75, 15)]),
        ("cast", "AnimAttaque1", [(0.15, 3), (0.35, 8), (0.45, 10), (0.58, 13), (0.67, 15), (0.8, 18)]),
        ("walk", "AnimMarche", [(0.0, 0), (0.16, 4), (0.32, 8), (0.48, 12), (0.64, 16), (0.8, 20)]),
        ("run", "AnimCourse", [(0.0, 0), (0.08, 2), (0.16, 4), (0.24, 6), (0.32, 8), (0.4, 10)])]),
}


# --- the comparison with the sprites ------------------------------------------------------------------------------

BACKGROUND = (62, 70, 86, 255)
FRONT, BACK, ELEVATION = 135, 45, 24  # the angles of the sprites _1 and _5


def seen_from_origin(model, azimuth, scale, pose):
    """A render of the model, and where its origin (its feet) is in it."""
    image = kit.render(model, azimuth, ELEVATION, scale, pose, background=BACKGROUND)
    az, el = math.radians(azimuth), math.radians(ELEVATION)
    cam = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    right = np.cross(-cam, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, -cam)
    matrices, points = kit.bone_matrices(model, pose), []
    for cube in model.cubes():
        m, o = matrices[cube.bone.name]
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        frm, to = np.array(cube.frm) - cube.inflate, np.array(cube.to) + cube.inflate
        corners = np.array(np.meshgrid(*zip(frm, to))).T.reshape(-1, 3)
        points += [m @ (rot @ (corner - origin) + origin) + o for corner in corners]
    points = np.array(points)
    lo, hi = points.min(0), points.max(0)
    points = np.vstack([points, [[x, 0, z] for x in (lo[0], hi[0]) for z in (lo[2], hi[2])]])
    return image, (-((points @ right).min() - 2) * scale, ((points @ up).max() + 2) * scale)


def solid_box(image):
    """The box of what is really drawn in a frame, without its glow."""
    alpha = np.asarray(image)[..., 3] > 170
    ys, xs = np.nonzero(alpha)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def frame_of(name, animation, frame):
    files = sorted((SPRITES / name / "sprites/poses" / animation).glob("*.png"))
    return Image.open(files[min(frame, len(files) - 1)]).convert("RGBA")


def comparison(model, anims, out, name, rows, scale=9):
    """The sheet that judges the model: the sprite from the front and the back next to the model from the same angles,
    then for each animation six frames of the sprite and the model at the same moments, at the same scale."""
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    data = kit.animation_json(anims)["animations"]
    rest = kit.pose_from_animation(data["animation.model.idle"], 0)
    height = fp.bounds(model)[0] * 16

    def tile(image, anchor, size):
        """An image in a tile, its feet `anchor` at the same place in all of them."""
        result = Image.new("RGBA", size, BACKGROUND)
        x, y = int(size[0] * 0.46 - anchor[0]), int(size[1] * 0.8 - anchor[1])
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        layer.paste(image, (x, y))
        result.alpha_composite(layer)
        return result

    def sprite_tile(animation, frame, scale, size, first=0):
        """A frame as high as the model when it is at rest, its feet at the same place."""
        box = solid_box(frame_of(name, animation, first))
        factor = height * scale / (box[3] - box[1]) * 1.04
        image = frame_of(name, animation, frame)
        image = image.resize((round(image.width * factor), round(image.height * factor)), Image.LANCZOS)
        return tile(image, (feet_x(name, animation, first) * factor, box[3] * factor - 8), size)

    big = (round(height * scale * 3.4), round(height * scale * 2.5))
    top = [sprite_tile("AnimStatique_1", 0, scale * 1.7, big),
           tile(*seen_from_origin(model, FRONT, scale * 1.7, rest), big),
           sprite_tile("AnimStatique_5", 0, scale * 1.7, big),
           tile(*seen_from_origin(model, BACK, scale * 1.7, rest), big)]
    small = (round(height * scale * 2.3), round(height * scale * 1.9))
    width = max(4 * big[0], 6 * small[0])
    sheet = Image.new("RGBA", (width, big[1] + len(rows) * 2 * small[1]), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    for k, image in enumerate(top):
        sheet.paste(image, (k * width // 4, 0))
    for r, (key, animation, moments) in enumerate(rows):
        y = big[1] + r * 2 * small[1]
        for k, (time, frame) in enumerate(moments):
            x = k * width // 6
            sheet.paste(sprite_tile(f"{animation}_1", frame, scale, small), (x, y))
            pose = kit.pose_from_animation(data[f"animation.model.{key}"], time)
            sheet.paste(tile(*seen_from_origin(model, FRONT, scale, pose), small), (x, y + small[1]))
            draw.text((x + 6, y + 2), f"{animation} {frame}", font=font, fill=(255, 230, 120))
            draw.text((x + 6, y + small[1] + 2), f"{key} {time:.2f} s", font=font, fill=(160, 230, 255))
    out.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out / "comparaison.png")


def feet_x(name, animation, frame):
    """The middle of the feet in a frame: of the lowest tenth of what is drawn."""
    alpha = np.asarray(frame_of(name, animation, frame))[..., 3] > 170
    ys, xs = np.nonzero(alpha)
    low = ys > ys.max() - (ys.max() - ys.min()) * 0.1
    return (xs[low].min() + xs[low].max()) / 2


def views(model, anims, out, scale=12):
    """The model at rest from six sides, from above and at the same height, and its texture."""
    rest = kit.pose_from_animation(kit.animation_json(anims)["animations"]["animation.model.idle"], 0)
    images = [kit.render(model, az, el, scale, rest, background=BACKGROUND)
              for az, el in ((180, 8), (150, 22), (90, 8), (30, 22), (0, 8), (150, 60))]
    out.mkdir(parents=True, exist_ok=True)
    kit.sheet(images, 3, background=BACKGROUND).save(out / "views.png")
    front(model, anims).save(out / "front.png")
    texture = model.texture
    texture.resize((texture.width * 8, texture.height * 8), Image.NEAREST).save(out / "texture.png")


# --- writing them -------------------------------------------------------------------------------------------------

def arguments(names):
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="some of " + ", ".join(names))
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    unknown = [n for n in args.names if n not in names]
    if unknown:
        parser.error(f"unknown {unknown}")
    return args


def write(name, model, anims, rows, args, texture_width=64):
    """Paints the model, prints its size and the lowest point of its animations, previews it and exports it."""
    anims = {f"animation.model.{key}": animation for key, animation in anims.items()}
    height, width = (round(float(size), 2) for size in fp.bounds(model))
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, texture_width)
    print(f"{name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {model.texture_size}, "
          f"{len(shrunk)} faces shrunk, {height:.2f} high, {width:.2f} wide")
    for key, animation in kit.animation_json(anims)["animations"].items():
        low, t = min((lowest(model, kit.pose_from_animation(animation, t)), round(float(t), 2))
                     for t in np.linspace(0, animation["animation_length"], 60))
        print(f"  {key}: {animation['animation_length']} s, lowest point {low:+.2f} units at {t} s")
    if args.preview:
        out = Path(args.preview) / name
        views(model, anims, out)
        comparison(model, anims, out, name, rows)
    if args.no_export:
        return
    if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
        print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    box = (max(1.5, width + 0.5), height + 0.7, (0, height / 2, 0))
    fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))
    incarnam_halo.write(name)


def main():
    args = arguments(PLANTS)
    for name in args.names or PLANTS:
        build, animations, rows = PLANTS[name]
        model = build()
        write(name, model, animations(model), rows, args)


if __name__ == "__main__":
    main()
