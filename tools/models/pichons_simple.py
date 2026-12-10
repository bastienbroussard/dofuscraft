"""
Simple versions of the five snappers (the Pichons of Dofus 3), in the Minecraft style of the gobball and the piwi: few
big boxes, box UV, one texel per unit. Same size and releases as the detailed ones (pichons.py), whose animations they
play; only the walk and the run of the white one are its own.

One family: a square body with a thin layer on its back, a bulging box for each eye, its pupil painted around the
corner, a stub of a tail ending in a flat fin, two flat side fins, two short legs. What tells each of them apart:
- brown_snapper (Pichon Orange): its yellow trumpet mouth, its spiny dorsal fin, dark spots on orange-red;
- blue_snapper (Pichon Bleu): its long sword nose, its tall sail, eyes ringed with orange;
- white_snapper (Pichon Blanc): a pale whale, a big head with a blowhole on a small body, small teeth, four flippers;
- green_snapper (Pichon Vert): an anglerfish, its lure on a square stalk (it glows, and the two knobs of its back too: a
  glowmask), its underbite with three big teeth;
- kloon_snapper (Pichon Kloune): its fat yellow lips, a cream mask edged with brown, round fins.

Writes, for each (all of them, or the ones named), with <name> like brown_snapper_simple:
- src/client/resources/assets/dofuscraft/geckolib/models/<name>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>.png (and <name>_glowmask.png for what glows)
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>.animation.json: idle, walk, run, swim, attack
  and cast; dive and emerge for the white one
- <models folder>/<name>.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/pichons_simple.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as detailed
import sacarid as sc
import squirrol
from gobball_family import ASSETS, CLEAR, S, noise, rgb

EYE = {"W": rgb("#fdf6e6"), "w": rgb("#dfcfac"), "P": rgb("#1a0f0a"), "S": rgb("#ffffff")}

# light: the top; skin and patch: its two close tones; dark and dark_patch: low down. The letters are the ones of the
# drawings below: R the rays of the fins, F their web, T its edge
BROWN = {
    "light": rgb("#dc4a22"), "skin": rgb("#c93c1c"), "patch": rgb("#be3618"), "dark": rgb("#98260f"),
    "dark_patch": rgb("#8c210c"), "spot": rgb("#7e1c0b"), "leg": rgb("#b8341a"), "foot": rgb("#7c1d0b"),
    "R": rgb("#cf4018"), "F": rgb("#f0941e"), "T": rgb("#f9b03a"),
    "ring": rgb("#f7a823"), "ring_light": rgb("#ffc64a"), "ring_dark": rgb("#cf7c14"), "hole": rgb("#4a1a08"),
    "eye": EYE,
}
BLUE = {
    "light": rgb("#2f9fdc"), "skin": rgb("#2379c6"), "patch": rgb("#1f70ba"), "dark": rgb("#164f90"),
    "dark_patch": rgb("#134684"), "leg": rgb("#2068ae"), "foot": rgb("#123c74"),
    "R": rgb("#1a58a0"), "F": rgb("#3d97e2"), "T": rgb("#62b4f2"), "C": rgb("#d9cda6"),
    "sword_light": rgb("#49b4e6"), "sword": rgb("#2a86cc"), "sword_dark": rgb("#164f90"),
    "eye": dict(EYE, O=rgb("#e0692a")),
}
WHITE = {
    "light": rgb("#fffbe6"), "skin": rgb("#f8eecd"), "patch": rgb("#f1e5bf"), "dark": rgb("#c4a67c"),
    "dark_patch": rgb("#b99a70"), "lip": rgb("#fff9e2"), "leg": rgb("#f3e7c5"), "foot": rgb("#d3bd90"),
    "ring": rgb("#a68a64"), "hole": rgb("#54402d"), "mouth": rgb("#6e5038"), "T": rgb("#ffffff"),
    "eye": dict(EYE, W=rgb("#ffffff"), w=rgb("#c9ad82")),
}
GREEN = {
    "light": rgb("#33b673"), "skin": rgb("#1f9a5e"), "patch": rgb("#1b8f56"), "dark": rgb("#126844"),
    "dark_patch": rgb("#0f5e3d"), "leg": rgb("#1a8050"), "foot": rgb("#0d4f34"),
    "R": rgb("#1f9a5e"), "F": rgb("#a6da3c"), "T": rgb("#c9ee52"),
    "lip": rgb("#c0e645"), "mouth": rgb("#3a1616"), "tooth": rgb("#f8edcf"), "tooth_dark": rgb("#d6c49a"),
    "stalk": rgb("#2bab6b"), "stalk_dark": rgb("#1a8050"),
    "glow": rgb("#aef02c"), "glow_light": rgb("#e6ff8a"), "glow_dark": rgb("#86cc1e"),
    "eye": dict(EYE, W=rgb("#e6dcc2"), w=rgb("#bfb496"), P=rgb("#7d7c66")),
}
KLOON = {
    "light": rgb("#e0602a"), "skin": rgb("#cc4c20"), "patch": rgb("#c1451c"), "dark": rgb("#84260f"),
    "dark_patch": rgb("#78200c"), "cream": rgb("#f8dc94"), "cream_patch": rgb("#f1d085"), "edge": rgb("#5e2a0e"),
    "leg": rgb("#c39a5c"), "foot": rgb("#9a7440"),
    "R": rgb("#a83414"), "F": rgb("#d9541f"), "T": rgb("#6e320f"),
    "lip": rgb("#f9b52e"), "lip_light": rgb("#ffd05a"), "lip_dark": rgb("#d18a1a"), "mouth": rgb("#5a1a0a"),
    "eye": EYE,
}

# an eye unfolded around its front outer corner, from the back of its side to the inside of its front: W its white,
# w the shade below, S the shine, P its pupil, O its iris
BIG_PUPIL = ("WWWWW" "WWWW",
             "WWPPP" "PSWW",
             "WWPPP" "PPWW",
             "WWPPP" "PPWW",
             "wwwww" "wwww")
IRIS = ("WWWWW" "WWWW",
        "WWOOO" "OSWW",
        "WWOOP" "POWW",
        "WWOOO" "OOWW",
        "wwwww" "wwww")
SMALL_PUPIL = ("WWWWW" "WWWW",
               "WWWWS" "SWWW",
               "WWWWP" "PPWW",
               "WWWWP" "PPWW",
               "wwwww" "wwww")

# the upright fins, seen from its right: its front on the right
SPINES = (".....R....",
          ".....R....",
          "..R..RT..R",
          "..RT.RFT.R",
          "..RFTRFFTR",
          "R..RFFRFFR",
          "RTFRFFRFFR",
          "RFFRFFRFFR")
SAIL = (".....R.....",
        "..R..R.....",
        "..RT.RT....",
        "..RFTRFT...",
        "...RFFRFTR.",
        "R.TRFFRFFR.",
        "RTFRFFRFFR.",
        ".RFFRFFRFFR",
        ".RFFRFFRFFR",
        ".RFFRFFRFFR")
LOBES = ("...TTTT..",
         ".TTFFFFT.",
         "TFFFFFFFT",
         "TFFRFFRFT",
         "TTFRFFRFF",
         ".TFRFFRFF")
SPINY_TAIL = ("R.....",
              "RR....",
              "FRR...",
              ".FRR..",
              "R.FFRR",
              "RRRRRR",
              "RRRRRR",
              "R.FFRR",
              ".FRR..",
              "FRR...",
              "RR....",
              "R.....")
CRESCENT = ("R.....",
            "FR....",
            "CFR...",
            "CFRR..",
            ".CFFR.",
            "..CFFR",
            "..CFFR",
            "..CFFR",
            ".CFFR.",
            "CFRR..",
            "CFR...",
            "FR....",
            "R.....")
ROUND_TAIL = ("..TTT.",
              ".TFFFT",
              "TFFFFF",
              "TFFRRF",
              "TTRFFF",
              ".TTFFF",
              ".TTFFF",
              "TTRFFF",
              "TFFRRF",
              "TFFFFF",
              ".TFFFT",
              "..TTT.")
SMALL_TAIL = ("RR...",
              "TRR..",
              "TFRR.",
              ".TFRR",
              "..FRR",
              "..FRR",
              ".TFRR",
              "TFRR.",
              "TRR..",
              "RR...")
# the side fins, seen from its right: they leave its body by their front edge
SPINY_FIN = ("R....",
             "FRR..",
             "FFFRR",
             "RRRRR",
             "FFFRR",
             "FRR..",
             "R....")
PLAIN_FIN = ("RRR..",
             "FFFRR",
             ".FFFR",
             ".FFFR",
             "FFFRR",
             "RRR..")
ROUND_FIN = (".TTT.",
             "TFFFR",
             "TFRRR",
             "TFFFR",
             "TFRRR",
             ".TTT.")
# the lips of the clown fish, its corners down
POUT = ("LLLLLL",
        "LMMMML",
        "MllllM",
        "dddddd")


# --- materials ----------------------------------------------------------------------------------------------------

def inside(ctx):
    """The cell of the model under a texel: the texels of two faces meeting at an edge share theirs."""
    return tuple(int(math.floor(c)) for c in ctx.model - ctx.normal * 0.5)


def skin(p, low=6, marks=None):
    """The skin of a fish, in soft patches: light on top, dark below the height `low`. marks: function(ctx, x, y, z) ->
    a color over it, or None."""

    def paint(ctx):
        x, y, z = inside(ctx)
        mark = marks and marks(ctx, x, y, z)
        if mark:
            return mark
        patch = noise(x // 3, y // 2, z // 3, 5) > 0.6
        if y < low:
            return p["dark_patch" if patch else "dark"]
        if ctx.normal[1] > 0.5:
            return p["skin" if patch else "light"]
        return p["patch" if patch else "skin"]

    return paint


def drawn(p, rows):
    """A drawing cut out of a face, one letter per texel, the dots left clear."""

    def paint(ctx):
        key = rows[ctx.j][ctx.i]
        return CLEAR if key == "." else p[key]

    return paint


def eye(p, rows, hide):
    """An eye on its box: drawn on its front and on its outer side, the skin on the other faces."""

    def paint(ctx):
        outer = "east" if ctx.cube.frm[0] > 0 else "west"
        if ctx.face == outer:
            depth = ctx.i if outer == "west" else ctx.w - 1 - ctx.i
            return p["eye"][rows[ctx.j][4 - depth]]
        if ctx.face == "north":
            return p["eye"][rows[ctx.j][5 + (ctx.i if outer == "east" else ctx.w - 1 - ctx.i)]]
        return hide(ctx)

    return paint


def leg(p):
    return lambda ctx: p["foot"] if inside(ctx)[1] < 1 else p["leg"]


def glow(p):
    """What glows: lighter in the middle of its faces."""

    def paint(ctx):
        if ctx.face == "down":
            return p["glow_dark"]
        edge = ctx.i in (0, ctx.w - 1) or ctx.j in (0, ctx.h - 1)
        return p["glow" if edge else "glow_light"]

    return paint


# --- the family ---------------------------------------------------------------------------------------------------

def upright(model, bone, z, y, p, rows, name, x=0.0, turn=0):
    """A flat fin standing along the body: its front at z, its base at y, turned out around its front edge."""
    width, height = len(rows[0]), len(rows)
    model.cube(bone, (x, y, z), (x, y + height, z + width), drawn(p, rows), name=name, rotation=(0, turn, 0),
               origin=(x, y, z))


def eyes(model, body, p, rows, hide, y, z):
    for side in (-1, 1):
        model.cube(body, (side * 3, y, z), (side * 7, y + 5, z + 5), eye(p, rows, hide), name="eye")


def fish(name, p, pupil, tail, fin, dorsal=None, dorsal_z=-3, low=6, marks=None, tail_y=2):
    """What the four fish share: the body, its eyes, its tail, its fins and its legs. Their mouths are their own."""
    model = kit.Model(f"{name}_simple")
    root = model.bone(model.name, (0, 0, 0))
    body = model.bone("body", (0, 6, 0), root)
    hide = skin(p, low, marks)
    model.cube(body, (-5, 3, -4), (5, 13, 6), hide, name="body")
    model.cube(body, (-4, 13, -3), (4, 14, 5), hide, name="back")
    eyes(model, body, p, pupil, hide, 7, -5)
    if dorsal:
        upright(model, model.bone("dorsal", (0, 13, 0), body), dorsal_z, 13, p, dorsal, "dorsal")
    for bone_name, side in (("fin_left", -1), ("fin_right", 1)):
        bone = model.bone(bone_name, (side * 5, 6, 1), body)
        upright(model, bone, 1, 3, p, fin, bone_name, side * 5, side * 50)
    stem = model.bone("tail", (0, 8, 5), body)
    model.cube(stem, (-2, 6, 5), (2, 10, 8), hide, name="tail")
    upright(model, stem, 7, tail_y, p, tail, "tail_fin")
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 2.5, 4, 0.5), body)
        model.cube(bone, (side * 2.5 - 1.5, 0, -1), (side * 2.5 + 1.5, 4, 2), leg(p), name=bone_name)
    return model, body, hide


def brown_snapper():
    p = BROWN
    spots = ((0, 11, -4, 2.2), (-3, 14, 1, 1.9), (3, 14, 4, 2.2), (5, 11, 4, 1.8), (5, 8, 1, 1.6), (-5, 10, 4, 2.2),
             (-5, 7, 2, 1.5), (-3, 11, 6, 1.8), (3, 8, 6, 2.2))

    def marks(ctx, x, y, z):
        near = any(math.dist((x + 0.5, y + 0.5, z + 0.5), spot[:3]) < spot[3] for spot in spots)
        return p["spot"] if near else None

    model, body, hide = fish("brown_snapper", p, BIG_PUPIL, SPINY_TAIL, SPINY_FIN, SPINES, marks=marks, tail_y=3)

    def ring(ctx):
        """The end of the trumpet: a hole in a thick ring."""
        if ctx.face == "north":
            across, up = abs(ctx.model[0]), ctx.model[1] - 7
            if max(across, abs(up)) < 1:
                return p["hole"]
            if max(across, abs(up)) < 2:
                return p["ring_dark"]
            return p["ring_light" if up > 2 else "ring"]
        return p["ring_light"] if ctx.face == "up" else p["ring_dark"] if ctx.face == "down" else p["ring"]

    mouth = model.bone("mouth", (0, 7, -4), body)
    model.cube(mouth, (-2, 5, -6), (2, 9, -3), hide, name="snout")
    model.cube(mouth, (-3, 4, -8), (3, 10, -6), ring, name="trumpet")
    return model


def blue_snapper():
    p = BLUE
    model, body, hide = fish("blue_snapper", p, IRIS, CRESCENT, PLAIN_FIN, SAIL, -4)
    sword = fp.lit(p["sword_light"], p["sword"], p["sword_dark"])
    mouth = model.bone("mouth", (0, 7, -4), body)
    model.cube(mouth, (-2, 5, -7), (2, 9, -3), sword, name="nose")
    model.cube(mouth, (-1, 6, -14), (1, 8, -7), sword, name="sword")
    model.cube(mouth, (-0.5, 6.5, -19), (0.5, 7.5, -14), sword, name="sword_tip")
    return model


def green_snapper():
    p = GREEN

    def marks(ctx, x, y, z):
        # the dark of its mouth, behind its teeth
        return p["mouth"] if ctx.face == "north" and z == -4 and 6 <= y < 8 and abs(ctx.model[0]) < 3 else None

    model, body, hide = fish("green_snapper", p, BIG_PUPIL, SMALL_TAIL, PLAIN_FIN, marks=marks, tail_y=3)
    # its big lower jaw, three teeth up
    mouth = model.bone("mouth", (0, 6, -3), body)
    jaw = lambda ctx: p["mouth"] if ctx.face == "up" else p["lip"] if inside(ctx)[1] == 5 else hide(ctx)
    model.cube(mouth, (-4, 3, -7), (4, 6, -3), jaw, name="jaw")
    tooth = lambda ctx: p["tooth_dark"] if inside(ctx)[1] < 6 else p["tooth"]
    for x, height in ((-3.5, 2), (-0.5, 3), (2.5, 4)):
        model.cube(mouth, (x, 5, -7.5), (x + 1, 6 + height, -6.5), tooth, name="tooth")
    # its lure: a square stalk over its head, the lamp hanging at its end
    lure = model.bone("lure", (0, 12, -1), body)
    stalk = fp.lit(p["stalk"], p["stalk"], p["stalk_dark"])
    model.cube(lure, (-0.5, 12, -1.5), (0.5, 23, -0.5), stalk, name="stalk")
    model.cube(lure, (-0.5, 22, -12.5), (0.5, 23, -1.5), stalk, name="stalk")
    model.cube(lure, (-0.5, 18, -12.5), (0.5, 22, -11.5), stalk, name="stalk")
    model.cube(lure, (-2, 14.5, -14), (2, 18.5, -10), glow(p), name="lamp", glow=True)
    for y, z in ((13, 4), (9, 6)):
        model.cube(body, (-1, y, z), (1, y + 2, z + 2), glow(p), name="knob", glow=True)
    return model


def kloon_snapper():
    p = KLOON

    def marks(ctx, x, y, z):
        """A cream mask on its forehead, edged with brown, and a cream patch on each side of its back."""
        across = int(abs(ctx.model[0] - ctx.normal[0] * 0.5))
        if z < 2:
            # lower and further back in the middle
            point = 1 if across < 2 else 0
            depth = min(y - 11 + point, 3 - across, point - z)
            if depth == 0:
                return p["edge"]
        else:
            depth = 2.8 - math.dist((across, y, z), (5, 9, 5))
        if depth < 0:
            return None
        return p["cream_patch" if noise(x // 2, y // 2, z // 2, 3) > 0.6 else "cream"]

    model, body, hide = fish("kloon_snapper", p, BIG_PUPIL, ROUND_TAIL, ROUND_FIN, LOBES, -2, marks=marks)
    # its fat lips, pouting
    mouth = model.bone("mouth", (0, 7, -4), body)
    lips = lambda ctx: p[{"L": "lip_light", "l": "lip", "d": "lip_dark", "M": "mouth"}[POUT[ctx.j][ctx.i]]] \
        if ctx.face == "north" else p["lip_light" if ctx.face == "up" else "lip_dark" if ctx.face == "down" else "lip"]
    model.cube(mouth, (-3, 5, -7), (3, 9, -4), lips, name="lips")
    return model


def white_snapper():
    p = WHITE
    model = kit.Model("white_snapper_simple")
    root = model.bone(model.name, (0, 0, 0))
    body = model.bone("body", (0, 6, 0), root)
    hide = skin(p, 6)

    def head(ctx):
        x, y, z = inside(ctx)
        if ctx.face == "up" and y == 16:
            along, across = abs(ctx.model[0]), abs(ctx.model[2] + 1)
            if along < 3 and across < 2:
                return p["hole" if along < 2 and across < 1 else "ring"]
        if ctx.face == "north" and y == 7:
            return p["lip"]
        return hide(ctx)

    chest = lambda ctx: p["mouth"] if ctx.face == "north" and inside(ctx)[1] >= 5 else hide(ctx)
    model.cube(body, (-5, 1, -5), (5, 7, 5), chest, name="body")
    model.cube(body, (-6, 7, -6), (6, 16, 5), head, name="head")
    model.cube(body, (-5, 16, -5), (5, 17, 4), head, name="head_top")
    model.cube(body, (-5, 7, -7), (5, 15, -6), head, name="head_front")
    model.cube(body, (-5, 8, 5), (5, 15, 6), hide, name="head_back")
    for side in (-1, 1):
        model.cube(body, (side * 6, 8, -5), (side * 7, 15, 4), hide, name="head_side")
    for side in (-1, 1):
        model.cube(body, (side * 4, 6, -8), (side * 8, 11, -3), eye(p, SMALL_PUPIL, hide), name="eye")
    model.cube(body, (-4, 5, -6), (4, 7, -6), drawn(p, ("T.TT.T.T", "T..T...T")), name="teeth")
    mouth = model.bone("mouth", (0, 4, -5), body)
    model.cube(mouth, (-4, 2, -6), (4, 4, -4), hide, name="jaw")
    # two flippers flat on the ground in front, turned out, and two small feet behind
    flipper = lambda ctx: p["foot"] if ctx.local[2] < -9 else p["leg"]
    for side_name, side in (("left", -1), ("right", 1)):
        origin = (side * 3, 0.5, -2)
        bone = model.bone(f"leg_front_{side_name}", origin, body)
        model.cube(bone, (side * 3 - 1.5, 0, -10), (side * 3 + 1.5, 1, -2), flipper, rotation=(0, side * -40, 0),
                   origin=origin, name="flipper")
        bone = model.bone(f"leg_back_{side_name}", (side * 4, 1, 3), body)
        model.cube(bone, (side * 4 - 1.5, 0, 1.5), (side * 4 + 1.5, 2, 5.5), leg(p), name="foot")
    # its tail, the two halves of its fluke spread
    tail = model.bone("tail", (0, 3, 5), body)
    model.cube(tail, (-1.5, 2, 4), (1.5, 4, 9), hide, name="tail")
    for side in (-1, 1):
        model.cube(tail, (-1.5, 2.5, 8), (1.5, 3.5, 14), lambda ctx: p["leg"], rotation=(0, side * 50, 0),
                   origin=(0, 3, 8), name="fluke")
    return model


BUILDS = {"brown_snapper": brown_snapper, "blue_snapper": blue_snapper, "white_snapper": white_snapper,
          "green_snapper": green_snapper, "kloon_snapper": kloon_snapper}


# --- animations ---------------------------------------------------------------------------------------------------

def crawl(length, row, lift, low):
    """The whale crawling on its belly: each front flipper reaches forward lifted, then pulls back flat on the ground,
    the small foot opposite to it stepping with it. row: the degrees it sweeps on each side; lift: how much it rises;
    low: its tilt on the ground, that of the body taken back."""
    # (reach forward, lift) at each quarter of the period, from the middle of the stroke in the air
    stroke = ((0, 1), (1, 0), (0, 0), (-1, 0))
    bones = {}
    for flipper, foot, side, late in (("left", "right", 1, 0), ("right", "left", -1, 2)):
        keys = [(k * length / 4, *stroke[(k + late) % 4], S if k else None) for k in range(5)]
        bones[f"leg_front_{flipper}"] = {"rotation": [(t, [-low - lift * up, side * row * reach, 0], easing)
                                                      for t, reach, up, easing in keys]}
        bones[f"leg_back_{foot}"] = {"position": [(t, [0, lift * up / 12, -reach], easing)
                                                  for t, reach, up, easing in keys]}
    return bones


def animations(name, model):
    """The animations of the detailed snapper, those of the bones it has; the whale crawls in its own way, its flippers
    flat instead of digging in the ground."""
    anims, poses = detailed.animations(name, model)
    if name == "white_snapper":
        for key, stroke in (("walk", (22, 14, 2)), ("run", (30, 16, 5))):
            animation = anims[f"animation.model.{key}"]
            animation["bones"].update(crawl(animation["length"], *stroke))
    return {key: fp.only(model, animation) for key, animation in anims.items()}, poses


# for each, where its spell leaves from at the release of its attack: the point of the simple one, of the detailed one
RELEASE_POINTS = {
    "brown_snapper": (detailed.SPIT_RELEASE, "mouth", (0, 7, -8), (0, 7, -7)),
    "blue_snapper": (detailed.THRUST_RELEASE, "mouth", (0, 7, -19), (0, 7, -19)),
    "white_snapper": (detailed.PUFF_RELEASE, "body", (0, 6, -7), (0, 5, -7)),
    "green_snapper": (detailed.STRIKE_RELEASE, "lure", (0, 16.5, -12), None),
    "kloon_snapper": (detailed.SPIT_RELEASE, "mouth", (0, 7, -7), (0, 7, -8)),
}


def report(name, model, anims):
    """Where its attack leaves from, beside the detailed one, and how low it goes in each animation."""
    time, bone, point, before = RELEASE_POINTS[name]
    old = detailed.SNAPPERS[name][0]()
    if before is None:
        lamp = next(c for c in old.cubes() if c.name == "bulb")
        before = tuple((np.array(lamp.frm) + np.array(lamp.to)) / 2)
    old_anims = detailed.animations(name, old)[0]
    places = []
    for m, a, at in ((model, anims, point), (old, old_anims, before)):
        pose = kit.pose_from_animation(kit.animation_json(a)["animations"]["animation.model.attack"], time)
        matrix, offset = kit.bone_matrices(m, pose)[bone]
        places.append((matrix @ np.array(at, dtype=float) + offset) / 16)
    print("  attack leaves from y {:.2f}, {:.2f} forward (blocks); the detailed one y {:.2f}, {:.2f} forward".format(
        places[0][1], -places[0][2], places[1][1], -places[1][2]))
    for key, animation in kit.animation_json(anims)["animations"].items():
        times = np.arange(0, animation["animation_length"] + 0.001, 0.02)
        low = [min((squirrol.lowest(m, kit.pose_from_animation(animation if m is model else
                                                               kit.animation_json(old_anims)["animations"][key], t)), t)
                   for t in times) for m in (model, old)]
        same = old_anims[key]["length"] == anims[key]["length"] and old_anims[key]["loop"] == anims[key]["loop"]
        print(f"  {key}: lowest {low[0][0]:+.2f} at {low[0][1]:.2f} s (detailed {low[1][0]:+.2f})"
              + ("" if same else " LENGTH OR LOOP CHANGED"))
    if set(old_anims) != set(anims):
        print("  MISSING ANIMATIONS", set(old_anims) ^ set(anims))


def shots(name):
    """The key poses of its sheet: (animation, time, label)."""
    a = "animation.model."
    time = RELEASE_POINTS[name][0]
    result = [(a + "walk", 0.0, "walk"), (a + "run", 0.0, "run"), (a + "swim", 0.2, "swim"),
              (a + "attack", 0.25, "attack: draws back"), (a + "attack", time, "attack (release)")]
    if name == "white_snapper":
        return result + [(a + "dive", 0.45, "dive: hop"), (a + "dive", 0.75, "dive: into the sand"),
                         (a + "emerge", 0.35, "emerge")]
    cast = detailed.CLOWN_RELEASE if name == "kloon_snapper" else detailed.CAST_RELEASE
    return result + [(a + "cast", cast - 0.25, "cast: rises"), (a + "cast", cast, "cast (release)"),
                     (a + "cast", cast + 0.3, "cast: holds")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="some of " + ", ".join(BUILDS))
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    names = [n.removesuffix("_simple") for n in args.names] or list(BUILDS)
    unknown = [n for n in names if n not in BUILDS]
    if unknown:
        parser.error(f"unknown {unknown}")
    fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/pichons")
    for name in names:
        model = BUILDS[name]()
        anims, poses = animations(name, model)
        shrunk = kit.separate_touching_faces(model)
        model.texture = kit.pack_box_uv_and_paint(model, 64)
        mask = detailed.glowmask(model)
        print(f"{model.name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {model.texture_size}, "
              f"{len(shrunk)} faces shrunk" + (", glowmask" if mask else ""))
        report(name, model, anims)
        if args.preview:
            fam.preview(model, anims, args.preview, model.name, detailed.SNAPPERS[name][1], 14, attack_poses=poses)
            sc.summary(model, anims, args.preview, model.name, shots(name), 12)
        if args.no_export:
            continue
        if (Path(args.models) / f"{model.name}.bbmodel").exists() and not args.force:
            print(f"  {model.name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to "
                  "overwrite)")
            continue
        tall = 1.6 if name in ("green_snapper", "blue_snapper") else 1.2
        fam.export(model, anims, model.name, args.models, (1.5, tall, (0, 0.5, 0)), (1.5, tall, 0.5))
        if mask:
            mask.save(ASSETS / f"textures/entity/mob/{model.name}_glowmask.png")


if __name__ == "__main__":
    main()
