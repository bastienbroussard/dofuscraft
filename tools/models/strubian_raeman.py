"""
The strubian raeman (Ramane Strubien of Dofus 3, monster 3205, bone 437), the shaman of the rats of the sewers of
Astrub, made after its Dofus 3 sprites (dofus-tools/monstres/egouts_astrub/ramane_strubien) in the Minecraft style of
the gobball and of the piwi: few big boxes, axis aligned, its face painted flat, two or three close tones per material.

What tells it apart: its mane of purple hair, two boxes with their lower edges cut in big teeth and a fan of square
spikes thrown up and back; the yellow skull of a rodent worn on its forehead; under it its own face, yellow eyes ringed
with black on each side of a long grey snout with a purple nose and big incisors; and its staff, taller than it, a
spiral carved on its knob. The staff moves on its own: the arm reaches for it and stretches as needed (see hold()).

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/strubian_raeman.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/strubian_raeman.png
- src/client/resources/assets/dofuscraft/geckolib/animations/strubian_raeman.animation.json: idle, walk, run,
  roblochon (Roblochon ancestral) and emmental (Trou d'Emmental)
- <models folder>/strubian_raeman.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/strubian_raeman.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import miliboowolf as mil
import model_kit as kit
import pichons as pc
import prespic as pre
import sacarid as sc
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/egouts_astrub")

NAME = "strubian_raeman"
only, swing, keys, both = fp.only, pc.swing, fp.keys, pre.both

P = {
    "fur_light": rgb("#5e4a36"), "fur": rgb("#503e2d"), "fur_dark": rgb("#42342a"),
    "belly_light": rgb("#e6dbc4"), "belly": rgb("#ded2ba"), "belly_shade": rgb("#a2968a"),
    "grey_light": rgb("#d8d8cc"), "grey": rgb("#c4c0b2"), "grey_dark": rgb("#948a78"), "cheek": rgb("#847866"),
    "ring": rgb("#17120e"), "eye": rgb("#fcfcb4"), "eye_shade": rgb("#e2dc88"), "pupil": rgb("#241e12"),
    "bone_light": rgb("#fffdc4"), "bone": rgb("#f6f4a4"), "bone_dark": rgb("#d0ca68"), "hole": rgb("#30301e"),
    "tooth": rgb("#fbf8ec"), "tooth_shade": rgb("#d8d2c6"), "mouth": rgb("#3a1612"), "tongue": rgb("#b8482c"),
    "thigh": rgb("#6a543e"),
    "purple": rgb("#8a3c72"), "purple_dark": rgb("#6a2a56"),
    "ear": rgb("#e8a070"), "ear_shade": rgb("#d07a58"), "ear_back": rgb("#3c1c30"),
    "wood_light": rgb("#8e5e3e"), "wood": rgb("#784e30"), "wood_dark": rgb("#5e3a24"), "carved": rgb("#a87850"),
    # its hair: (light, base, dark, tips)
    "mane": (rgb("#94427c"), rgb("#7c3468"), rgb("#602448"), rgb("#a6508c")),
    "nape": (rgb("#6a2a52"), rgb("#5a2246"), rgb("#481e36"), rgb("#8a3c72")),
}


# --- materials ----------------------------------------------------------------------------------------------------

def spike(colors):
    """A square spike of its mane, lying backward, its end lighter."""
    light, base, dark, tip = colors

    def paint(ctx):
        left = ctx.cube.to[2] - ctx.local[2]
        if left < 2 or ctx.face == "south":
            return tip
        return dark if ctx.face == "down" else light if ctx.face == "up" else base

    return paint


# half of its belly, from its side to its middle, top row first: F its fur, S the cream in the shade of its head
BELLY = ["FSSS", "FSSS", "FSSS", "FCCC", "FCCC", "FCCC", "FCCC", "FCCC", "FFCC", "FFFF"]


def body(ctx):
    fur = pre.patches(P["fur_light"], P["fur"], P["fur_dark"])
    if ctx.face == "north":
        row, column = int(ctx.cube.to[1] - ctx.local[1]), int(ctx.local[0] - ctx.cube.frm[0])
        key = BELLY[min(row, len(BELLY) - 1)][min(column, 7 - column)]
        if key != "F":
            x, y, z = cell(ctx)
            light = noise(x // 2, y // 2, 0, 3) > 0.5
            return P["belly_shade"] if key == "S" else P["belly_light"] if light else P["belly"]
    return fur(ctx)


# half of its face, from its side to its middle, top row first: H its hair, G its grey brow, K the ring of its eye,
# y, Y its eye, W a light in it, P its pupil, C its cheek, B its fur, M its mouth behind its jaw. Its eyes turn round
# its head
FACE = ["GGGGG", "KKKKG", "yyyKG", "YWPKG", "YYPKC", "YYYKC", "KKKMM"]
# a side of its head, from its front
SIDE = ["GGHH", "KKKH", "yyKB", "YYKB", "YYKB", "YYKB", "KKKB"]


def face(ctx):
    c, fur = ctx.cube, pre.patches(P["fur_light"], P["fur"], P["fur_dark"])
    colors = {"H": P["mane"][2], "G": P["grey_dark"], "K": P["ring"], "y": P["eye_shade"], "Y": P["eye"],
              "P": P["pupil"], "W": P["tooth"], "C": P["cheek"], "B": None, "M": P["mouth"]}
    row = int(c.to[1] - ctx.local[1])
    key = "B"
    if ctx.face == "north":
        column = int(ctx.local[0] - c.frm[0])
        key = FACE[row][min(column, 9 - column)]
    elif ctx.face in ("east", "west"):
        key = SIDE[row][min(3, int(ctx.local[2] - c.frm[2]))]
    return colors[key] or fur(ctx)


def eyes_wide(ctx):
    """Its eyes wide open: a plane in front of its face."""
    rows = ["KKKK", "YYYK", "YYYK", "YPYK", "YYYK", "YYYK", "KKKK"]
    column = int(ctx.local[0] - ctx.cube.frm[0])
    column = min(column, 9 - column)
    return CLEAR if column > 3 else {"K": P["ring"], "Y": P["eye"], "P": P["pupil"]}[rows[ctx.j][column]]


def snout(ctx):
    if ctx.face == "down":
        return P["mouth"]
    row = int(ctx.cube.to[1] - ctx.local[1])
    if ctx.face == "up" or row == 0:
        return P["grey_light"]
    return P["grey"] if row == 1 else P["grey_dark"]


def jaw(ctx):
    if ctx.face == "up":
        return P["tongue"] if abs(ctx.local[0]) < 1 else P["mouth"]
    return P["grey_dark"]


# a half of the tufts of its grey brow, from its middle to its tip, top row first: L, G light and darker
BROW = ["....LL", "..LLLL", ".LLLLG", "LLLGG.", "GGGG.."]


def brow(ctx):
    """The tufts of grey hair over its eyes: a plane behind the skull."""
    column = int(abs(ctx.local[0]))
    key = BROW[ctx.j][column]
    return CLEAR if key == "." else P["grey_light"] if key == "L" else P["belly_shade"]


SKULL = ["bBBBBBb", "BHHBHHB", "BHHBHHB", "bHHBHHb", "bbBBBbb"]


def skull(ctx):
    """The skull it wears: big holes for its eyes."""
    c = ctx.cube
    if ctx.face == "north":
        key = SKULL[int(c.to[1] - ctx.local[1])][int(ctx.local[0] - c.frm[0])]
        return P["hole"] if key == "H" else P["bone_light"] if key == "B" else P["bone"]
    return P["bone_light"] if ctx.face == "up" else P["bone_dark"]


def skull_nose(ctx):
    c = ctx.cube
    if ctx.face == "north":
        row, column = int(c.to[1] - ctx.local[1]), int(ctx.local[0] - c.frm[0])
        return P["hole"] if row == 0 and column in (1, 2) else P["bone"]
    return P["bone_light"] if ctx.face == "up" else P["bone_dark"]


# its ear, from its head to its tip, top row first: D its dark edge, E, e its inside
EAR = ["........D",
       "......DDD",
       ".....DDED",
       "....DDEED",
       "...DDEEED",
       "..DDEEEED",
       ".DDeEEED.",
       "DDeeEEED.",
       "DeeeEED..",
       "DDeeDD..."]


def ear(side):
    """A thin ear pointing up and outward, orange in front with a dark rim, dark behind."""
    def paint(ctx):
        if ctx.face not in ("north", "south"):
            return CLEAR
        column = int(ctx.local[0] - ctx.cube.frm[0]) if side > 0 else int(ctx.cube.to[0] - ctx.local[0])
        key = EAR[int(ctx.cube.to[1] - ctx.local[1])][column]
        if key == ".":
            return CLEAR
        return P["ear_back"] if key == "D" or ctx.face == "south" else P["ear"] if key == "E" else P["ear_shade"]

    return paint


def limb(ctx):
    """An arm lying forward, its hand purple."""
    if ctx.local[2] - ctx.cube.frm[2] < 1:
        return P["purple"]
    return P["fur"] if ctx.normal[1] > -0.5 else P["fur_dark"]


def tail(ctx):
    """Purple rings, thin darker lines between them."""
    if int(ctx.local[2] - ctx.cube.frm[2]) % 3 == 2:
        return P["nape"][2]
    return P["purple_dark"] if ctx.face != "up" else P["purple"]


def stick(ctx):
    x, y, z = cell(ctx)
    return P["wood_dark"] if ctx.face == "down" or noise(x, y // 3, z, 4) > 0.7 else P["wood"]


SPIRAL = ["......",
          ".oooo.",
          ".o..o.",
          ".o.oo.",
          ".o....",
          "......"]


def knob(ctx):
    """Its wooden knob, a spiral carved on its sides."""
    if abs(ctx.normal[1]) < 0.5:
        if SPIRAL[ctx.j][ctx.i] == "o":
            return P["carved"]
        return P["wood_dark"] if ctx.j == ctx.h - 1 else P["wood"]
    return P["wood_light"] if ctx.normal[1] > 0 else P["wood_dark"]


# --- the model ----------------------------------------------------------------------------------------------------

STAFF = (-8, 0, -5)     # the foot of its staff
GRIP = 9.0              # how high its hand holds it
SHOULDER = (-5, 9, 1)
ARM = 6.0               # the length of its left arm, forward


def build():
    model, root = fp.frame(NAME)
    for name, x in (("leg_left", -3), ("leg_right", 3)):
        bone = model.bone(name, (x, 4, 0), root)
        model.cube(bone, (x - 2, 1, -2), (x + 2, 5, 3), pre.patches(P["thigh"], P["thigh"], P["fur"], 3), name="thigh")
        model.cube(bone, (x - 1.5, 0, -5), (x + 1.5, 1, 1),
                   lambda ctx: P["purple"] if ctx.face == "up" else P["purple_dark"], name="foot")

    trunk = model.bone("body", (0, 2, 1), root)
    model.cube(trunk, (-4, 2, -3), (4, 12, 4), body, name="body")
    bone = model.bone("tail", (0, 3, 4), trunk, rotation=(-12, 0, 0))
    model.cube(bone, (-1, 2, 3), (1, 4, 12), tail, name="tail")
    bone = model.bone("arm_right", (4, 9, -1), trunk)
    model.cube(bone, (3, 7, -5), (5, 9, 0), limb, name="arm_right")
    bone = model.bone("arm_left", SHOULDER, trunk)
    x, y, z = SHOULDER
    model.cube(bone, (x - 1, y - 1, z - ARM), (x + 1, y + 1, z), limb, name="arm_left")

    head = model.bone("head", (0, 11, 0), trunk)
    model.cube(head, (-5, 10, -5), (5, 17, 2), face, name="head")
    # its snout, leaning down
    bone = model.bone("snout", (0, 12, -5), head, rotation=(-14, 0, 0))
    model.cube(bone, (-2, 10, -10), (2, 13, -4), snout, name="snout")
    model.cube(bone, (-1, 10, -12), (1, 12, -10), lambda ctx: P["purple_dark"] if ctx.face == "down" else P["purple"],
               name="nose")
    model.cube(bone, (-1, 7, -10.5), (1, 10, -9.5), lambda ctx: P["tooth_shade"] if ctx.j == 2 else P["tooth"],
               name="incisors")
    bone = model.bone("jaw", (0, 10, -5), head, rotation=(-14, 0, 0))
    model.cube(bone, (-2, 9, -9), (2, 10, -4), jaw, name="jaw")
    bone = model.bone("eyes_wide", (0, 13.5, -4.5), head)
    model.cube(bone, (-5, 10, -4.5), (5, 17, -4.5), eyes_wide, name="eyes_wide")
    for name, side in (("ear_left", -1), ("ear_right", 1)):
        bone = model.bone(name, (side * 5, 14, -3), head, rotation=(0, -side * 28, 0))
        model.cube(bone, (side * 4, 12, -4), (side * 13, 22, -3), ear(side), inflate=-0.45, name="ear")

    model.cube(head, (-6, 15, -5.5), (6, 20, -5.5), brow, name="brow")
    bone = model.bone("skull", (0, 16, -4), head)
    model.cube(bone, (-3.5, 16, -6), (3.5, 21, -2), skull, name="skull")
    model.cube(bone, (-2, 15, -7), (2, 17, -4), skull_nose, name="skull_nose")

    mane = model.bone("mane", (0, 16, 0), head)
    model.cube(mane, (-5.5, 13, -2), (5.5, 19, 5), pre.quills(P["mane"]), name="mane")
    model.cube(mane, (-4.5, 8, 2), (4.5, 16, 6), pre.quills(P["nape"]), name="nape")
    # its spikes, thrown up and back: where they leave from, their length, how they rise and spread
    for (x, y, z), length, up, out in (
            ((-4.2, 17, 0), 8, 8, 30), ((4.2, 17, 0), 8, 8, 30),
            ((-1.7, 17.5, 1), 8, 22, 10), ((1.7, 17.5, 1), 8, 22, 10),
            ((-3, 14.5, 4), 7, 10, 22), ((3, 14.5, 4), 7, 10, 22), ((0, 12.5, 4), 8, 0, 0)):
        model.cube(mane, (x - 1, y - 1, z), (x + 1, y + 1, z + length), spike(P["mane"]),
                   rotation=(-up, math.copysign(out, x), 0), origin=(x, y, z), name="spike")

    x, y, z = STAFF
    staff = model.bone("staff", STAFF, root)
    model.cube(staff, (x - 1, 0, z - 1), (x + 1, 22, z + 1), stick, name="stick")
    for height in (5, 15):
        model.cube(staff, (x - 1.5, height, z - 1.5), (x + 1.5, height + 2, z + 1.5),
                   lambda ctx: P["wood_light"] if ctx.face == "up" else P["wood"], name="knot")
    model.cube(staff, (x - 3, 22, z - 3), (x + 3, 28, z + 3), knob, name="knob")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back), -x raises it; positions: -z forward

# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {"roblochon": (0.6, 1.6), "emmental": (0.5, 1.4)}


def hold(model, anim, frames):
    """Keyframes of its staff and of the arm holding it: frames of (time, where the foot of the staff goes from its
    rest, how it leans (x: its top forward, z: its top to its right), how high the hand holds it, easing). The keys
    of the body must already be in the animation: the arm turns and stretches to reach the staff."""
    channels = {"staff": {"position": [], "rotation": []}, "arm_left": {"rotation": [], "scale": []}}
    for t, (x, y, z), (lean, tilt), grip, easing in frames:
        t = round(t, 4)
        channels["staff"]["position"].append((t, [x, y, z], easing))
        channels["staff"]["rotation"].append((t, [lean, 0, tilt], easing))
        hand = np.array(STAFF) + [-x, y, z] + kit.euler_matrix(-lean, 0, tilt) @ np.array([0, grip, 0])
        pose = {b: {c: kit.sample_channel({str(k[0]): k[1] for k in v}, t) for c, v in cs.items()}
                for b, cs in anim["bones"].items() if b == "body"}
        m, o = kit.bone_matrices(model, pose)["body"]
        to = np.linalg.inv(m) @ (hand - o) - np.array(SHOULDER)
        size = float(np.linalg.norm(to))
        yaw, pitch = math.degrees(math.atan2(to[0], -to[2])), math.degrees(math.asin(to[1] / size))
        channels["arm_left"]["rotation"].append((t, [round(-pitch, 2), round(yaw, 2), 0], easing))
        channels["arm_left"]["scale"].append((t, [1.5, 1.5, round((size + 1.5) / ARM, 3)], easing))
    anim["bones"].update(channels)
    return anim


def idle(model, length=3.2):
    """It breathes and sways, its staff following, its ears twitching, its tail wagging slowly."""
    L = length
    anim = only(model, {"length": L, "loop": "loop", "bones": {
        "body": {"position": keys((0, [0, 0, 0]), (L / 2, [0, -0.3, 0]), (L, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (L * 0.25, [0, 0, 2]), (L / 2, [2, 0, 0]), (L * 0.75, [0, 0, -2]),
                                  (L, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (L * 0.2, [-2, 6, 2]), (L * 0.42, [-2, 6, 2]),
                                  (L * 0.6, [4, -10, -2]), (L * 0.8, [4, -10, -2]), (L, [0, 0, 0]))},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (L * 0.28, [0, 0, 0]), (L * 0.33, [0, 20, 10]),
                                      (L * 0.38, [0, 0, 0]), (L * 0.43, [0, 20, 10]), (L * 0.5, [0, 0, 0]),
                                      (L, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (L * 0.66, [0, 0, 0]), (L * 0.71, [0, -20, -10]),
                                       (L * 0.78, [0, 0, 0]), (L, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (L * 0.62, [0, 0, 0]), (L * 0.67, [14, 0, 0]), (L * 0.72, [0, 0, 0]),
                                 (L * 0.77, [14, 0, 0]), (L * 0.82, [0, 0, 0]), (L, [0, 0, 0]))},
        "tail": {"rotation": swing(L, 12, axis=1)},
        "arm_right": {"rotation": swing(L, 7)},
    }})
    return hold(model, anim, [(0, (0, 0, 0), (0, 0), GRIP, None), (L * 0.25, (0, 0, 0), (1, 3), GRIP, S),
                              (L / 2, (0, 0, 0), (3, 0), GRIP, S), (L * 0.75, (0, 0, 0), (1, -2), GRIP, S),
                              (L, (0, 0, 0), (0, 0), GRIP, S)])


def steps(model, length, amount, lift, shift=0.0, planted=0.5, beats=8):
    """Its legs swinging back and forth by `amount` degrees: a foot pushes on the ground for `planted` of the step, its
    lowest corner on it, then swings forward, `lift` high. With a `shift` of a quarter, its legs are apart when its body
    is at its highest: it leaps."""
    bones = {}
    for name, start in (("leg_left", 0), ("leg_right", 0.5)):
        bone = next(b for b in model.bones if b.name == name)
        corners = np.array([(0, y, z) for c in bone.cubes for y in (c.frm[1], c.to[1]) for z in (c.frm[2], c.to[2])])
        rotation, position = [], []
        for k in range(beats + 1):
            phase = (k / beats + start + shift) % 1
            on_ground = phase <= planted
            part = phase / planted if on_ground else (phase - planted) / (1 - planted)
            angle = -amount * math.cos(math.pi * part) * (1 if on_ground else -1)
            low = ((corners - bone.pivot) @ kit.euler_matrix(-angle, 0, 0).T)[:, 1].min() + bone.pivot[1]
            height = 0 if on_ground else lift * math.sin(math.pi * part)
            t = round(length * k / beats, 4)
            rotation.append((t, [round(angle, 2), 0, 0], None))
            position.append((t, [0, round(height - low, 2), 0], None))
        bones[name] = {"rotation": rotation, "position": position}
    return bones


def leaps(model, anim):
    """Its whole body leaves the ground when it bounces, its feet too."""
    anim["bones"][model.name] = {"position": anim["bones"]["body"].pop("position")}


def walk(model, length=0.72):
    """It waddles, planting its staff in front of it at every other step."""
    L = length
    anim = fp.gait(model, L, 0, 0.8, 0, sway=5, nod=3, lean=3, sound="walk")
    del anim["bones"]["arm_left"]
    anim["bones"].update(steps(model, L, 32, 1.2))
    anim["bones"].update({
        "arm_right": {"rotation": swing(L, 14)},
        "tail": {"rotation": swing(L, 14, axis=1)},
        "mane": {"rotation": keys((0, [-2, 0, 0]), (L / 4, [3, 0, 0]), (L / 2, [-2, 0, 0]), (L * 3 / 4, [3, 0, 0]),
                                  (L, [-2, 0, 0]))},
    })
    return hold(model, anim, [(0, (0.5, 0, -2.5), (-6, 0), GRIP, None), (L / 4, (0, 0, -0.5), (4, 0), GRIP, S),
                              (L / 2, (0, 0.4, 2), (16, 0), GRIP, S), (L * 3 / 4, (0, 2, 0.5), (8, 0), GRIP, O),
                              (L, (0.5, 0, -2.5), (-6, 0), GRIP, I)])


def run(model, length=0.5):
    """Great leaps, leaning forward, its staff off the ground, its knob ahead."""
    L = length
    anim = fp.gait(model, L, 0, 2.6, 0, sway=4, nod=5, lean=12, sound="run")
    del anim["bones"]["arm_left"]
    leaps(model, anim)
    anim["bones"].update(steps(model, L, 46, 1.5, shift=0.25))
    anim["bones"].update({
        "jaw": {"rotation": keys((0, [6, 0, 0]), (L / 4, [20, 0, 0]), (L / 2, [6, 0, 0]), (L * 3 / 4, [20, 0, 0]),
                                 (L, [6, 0, 0]))},
        "arm_right": {"rotation": swing(L, 18)},
        "tail": {"rotation": swing(L, 14, axis=1, base=(-14, 0, 0))},
        "mane": {"rotation": keys((0, [-5, 0, 0]), (L / 4, [5, 0, 0]), (L / 2, [-5, 0, 0]), (L * 3 / 4, [5, 0, 0]),
                                  (L, [-5, 0, 0]))},
    })
    low, high = (0, 2.2, 0.5), (0, 3, -0.5)
    return hold(model, anim, [(0, low, (26, 0), GRIP, None), (L / 4, high, (20, 0), GRIP, O),
                              (L / 2, low, (28, 0), GRIP, I), (L * 3 / 4, high, (20, 0), GRIP, O),
                              (L, low, (26, 0), GRIP, I)])


def roblochon(model, release, length):
    """Roblochon ancestral: hunches, then straightens up, its eyes wide, its mouth wide open, its staff upright, its
    head trembling as it stares and chants; the cheese falls on its target at `release`, and it goes on until it closes
    its mouth and bows its head."""
    low, up, end, bow = 0.2, 0.36, length - 0.4, length - 0.22
    chant = [up + 0.06 * (k + 1) for k in range(int((end - up) / 0.06) - 1)]
    anim = {"length": length, "loop": "once", "bones": {
        "body": {"position": keys((0, [0, 0, 0]), (low, [0, -1.2, 0.5]), (up, [0, 0.6, 0]), (release, [0, 0.2, 0]),
                                  (end, [0, 0.4, 0]), (bow, [0, -0.8, 0]), (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (low, [14, 0, 0]), (up, [-9, 0, 0]), (end, [-7, 0, 0]),
                                  (bow, [8, 0, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (low, [16, 0, 0]), (up, [-6, 0, 0]))
                 + fam.shiver([-4, 0, 0], chant, 4)
                 + [(end, [-4, 0, 0], S), (bow, [18, 0, 0], S), (length, [0, 0, 0], S)]},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (low, [0, 0, 0]), (up, [50, 0, 0]))
                + fam.shiver([47, 0, 0], chant, 5, axis=0) + [(end, [44, 0, 0], S), (bow, [0, 0, 0], S)]},
        "eyes_wide": {"position": keys((0, [0, 0, 0]), (low, [0, 0, 0]), (low + 0.08, [0, 0, -0.75]),
                                       (end, [0, 0, -0.75]), (end + 0.08, [0, 0, 0])),
                      "scale": keys((0, [1, 1, 1]), (low + 0.08, [1, 1, 1]), (up, [1.12, 1.12, 1]),
                                    (release, [1.2, 1.2, 1]), (end, [1.06, 1.06, 1]), (end + 0.08, [1, 1, 1]))},
        "mane": {"rotation": keys((0, [0, 0, 0]), (low, [-6, 0, 0]), (up, [8, 0, 0]), (end, [6, 0, 0]),
                                  (bow, [-6, 0, 0]), (length, [0, 0, 0]))},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (low, [0, -12, 8]), (up, [0, 18, -16]), (end, [0, 18, -14]),
                                      (bow, [0, -10, 8]), (length, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (low, [0, 12, -8]), (up, [0, -18, 16]), (end, [0, -18, 14]),
                                       (bow, [0, 10, -8]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (low, [10, 0, 0]), (up, [-40, 15, 0]), (release, [-46, 15, 0]),
                                       (end, [-38, 15, 0]), (bow, [5, 0, 0]), (length, [0, 0, 0]))},
        "tail": {"rotation": keys((0, [0, 0, 0]), (low, [8, 0, 0]), (up, [-8, 10, 0]), (release, [-6, -10, 0]),
                                  (end, [-8, 10, 0]), (length, [0, 0, 0]))},
    }}
    return hold(model, anim, [(0, (0, 0, 0), (0, 0), GRIP, None), (low, (0, 0.1, -0.8), (13, 0), GRIP, S),
                              (up, (0, 0.8, 0), (-4, 0), GRIP, S), (release, (0, 0, 0), (-2, 0), GRIP, I),
                              (end, (0, 0, 0), (-2, 0), GRIP, S), (bow, (0, 0.1, -0.8), (11, 0), GRIP, S),
                              (length, (0, 0, 0), (0, 0), GRIP, S)])


def emmental(model, release, length):
    """Trou d'Emmental: hunches, then raises its staff as high as it can, its mouth open, and holds it up, shaking it;
    the spell leaves from its knob at `release`, when it is at its top; then it brings it down."""
    low, end, down = 0.18, release + 0.42, release + 0.66
    shakes = [release + 0.07 * (k + 1) for k in range(5)]
    anim = {"length": length, "loop": "once", "bones": {
        "body": {"position": keys((0, [0, 0, 0]), (low, [0, -1.2, 0.5]), (release, [0, 1, 0]), (end, [0, 0.8, 0]),
                                  (down, [0, -1, 0]), (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (low, [14, 0, 0]), (release, [-11, 0, 3]), (end, [-9, 0, 3]),
                                  (down, [11, 0, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (low, [14, 0, 0]), (release, [-8, 0, 0]), (end, [-6, 0, 0]),
                                  (down, [12, 0, 0]), (length, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (low, [0, 0, 0]), (release, [48, 0, 0]), (end, [42, 0, 0]),
                                 (down, [6, 0, 0]), (length, [0, 0, 0]))},
        "eyes_wide": {"position": keys((0, [0, 0, 0]), (low, [0, 0, 0]), (low + 0.1, [0, 0, -0.75]),
                                       (end, [0, 0, -0.75]), (end + 0.08, [0, 0, 0]))},
        "mane": {"rotation": keys((0, [0, 0, 0]), (low, [-6, 0, 0]), (release, [8, 0, 0]), (end, [6, 0, 0]),
                                  (down, [-8, 0, 0]), (length, [0, 0, 0]))},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (low, [0, -12, 8]), (release, [0, 18, -16]), (end, [0, 18, -14]),
                                      (down, [0, -10, 8]), (length, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (low, [0, 12, -8]), (release, [0, -18, 16]), (end, [0, -18, 14]),
                                       (down, [0, 10, -8]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (low, [10, 0, 0]), (release, [-50, 15, 0]), (end, [-46, 15, 0]),
                                       (down, [8, 0, 0]), (length, [0, 0, 0]))},
        "tail": {"rotation": keys((0, [0, 0, 0]), (low, [10, 0, 0]), (release, [-10, 0, 0]), (end, [-8, 0, 0]),
                                  (down, [8, 0, 0]), (length, [0, 0, 0]))},
    }}
    # raised, its hand holds it by its foot
    top, held = (-0.5, 12.5, 0.5), 3.0
    shaken = [(t, top, (4 if k % 2 else -4, 5 if k % 2 else -3), held, S) for k, t in enumerate(shakes)]
    return hold(model, anim, [(0, (0, 0, 0), (0, 0), GRIP, None), (low, (0, 0.1, -0.8), (13, 0), GRIP, S),
                              (release, top, (-2, 0), held, O)] + shaken
                + [(end + 0.02, top, (0, 0), held, S), (down, (0, 0.1, -0.8), (13, 0), GRIP, I),
                   (length, (0, 0, 0), (0, 0), GRIP, S)])


def animations(model):
    anims = {"animation.model.idle": idle(model), "animation.model.walk": walk(model),
             "animation.model.run": run(model),
             "animation.model.roblochon": roblochon(model, *RELEASES["roblochon"]),
             "animation.model.emmental": emmental(model, *RELEASES["emmental"])}
    return anims, [(animation, time) for animation, time, _ in SHOTS]


def report(model, anims):
    """Where the spells leave, in units from the feet: x to its right, y up, z forward."""
    poses = kit.animation_json(anims)["animations"]
    for label, spell, bone, point in (
            ("roblochon: its mouth", "roblochon", "head", (0, 9, -8)),
            ("roblochon: its eyes", "roblochon", "head", (0, 12.5, -5)),
            ("roblochon: the knob of its staff", "roblochon", "staff", (STAFF[0], 25, STAFF[2])),
            ("emmental: the knob of its staff", "emmental", "staff", (STAFF[0], 25, STAFF[2]))):
        pose = kit.pose_from_animation(poses[f"animation.model.{spell}"], RELEASES[spell][0])
        m, o = kit.bone_matrices(model, pose)[bone]
        x, y, z = m @ np.array(point, dtype=float) + o
        print(f"  {label} at the release: x {x:+.1f}, y {y:+.1f}, z {-z:+.1f}")


ROBLOCHON, EMMENTAL = RELEASES["roblochon"][0], RELEASES["emmental"][0]
SHOTS = [("animation.model.walk", 0.0, "walk"), ("animation.model.walk", 0.36, "walk: other step"),
         ("animation.model.run", 0.0, "run"), ("animation.model.run", 0.125, "run: leap"),
         ("animation.model.roblochon", 0.2, "roblochon: hunches"),
         ("animation.model.roblochon", ROBLOCHON, "roblochon: chants (release)"),
         ("animation.model.roblochon", 1.38, "roblochon: bows"),
         ("animation.model.emmental", 0.18, "emmental: hunches"),
         ("animation.model.emmental", EMMENTAL, "emmental: raised (release)"),
         ("animation.model.emmental", EMMENTAL + 0.14, "emmental: shakes it"),
         ("animation.model.emmental", EMMENTAL + 0.66, "emmental: brings it down")]


def run_script(name, build_model, make_animations, sprite_folder, scale, shots, size, report_releases):
    """Builds a mob, prints its size, previews it in --preview and exports it (the .bbmodel not overwritten without
    --force). Its cubes fill a texture of this size closely."""
    args = fam.arguments()
    model = build_model()
    anims, poses = make_animations(model)
    height, width = fp.bounds(model)
    kit.separate_touching_faces(model)
    mil.pack(model, *size)
    print(f"{name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {model.texture_size}, "
          f"{height * 16:.1f} high, {width * 16:.1f} wide")
    report_releases(model, anims)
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
    run_script(NAME, build, animations, "ramane_strubien", 10, SHOTS, (128, 64), report)


if __name__ == "__main__":
    main()
