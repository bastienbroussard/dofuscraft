"""
The four living fires of Incarnam, made after their Dofus 3 sprites (dofus-tools/monstres/incarnam) in the Minecraft
style of the mod: one big box with its core and its round eyes painted on it, a smaller one on top, a flame which comes
off and grows again.
- high_heat: Feu Vif (monster 3270), a fat green drop;
- bonfire: Feu de Joie (3271), a tall lime flame leaning one way then the other, two half moon eyes side by side;
- firebrain: Feu Furieux (3272), bright cyan, two horns of fire and a point between them, angry brows;
- will_o_the_wisp: Feu Follet (3273), a pale blue drop whose top curls, round eyes like glasses.
All four are the same being: a pale round core showing low down through a flame (green above, white below), eyes
ringed with dark teal on the front of it. The cats of incarnam_cats.py carry the same ones, and the tigrimas throws one
(incarnam_spell_fx.py): they call fire() and flicker().

Writes, for each of them:
- src/client/resources/assets/dofuscraft/geckolib/models/<id>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<id>.png and <id>_glowmask.png (all of it glows)
- src/client/resources/assets/dofuscraft/geckolib/animations/<id>.animation.json: idle, walk, run and attack (Brulure
  legere), see RELEASES
- <models folder>/<id>.bbmodel and .png, to edit it in Blockbench (overwritten)
- <preview folder>/<id>/comparaison.png: the sprites of Dofus 3 and the model at the same moments, and front.png: the
  model alone

Run with: python tools/models/incarnam_fires.py [names...] [--models E:/Desktop/dofuscraft_models]
[--preview build/incarnam] [--no-export]. Needs numpy and Pillow.
"""
import argparse
import copy
import glob
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import field_plants as fp
import gobball_family as fam
import incarnam_halo
import model_kit as kit
import pichons as pc
import prespic as pr
from gobball_family import I, O, S, cell, mix, noise, rgb

SPRITES = Path("E:/Desktop/dofus-tools/monstres/incarnam")
BACKGROUND = (62, 70, 86, 255)

cast, only = pr.cast, fp.only

# the colors of a flame, taken from the sprites: light near the core, deep at the tips
CORE = {"ring": "#b1f9e7", "cap": "#abffc9", "white": "#ffffff", "eye": "#1b9393", "pupil": "#06181c"}
FLAMES = {
    "high_heat": {"light": "#7bf5c5", "flame": "#51f3b1", "deep": "#43dca0"},
    "bonfire": {"light": "#dbfb9f", "flame": "#cdf987", "deep": "#b6e36c"},
    "firebrain": {"light": "#5cfff3", "flame": "#25fcee", "deep": "#03e3f0"},
    "will_o_the_wisp": {"light": "#d6ffff", "flame": "#b9fffb", "deep": "#98eef0"},
    "acrocat": {"light": "#c3ffff", "flame": "#a5f8fb", "deep": "#7fe0f2"},
}


def palette(kind):
    return {name: rgb(value) for name, value in {**CORE, **FLAMES[kind]}.items()}


# --- materials ----------------------------------------------------------------------------------------------------

