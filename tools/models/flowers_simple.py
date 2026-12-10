"""
Simple flowers of the fields of Astrub, in the Minecraft style of the gobball and the piwi: few big boxes, a face painted
flat, box UV, one texel per unit. Same sizes, animations and releases as the detailed ones (field_plants.py), whose
animations they play with fewer bones.
- wild_sunflower_simple (Tournesol Sauvage of Dofus 3): one big crown of yellow petals, two planes one behind the other
  cut out in the texture; a brown box for a face, its two goofy eyes sticking out of its sides, its wide smile; two green
  feet, its stalk behind.
- famished_sunflower_simple (Tournesol Affamé, the boss): a bigger crown, its dry petals brown on top; a big maw full of
  teeth under two white eyes ringed with black; a red rag and a green band tied on its head, a tuft of petals coming out
  of them; toothed leaves for hands; its red pot of a body.
- demonic_rose_simple (Rose Démoniaque): the red boxes of its bud one over the other, their edges orange, an orange curl
  on top; two white eyes ringed with black; a green collar; pale thorns for claws.

Writes, for each (all of them, or the ones named):
- src/client/resources/assets/dofuscraft/geckolib/models/<name>_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>_simple.animation.json: the ones of field_plants.py
  (see RELEASES there for when their spells leave)
- <models folder>/<name>_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/flowers_simple.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import sacarid as sc
from gobball_family import CLEAR, S, cell, noise, rgb
from squirrol import lowest

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/plantes_des_champs")

EYE = {"white": rgb("#fffdf2"), "ring": rgb("#14100c"), "lid": rgb("#b99b6c")}
GREEN = {"leaf_light": rgb("#5fae40"), "leaf": rgb("#4f9c3a"), "leaf_dark": rgb("#2c6e38"),
         "stem": rgb("#2f7a4a"), "stem_patch": rgb("#286c44"), "stem_dark": rgb("#1f5638"), "spot": rgb("#86b03a"),
         "stem_light": rgb("#74a838")}
SUNFLOWER = {**EYE, **GREEN, **{
    "petal_light": rgb("#ffe046"), "petal": rgb("#fdcf30"), "petal_dark": rgb("#eba51c"),
    "back_light": rgb("#f8b41c"), "back": rgb("#eda417"), "back_dark": rgb("#cf8410"),
    "seed_light": rgb("#80512a"), "seed": rgb("#6b401e"), "seed_dark": rgb("#553117"),
    "lip": rgb("#c8a46a"), "mouth": rgb("#2c1512"), "tongue": rgb("#6e3a35"),
}}
FAMISHED = {**SUNFLOWER, **{
    "seed_light": rgb("#8a5429"), "seed": rgb("#77461f"), "seed_dark": rgb("#5b3417"),
    "lip": rgb("#a5683a"), "lip_dark": rgb("#8a5430"), "mouth": rgb("#43120f"), "tongue": rgb("#8e1f18"),
    "fang": rgb("#fbf1d4"),
    "red_light": rgb("#da4420"), "red": rgb("#c43818"), "red_dark": rgb("#9a2a12"),
    "dry_light": rgb("#b8651c"), "dry": rgb("#a35616"), "dry_dark": rgb("#7c3f10"),
    "lime_light": rgb("#b9d23c"), "lime": rgb("#a3bf34"), "lime_dark": rgb("#7c9c2c"),
}}
ROSE = {**EYE, **GREEN, **{
    "rose_light": rgb("#cf3a1e"), "rose": rgb("#bb2c1a"), "rose_dark": rgb("#8f1f15"), "rose_deep": rgb("#6f1812"),
    "edge_light": rgb("#ff8a2a"), "edge": rgb("#f47318"), "edge_dark": rgb("#cf5a10"),
    "leaf_light": rgb("#8fbe36"), "leaf": rgb("#3f9244"), "leaf_dark": rgb("#2b7440"),
    "thorn": rgb("#fdf1cf"), "thorn_base": rgb("#d9bf8d"), "thorn_tip": rgb("#a87c48"),
}}


# --- materials ----------------------------------------------------------------------------------------------------

def soft(light, base, low=None, seed=7, share=0.5, below=None):
    """Two close tones in patches of two texels, like the wool of the gobball; `low` underneath and below the height
    `below`."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if low and (ctx.normal[1] < -0.5 or below is not None and ctx.model[1] < below):
            return low
        return light if noise(x // 2, y // 2, z // 2, seed) > share else base

    return paint


def drawn(rows, colors, around):
    """Pixels on the front of a cube, rows from the top, columns from its left side (low x): the colors by letter, the
    material `around` for the others and on the other faces."""

    def paint(ctx):
        if ctx.face == "north":
            letter = rows[int(ctx.cube.to[1] - ctx.local[1])][int(ctx.local[0] - ctx.cube.frm[0])]
            if letter in colors:
                return colors[letter]
        return around(ctx)

    return paint


def petals(center, rings):
    """Petals cut out of an upright plane around `center` (x, y), the first rings over the others, the same on both sides
    of x = 0. A ring: its petals (degrees from the top, length, half width), its colors (light, base, dark) and how far
    from the center it starts."""

    def paint(ctx):
        x, y = abs(ctx.model[0] - center[0]), ctx.model[1] - center[1]
        for ring, (light, base, dark), start in rings:
            best = None
            for angle, length, half in ring:
                turn = math.radians(angle)
                along = x * math.sin(turn) + y * math.cos(turn)
                across = x * math.cos(turn) - y * math.sin(turn)
                # wide, then narrowing to its tip
                if start < along < length and abs(across) <= half * min(1, (1 - along / length) / 0.5) ** 0.6 + 0.2:
                    if best is None or abs(across) < abs(best[1]):
                        best = along, across, length
            if best:
                along, across, length = best
                if along < 0.45 * length or abs(across) < 0.55 and along < 0.6 * length:
                    return dark
                return light if across < 0 else base
        return CLEAR

    return paint


def half_drawn(rows, colors):
    """An upright plane drawn by its half, rows from the top, from its middle to its side."""
    return lambda ctx: colors.get(rows[int(ctx.cube.to[1] - ctx.local[1])][int(abs(ctx.model[0]))], CLEAR)


def saw(paint_leaf, depth, tooth, edge, middle=False):
    """The sides of a box open on top, cut in teeth `tooth` wide and `depth` high, their edge of another color. Teeth at
    the middle of the sides and on their corners if `middle`, else side by side from corner to corner."""

    def height(across):
        """Of the edge at `across` (from the middle of the side), from the top of the box."""
        phase = (across / tooth + (0 if middle else 0.5)) % 1
        return int((1 - 2 * abs(phase - 0.5)) * depth)

    def paint(ctx):
        c = ctx.cube
        if ctx.face == "up":
            return CLEAR
        if ctx.face == "down":
            return paint_leaf(ctx)
        axis = 0 if ctx.face in ("north", "south") else 2
        row, top = int(c.to[1] - ctx.local[1]), height(ctx.local[axis] - (c.frm[axis] + c.to[axis]) / 2)
        return CLEAR if row < top else edge if row == top else paint_leaf(ctx)

    return paint


def spotted(p, spot, below=None):
    """A green limb: two close tones, a paler spot on the faces around it at `spot` ((y0, y1), from its bottom, one
    texel away from its edges)."""
    green = soft(p["stem"], p["stem_patch"], p["stem_dark"], below=below)

    def paint(ctx):
        c = ctx.cube
        if ctx.face not in ("up", "down"):
            axis = 0 if ctx.face in ("north", "south") else 2
            if spot[0] < ctx.local[1] - c.frm[1] < spot[1] and 1 < ctx.local[axis] - c.frm[axis] < c.to[axis] - c.frm[axis] - 1:
                return p["spot"]
        return green(ctx)

    return paint


# --- the wild sunflower -------------------------------------------------------------------------------------------

# an eye, rows from the top, its left side (low x) first: W white, K its pupil, toward its nose
GOOFY = ("WWWW",
         "WWKK",
         "WWKK",
         "WWWW")
# its smile: L its lip, D the dark inside, T its tongue, s its skin
SMILE = ("LssssssL",
         "LDDDDDDL",
         "LDDTTDDL",
         "sLLLLLLs")
# half of its petals, from the middle to the side: L light, P base, D dark; the eight in front, then the eight showing
# between them behind, with the green star of its sepals (G light, g dark) on them, seen from behind only
PETALS = ("L........",
          "LL.......",
          "DL...L...",
          "DLP.LLP..",
          "DLPLDPP..",
          "DDDDDP...",
          "DDDDLL...",
          "DDDDLLLL.",
          "DDDDDDDLL",
          "DDDDDDDPP",
          "DDDDPPPP.",
          "DDDDPP...",
          "DDDDDL...",
          "DLPLDLL..",
          "DLP.LLL..",
          "LL...P...",
          "L........")
PETALS_BACK = (".........",
               "...L.....",
               "..LLL....",
               "GLLPP....",
               "GgLDPLL..",
               "ggDDGLLL.",
               "gggGgDP..",
               "ggggGP...",
               "ggggggGG.",
               "ggggggGG.",
               "ggggGL...",
               "gggGgDL..",
               "ggDDGPPP.",
               "GgLDPPP..",
               "G.LPP....",
               "..LPP....",
               "...P.....")


def wild_sunflower_simple():
    p = SUNFLOWER
    model, root = fp.frame("wild_sunflower_simple")
    for name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(name, (side * 2, 3, 0), root)
        model.cube(bone, (side * 2 - 1.5, 0, -2), (side * 2 + 1.5, 3, 2), spotted(p, (1, 2)), name="foot")
    body = model.bone("body", (0, 3, 0), root)
    model.cube(body, (-2, 2, 0.75), (2, 7, 3.75), soft(p["stem"], p["stem_patch"], p["stem_dark"]), name="body")

    head = model.bone("head", (0, 7, 0), body)
    seeds = soft(p["seed_light"], p["seed"], p["seed_dark"], seed=3, share=0.6)
    model.cube(head, (-4, 7, -4.5), (4, 15, -0.5), seeds, name="face")
    for side in (-1, 1):
        rows = GOOFY if side < 0 else [row[::-1] for row in GOOFY]
        model.cube(head, (side * 1, 11, -5.5), (side * 5, 15, -3.5),
                   drawn(rows, {"K": p["ring"]}, lambda ctx: p["lid"] if ctx.face == "up" else p["white"]), name="eye")
    mouth = model.bone("mouth", (0, 9, -4.5), head)
    model.cube(mouth, (-4, 7, -5.5), (4, 11, -4.5),
               drawn(SMILE, {"L": p["lip"], "D": p["mouth"], "T": p["tongue"]}, seeds), name="mouth")

    crown = model.bone("petals", (0, 11, 0), head)
    yellow, orange = [{"L": p[f"{kind}_light"], "P": p[kind], "D": p[f"{kind}_dark"], "G": p["leaf"], "g": p["leaf_dark"]}
                      for kind in ("petal", "back")]
    model.cube(crown, (-9, 3, -0.25), (9, 20, -0.25), half_drawn(PETALS, yellow), name="petals")
    model.cube(crown, (-9, 3, 0.4), (9, 20, 0.4), half_drawn(PETALS_BACK, orange), name="petals_back")
    # its stalk, up to the middle of the flower behind it
    model.cube(head, (-1, 6, 1.65), (1, 12, 3.65), soft(p["stem_light"], p["stem_light"], p["stem_dark"]), name="stalk")
    model.cube(head, (-2, 9, 0.65), (2, 13, 1.65), soft(p["leaf_dark"], p["stem_dark"]), name="sepals")
    return model


# --- the famished sunflower, the boss -----------------------------------------------------------------------------

# its maw: L its lips, F its teeth, D the dark inside, R its tongue
MAW = ("LLLLLLLLLLLL",
       "LDDFFDDFFDDL",
       "LDDFFDDFFDDL",
       "LDDFDRRDFDDL",
       "LFDDRRRRDDFL",
       "LFFDDFFDDFFL",
       "LFFDDFFDDFFL",
       "LLLLLLLLLLLL")
RINGED = ("KKKK",  # an eye, its left side (low x) first: K its black ring, W white
          "KWWW",
          "KWWW",
          "KWWW")


def famished_sunflower_simple():
    p = FAMISHED
    model, root = fp.frame("famished_sunflower_simple")
    for name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(name, (side * 6, 6, 2.5), root)
        model.cube(bone, (side * 4.5, 2, 0.5), (side * 7.5, 7, 4.5), spotted(p, (1, 4)), name="leg")
        model.cube(bone, (side * 4.5, 0, -3.5), (side * 7.5, 2, 4.5), soft(p["stem_patch"], p["stem_dark"]), name="foot")
    body = model.bone("body", (0, 9, 2.5), root)
    model.cube(body, (-5, 3, -2), (5, 9, 6), soft(p["red_light"], p["red"], p["red_dark"], below=5), name="pot")
    model.cube(body, (-4, 9, -1), (4, 13, 5), spotted(p, (0, 3)), name="belly")
    model.cube(body, (-2, 13, 1), (2, 20, 4), soft(p["stem"], p["stem_patch"], p["stem_dark"]), name="stem")

    # thin arms leaning out, a toothed leaf for a hand
    for name, side in (("arm_left", -1), ("arm_right", 1)):
        shoulder = (side * 2, 18, 2.5)
        bone = model.bone(name, shoulder, body)
        turn = (30, 0, side * 35)
        model.cube(bone, (shoulder[0] - 1, 10, 1.5), (shoulder[0] + 1, 18, 3.5),
                   soft(p["stem"], p["stem_patch"], p["stem_dark"]), rotation=turn, origin=shoulder, name="arm")
        ex, ey, ez = (round(v * 2) / 2 for v in np.array(shoulder) + kit.euler_matrix(*turn) @ np.array([0, -8, 0]))
        lime = soft(p["lime_light"], p["lime"], p["lime_dark"])
        vein = lambda ctx: p["lime_dark"] if ctx.face == "north" and int(ctx.local[0] - ctx.cube.frm[0]) == 1 else lime(ctx)
        model.cube(bone, (ex - 1.5, ey - 7, ez - 1), (ex + 1.5, ey + 1, ez + 1), vein, rotation=(0, 0, side * 15),
                   origin=(ex, ey, ez), name="hand")
        model.cube(bone, (ex - 3.5, ey - 6, ez), (ex + 3.5, ey, ez), toothed_leaf(p), rotation=(0, 0, side * 15),
                   origin=(ex, ey, ez), name="hand_teeth")

    head = model.bone("head", (0, 20, 2.5), body)
    seeds = soft(p["seed_light"], p["seed"], p["seed_dark"], seed=3, share=0.6)
    model.cube(head, (-6, 18, -6), (6, 28, 0), seeds, name="face")
    for side in (-1, 1):
        rows = RINGED if side < 0 else [row[::-1] for row in RINGED]
        model.cube(head, (side * 1, 24, -7.25), (side * 5, 28, -5.25),
                   drawn(rows, {"W": p["white"]}, lambda ctx: p["ring"]), name="eye")
    mouth = model.bone("mouth", (0, 24, -6), head)
    lips = soft(p["lip"], p["lip_dark"], p["lip_dark"], seed=3)
    model.cube(mouth, (-6, 16, -8), (6, 24, -5),
               drawn(MAW, {"F": p["fang"], "D": p["mouth"], "R": p["tongue"]}, lips),
               name="maw")
    # the red rag around its head, its knot on its right, the green band over it, a tuft of petals coming out of it
    model.cube(head, (-7, 27, -6.5), (7, 30, 0.5), soft(p["red_light"], p["red"], p["red_dark"]), name="rag")
    model.cube(head, (6, 24, -4.5), (8, 29, -1.5), soft(p["red"], p["red_dark"]), name="knot")
    model.cube(head, (-5, 30, -6), (5, 32, -1), soft(p["lime"], p["leaf"], p["leaf_dark"]), name="band")
    model.cube(head, (-4, 32, -5.5), (4, 36, -1.5), saw(soft(p["petal"], p["petal_dark"]), 4, 4, p["petal_light"]),
               name="tuft")

    crown = model.bone("petals", (0, 24, -0.5), head)
    yellow, orange, dry, green = [tuple(p[f"{kind}{tone}"] for tone in ("_light", "", "_dark"))
                                  for kind in ("petal", "back", "dry", "leaf")]
    front = [(36 * k, 14.3, 3.6) for k in range(6)]
    back = [(36 * k + 18, 14.3, 3.6) for k in range(5)]
    tips = [(0, 17, 2.4), (20, 16.5, 2.4)]
    star = [(36 * k, 9.5, 2) for k in range(6)]  # its sepals, seen from behind only
    model.cube(crown, (-14, 10, 0.25), (14, 38, 0.25), petals((0, 24), [(front, yellow, 0)]), name="petals")
    model.cube(crown, (-14, 10, 0.7), (14, 40, 0.7), petals((0, 24), [(star, green, 0), (tips, dry, 9), (back, orange, 0)]),
               name="petals_back")
    model.cube(head, (-2, 18, 1), (2, 26, 3), soft(p["stem"], p["stem_patch"], p["stem_dark"]), name="stalk")
    return model


def toothed_leaf(p):
    """The thorny edge of its leaf of a hand, a tooth in two rows."""

    def paint(ctx):
        c = ctx.cube
        row, column = int(c.to[1] - ctx.local[1]), abs(ctx.local[0] - (c.frm[0] + c.to[0]) / 2)
        if column > (3.6 if row % 2 == 0 else 2.6):
            return CLEAR
        return p["lime_dark"] if column > 2.6 else p["lime"]

    return paint


# --- the demonic rose ---------------------------------------------------------------------------------------------

ROSE_FACE = ("..........",  # K the black ring of its eyes, W white
             ".KKK..KKK.",
             "KWWW..WWWK",
             "KWWW..WWWK",
             "KWWW..WWWK",
             ".KKK..KKK.")


def bud(p, low):
    """A box of its bud: red, darker below `low`, the top of its sides and the rim of its top orange, the inside of its
    top dark."""
    red = soft(p["rose_light"], p["rose"], p["rose_dark"], below=low)

    def paint(ctx):
        c = ctx.cube
        if ctx.face == "up":
            edge = min(ctx.local[0] - c.frm[0], c.to[0] - ctx.local[0], ctx.local[2] - c.frm[2], c.to[2] - ctx.local[2])
            return p["edge_light"] if edge < 1 else p["rose_deep"]
        if ctx.face != "down" and c.to[1] - ctx.local[1] < 1:
            return p["edge"]
        return red(ctx)

    return paint


def demonic_rose_simple():
    p = ROSE
    model, root = fp.frame("demonic_rose_simple")
    green = soft(p["stem"], p["stem_patch"], p["stem_dark"])
    for name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 2
        bone = model.bone(name, (x, 5, 0), root)
        model.cube(bone, (x - 1, 1, -1), (x + 1, 5, 1), green, name="leg")
        model.cube(bone, (x - 1, 0, -3), (x + 1, 1, 1), lambda ctx: p["thorn"] if ctx.local[2] < -2 else green(ctx),
                   name="foot")
    body = model.bone("body", (0, 5, 0), root)
    model.cube(body, (-2, 4, -1.5), (2, 8, 1.5), green, name="body")
    up = lambda ctx: p["thorn_base"] if ctx.local[1] < ctx.cube.frm[1] + 1 else p["thorn"]
    forward = lambda ctx: p["thorn_base"] if ctx.local[2] > ctx.cube.to[2] - 1 else p["thorn"]
    for name, side in (("arm_left", -1), ("arm_right", 1)):
        shoulder = (side * 1.5, 7.5, 0)
        bone = model.bone(name, shoulder, body)
        turn = (0, 0, side * 55)
        model.cube(bone, (shoulder[0] - 1, 1.5, -1), (shoulder[0] + 1, 7.5, 1), green, rotation=turn, origin=shoulder,
                   name="arm")
        # its fist and its three thorns: one up, one in front, one down
        x = side * 6
        model.cube(bone, (x - 1.5, 2.5, -1.5), (x + 1.5, 5.5, 1.5), soft(p["spot"], p["leaf"], p["leaf_dark"]), name="hand")
        model.cube(bone, (x + side * 0.5, 4.5, -1), (x + side * 2.5, 8.5, 1), up, name="thorn")
        model.cube(bone, (x - 1, 3, -4.5), (x + 1, 5, -1.5), forward, name="thorn")
        model.cube(bone, (x - 1, 0.5, -0.5), (x + 1, 2.5, 1.5), fam.solid(p["thorn_tip"]), name="thorn")

    head = model.bone("head", (0, 8, 0), body)
    model.cube(head, (-5, 8, -5), (5, 14, 5), drawn(ROSE_FACE, {"K": p["ring"], "W": p["white"]}, bud(p, 10)), name="bud")
    model.cube(head, (-4, 14, -4), (4, 17, 4), bud(p, 0), name="bud_middle")
    model.cube(head, (-3, 17, -3), (3, 18, 3), bud(p, 0), name="bud_top")
    curl = model.bone("curl", (0, 18, 1), head)
    orange = soft(p["edge_light"], p["edge"], p["edge_dark"])
    model.cube(curl, (-1, 18, 0.5), (1, 21, 1.5), orange, name="curl")
    model.cube(curl, (-1, 20, -1.5), (1, 21, 0.5), orange, name="curl")
    model.cube(curl, (-1, 19, -2.5), (1, 21, -1.5), orange, name="curl")
    collar = model.bone("collar", (0, 8.5, 0), head)
    model.cube(collar, (-6, 7, -6), (6, 11, 6),
               saw(soft(p["leaf"], p["leaf_dark"], p["leaf_dark"]), 3, 6, p["leaf_light"], middle=True), name="collar")
    return model


# --- animations ---------------------------------------------------------------------------------------------------

def grounded(model, animation):
    """Lifts each leg of a walk or a run just enough for its foot not to go under the ground."""
    poses = kit.animation_json({"a": animation})["animations"]["a"]
    matrices = [(t, kit.bone_matrices(model, kit.pose_from_animation(poses, t)))
                for t in np.linspace(0, animation["length"], 9)]
    for name in ("leg_left", "leg_right"):
        lifts = []
        for t, transforms in matrices:
            m, o = transforms[name]
            low = min((m @ np.array(corner) + o)[1] for c in model.cubes() if c.bone.name == name
                      for corner in np.array(np.meshgrid(*zip(c.frm, c.to))).T.reshape(-1, 3))
            lifts.append((round(float(t), 4), [0, round(max(0.0, -low), 2), 0], S if t else None))
        animation["bones"][name]["position"] = lifts
    return animation


def animations(name, model):
    """The animations of the detailed one, for the bones this one has."""
    anims, _ = fp.animations(name, model)
    for key in ("walk", "run"):
        grounded(model, anims[f"animation.model.{key}"])
    return anims


FLOWERS = {
    # name: (build, sprite folder, texture width, preview scale)
    "wild_sunflower": (wild_sunflower_simple, "tournesol_sauvage", 64, 12),
    "famished_sunflower": (famished_sunflower_simple, "tournesol_affame", 128, 7),
    "demonic_rose": (demonic_rose_simple, "rose_demoniaque", 64, 12),
}


def shots(name):
    """The key poses: (animation, time, label)."""
    found = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.0, "run")]
    for key, (release, _) in fp.RELEASES[name].items():
        before = release - 0.2
        found += [(f"animation.model.{key}", before, f"{key}: before"),
                  (f"animation.model.{key}", release, f"{key}: release")]
    if name == "famished_sunflower":
        found += [("animation.model.spin", 0.6, "spin: whirl"), ("animation.model.spawn", 0.4, "spawn: out of the ground"),
                  ("animation.model.spawn", 2.0, "spawn: snaps its maw")]
    return found


