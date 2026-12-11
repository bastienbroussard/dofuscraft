"""
The sick tofu (Tofu Malade of Dofus 3, monster 473, bone 649), made after its Dofus 3 sprites (dofus-tools/monstres/
souterrains_astrub/tofu_malade) in the Minecraft style of the gobball and of the piwi: few big boxes, axis aligned, two
or three close tones per material.

What tells it apart: a pale ball of a bird that has lost its yellow, browner low down; huge eyes side by side low on
its face, half closed under heavy orange-brown eyelids, with bags under them; a short wide beak right below; a few dry
straws standing in a fan on its head; small drooping wings and red-brown feet.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/sick_tofu.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/sick_tofu.png
- src/client/resources/assets/dofuscraft/geckolib/animations/sick_tofu.animation.json: idle (it dozes off, then
  sneezes), walk, run, peck (Béco Morveux) and takeoff (Tentative d'Envol)
- <models folder>/sick_tofu.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/sick_tofu.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import prespic as pr
import sacarid as sc
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/souterrains_astrub")

cast, only = pr.cast, fp.only

PALETTE = {
    "down": rgb("#e9d1a3"), "down_light": rgb("#f1deb6"), "down_dark": rgb("#dbc394"),
    "belly": rgb("#a98f6c"), "belly_light": rgb("#b89e78"), "belly_dark": rgb("#8d7557"),
    "lid": rgb("#c98f5e"), "lid_light": rgb("#e3bf8d"), "lid_dark": rgb("#a96d44"),
    "eye": rgb("#fffdf8"), "bag": rgb("#d3c8b6"), "bag_dark": rgb("#9a7460"), "pupil": rgb("#15120e"),
    "beak": rgb("#efd39b"), "beak_light": rgb("#f9e4b4"), "beak_dark": rgb("#d3ad74"),
    "mouth": rgb("#6e0d0b"), "tongue": rgb("#c4504a"),
    "foot": rgb("#a24e32"), "foot_light": rgb("#bb6a3c"), "foot_dark": rgb("#85381f"),
    "straw": rgb("#d9b173"), "straw_light": rgb("#eed79c"), "straw_dark": rgb("#b98a50"),
}


# --- materials ----------------------------------------------------------------------------------------------------

def plumage(p):
    """Pale down, its lower part brown, higher up at its back, the limit between them wavy."""
    down, belly = pr.patches(p["down_light"], p["down"], p["down_dark"]), pr.patches(p["belly_light"], p["belly"],
                                                                                    p["belly_dark"])

    def paint(ctx):
        x, y, z = cell(ctx)
        limit = 5 + (z + 5) // 4 + (1 if noise(x // 2, 0, z // 2, 3) > 0.5 else 0)
        return belly(ctx) if ctx.face == "down" or y < limit else down(ctx)

    return paint


# an eye from its outer side to its inner one, top row first: H, L the skin above and under its eyelid, W white,
# P pupil, B its bag
EYE = ["HHHHH",
       "LLLLL",
       "WWPPW",
       "WWPPW",
       "WWPPW",
       "BBBBB"]


def eye(p):
    colors = {"H": p["lid_light"], "L": p["lid"], "W": p["eye"], "P": p["pupil"], "B": p["bag"]}

    def paint(ctx):
        c = ctx.cube
        row = int(c.to[1] - ctx.local[1])
        if ctx.face != "north":
            return p["lid_light"] if row == 0 or ctx.face == "up" else p["lid"] if row < 3 else p["bag"] if row < 5 else \
                p["bag_dark"]
        column = int(ctx.local[0] - c.frm[0])
        return colors[EYE[row][column if c.frm[0] < 0 else 4 - column]]

    return paint


def eyelid(p):
    """A heavy eyelid in front of its eye, its lower edge one texel lower on its outer side: it looks bored."""
    def paint(ctx):
        c = ctx.cube
        row = int(c.to[1] - ctx.local[1])
        outer = max(abs(c.frm[0]), abs(c.to[0])) - abs(ctx.local[0])
        if ctx.face == "up":
            return p["lid_light"]
        if (row == 2 or ctx.face == "down") and outer > 3 and ctx.face in ("north", "south", "down"):
            return CLEAR
        return p["lid_light"] if row == 0 else p["lid_dark"] if ctx.face == "down" else p["lid"]

    return paint


def wing(p):
    """A small thin wing, the corners of its end cut round, its rim and its underside orange."""
    def paint(ctx):
        c = ctx.cube
        out = abs(ctx.local[0]) - min(abs(c.frm[0]), abs(c.to[0]))
        side = min(ctx.local[2] - c.frm[2], c.to[2] - ctx.local[2])
        if out > 4 and side < 1:
            return CLEAR
        if ctx.face in ("east", "west", "north", "south") or ctx.face == "down":
            return p["lid"]
        return p["lid_light"] if out > 4 or side < 1 and out > 3 else p["down_light"]

    return paint


def foot(p):
    """A red-brown foot, lighter on its toes."""
    def paint(ctx):
        c = ctx.cube
        front = ctx.local[2] - c.frm[2]
        if ctx.face == "down":
            return p["foot_dark"]
        if ctx.face in ("up", "north") and front < 2 and abs(ctx.local[0] - (c.frm[0] + c.to[0]) / 2) > 0.5:
            return p["foot_light"] if ctx.face == "up" or ctx.local[1] > 1 else p["foot"]
        return p["foot_dark"] if ctx.local[1] < 1 else p["foot"]

    return paint


def straw(p):
    """A dry straw, its tip light, its foot dark."""
    def paint(ctx):
        c = ctx.cube
        return p["straw_light"] if ctx.local[1] > c.to[1] - 2 else p["straw_dark"] if ctx.local[1] < c.frm[1] + 2 else \
            p["straw"]

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

BEAK = (0, 3.5, -9)  # the tip of its beak


def build():
    p = PALETTE
    model, root = fp.frame("sick_tofu")
    bird = model.bone("bird", (0, 6, 0), root)

    # its feet turned outward, to be seen from behind too
    for name, x, turn in (("leg_left", -3.5, 28), ("leg_right", 3.5, -28)):
        bone = model.bone(name, (x, 2, 0), bird)
        model.cube(bone, (x - 2, 0, -6), (x + 2, 2, 2), foot(p), rotation=(0, turn, 0), origin=(x, 0, 0), name=name)

    # its body, all head: a ball, one box wider, one taller, and one texel more in front and behind
    body = model.bone("body", (0, 2, 0), bird)
    for frm, to in (((-5.5, 3, -4), (5.5, 12, 4)), ((-4.5, 2, -4), (4.5, 13, 4)), ((-4.5, 3, -5), (4.5, 12, -4)),
                    ((-4.5, 3, 4), (4.5, 12, 5))):
        model.cube(body, frm, to, plumage(p), name="body")

    eyes = model.bone("eyes", (0, 7, -5), body)
    lids = model.bone("eyelids", (0, 10, -6), eyes)
    for x in (-5.5, 0.5):
        model.cube(eyes, (x, 4, -6), (x + 5, 10, -5), eye(p), name="eye")
        model.cube(lids, (x, 7, -7), (x + 5, 10, -6), eyelid(p), name="eyelid")

    beak = model.bone("beak", (0, 3, -5), body)
    model.cube(beak, (-2.5, 3, -9), (2.5, 4, -5), lambda ctx: p["beak_light"] if ctx.face == "up" else p["mouth"]
               if ctx.face == "down" else p["beak"], name="beak")
    jaw = model.bone("jaw", (0, 3, -5), beak)
    model.cube(jaw, (-2.5, 2, -8), (2.5, 3, -5), lambda ctx: p["mouth"] if ctx.face == "up" and
               (abs(ctx.local[0]) > 1 or ctx.local[2] < -7) else p["tongue"] if ctx.face == "up" else p["beak_dark"],
               name="jaw")

    for name, s in (("wing_left", -1), ("wing_right", 1)):
        bone = model.bone(name, (5.5 * s, 8, 0), body)
        model.cube(bone, (5 * s, 7.5, -2.5), (10 * s, 8.5, 2.5), wing(p), rotation=(0, 0, -35 * s),
                   origin=(5.5 * s, 8, 0), name=name)

    tuft = model.bone("tuft", (0, 13, 0), body)
    for x, height, turn, lean in ((-0.5, 6, 6, -8), (-1.5, 6, 42, 6), (0.5, 6, -24, 6), (1.5, 6, -54, -6)):
        model.cube(tuft, (x - 0.5, 12, -0.5), (x + 0.5, 12 + height, 0.5), straw(p), rotation=(lean, 0, turn),
                   origin=(x, 12, 0), name="straw")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (the tail rises, the whole rolls forward), -x raises it;
# +z raises a wing on its right and lowers one on its left; positions: -z forward

def drooping(amount):
    """The scale and the position of its eyelids: 0 half closed as at rest, 1 shut, -1 wide open."""
    return {"scale": [1, round(1 + 0.8 * amount if amount > 0 else 1 + 0.5 * amount, 3), 1],
            "position": [0, round(min(0, -1.3 * amount), 3), 0]}


def wings(raised, back=0):
    """Its two wings raised by `raised` degrees, turned back by `back`."""
    return {"wing_right": {"rotation": [0, -back, raised]}, "wing_left": {"rotation": [0, back, -raised]}}


def flaps(start, end, beat, low=-25, high=65, back=0):
    """The channels of its wings beating from `start` to `end`, one beat every `beat` seconds."""
    keys = {"wing_right": [], "wing_left": []}
    for k in range(int(round((end - start) / beat * 2)) + 1):
        for bone, pose in wings(high if k % 2 == 0 else low, back).items():
            keys[bone].append((round(start + k * beat / 2, 3), pose["rotation"], S))
    return keys


def beating(animation, start, end, beat, **options):
    """Its wings beat from `start` to `end` in a spell, in place of what its poses gave them between these times."""
    for bone, keys in flaps(start, end, beat, **options).items():
        others = [k for k in animation["bones"][bone]["rotation"] if k[0] < start - 0.01 or k[0] > end + 0.01]
        animation["bones"][bone]["rotation"] = sorted(others + keys, key=lambda k: k[0])
    return animation


def idle(model, length=4.8):
    """It sways and dozes off, its eyelids drooping, wakes up with a start, then sneezes."""
    L = length
    return only(model, {"length": L, "loop": "loop", "bones": {
        "body": {
            "rotation": [(0, [0, 0, 0], None), (0.6, [1, 0, 3.5], S), (1.3, [4, 0, -3.5], S), (2.1, [10, 0, 4], S),
                         (2.22, [-3, 0, 0], O), (2.6, [0, 0, 0], S), (2.95, [-5, 0, 0], S), (3.3, [-13, 0, 0], S),
                         (3.42, [14, 0, 0], I), (3.62, [10, 0, 0], S), (4.0, [0, 0, -2], S), (L, [0, 0, 0], S)],
            "position": [(0, [0, 0, 0], None), (3.3, [0, 0, 0], None), (3.42, [0, 1, -1], I), (3.62, [0, 0.6, -1], S),
                         (4.0, [0, 0, 0], S), (L, [0, 0, 0], None)],
            "scale": [(0, [1, 1, 1], None), (0.7, [1.02, 0.97, 1.02], S), (1.4, [1, 1, 1], S),
                      (2.1, [1.03, 0.95, 1.03], S), (2.24, [0.98, 1.04, 0.98], O), (2.6, [1, 1, 1], S),
                      (3.3, [0.97, 1.06, 0.97], S), (3.42, [1.06, 0.9, 1.06], I), (3.7, [1, 1, 1], S),
                      (L, [1, 1, 1], None)]},
        "eyelids": {channel: [(t, drooping(amount)[channel], easing) for t, amount, easing in (
            (0, 0, None), (0.5, 0.1, S), (0.6, 1, S), (0.72, 0.05, S), (1.3, 0.35, S), (1.9, 1, S), (2.1, 1, None),
            (2.22, -0.8, O), (2.7, 0, S), (3.1, 1, S), (3.62, 1, None), (3.9, 0.1, S), (L, 0, S))]
            for channel in ("scale", "position")},
        "jaw": {"rotation": [(0, [0, 0, 0], None), (2.9, [0, 0, 0], None), (3.3, [14, 0, 0], S), (3.42, [34, 0, 0], I),
                             (3.6, [28, 0, 0], S), (3.8, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "tuft": {"rotation": [(0, [0, 0, 0], None), (0.75, [0, 0, 4], S), (1.45, [0, 0, -4], S), (2.1, [6, 0, 4], S),
                              (2.28, [-12, 0, 0], O), (2.6, [0, 0, 0], S), (3.3, [8, 0, 0], S), (3.46, [-22, 0, 0], I),
                              (3.66, [14, 0, 0], S), (3.86, [-5, 0, 0], S), (4.1, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "wing_right": {"rotation": [(0, [0, 0, 0], None), (1.2, [0, 0, -8], S), (2.1, [0, 0, -14], S), (2.22, [0, 0, 28], O),
                                    (2.6, [0, 0, 0], S), (3.3, [0, -20, 18], S), (3.42, [0, 20, -14], I),
                                    (3.8, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "wing_left": {"rotation": [(0, [0, 0, 0], None), (1.2, [0, 0, 8], S), (2.1, [0, 0, 14], S), (2.22, [0, 0, -28], O),
                                   (2.6, [0, 0, 0], S), (3.3, [0, 20, -18], S), (3.42, [0, -20, 14], I),
                                   (3.8, [0, 0, 0], S), (L, [0, 0, 0], None)]},
    }})


def hops(model, length, height, stride, lean, flap, sound):
    """A hop on each foot, its legs wide apart in the air, its wings beating twice a hop."""
    h, q = length / 2, length / 4
    bones = {
        "bird": {"position": [(0, [0, 0, 0], None), (q, [0, height, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, height, 0], O), (length, [0, 0, 0], I)]},
        "body": {"rotation": [(0, [lean + 4, 0, 4], None), (q, [lean - 4, 0, 0], S), (h, [lean + 4, 0, -4], S),
                              (3 * q, [lean - 4, 0, 0], S), (length, [lean + 4, 0, 4], S)],
                 "scale": [(0, [1.07, 0.88, 1.07], None), (q, [0.97, 1.05, 0.97], O), (h, [1.07, 0.88, 1.07], I),
                           (3 * q, [0.97, 1.05, 0.97], O), (length, [1.07, 0.88, 1.07], I)]},
        "tuft": {"rotation": [(0, [10, 0, 0], None), (q, [-12, 0, 0], S), (h, [10, 0, 0], S), (3 * q, [-12, 0, 0], S),
                              (length, [10, 0, 0], S)]},
        # each foot lands flat in turn, the other one behind
        "leg_left": {"rotation": [(0, [0, 0, 0], None), (q, [stride, 0, 0], S), (h, [stride * 0.4, 0, 0], S),
                                  (3 * q, [-stride, 0, 0], S), (length, [0, 0, 0], S)],
                     "position": [(0, [0, 0, -1], None), (q, [0, 1.2, 1], S), (h, [0, 1.5, 2], S),
                                  (3 * q, [0, 0, -2], S), (length, [0, 0, -1], S)]},
        "leg_right": {"rotation": [(0, [stride * 0.4, 0, 0], None), (q, [-stride, 0, 0], S), (h, [0, 0, 0], S),
                                   (3 * q, [stride, 0, 0], S), (length, [stride * 0.4, 0, 0], S)],
                      "position": [(0, [0, 1.5, 2], None), (q, [0, 0, -2], S), (h, [0, 0, -1], S),
                                   (3 * q, [0, 1.2, 1], S), (length, [0, 1.5, 2], S)]},
    }
    bones.update({bone: {"rotation": [(t, v, None if t == 0 else e) for t, v, e in keys]}
                  for bone, keys in flaps(0, length, flap, low=-20, high=50).items()})
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, sound), (h, sound)], "bones": bones})


# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {"peck": (0.5, 1.4), "takeoff": (0.55, 1.6)}


def legs(left, right=None, **channels):
    """Its legs, by their rotations around x."""
    return {"leg_left": {"rotation": [left, 0, 0], **channels},
            "leg_right": {"rotation": [left if right is None else right, 0, 0], **channels}}


def peck(model, release, length):
    """Béco Morveux: leans back, a foot and its wings up, then leaps forward stretched in all its length, its beak
    first, which hits at `release`; it hangs there a moment beating wildly its wings, and falls back on its feet."""
    back = {"bird": {"position": [0, 0, 2]}, "body": {"rotation": [-20, 0, 0], "scale": [1.04, 0.95, 1.02]},
            "eyelids": drooping(0.3), "tuft": {"rotation": [14, 0, 0]}, **wings(48, 30),
            "leg_left": {"rotation": [0, 0, 0]}, "leg_right": {"rotation": [-30, 0, 0], "position": [0, 1.7, -1.5]}}
    coiled = {**back, "bird": {"position": [0, 0, 3.2]}, "body": {"rotation": [-27, 0, 0], "scale": [1.08, 0.9, 1.05]},
              **wings(60, 40)}
    strike = {"bird": {"position": [0, 4.5, -8]}, "body": {"rotation": [12, 0, 0], "scale": [0.9, 0.88, 1.3]},
              "beak": {"scale": [1, 1.1, 1.8]}, "eyelids": drooping(0.8), "tuft": {"rotation": [-40, 0, 0]},
              **wings(30, 55), **legs(62, 78)}
    hang = {"bird": {"position": [0, 5.5, -4.5]}, "body": {"rotation": [-4, 0, 3]}, "tuft": {"rotation": [12, 0, 0]},
            "eyelids": drooping(-0.3), **legs(25, 5)}
    drift = {"bird": {"position": [0, 6, -1.5]}, "body": {"rotation": [-8, 0, -4], "scale": [0.97, 1.05, 0.97]},
             "tuft": {"rotation": [-5, 0, 0]}, **legs(0, 28)}
    landing = {"body": {"rotation": [7, 0, 0], "scale": [1.12, 0.8, 1.12]}, "tuft": {"rotation": [16, 0, 0]},
               "eyelids": drooping(0.9), **wings(-15)}
    end = release + 0.6
    anim = cast(model, length, [(0, {}, None), (0.2, back, S), (release - 0.12, coiled, S), (release, strike, I),
                                (release + 0.08, strike, None), (release + 0.26, hang, S), (end - 0.08, drift, S),
                                (end + 0.08, landing, I), (end + 0.2, {"body": {"scale": [0.98, 1.04, 0.98]}}, S),
                                (length, {}, S)])
    return beating(anim, release + 0.16, end, 0.09)


def takeoff(model, release, length):
    """Tentative d'Envol, on the spot: crouches, then jumps and flaps as hard as it can (the spell leaves at `release`);
    it hangs half a block up, its wings beating too fast to be seen, gives up, and falls back on its bottom."""
    crouch = {"body": {"rotation": [8, 0, 0], "scale": [1.14, 0.76, 1.14]}, "tuft": {"rotation": [14, 0, 0]},
              "eyelids": drooping(0.5), **wings(-25)}
    leap = {"bird": {"position": [0, 5, 0]}, "body": {"rotation": [-10, 0, 0], "scale": [0.9, 1.16, 0.9]},
            "tuft": {"rotation": [-16, 0, 0]}, "eyelids": drooping(-0.8), **legs(35)}

    def hover(height, tilt, sway, kick):
        return {"bird": {"position": [0, height, 0]}, "body": {"rotation": [tilt, 0, sway], "scale": [0.95, 1.07, 0.95]},
                "tuft": {"rotation": [6, 0, -sway]}, "eyelids": drooping(-0.8), **legs(20 + kick, 20 - kick)}

    top = release + 0.15
    tired = {"bird": {"position": [0, 8.5, 0]}, "body": {"rotation": [-12, 0, 0]}, "tuft": {"rotation": [-8, 0, 0]},
             "eyelids": drooping(-1), **legs(-25)}
    sat = {"bird": {"position": [0, 0, 0]}, "body": {"position": [0, -1.3, 2], "rotation": [-12, 0, 0],
                                                     "scale": [1.14, 0.78, 1.14]},
           "tuft": {"rotation": [22, 0, 0]}, "jaw": {"rotation": [22, 0, 0]}, "eyelids": drooping(1), **wings(-25),
           "leg_left": {"rotation": [-18, 16, 0], "position": [1.2, 0.9, -4]},
           "leg_right": {"rotation": [-18, -16, 0], "position": [-1.2, 0.9, -4]}}
    sitting = {**sat, "body": {"position": [0, -1.3, 2], "rotation": [-10, 0, 0]}, "tuft": {"rotation": [-6, 0, 0]},
               "eyelids": drooping(0.3), "jaw": {}}
    fall = release + 0.65
    anim = cast(model, length, [
        (0, {}, None), (0.22, crouch, S), (0.3, crouch, None), (release - 0.1, leap, O), (release, hover(7, -4, 5, 25), S),
        (top, hover(8.5, 4, -6, -25), S), (top + 0.15, hover(7.5, -4, 6, 25), S), (top + 0.3, hover(9, 2, -5, -25), S),
        (fall - 0.12, tired, S), (fall, {**sat, "eyelids": drooping(-1)}, I), (fall + 0.1, sitting, S),
        (fall + 0.22, sitting, None), (length, {}, S)])
    return beating(anim, release - 0.13, fall - 0.1, 0.08, low=-35, high=70)


def animations(model):
    anims = {"animation.model.idle": idle(model),
             "animation.model.walk": hops(model, 0.64, 2.2, 38, 2, 0.16, "walk"),
             "animation.model.run": hops(model, 0.4, 3.2, 55, 9, 0.1, "run"),
             "animation.model.peck": peck(model, *RELEASES["peck"]),
             "animation.model.takeoff": takeoff(model, *RELEASES["takeoff"])}
    return anims, [(animation, time) for animation, time, _ in SHOTS]


def report(model, anims):
    """Where the spells leave, in units from the feet: x to its right, y up, z forward; the lowest point of each loop."""
    poses = kit.animation_json(anims)["animations"]
    for label, spell, bone, point in (("peck: the tip of its beak", "peck", "beak", BEAK),
                                      ("takeoff: the bottom of its body", "takeoff", "body", (0, 2, 0))):
        pose = kit.pose_from_animation(poses[f"animation.model.{spell}"], RELEASES[spell][0])
        m, o = kit.bone_matrices(model, pose)[bone]
        x, y, z = m @ np.array(point, dtype=float) + o
        print(f"  {label} at the release: x {x:+.1f}, y {y:+.1f}, z {-z:+.1f} units from the feet")
    for name, animation in poses.items():
        low = min((lowest(model, kit.pose_from_animation(animation, t)), round(float(t), 2))
                  for t in np.linspace(0, animation["animation_length"], 60))
        print(f"  {name}: lowest point {low[0]:+.2f} at {low[1]}")


def lowest(model, pose):
    """The height of the lowest corner of the model in a pose."""
    matrices = kit.bone_matrices(model, pose)
    heights = []
    for cube in model.cubes():
        m, o = matrices[cube.bone.name]
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            heights.append((m @ (rot @ (corner - origin) + origin) + o)[1])
    return min(heights)


PECK, TAKEOFF = RELEASES["peck"][0], RELEASES["takeoff"][0]
SHOTS = [("animation.model.idle", 2.05, "idle: dozing"), ("animation.model.idle", 3.3, "idle: about to sneeze"),
         ("animation.model.idle", 3.44, "idle: sneeze"), ("animation.model.walk", 0.16, "walk"),
         ("animation.model.walk", 0.32, "walk: landing"), ("animation.model.run", 0.1, "run"),
         ("animation.model.peck", PECK - 0.12, "peck: leaning back"), ("animation.model.peck", PECK, "peck (release)"),
         ("animation.model.peck", PECK + 0.3, "peck: flapping"), ("animation.model.peck", PECK + 0.68, "peck: landing"),
         ("animation.model.takeoff", 0.26, "takeoff: crouch"), ("animation.model.takeoff", TAKEOFF, "takeoff (release)"),
         ("animation.model.takeoff", TAKEOFF + 0.45, "takeoff: hanging"),
         ("animation.model.takeoff", TAKEOFF + 0.75, "takeoff: on its bottom")]


def main():
    sc.run("sick_tofu", build, animations, "tofu_malade", 12, SHOTS, texture_width=64, report=report)


if __name__ == "__main__":
    main()