def flame(p):
    """Flat patches of two tones; lighter from above, deeper on its left and right sides: it is drawn at full light, so
    its shape has to be painted."""
    def paint(ctx):
        x, y, z = cell(ctx)
        patch = noise(x // 3, y // 2, z // 3, 5) > 0.62
        if ctx.face == "up":
            return p["light"]
        if ctx.face == "down":
            return p["deep"]
        if ctx.face in ("east", "west"):
            return mix(p["flame"], p["deep"], 0.5) if patch else p["deep"]
        return mix(p["flame"], p["light"], 0.5) if patch else p["flame"]

    return paint


# the pictures of a fire, as seen from outside, top row first: . the flame, R the pale ring of its core, G its green
# cap, W white, T the teal ring of its eyes and its brows, P the pupils. The core alone, by the width of its box
CORES = {
    10: ["...RRRR...", "..RGGGGR..", ".RGGGGGGR.", ".RWWWWWWR.", ".RWWWWWWR.", "..RWWWWR..", "...RRRR...",
         ".........."],
    8: ["..RRRR..", ".RGGGGR.", ".RWWWWR.", ".RWWWWR.", "..RRRR..", "........"],
}
# its front, its eyes on the core; the small ones are the fires of the cats
FRONTS = {
    "round": ["...RRRR...", "..RGGGGR..", ".TTGGGGTT.", "TWWTGGTWWT", "TWPTGGTPWT", "TWPTGGTPWT", ".TT.RR.TT.",
              ".........."],
    "moon": ["..RRRR..", ".RGGGGR.", ".TTGGTT.", "TWWTTWWT", "TWPTTPWT", "TTTTTTTT", "........"],
    "angry": ["..RRRR..", "TTGGGGTT", "TTTGGTTT", "WWTTTTWW", "WWPTTPWW", ".TTRRTT.", "........"],
    "glasses": ["...RRRR...", "..RGGGGR..", ".TTTGGTTT.", "TWWWTTWWWT", "TWWPTTPWWT", "TWWPTTPWWT", ".TTTRRTTT.",
                ".........."],
    "small_round": ["..RRRR..", ".TTGGTT.", "TWWTTWWT", "TWPTTPWT", ".TTRRTT.", "........"],
    "small_moon": ["..RRRR..", ".TTGGTT.", "TWWTTWWT", "TWPTTPWT", "TTTTTTTT", "........"],
}


def ball(p, front):
    """The box of a fire: the flame, its core low down on its four sides, its eyes in front."""
    around = flame(p)
    colors = {"R": p["ring"], "G": p["cap"], "W": p["white"], "T": p["eye"], "P": p["pupil"]}

    def paint(ctx):
        rows = FRONTS[front] if ctx.face == "north" else CORES[ctx.w]
        row = ctx.j - ctx.h + len(rows)
        return around(ctx) if ctx.face in ("up", "down") or row < 0 else colors.get(rows[row][ctx.i]) or around(ctx)

    return paint


# --- the model ----------------------------------------------------------------------------------------------------
# A shape: the width and the height of its box, the picture of its front, then what burns above, boxes (from, to) from
# the middle of its bottom: `crown` sways on the box, `tip` on the crown, the `horns` stay on the box; `lean`: how its
# tip (or its crown, without a tip) leans at rest, in degrees, around the middle of its bottom or its `corner`; `wisps`:
# how many little flames leave it. The front of the model is -z, its right is +x (on the left, seen from the front).

SHAPES = {
    "high_heat": {"width": 10, "height": 9, "front": "round", "lean": 8, "wisps": 1,
                  "crown": ((-4, 8, -4), (4, 12, 4)), "tip": [((-2, 11, -2), (2, 15, 2))]},
    "bonfire": {"width": 8, "height": 8, "front": "moon", "lean": -10, "wisps": 1,
                "crown": ((-5, 7, -3), (2, 11, 3)), "tip": [((-1, 10, -2), (3, 15, 2))]},
    "firebrain": {"width": 8, "height": 8, "front": "angry", "lean": 45, "wisps": 1,
                  "crown": ((-1, 7, -1), (1, 11, 1)), "tip": [((0, 10, -1), (4, 14, 1))], "corner": (0, 10, 0),
                  "horns": ((3, 6, -2), (5, 13, 2))},
    "will_o_the_wisp": {"width": 10, "height": 9, "front": "glasses", "lean": 14, "wisps": 2,
                        "crown": ((-4, 8, -3), (3, 12, 3)),
                        "tip": [((-4, 11, -1), (-1, 15, 1)), ((-3, 14, -1), (2, 16, 1))]},
    # the ones of the cats: above the acrocat; under the tigrimas, its flame between the paws of the cat; the one it
    # throws, its flame behind; in the arms and the tail of the purrsnikit
    "flying": {"width": 8, "height": 7, "front": "small_round", "lean": 10, "wisps": 0,
               "crown": ((-3, 6, -3), (3, 9, 3)), "tip": [((-2, 8, -1), (0, 12, 1))]},
    "ridden": {"width": 10, "height": 9, "front": "glasses", "lean": 8, "wisps": 0,
               "crown": ((-2, 8, -4), (2, 14, -1)), "tip": []},
    "thrown": {"width": 10, "height": 9, "front": "glasses", "lean": 14, "wisps": 1,
               "crown": ((-3, 8, -3), (3, 14, 3)), "tip": [((-1, 13, -1), (2, 19, 2))]},
    "held_green": {"width": 8, "height": 7, "front": "small_round", "lean": -8, "wisps": 0,
                   "crown": ((-2, 6, 0), (3, 12, 4)), "tip": []},
    "held_lime": {"width": 8, "height": 7, "front": "small_moon", "lean": 8, "wisps": 0,
                  "crown": ((-3, 6, 0), (2, 15, 4)), "tip": []},
    "held_cyan": {"width": 8, "height": 7, "front": "small_round", "lean": 10, "wisps": 0,
                  "crown": ((-2, 6, -3), (2, 13, 0)), "tip": []},
}


def middle(boxes):
    (x0, y0, z0), (x1, _, z1) = boxes[0]
    return (x0 + x1) / 2, y0, (z0 + z1) / 2


def fire(model, parent, at, shape, kind, prefix=""):
    """A living fire, the middle of its bottom at `at`. Its bones: `fire` (all of it), `crown` and its `tip`, its horns,
    and the little flames `wisp_1` and `wisp_2`, inside its box at rest."""
    p, shape = palette(kind), SHAPES[shape]
    r, h = shape["width"] / 2, shape["height"]

    def place(point):
        return tuple(a + b for a, b in zip(at, point))

    def box(bone, frm, to, material, name):
        model.cube(bone, place(frm), place(to), material, name=name, glow=True)

    body = model.bone(prefix + "fire", at, parent)
    box(body, (-r, 0, -r), (r, h, r), ball(p, shape["front"]), "ball")
    lean = (0, 0, shape["lean"])
    crown = model.bone(prefix + "crown", place(middle([shape["crown"]])), body, (0, 0, 0) if shape["tip"] else lean)
    box(crown, *shape["crown"], flame(p), "crown")
    if shape["tip"]:
        tip = model.bone(prefix + "tip", place(shape.get("corner") or middle(shape["tip"])), crown, lean)
        for frm, to in shape["tip"]:
            box(tip, frm, to, flame(p), "tip")
    if "horns" in shape:
        (x0, y0, z0), (x1, y1, z1) = shape["horns"]
        for name, s in (("horn_left", -1), ("horn_right", 1)):
            horn = model.bone(prefix + name, place((x0 * s, y0, 0)), body, (0, 0, -8 * s))
            box(horn, (x0 * s, y0, z0), (x1 * s, y1, z1), flame(p), "horn")
    for k in range(1, shape["wisps"] + 1):
        wisp = model.bone(f"{prefix}wisp_{k}", place((0, 4, 0)), body)
        box(wisp, (-1, 3, -1), (1, 5, 1), flame(p), "wisp")
    return body


# --- what its flame does all the time -------------------------------------------------------------------------------
# rotations like in Blockbench: +x tips the top of a bone forward, -x back; +z tips it to its left (-x), positions: -z
# forward, +x to its left (they are mirrored in Blockbench, like in the files of GeckoLib)

# how the top of each one burns: how long a cycle lasts (from its AnimStatique), how much the crown stretches, how much
# it sways, how much the tip curls against it, when the tip comes off (a fraction of the cycle) and how high it rises
BURNS = {
    "high_heat": {"cycle": 1.12, "stretch": 1.4, "sway": 6, "curl": 10, "off": 0.5, "rise": 7},
    "bonfire": {"cycle": 1.84, "stretch": 1.2, "sway": 11, "curl": 24, "off": 0.45, "rise": 8},
    "firebrain": {"cycle": 1.84, "stretch": 1.25, "sway": 6, "curl": 14, "off": 0.4, "rise": 9},
    "will_o_the_wisp": {"cycle": 1.2, "stretch": 1.15, "sway": 8, "curl": 30, "off": 0.55, "rise": 5},
}
BURNS.update({"flying": BURNS["high_heat"], "ridden": BURNS["will_o_the_wisp"], "thrown": BURNS["will_o_the_wisp"],
              "held_green": BURNS["high_heat"], "held_lime": BURNS["bonfire"], "held_cyan": BURNS["will_o_the_wisp"]})


def flicker(shape, length, cycles, prefix="", back=0.0, phase=0.0):
    """The channels of the top of a fire burning, `cycles` times in `length` seconds: the crown stretches and sways, its
    tip comes off, rises, vanishes, then grows again, the little flames after it. Without a tip, the crown only licks
    up and shrinks. `back`: the angle of the wind that lays it down behind; `phase`: where in the cycle it starts, for
    the fires that burn side by side."""
    burn, form = BURNS[shape], SHAPES[shape]
    T = length / cycles
    off, stretch, sway, curl = burn["off"], burn["stretch"], burn["sway"], burn["curl"]
    lean = np.radians(back)
    # the wind also pushes the crown to the back of the box
    behind = back / 14 - middle([form["crown"]])[2] * back / 70

    def channel(points):
        """A channel over the cycles from its points in one, (phase, vector), the first and the last the same."""
        result = []
        steps = sorted({0.0, length} | {round((n + q - phase) * T, 3) for n in range(cycles + 2) for q, _ in points})
        track = [(n + q, np.array(v, dtype=float)) for n in range(cycles + 2) for q, v in points]
        for t in (t for t in steps if 0 <= t <= length):
            value = np.array(points[0][1], dtype=float)
            for (a, va), (b, vb) in zip(track, track[1:]):
                if a - 1e-3 <= t / T + phase <= b + 1e-3:
                    value = va + (vb - va) * (np.clip((t / T + phase - a) / (b - a), 0, 1) if b > a else 1)
                    if t / T + phase < b - 1e-3:
                        break
            result.append((t, [round(float(v), 3) for v in value], None))
        return result

    low = [1.06, 0.8, 1.06] if form["tip"] else [0.9, 0.5, 0.9]
    bones = {"crown": {
        "rotation": channel([(0, [-back, 0, 0]), (0.25, [-back, 0, sway]), (0.5, [-back - 4, 0, 0]),
                             (0.75, [-back, 0, -sway]), (1, [-back, 0, 0])]),
        "position": [(0, [0, -back / 22, behind], None)],
        "scale": channel([(0, [1, 1, 1]), (off - 0.1, [0.94, stretch, 0.94]), (off + 0.1, low), (1, [1, 1, 1])])}}
    if form["tip"]:
        # along the crown, which the wind lays down
        away = [0, burn["rise"], 0]
        gone = off + 0.26
        bones["tip"] = {
            "rotation": channel([(0, [-back * 0.25, 0, 0]), (0.25, [-back * 0.25, 0, -curl]),
                                 (0.5, [-back * 0.25, 0, 0]), (0.75, [-back * 0.25, 0, curl]),
                                 (1, [-back * 0.25, 0, 0])]),
            "position": channel([(0, [0, 0, 0]), (off - 0.06, [0, 0, 0]), (gone, away), (gone + 0.01, [0, 0, 0]),
                                 (1, [0, 0, 0])]),
            "scale": channel([(0, [1, 1, 1]), (off - 0.1, [1.1, stretch, 1.1]), (off, [1, 0.9, 1]),
                              (gone - 0.08, [0.7, 0.7, 0.7]), (gone, [0, 0, 0]), (gone + 0.02, [0, 0, 0]),
                              (1, [1, 1, 1])])}
    for k in range(1, form["wisps"] + 1):
        # from the top of its box, up (or behind, in the wind)
        go, side = off + 0.06 * k, 2.5 if k == 1 else -3
        gone, rise = min(0.97, go + 0.4), burn["rise"] * (1.1 - 0.25 * k)
        start = np.array([side, 3 + 4 * np.cos(lean), 6 * np.sin(lean)])
        path = np.array([side * 0.3, rise * np.cos(lean), rise * np.sin(lean)])
        bones[f"wisp_{k}"] = {
            "position": channel([(0, [0, 0, 0]), (go - 0.02, [0, 0, 0]), (go, start), (gone, start + path),
                                 (gone + 0.01, [0, 0, 0]), (1, [0, 0, 0])]),
            "scale": channel([(0, [0, 0, 0]), (go - 0.01, [0, 0, 0]), (go, [1, 1.4, 1]), (gone, [0, 0, 0]),
                              (1, [0, 0, 0])]),
            "rotation": channel([(0, [0, 0, 0]), (go, [-back, 0, 0]), (gone, [-back, 60, side * 12]),
                                 (gone + 0.01, [0, 0, 0]), (1, [0, 0, 0])])}
    return {prefix + bone: channels for bone, channels in bones.items()}


def merged(*parts):
    """Channels of several dicts of bones put together."""
    bones = {}
    for part in parts:
        for bone, channels in part.items():
            bones.setdefault(bone, {}).update(channels)
    return bones


# --- animations ---------------------------------------------------------------------------------------------------

def idle(model, name):
    """It burns and bobs, then looks around, turning its back for a moment (AnimAttaque1 and 2)."""
    cycles = {"high_heat": 4, "will_o_the_wisp": 4}.get(name, 3)
    L = round(BURNS[name]["cycle"] * cycles, 3)
    turn = {"rotation": [(0, [0, 0, 0], None), (L * 0.36, [0, 0, 0], None), (L * 0.42, [0, 42, 0], S),
                         (L * 0.52, [0, 42, 0], None),
                         (L * 0.58, [0, -38, 0], S), (L * 0.64, [0, -38, 0], None), (L * 0.72, [0, -175, 0], S),
                         (L * 0.83, [0, -170, 0], None), (L * 0.92, [0, 0, 0], S), (L, [0, 0, 0], None)],
            "position": [(0, [0, 0, 0], None)] + [(round(L * (k + 0.5) / cycles, 3), [0, 1.2, 0], S) if half else
                                                  (round(L * (k + 1) / cycles, 3), [0, 0, 0], S)
                                                  for k in range(cycles) for half in (True, False)],
            "scale": [(0, [1, 1, 1], None)] + [(round(L * (k + q) / cycles, 3), v, S) for k in range(cycles) for q, v in
                                               ((0.4, [0.97, 1.05, 0.97]), (0.65, [1.05, 0.94, 1.05]), (1, [1, 1, 1]))]}
    return only(model, {"length": L, "loop": "loop", "bones": merged(flicker(name, L, cycles), {"fire": turn})})


def drift(model, name, length, wind, hop, tilt, stretch, sound, cycles=1):
    """It flies, its flame laid behind it, its whole body pulled longer and shorter."""
    L = length
    long, short = [1 - stretch / 2, 1 - stretch / 3, 1 + stretch], [1 + stretch / 3, 1 + stretch / 3, 1 - stretch / 4]
    return only(model, {"length": L, "loop": "loop", "sounds": [(0.0, sound)], "bones": merged(
        flicker(name, L, cycles, back=wind),
        {"fire": {"rotation": [(0, [tilt, 0, 4], None), (L * 0.25, [tilt - 3, 0, 0], S), (L / 2, [tilt, 0, -4], S),
                               (L * 0.75, [tilt + 3, 0, 0], S), (L, [tilt, 0, 4], S)],
                  "position": [(0, [0, 0, 0], None), (L / 2, [0, hop, 0], S), (L, [0, 0, 0], S)],
                  "scale": [(0, short, None), (L / 2, long, S), (L, short, S)]}})})


# the times the spells leave in their animations, and their lengths (seconds)
RELEASES = {"high_heat": (0.7, 1.5), "bonfire": (0.7, 1.5), "firebrain": (0.7, 1.5), "will_o_the_wisp": (0.5, 1.3)}


def slam(model, release, length):
    """Brûlure légère, like its AnimAttaque0: it goes up while swelling, its eyes wide open as it stretches, trembles
    there, its top coming off, then throws itself down on the enemy at `release`, flattened on the ground, squinting; it
    slides back, still low, and pops."""
    def bits(height, size, side=3.0):
        """Its top come off, `height` units over its place, the little flame beside it."""
        return {"tip": {"position": [-side, height, 0], "scale": [size, size, size]},
                "wisp_1": {"position": [side, height + 6, 0], "scale": [size * 1.2, size * 1.6, size * 1.2]}}

    start = {"fire": {"position": [0, 1.5, 1], "rotation": [4, 0, 6], "scale": [1.06, 1.14, 1.06]},
             "crown": {"scale": [1, 1.2, 1]}}
    up = {"fire": {"position": [0, 7, 2], "rotation": [10, 0, -8], "scale": [1.2, 1.35, 1.2]},
          "crown": {"scale": [1.05, 1.5, 1.05], "rotation": [0, 0, -10]},
          "tip": {"scale": [1.2, 1.4, 1.2], "rotation": [0, 0, 20]}}

    def swollen(height, sway, size):
        return {**bits(4.5, 0.9), "crown": {"scale": [1.15, 0.75, 1.15]},
                "fire": {"position": [0, height, 3], "rotation": [14, 0, sway], "scale": [size, size * 1.04, size]}}

    fall = {"fire": {"position": [0, 6, -2], "rotation": [34, 0, 0], "scale": [1.1, 1.4, 1.1]}, **bits(2, 0.7, 2),
            "crown": {"scale": [0.9, 1.4, 0.9], "rotation": [-25, 0, 0]}}
    flat = {"fire": {"position": [0, -1.4, -10], "rotation": [6, 0, 0], "scale": [1.5, 0.55, 1.5]}, **bits(3, 0.8),
            "crown": {"scale": [1.1, 1.3, 1.1], "rotation": [-14, 0, 0]}}
    spread = {"fire": {"position": [0, -1.4, -9.5], "scale": [1.35, 0.6, 1.35]}, **bits(7, 0.0),
              "crown": {"scale": [1.1, 0.8, 1.1], "rotation": [-14, 0, 0]}}
    growing = {"tip": {"scale": [0, 0, 0]}}
    tired = {"fire": {"position": [0, -0.9, -3], "scale": [1.1, 0.75, 1.1]}, "crown": {"scale": [1, 0.8, 1]},
             "tip": {"scale": [0.6, 0.6, 0.6]}}
    low = {"fire": {"position": [0, -0.9, 0], "scale": [1.14, 0.75, 1.14]}}
    pop = {"fire": {"position": [0, 2.4, 0], "scale": [0.9, 1.25, 0.9]}, "crown": {"scale": [1, 1.3, 1]}}
    return cast(model, length, [
        (0, {}, None), (0.12, start, S), (0.28, up, O), (0.36, swollen(8, 5, 1.32), S),
        (0.42, swollen(8.6, -5, 1.36), S),
        (0.48, swollen(8.4, 5, 1.4), S), (0.54, swollen(8.8, -5, 1.42), S), (0.6, swollen(9, 2, 1.42), S),
        (release - 0.05, fall, I), (release, flat, I), (release + 0.1, spread, S),
        (release + 0.11, {**spread, **growing}, None), (release + 0.26, tired, S),
        (length - 0.28, low, S), (length - 0.14, pop, O), (length, {}, S)])


def splash(model, release, length):
    """Brûlure légère of the will-o'-the-wisp, like its AnimAttaque0: it stretches up, leans back, throws itself forward
    and bursts on the enemy at `release`, a lobe on each side, its top behind, swirls and gathers back into a drop."""
    def lobes(out, size, turn=0.0):
        a = np.radians(turn)
        x, y = round(float(np.cos(a)) * out, 3), round(float(np.sin(a)) * out * 0.8, 3)
        return {f"wisp_{k}": {"position": [s * x, s * y, 0], "scale": [size, size, size]} for k, s in ((1, 1), (2, -1))}

    high = {"fire": {"position": [0, 1.5, 1.5], "rotation": [-8, 0, 0], "scale": [0.9, 1.18, 0.9]},
            "tip": {"rotation": [0, 0, -25]}}
    coiled = {"fire": {"position": [0, 0.5, 4], "rotation": [-16, 0, 0], "scale": [1.1, 0.92, 1.1]},
              "tip": {"rotation": [0, 0, 25]},
              "crown": {"rotation": [-10, 0, 0], "scale": [1.05, 0.9, 1.05]}}
    thrown = {"fire": {"position": [0, 1.2, -11], "rotation": [10, 0, 0], "scale": [1.05, 0.92, 1.3]},
              "crown": {"rotation": [-60, 0, 0], "scale": [0.75, 1.2, 0.75], "position": [0, -2, 2]},
              "tip": {"rotation": [-15, 0, 0], "scale": [0.7, 1.4, 0.7]}, **lobes(3, 2.2)}
    burst = {"fire": {"position": [0, 2.6, -13], "scale": [1.1, 0.95, 0.9]},
             "crown": {"rotation": [-40, 0, 0], "scale": [1.1, 0.8, 1.1]},
             "tip": {"rotation": [-20, 0, 0], "scale": [0.8, 0.8, 0.8]}, **lobes(6.5, 2.9, 15)}
    rings = {"fire": {"position": [0, 2.8, -13], "scale": [1, 0.98, 0.95]},
             "crown": {"rotation": [-30, 0, 0], "scale": [0.9, 0.6, 0.9]},
             "tip": {"position": [0, 4, 0], "scale": [0.6, 0.6, 0.6]}, **lobes(9, 1.7, 40)}
    swirl = {"fire": {"position": [0, 2.2, -10], "rotation": [0, 0, 8], "scale": [1.04, 0.95, 1.04]},
             "crown": {"rotation": [-20, 0, 16], "scale": [0.95, 0.9, 0.95]},
             "tip": {"rotation": [0, 0, 35], "scale": [0.7, 0.7, 0.7]}, **lobes(8, 1.1, 95)}
    gathered = {"fire": {"position": [0, 0.5, -5], "rotation": [0, 0, -6], "scale": [1.05, 0.95, 1.05]},
                "crown": {"rotation": [-10, 0, -12], "scale": [1.05, 1, 1.05]}, "tip": {"rotation": [0, 0, -40]},
                **lobes(2, 0.8, 150)}
    last = {"fire": {"position": [0, 0.8, -1], "scale": [0.97, 1.06, 0.97]}, "crown": {"rotation": [0, 0, 8]},
            "tip": {"rotation": [0, 0, 25]}}
    return cast(model, length, [
        (0, {}, None), (0.16, high, S), (0.34, coiled, S), (0.4, coiled, None), (release, thrown, I),
        (release + 0.1, burst, O),
        (release + 0.22, rings, S), (release + 0.38, swirl, S), (release + 0.56, gathered, S), (length - 0.1, last, S),
        (length, {}, S)])


def animations(model, name):
    attack = splash if name == "will_o_the_wisp" else slam
    wet = name == "will_o_the_wisp"
    return {"animation.model.idle": idle(model, name),
            "animation.model.walk": drift(model, name, 0.8, 24, 1.4, 4, 0.05, "walk"),
            "animation.model.run": drift(model, name, 0.48, 72, 1, 2, 0.3 if wet else 0.22, "run"),
            "animation.model.attack": attack(model, *RELEASES[name])}


def build(name):
    model, root = fp.frame(name)
    fire(model, root, (0, 2, 0), name, name)
    return model


# --- the sheet to compare a model with its sprites ------------------------------------------------------------------

class FullLight:
    """In the place of a light of the kit: every face fully lit."""
    __array_ufunc__ = None

    def __rmatmul__(self, normal):
        return 1.0


def staged(model, low, high):
    """The model with an invisible box from `low` to `high`, for renders which all show the same place."""
    stage = copy.copy(model)
    width, height = model.texture.size
    stage.texture = Image.new("RGBA", (width, height + 1))
    stage.texture.paste(model.texture, (0, 0))
    bone = kit.Bone("stage", (0, 0, 0))
    cube = kit.Cube(bone, low, high, None, origin=(0, 0, 0))
    cube.uvs = {face: (0, height, 1, 1) for face in kit.FACES}
    bone.cubes.append(cube)
    stage.bones = model.bones + [bone]
    return stage


def photo(model, pose, azimuth, scale, low, high, mask=None, elevation=26):
    """The model in a pose, what glows drawn at full light like in game."""
    stage = staged(model, low, high)
    image = kit.render(stage, azimuth, elevation, scale, pose, background=BACKGROUND)
    if mask is None:
        return image
    glow = np.zeros((stage.texture.height, stage.texture.width, 4), dtype=np.uint8)
    texture = np.asarray(stage.texture)
    glow[..., 3] = texture[..., 3]
    lit = np.asarray(mask)[..., 3] > 0
    glow[:mask.height][lit, :3] = 255
    lights, kit.LIGHT0, kit.LIGHT1 = (kit.LIGHT0, kit.LIGHT1), FullLight(), FullLight()
    try:
        full = kit.render(stage, azimuth, elevation, scale, pose, background=BACKGROUND, ground=True)
        where = kit.render(stage, azimuth, elevation, scale, pose, background=(0, 0, 0, 255), ground=True,
                           texture=Image.fromarray(glow, "RGBA"))
    finally:
        kit.LIGHT0, kit.LIGHT1 = lights
    return Image.composite(full, image, where.convert("L").point(lambda v: 255 if v > 127 else 0))


def sprites(mob, animation, frames, factor):
    """Frames of a sprite, cropped alike, on the background."""
    files = sorted(glob.glob(str(SPRITES / mob / "sprites/poses" / animation / "*.png")))
    images = [Image.open(files[min(f, len(files) - 1)]).convert("RGBA") for f in frames]
    boxes = [image.getbbox() for image in images]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    result = []
    for image in images:
        image = image.crop(box)
        image = image.resize((max(1, round(image.width * factor)), max(1, round(image.height * factor))), Image.LANCZOS)
        background = Image.new("RGBA", image.size, BACKGROUND)
        background.alpha_composite(image)
        result.append(background)
    return result


def portrait(model, pose, file):
    """The model alone in a pose, cropped."""
    image = np.array(kit.render(model, 150, 25, 8, pose, background=(*BACKGROUND[:3], 0), ground=True))
    ys, xs = np.nonzero(image[..., 3])
    image[..., 3] = 255
    box = (max(0, xs.min() - 12), max(0, ys.min() - 12), xs.max() + 13, ys.max() + 13)
    Image.fromarray(image, "RGBA").crop(box).convert("RGB").save(file)


def comparison(model, anims, mob, rows, out, pixels, box, spell_box, scale=15, spell_scale=8):
    """front.png, the model alone, and comparaison.png: the sprite at rest and the model from the same angles, then for
    each (animation, the one of Dofus, [(frame, time)...]) a row of the sprite and one of the model under it. `pixels`:
    how many of the sprite for a unit."""
    poses = kit.animation_json(anims)["animations"]
    mask = pc.glowmask(model)
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    lines = [[sprites(mob, "AnimStatique_1", [0], scale / pixels)[0], photo(model, rest, 135, scale, *box, mask),
              sprites(mob, "AnimStatique_5", [0], scale / pixels)[0], photo(model, rest, 315, scale, *box, mask),
              photo(model, rest, 180, scale * 0.8, *box, mask, 8), photo(model, rest, 90, scale * 0.8, *box, mask, 8)]]
    labels = [f"{mob}: AnimStatique, the model from the front and the back 3/4, the front, the side"]
    for animation, dofus, moments in rows:
        lines.append(sprites(mob, dofus, [f for f, _ in moments], spell_scale / pixels))
        labels.append(f"{dofus} " + " ".join(str(f) for f, _ in moments))
        lines.append([photo(model, kit.pose_from_animation(poses[f"animation.model.{animation}"], t),
                            315 if dofus.endswith("_5") else 135,
                            spell_scale, *spell_box, mask) for _, t in moments])
        labels.append(f"{animation} " + " ".join(f"{t:.2f}" for _, t in moments))
    width = max(sum(i.width + 6 for i in line) for line in lines)
    height = sum(max(i.height for i in line) + 22 for line in lines)
    sheet = Image.new("RGBA", (width, height), (30, 34, 42, 255))
    draw, y = ImageDraw.Draw(sheet), 0
    for line, label in zip(lines, labels):
        draw.text((4, y + 4), label, fill=(255, 230, 120))
        x, tall = 0, max(i.height for i in line)
        for image in line:
            sheet.paste(image, (x, y + 20 + tall - image.height))
            x += image.width + 6
        y += tall + 22
    folder = Path(out) / mob
    folder.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(folder / "comparaison.png")
    portrait(model, rest, folder / "front.png")


def lowest(model, pose):
    """The height of the lowest corner of the model in a pose."""
    matrices = kit.bone_matrices(model, pose)
    heights = []
    for cube in model.cubes():
        m, o = matrices[cube.bone.name]
        if abs(np.linalg.det(m)) < 1e-6:
            continue
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            heights.append((m @ (rot @ (corner - origin) + origin) + o)[1])
    return min(heights)


def report(model, anims):
    """The lowest point of each animation, in units over the ground."""
    for name, animation in kit.animation_json(anims)["animations"].items():
        low = min((lowest(model, kit.pose_from_animation(animation, t)), round(float(t), 2))
                  for t in np.linspace(0, animation["animation_length"], 60))
        print(f"  {name}: lowest point {low[0]:+.2f} at {low[1]}")


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview", default=str(fam.REPO / "build/incarnam"))
    parser.add_argument("--no-export", action="store_true")
    return parser.parse_args()


def write(model, anims, name, args, texture_width=64):
    """Paints the model and exports it (overwriting the Blockbench project), with its glowmask."""
    height, width = fp.bounds(model)
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, texture_width)
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk, "
          f"{height:.2f} high, "
          f"{width:.2f} wide")
    report(model, anims)
    if args.no_export:
        return
    box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
    fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))
    pc.glowmask(model).save(fam.ASSETS / f"textures/entity/mob/{name}_glowmask.png")
    incarnam_halo.write(name)


# the frames of AnimAttaque0 and the moments of the attack they are compared with
SLAM = [(0, 0.0), (5, 0.24), (12, 0.5), (17, 0.7), (22, 0.92), (34, 1.36)]
SPLASH = [(0, 0.0), (4, 0.36), (5, 0.5), (8, 0.6), (12, 0.72), (20, 0.95), (29, 1.2)]
PIXELS = {"high_heat": 10.5, "bonfire": 13, "firebrain": 15, "will_o_the_wisp": 13}


def main():
    args = arguments()
    for name in args.names or list(RELEASES):
        model = build(name)
        anims = animations(model, name)
        write(model, anims, name, args)
        attack = SPLASH if name == "will_o_the_wisp" else SLAM
        comparison(model, anims, name, [("walk", "AnimMarche_1", [(f, f / 25) for f in (0, 4, 8, 12, 16)]),
                                        ("run", "AnimCourse_1", [(f, f / 25) for f in (0, 3, 6, 9)]),
                                        ("attack", "AnimAttaque0_1", attack)], args.preview, PIXELS[name],
                   ((-9, 0, -9), (9, 24, 9)), ((-11, 0, -18), (11, 30, 12)))


if __name__ == "__main__":
    main()
