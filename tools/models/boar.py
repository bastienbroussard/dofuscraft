"""The animations of the boar (Sanglier of Dofus 3, monster 104, bone 4948), made after the Dofus 3 sprites: its model is
the one of boar_simple.py, which plays them. See RELEASES for when the spells leave.

Its first model, much more detailed, was built here until the commit 720d1ff, where it can still be looked at.

Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as pc
from gobball_family import I, O, S, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/foret_astrub")

lit, keys, once, only, swing = fp.lit, fp.keys, fp.once, fp.only, pc.swing


# --- palette ------------------------------------------------------------------------------------------------------

# the colors of the sprite, its hide and its leaves lightened by a third: an upright face only gets half to three quarters
# of the light in game
BOAR = {
    "light": rgb("#c18d4a"), "mid": rgb("#a07038"), "dark": rgb("#7a532a"), "deep": rgb("#4f2d15"),
    "orange": rgb("#b87426"), "band": rgb("#b9781c"), "band_dark": rgb("#7b4d08"), "hoof": rgb("#24150d"),
    "hoof_light": rgb("#3c261c"),
    "leaf": rgb("#6f5939"), "leaf_dark": rgb("#3b301b"), "leaf_black": rgb("#1f190f"),
    "shine": rgb("#ffffff"), "ivory": rgb("#fff3de"), "ivory_step": rgb("#d0c5ae"), "ivory_shade": rgb("#d9c49e"),
    "gum": rgb("#c99c76"), "rim": rgb("#e0bd6c"),
    "eye": rgb("#fdf0cb"), "pupil": rgb("#080408"), "ring": rgb("#54301a"),
    "snout_light": rgb("#fba873"), "snout": rgb("#ea7f45"), "snout_shade": rgb("#b34524"), "nostril": rgb("#1e110a"),
}


# --- the boar -----------------------------------------------------------------------------------------------------

# the whole boar is moved back, its middle over the middle of its hitbox: below, its neck is at about z = -2
SHIFT = np.array([0, 0, 2.0])
LEGS = {"leg_front_left": (-4.2, -0.8), "leg_front_right": (4.2, -0.8), "leg_back_left": (-4.2, 5.2),
        "leg_back_right": (4.2, 5.2)}
HIP = 5.5
BODY = (0, 7, 2)


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back, the head goes down), -x raises it;
# positions: -z forward. Its legs hang from the root, to stay on the ground when its body moves: standing() and
# carried() keep them joined to it

def moved(point, rotation, position):
    """Where a point of the body goes when the body turns and moves (the values of its animation)."""
    matrix = kit.euler_matrix(-rotation[0], -rotation[1], rotation[2])
    pivot = np.array(BODY, dtype=float)
    return pivot + matrix @ (np.array(point, dtype=float) - pivot) + np.array(position) * np.array([-1, 1, 1])


def reared(angle, lift=0.0, back=0.0):
    """The body turned by `angle` (negative: rearing) on its hind legs: its rotation and its position."""
    hip = np.array([0, HIP, LEGS["leg_back_left"][1]])
    offset = hip - moved(hip, (angle, 0, 0), (0, 0, 0))
    return (angle, 0, 0), (0, offset[1] + lift, offset[2] + back)


def grounded(angle):
    """How high a hip must be for the hoof of its leg, turned by `angle`, to touch the ground with its lowest edge."""
    a = math.radians(abs(angle))
    return HIP * math.cos(a) + 1.5 * math.sin(a)


def standing(name, rotation, position, step=0.0, spread=0.0):
    """A leg whose hoof stays on the ground, `step` in front of where it is at rest (and `spread` degrees outward),
    its hip following the body: its rotation and its position."""
    x, z = LEGS[name]
    hip = moved((x, HIP, z), rotation, position)
    angle = math.degrees(math.atan2((z - step) - hip[2], HIP))
    side = -1 if x < 0 else 1
    return [angle, 0, spread * side], [-(hip[0] - x), grounded(angle) - HIP, hip[2] - z]


def carried(name, rotation, position, angle, spread=0.0, root=0.0):
    """A leg lifted by the body, turned by `angle`; never under the ground (the root of the boar `root` above it)."""
    x, z = LEGS[name]
    hip = moved((x, HIP, z), rotation, position)
    side = -1 if x < 0 else 1
    return ([angle, 0, spread * side],
            [-(hip[0] - x), max(hip[1], grounded(angle) - root) - HIP, hip[2] - z])


def stance(frames):
    """The channels of the body and of the legs from key poses: (time, easing, rotation of the body, its position,
    {leg: ("stand", step, spread) or ("carry", angle, spread)}, height of the root); a leg not named stands."""
    channels = {"body": {"rotation": [], "position": []}}
    channels.update({name: {"rotation": [], "position": []} for name in LEGS})
    for t, easing, rotation, position, legs, root in frames:
        channels["body"]["rotation"].append((t, list(rotation), easing))
        channels["body"]["position"].append((t, list(position), easing))
        for name in LEGS:
            how = legs.get(name, ("stand", 0, 0))
            turn, shift = standing(name, rotation, position, *how[1:]) if how[0] == "stand" \
                else carried(name, rotation, position, *how[1:], root=root)
            channels[name]["rotation"].append((t, [round(v, 3) for v in turn], easing))
            channels[name]["position"].append((t, [round(v, 3) for v in shift], easing))
    return channels


def both(side, *how):
    """The same thing for both front legs or both hind legs."""
    return {f"leg_{side}_left": how, f"leg_{side}_right": how}


def ears(*frames):
    """Both ears: (time, degrees laid back, degrees outward)."""
    return {f"ear_{name}": {"rotation": keys(*((t, [-back, 0, s * out]) for t, back, out in frames))}
            for name, s in (("left", -1), ("right", 1))}


def brows(*frames):
    """Both eyebrows: (time, height, degrees), up and turned up when it is furious, down when it frowns."""
    return {f"brow_{name}": {"position": keys(*((t, [0, up, 0]) for t, up, _ in frames)),
                             "rotation": keys(*((t, [0, 0, s * turn]) for t, _, turn in frames))}
            for name, s in (("left", -1), ("right", 1))}


def idle(model, length=4.0):
    """Breathes heavily, sniffs the ground on one side then the other, flicks its ears, wags its tail."""
    L = length
    breath = [(L * k / 4, S if k else None, (0, 0, 0), (0, -0.45 * (k % 2), 0), {}, 0) for k in range(5)]
    bones = stance(breath)
    bones["body"]["scale"] = [(L * k / 4, [1 + 0.025 * (k % 2), 1 - 0.015 * (k % 2), 1], S if k else None)
                              for k in range(5)]
    bones.update({
        "head": {"rotation": keys((0, [0, 0, 0]), (L * 0.16, [-5, 13, 2]), (L * 0.36, [-5, 13, 2]),
                                  (L * 0.5, [1, -3, 0]), (L * 0.6, [-4, -14, -2]), (L * 0.82, [-4, -14, -2]),
                                  (L, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (L / 4, [0, 0.4, 0]), (L / 2, [0, 0, 0]), (L * 3 / 4, [0, 0.4, 0]),
                                  (L, [0, 0, 0]))},
        "snout": {"scale": keys((0, [1, 1, 1]), (L * 0.2, [1, 1, 1]), (L * 0.23, [1.1, 1.14, 1]),
                                (L * 0.26, [1, 1, 1]), (L * 0.29, [1.1, 1.14, 1]), (L * 0.33, [1, 1, 1]),
                                (L * 0.68, [1, 1, 1]), (L * 0.71, [1.1, 1.14, 1]), (L * 0.75, [1, 1, 1]))},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (L * 0.4, [0, 0, 0]), (L * 0.43, [-14, 0, -18]),
                                      (L * 0.46, [4, 0, 4]), (L * 0.49, [-14, 0, -18]), (L * 0.54, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (L * 0.1, [0, 0, 0]), (L * 0.13, [-14, 0, 18]),
                                       (L * 0.17, [0, 0, 0]), (L * 0.86, [0, 0, 0]), (L * 0.89, [-14, 0, 18]),
                                       (L * 0.93, [0, 0, 0]))},
        "tail": {"rotation": [(L * k / 8, [0, (0, 16, 0, -16)[k % 4], 0], S if k else None) for k in range(9)]},
        "crest": {"rotation": swing(L / 2, 1.5)[:2] + [(L / 2 + t, v, S) for t, v, _ in swing(L / 2, 1.5)]},
    })
    bones.update(brows((0, 0, 0), (L * 0.5, 0, 0), (L * 0.56, 0.6, 5), (L * 0.64, -0.3, -4), (L * 0.82, 0, 0)))
    return only(model, {"length": L, "loop": "loop", "bones": bones})


def walk(model, length=0.6, stride=24, bounce=0.5, sway=3.5):
    """A heavy waddle on its tiny legs, diagonal legs together, its head swinging low."""
    h, q = length / 2, length / 4
    frames = []
    for k in range(5):
        # 0, 2: one diagonal forward, the other back; 1, 3: the legs cross, the body is highest
        side = (1, 0, -1, 0)[k % 4]
        legs = {}
        for name in LEGS:
            diagonal = 1 if name in ("leg_front_left", "leg_back_right") else -1
            lifted = k % 2 == 1 and diagonal == (1 if k == 3 else -1)
            legs[name] = ("carry", -18) if lifted else ("stand", side * diagonal * stride * 0.1)
        frames.append((q * k, S if k else None, (0, 0, side * sway), (0, bounce * (k % 2), 0), legs, 0))
    bones = stance(frames)
    for name in LEGS:
        for k in (1, 3):
            t, shift, easing = bones[name]["position"][k]
            if bones[name]["rotation"][k][1][0] == -18:
                bones[name]["position"][k] = (t, [shift[0], shift[1] + 0.9, shift[2]], easing)
    bones.update({
        "head": {"rotation": [(q * k, [(2, -3)[k % 2], (4, 0, -4, 0)[k % 4], (-2, 0, 2, 0)[k % 4]], S if k else None)
                              for k in range(5)]},
        "tail": {"rotation": swing(length, 16, axis=1)},
        "crest": {"rotation": [(q * k, [(-2, 2)[k % 2], 0, 0], S if k else None) for k in range(5)]},
        "ear_left": {"rotation": [(q * k, [(-6, 4)[k % 2], 0, 0], S if k else None) for k in range(5)]},
        "ear_right": {"rotation": [(q * k, [(-6, 4)[k % 2], 0, 0], S if k else None) for k in range(5)]},
    })
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, "walk"), (h, "walk")], "bones": bones})


def gallop(model, length, stride, bounce, pitch, low, lean=0.0, stretch=0.04, laid=15):
    """A gallop, like its AnimCourse: the hind legs push (stretched out), the front legs land, the hind legs gather
    under it. low: how far its head is lowered, tusks forward; laid: how far its ears and its crest are laid back."""
    q = length / 4
    s = stride
    poses = [
        # pushing off: hind legs far behind, front legs reaching forward
        ((lean - pitch, 0, 1.5), bounce * 0.45, -s, -s * 0.75, s * 0.95, s),
        # in the air
        ((lean, 0, 0), bounce, -s * 0.5, -s * 0.2, s * 0.75, s * 0.9),
        # landing on its front legs, the hind ones coming forward
        ((lean + pitch, 0, -1.5), bounce * 0.2, s * 0.35, s * 0.6, -s * 0.3, -s * 0.1),
        # its hind legs land under its belly, the front ones fold
        ((lean + pitch * 0.4, 0, 0), 0, s, s * 0.9, -s * 0.95, -s * 0.75),
    ]
    frames = []
    for k in range(5):
        rotation, up, fl, fr, bl, br = poses[k % 4]
        legs = {"leg_front_left": ("carry", fl), "leg_front_right": ("carry", fr), "leg_back_left": ("carry", bl),
                "leg_back_right": ("carry", br)}
        frames.append((q * k, S if k else None, rotation, (0, up, 0), legs, 0))
    bones = stance(frames)
    squash = ((1 - stretch / 2, 1 - stretch / 2, 1 + stretch), (1, 1, 1 + stretch / 2), (1, 1, 1),
              (1 + stretch, 1 - stretch, 1 - stretch / 2))
    nods = (low - 5, low - 2, low + 1, low)
    bones["body"]["scale"] = [(q * k, list(squash[k % 4]), S if k else None) for k in range(5)]
    bones.update({
        "head": {"rotation": [(q * k, [nods[k % 4] - poses[k % 4][0][0] * 0.6, 0, 0], S if k else None)
                              for k in range(5)],
                 "position": keys((0, [0, 0, 0]), (q, [0, 0, 0]), (2 * q, [0, 0.6, 0]), (3 * q, [0, 0.3, 0]),
                                  (length, [0, 0, 0]))},
        "tail": {"rotation": [(q * k, [(-25, -5, 10, -10)[k % 4], (8, 0, -8, 0)[k % 4], 0], S if k else None)
                              for k in range(5)]},
        "crest": {"rotation": [(q * k, [-laid / 3 + (-3, 3, 4, -2)[k % 4], 0, 0], S if k else None)
                               for k in range(5)]},
        "ear_left": {"rotation": [(q * k, [-laid + (-8, 6, 8, -4)[k % 4], 0, 0], S if k else None) for k in range(5)]},
        "ear_right": {"rotation": [(q * k, [-laid + (-8, 6, 8, -4)[k % 4], 0, 0], S if k else None)
                                   for k in range(5)]},
    })
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, "run")], "bones": bones})


def charge(model, length=0.4):
    """The furious gallop of its charge: its head down, tusks forward, longer strides and higher leaps."""
    anim = gallop(model, length, 55, 2.8, 9, 10, lean=3, stretch=0.1, laid=40)
    anim["bones"].update(brows((0, -0.4, -5)))
    # low enough to plough the ground, not deeper
    anim["bones"]["head"]["position"] = keys((0, [0, 0.6, -1]), (length / 4, [0, 0.6, -1.4]), (length / 2, [0, 2.6, -0.6]),
                                             (length * 3 / 4, [0, 2, -0.4]), (length, [0, 0.6, -1]))
    return anim


def bladder_buster(model, release, length):
    """Perce-vessie, like its AnimAttaque0: lowers itself, draws back standing tall with its head tucked in, then
    leaps forward stretched out, both tusks ahead, and tosses its head up at `release` (its target is thrown away);
    stays there leaning back, rears on its hind legs, falls back on its four legs, squashed, and stands up."""
    root = model.name
    down, back, held, leap = 0.13, release - 0.2, release - 0.1, release - 0.04
    toss, stay, rear, fall = release + 0.06, release + 0.26, release + 0.4, release + 0.53
    tossed, stayed, up = reared(-20), reared(-17), reared(-38, lift=0.4)
    bones = stance([
        (0, None, (0, 0, 0), (0, 0, 0), {}, 0),
        (down, S, (5, 0, 0), (0, -1.6, 0.5), {}, 0),
        (back, S, (3, 0, 0), (0, 0.9, 2.8), {}, 0),
        (held, S, (4, 0, 0), (0, 0.9, 3.4), {}, 0),
        (leap, I, (9, 0, 0), (0, 0.6, 0), {**both("front", "carry", 45, 0), **both("back", "carry", 55, 0)}, 1.2),
        (release, O, (-8, 0, 0), (0, 0.8, 0), {**both("front", "carry", -10, 8), **both("back", "stand", -2, 0)}, 0),
        (toss, O, *tossed, {"leg_front_left": ("carry", -50, 6), "leg_front_right": ("carry", -15, 6)}, 0),
        (stay, S, *stayed, {"leg_front_left": ("carry", -42, 6), "leg_front_right": ("carry", -12, 6)}, 0),
        (rear, O, *up, {"leg_front_left": ("carry", -55, 8), "leg_front_right": ("carry", -35, 8)}, 0),
        (fall, I, (5, 0, 0), (0, -1.9, 0), both("front", "stand", 0.8, 6), 0),
        (length, S, (0, 0, 0), (0, 0, 0), {}, 0),
    ])
    bones["body"]["scale"] = keys((0, [1, 1, 1]), (down, [1.05, 0.93, 1.03]), (back, [0.95, 1.07, 0.94]),
                                  (held, [0.94, 1.08, 0.9]), (leap, [0.94, 0.86, 1.2]), (release, [1, 1.04, 0.98]),
                                  (stay, [1, 1, 1]), (rear, [0.97, 1.05, 1]), (fall, [1.08, 0.88, 1.04]),
                                  (length, [1, 1, 1]))
    bones.update({
        root: {"position": [(0, [0, 0, 0], None), (held, [0, 0, 0], None), (leap, [0, 1.2, -5], I),
                            (release, [0, 0, -7], O), (stay, [0, 0, -6], S), (rear, [0, 0, -5], S),
                            (fall, [0, 0, -2], I), (length, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (down, [-4, 0, 0], S), (back, [12, 0, 0], S),
                              (held, [14, 0, 0], S), (leap, [-4, 0, 0], I), (release, [-26, 0, 0], O),
                              (toss, [-40, 0, 0], O), (toss + 0.07, [-32, 6, 5], S), (stay, [-30, -5, -4], S),
                              (rear, [-14, 0, 0], S), (fall, [2, 0, 0], I), (length, [0, 0, 0], S)],
                 "position": keys((0, [0, 0, 0]), (down, [0, 1, 0]), (back, [0, 1.6, 1.2]), (held, [0, 2, 1.6]),
                                  (leap, [0, 1, -2]), (release, [0, 0, -1]), (stay, [0, 0, 0]), (rear, [0, 0, 0]),
                                  (fall, [0, 2.3, 0]), (length, [0, 0, 0]))},
        "snout": {"scale": keys((0, [1, 1, 1]), (held, [1, 1, 1]), (release, [1.15, 1.2, 1.1]), (stay, [1, 1, 1]))},
        "tail": {"rotation": keys((0, [0, 0, 0]), (held, [30, 0, 0]), (leap, [-35, 0, 0]), (toss, [35, 0, 0]),
                                  (stay, [10, 10, 0]), (rear, [40, -10, 0]), (fall, [-35, 0, 0]),
                                  (length, [0, 0, 0]))},
        "crest": {"rotation": keys((0, [0, 0, 0]), (held, [6, 0, 0]), (leap, [-16, 0, 0]), (toss, [12, 0, 0]),
                                   (stay, [0, 0, 0]), (rear, [-6, 0, 0]), (fall, [10, 0, 0]), (length, [0, 0, 0])),
                  "scale": keys((0, [1, 1, 1]), (held, [1, 1.1, 1]), (leap, [1, 0.85, 1.05]), (toss, [1.05, 1.2, 1]),
                                (stay, [1, 1.05, 1]), (length, [1, 1, 1]))},
    })
    bones.update(ears((0, 0, 0), (down, 20, 0), (held, 35, 0), (leap, 60, 0), (toss, -15, 25), (stay, 10, 20),
                      (fall, 35, 0), (length, 0, 0)))
    bones.update(brows((0, 0, 0), (held, -0.4, -5), (release, 0.2, 0), (toss, 0.8, 6), (stay, 0, 0),
                       (length, 0, 0)))
    return once(model, length, bones)


def forced_charge(model, release, length):
    """Charge Forcee, like its AnimAttaque1: crouches, its whole body pressed down and shivering with rage, then
    springs up at `release` (the burst of energy around it), its legs spread, its crest bristling, its eyes wide;
    stays so, trembling, then snorts and shakes its head while a front hoof scrapes the ground."""
    root = model.name
    sink, bob, press, land = 0.12, 0.2, 0.3, release + 0.12
    calm, snort, end = release + 0.36, release + 0.5, length
    shakes = [press + 0.04 * (k + 1) for k in range(int(round((release - 0.06 - press) / 0.04)))]
    spread = {"leg_front_left": ("stand", 1.2, 14), "leg_front_right": ("stand", 1.2, 14),
              "leg_back_left": ("stand", -1.2, 14), "leg_back_right": ("stand", -1.2, 14)}
    scrape = [(snort, -32), (snort + 0.1, 28), (snort + 0.2, -32), (snort + 0.3, 28)]
    frames = [(0, None, (0, 0, 0), (0, 0, 0), {}, 0), (sink, S, (3, 0, 0), (0, -1.2, 0), {}, 0),
              (bob, S, (1, 0, 0), (0, -0.5, 0.2), {}, 0), (press, S, (5, 0, 0), (0, -1.9, 0.5), {}, 0)]
    frames += [(t, S, (5, 0, 2.4 * (-1) ** k), (0, -1.9 - 0.5 * (k + 1) / len(shakes), 0.5), {}, 0)
               for k, t in enumerate(shakes)]
    frames += [(release, O, (-9, 0, 0), (0, 1.6, 0), {**both("front", "carry", -38, 16), **both("back", "carry", 36, 16)},
                2.6),
               (land, I, (-3, 0, 0), (0, -0.7, 0), spread, 0)]
    frames += [(land + 0.04 * (k + 1), S, (-4, 0, 1.2 * (-1) ** k), (0, -0.2, 0), spread, 0) for k in range(5)]
    frames += [(calm, S, (-3, 0, 0), (0, 0, 0), spread, 0)]
    frames += [(t, S, (5, 0, 1.5 * (-1) ** k), (0, -1.0, 0.4), {"leg_front_right": ("carry", angle)}, 0)
               for k, (t, angle) in enumerate(scrape)]
    frames += [(end, S, (0, 0, 0), (0, 0, 0), {}, 0)]
    bones = stance(frames)
    # the hoof is lifted on its way back to the front
    for channel in (bones["leg_front_right"],):
        for j, t in enumerate((snort + 0.15,)):
            channel["rotation"].append((t, [-2, 0, 0], S))
            channel["position"].append((t, [0, 1.6, 0.4], S))
            for keyframes in channel.values():
                keyframes.sort(key=lambda frame: frame[0])
    bones["body"]["scale"] = keys((0, [1, 1, 1]), (sink, [1.03, 0.95, 1.02]), (bob, [1, 0.99, 1]),
                                  (press, [1.06, 0.9, 1.04]), (release - 0.06, [1.1, 0.85, 1.06]),
                                  (release, [0.88, 1.17, 0.93]), (land, [1.07, 0.93, 1.04]),
                                  (land + 0.1, [0.99, 1.03, 1]), (calm, [1, 1, 1]))
    bones.update({
        root: {"position": [(0, [0, 0, 0], None), (release - 0.06, [0, 0, 0], None), (release, [0, 2.6, 0], O),
                            (land, [0, 0, 0], I)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (sink, [-3, 0, 0], S), (press, [-5, 0, 0], S)]
                 + [(t, [-5, 3.5 * (-1) ** k, 0], S) for k, t in enumerate(shakes)]
                 + [(release, [-16, 0, 0], O), (land, [-10, 0, 0], I), (calm, [-14, 0, 0], S), (snort, [3, 0, 0], I)]
                 + [(snort + 0.07 * (k + 1), [-2, 13 * (-1) ** k, 5 * (-1) ** k], S) for k in range(4)]
                 + [(end, [0, 0, 0], S)],
                 "position": keys((0, [0, 0, 0]), (sink, [0, 1.1, 0]), (bob, [0, 0.5, 0]), (press, [0, 2, 0.3]),
                                  (release - 0.06, [0, 2.6, 0.5]), (release, [0, 0.5, -0.5]), (land, [0, 1, 0]),
                                  (calm, [0, 0.3, 0]), (snort, [0, 2.7, 0]), (snort + 0.3, [0, 2.4, 0]),
                                  (end, [0, 0, 0]))},
        "snout": {"scale": keys((0, [1, 1, 1]), (press, [1, 1, 1]), (release, [1.12, 1.15, 1]), (calm, [1, 1, 1]),
                                (snort, [1.2, 1.3, 1.15]), (snort + 0.1, [1, 1, 1]), (snort + 0.2, [1.2, 1.3, 1.15]),
                                (snort + 0.3, [1, 1, 1]))},
        "crest": {"rotation": [(0, [0, 0, 0], None), (press, [-8, 0, 0], S)]
                  + [(t, [-8, 0, 4 * (-1) ** k], S) for k, t in enumerate(shakes)]
                  + [(release, [6, 0, 0], O)]
                  + [(land + 0.04 * k, [2, 0, 4 * (-1) ** k], S) for k in range(6)]
                  + [(calm, [0, 0, 0], S), (end, [0, 0, 0], S)],
                  "scale": keys((0, [1, 1, 1]), (press, [1, 0.85, 1]), (release - 0.06, [1.02, 0.8, 1]),
                                (release, [1.12, 1.5, 1.08]), (land, [1.12, 1.25, 1.06]), (calm, [1.08, 1.2, 1.04]),
                                (snort, [1.02, 1.05, 1]), (end, [1, 1, 1]))},
        "mane": {"scale": keys((0, [1, 1, 1]), (press, [1, 0.85, 1]), (release, [1.1, 1.4, 1.1]),
                               (calm, [1.05, 1.15, 1]), (end, [1, 1, 1]))},
        "tail": {"rotation": [(0, [0, 0, 0], None), (press, [-20, 0, 0], S)]
                 + [(t, [-20, 10 * (-1) ** k, 0], S) for k, t in enumerate(shakes)]
                 + [(release, [40, 0, 0], O), (land, [15, 0, 0], S), (calm, [25, 0, 0], S), (snort, [-10, 20, 0], S),
                    (snort + 0.15, [-5, -20, 0], S), (end, [0, 0, 0], S)]},
    })
    bones.update(ears((0, 0, 0), (press, 30, 0), (release - 0.06, 40, 0), (release, -18, 20), (land, -5, 22),
                      (calm, 0, 15), (snort, 30, 0), (snort + 0.14, 10, 20), (snort + 0.28, 25, 0), (end, 0, 0)))
    bones.update(brows((0, 0, 0), (press, -0.6, -6), (release - 0.06, -0.7, -8), (release, 1.8, 9), (calm, 1.7, 8),
                       (snort, -0.4, -5), (end, 0, 0)))
    return once(model, length, bones)


# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {"attack": (0.5, 1.25), "charge_up": (0.6, 1.6)}


def animations(model):
    attack, charge_up = RELEASES["attack"], RELEASES["charge_up"]
    anims = {"animation.model.idle": idle(model), "animation.model.walk": walk(model),
             "animation.model.run": gallop(model, 0.48, 36, 1.4, 5, 2),
             "animation.model.charge": charge(model),
             "animation.model.attack": bladder_buster(model, *attack),
             "animation.model.charge_up": forced_charge(model, *charge_up)}
    poses = [("animation.model.attack", attack[0] + dt) for dt in (-0.37, -0.1, -0.04, 0, 0.06, 0.26, 0.4, 0.53)]
    poses += [("animation.model.charge_up", charge_up[0] + dt) for dt in (-0.28, -0.06, 0, 0.12, 0.36, 0.5, 0.6, 0.7)]
    return anims, poses


def corners(model, pose):
    """The corners of every cube in a pose, but for the flat planes: (cube, points)."""
    matrices = kit.bone_matrices(model, pose)
    for cube in model.cubes():
        if any(abs(a - b) < 1e-6 for a, b in zip(cube.frm, cube.to)):
            continue
        m, o = matrices[cube.bone.name]
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        points = np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3)
        yield cube, [m @ (rot @ (point - origin) + origin) + o for point in points]


def report(model, anims):
    """Where the points of its tusks are at the release of its attack, and what goes under the ground when it moves."""
    poses = kit.animation_json(anims)["animations"]
    release = RELEASES["attack"][0]
    for when, t in (("release", release), ("top of the toss", release + 0.06)):
        pose = kit.pose_from_animation(poses["animation.model.attack"], t)
        tip = [np.mean(points, 0) for cube, points in corners(model, pose)
               if cube.name == "tusk" and cube.params["t1"] > 0.99]
        print(f"  attack: the points of its tusks at y {tip[0][1] / 16:+.2f}, {-tip[0][2] / 16:+.2f} in front of its feet "
              f"(blocks), {when}")
    for name, animation in poses.items():
        lowest = {}
        for t in np.linspace(0, animation["animation_length"], 60):
            for cube, points in corners(model, kit.pose_from_animation(animation, t)):
                height = min(point[1] for point in points)
                if height < lowest.get(cube.bone.name, (-0.3,))[0]:
                    lowest[cube.bone.name] = (height, t)
        for bone, (height, t) in lowest.items():
            print(f"  {name}: {bone} {-height:.2f} units under the ground at {t:.2f} s")