def report(model, anims):
    """The lowest points of idle, walk and run."""
    for key in ("idle", "walk", "run"):
        data = kit.animation_json(anims)["animations"][f"animation.model.{key}"]
        low = min((lowest(model, kit.pose_from_animation(data, t)), t)
                  for t in np.arange(0, data["animation_length"] + 0.001, 0.02))
        print(f"  {key}: lowest point {low[0]:+.2f} units at {low[1]:.2f} s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="some of " + ", ".join(FLOWERS))
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    unknown = [n for n in args.names if n not in FLOWERS]
    if unknown:
        parser.error(f"unknown {unknown}")
    for name in args.names or FLOWERS:
        build, sprite_folder, texture_width, scale = FLOWERS[name]
        model = build()
        anims = animations(name, model)
        height, width = fp.bounds(model)
        shrunk = kit.separate_touching_faces(model)
        model.texture = kit.pack_box_uv_and_paint(model, texture_width)
        print(f"{model.name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {model.texture_size}, "
              f"{len(shrunk)} faces shrunk, {height:.2f} high, {width:.2f} wide")
        report(model, anims)
        if args.preview:
            fam.preview(model, anims, args.preview, model.name, sprite_folder, scale)
            sc.summary(model, anims, args.preview, model.name, shots(name), scale)
        if args.no_export:
            continue
        if (Path(args.models) / f"{model.name}.bbmodel").exists() and not args.force:
            print(f"  {model.name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
            continue
        box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
        fam.export(model, anims, model.name, args.models, box, (box[0], box[1], height / 2))


if __name__ == "__main__":
    main()
