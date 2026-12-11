"""
The three Chapardams of Incarnam, the cats which stole living fires, made after their Dofus 3 sprites
(dofus-tools/monstres/incarnam) in the Minecraft style of the mod: one big box for the body, one for the head, stumps
for the legs, the face painted flat.
- acrocat: Chakrobat (monster 982), a long cat with a fat belly hanging by both arms under a pale cyan fire which flies,
  screaming, its feet and its tail dangling;
- tigrimas: Tigrimas (4106), a round cat leaning with its straight front paws on a cyan fire which carries it, its rear
  in the air, its tail up, laughing with its eyes shut;
- purrsnikit: Ronronchon (4105), an enormous cube of a cat, asleep, its small face low on it, a green fire under its
  right paw, a lime one under its left paw, and a cyan one held high by its tail, which comes from behind and bends over
  it.
Pale blue fur, white above, on the head and on the paws, teal underneath and on the soles, rosy wrinkled faces. The
fires are the ones of incarnam_fires.py: fire() builds them, flicker() burns them; they glow in full (in the
glowmask), the white fur a little (incarnam_halo.py).

Writes, for each of them:
- src/client/resources/assets/dofuscraft/geckolib/models/<id>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<id>.png and <id>_glowmask.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<id>.animation.json: idle, walk, run and the spells, see
  RELEASES; the fire that the tigrimas throws is its bone `fire`, hidden from the release to 1.35 s
- <models folder>/<id>.bbmodel and .png, to edit it in Blockbench (overwritten)
- <preview folder>/<id>/comparaison.png: the sprites of Dofus 3 and the model at the same moments, and front.png: the
  model alone

Run with: python tools/models/incarnam_cats.py [names...] [--models E:/Desktop/dofuscraft_models]
[--preview build/incarnam] [--no-export]. Needs numpy and Pillow.
"""
import numpy as np

import field_plants as fp
import incarnam_fires as fires
import model_kit as kit
import prespic as pr
from gobball_family import CLEAR, I, O, S, cell, noise, rgb
from incarnam_fires import cast, fire, flicker, merged, only

P = {name: rgb(value) for name, value in {
    "white": "#f3f8f9", "white_light": "#ffffff", "blue": "#bce3eb", "blue_light": "#c9eaf0",
    "tail": "#abdbe7", "teal": "#5cb5c8", "teal_light": "#68c1d2", "glow": "#a6f3e6",
    "black": "#2d0303", "line": "#3a3f45", "red": "#a81c17", "red_light": "#d03a2c", "rose": "#f7c6c2",
    "cheek": "#fbd5f7", "brow": "#8cc9dc", "gum": "#f08a94",
}.items()}


# --- materials ----------------------------------------------------------------------------------------------------

def fur(color):
    """Big patches of two close tones."""
    def paint(ctx):
        x, y, z = cell(ctx)
        return P[color + "_light"] if noise(x // 3, y // 3, z // 3, 7) > 0.5 else P[color]

    return paint


white, blue, teal = fur("white"), fur("blue"), fur("teal")


def coat(low, high, patch=None):
    """Blue fur, teal under `low`, white over `high`; `patch`: a white oval on its belly (center y, half width, half
    height)."""
    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down" or ctx.local[1] < low:
            return teal(ctx)
        if ctx.face == "up" or ctx.local[1] > high + (noise(x // 3, 0, z // 3, 2) > 0.5):
            return white(ctx)
        if patch and ctx.face == "north":
            middle, wide, tall = patch
            if (abs(ctx.local[0]) / wide) ** 2 + ((ctx.local[1] - middle) / tall) ** 2 < 1:
                return white(ctx)
        return blue(ctx)

    return paint


KEYS = {"W": "white", "K": "line", "D": "black", "R": "red", "r": "red_light", "P": "rose", "M": "cheek", "B": "brow",
        "T": "teal", "t": "tail", "U": "gum"}


def drawn(rows, around, top=0):
    """The front of a box drawn by rows, `top` rows under its upper edge, as seen from the front; . for what `around`
    paints there. It is in the middle of the front."""
    def paint(ctx):
        row, column = ctx.j - top, ctx.i - (ctx.w - len(rows[0])) // 2
        if ctx.face != "north" or not (0 <= row < len(rows) and 0 <= column < len(rows[0])) or rows[row][column] == ".":
            return around(ctx)
        return P[KEYS[rows[row][column]]]

    return paint


def ear(ctx):
    """A pointed ear, pale blue inside."""
    across = abs(ctx.i + 0.5 - ctx.w / 2)
    if ctx.face in ("east", "west", "up") and ctx.j < 1 or ctx.face in ("north", "south") and ctx.j < 1 and across > 1:
        return CLEAR
    return P["tail"] if ctx.face == "north" and across < 1 and ctx.j > 1 else P["white"]


def paw(light):
    """A white paw, lit by its fire on its inner side, from this height to its end."""
    def paint(ctx):
        c = ctx.cube
        lit = light[0] < ctx.local[1] < light[1] and ctx.face == ("west" if c.frm[0] + c.to[0] > 0 else "east")
        return P["glow"] if lit else white(ctx)

    return paint


def foot(ctx):
    """A leg of one box, its foot in front: its teal sole, its lighter toes; white on top."""
    if ctx.face == "north":
        return P["tail"] if ctx.j == 0 else P["teal"]
    return white(ctx) if ctx.face == "up" else blue(ctx)


def tail(root, light, start):
    """A tail, teal on the first `root` units from its start, at the height `start`, white from `light` units on."""
    def paint(ctx):
        along = ctx.local[1] - start
        return teal(ctx) if along < root else white(ctx) if along > light else blue(ctx)

    return paint


def both(function):
    """Builds something on the right (s = 1) and on the left (s = -1)."""
    for side, s in (("left", -1), ("right", 1)):
        function(side, s)


def chain(model, parent, start, thick, parts, material):
    """A tail: the bones `tail_1`, `tail_2`, each one at the end of the one before, from `start`; `parts` gives how long
    each one is, and how much it turns from the one before (0: straight up, + towards the back)."""
    (x, y, z), half = start, thick / 2
    for k, (length, turn) in enumerate(parts, 1):
        parent = model.bone(f"tail_{k}", (x, y, z), parent, (turn, 0, 0))
        model.cube(parent, (x - half, y - (half if k > 1 else 0), z - half), (x + half, y + length, z + half),
                   material, name="tail")
        y += length


# --- the acrocat --------------------------------------------------------------------------------------------------

SCREAM = ["WWWWWWWW",
          "BKKWWKKB",
          "WWKPPKWW",
          "WMMPPMMW",
          "WDDDDDDW",
          "WWDDDDWW",
          "WDRRRRDW",
          "WWRrrRWW"]


def acrocat():
    model, root = fp.frame("acrocat")
    fire(model, root, (0, 23, 0), "flying", "acrocat")
    # all the cat swings around its hands, its body turns around its middle
    cat = model.bone("cat", (0, 26, 0), root)
    body = model.bone("body", (0, 11, 0), cat)
    model.cube(body, (-5, 5, -4), (5, 14, 4), coat(6, 12, (9, 3.2, 2.6)), name="body")
    head = model.bone("head", (0, 14, 0), body)
    model.cube(head, (-4, 14, -4), (4, 22, 3), drawn(SCREAM, white), name="head")

    def side(name, s):
        bone = model.bone(f"ear_{name}", (3 * s, 20, 1), head, (0, 0, -56 * s))
        model.cube(bone, (3 * s - 2, 20, 1), (3 * s + 2, 25, 2), ear, name="ear")
        # its arms up along its head, the paws on both sides of the fire
        bone = model.bone(f"arm_{name}", (5 * s, 13, -1), body, (0, 0, 4 * s))
        model.cube(bone, (4 * s, 12, -2), (6 * s, 27, 0), paw((19, 99)), name="arm")
        # its legs dangling in front, showing their soles
        bone = model.bone(f"leg_{name}", (3 * s, 7, -2), body, (0, -12 * s, 0))
        model.cube(bone, (1 * s, 4, -7), (5 * s, 8, -2), foot, name="leg")

    both(side)
    chain(model, body, (0, 8, 3), 2, [(8, 160), (7, -70)], tail(3, 11, 8))
    return model


# --- the tigrimas -------------------------------------------------------------------------------------------------

LAUGH = ["WWWWWWWWWW",
         "WBKKWWKKBW",
         "WKWWPPWWKW",
         "WMMWPPWMMW",
         "WDDDDDDDDW",
         "WDWDDDDWDW",
         "WWDRrrRDWW",
         "WWWWWWWWWW"]
LEAN = 16  # how much its chest is raised, at rest


def tigrimas():
    model, root = fp.frame("tigrimas")
    fire(model, root, (0, 2, -4), "ridden", "will_o_the_wisp")
    hide = coat(13, 18)

    def lit(ctx):
        """Its coat, its chest lit by the fire from below."""
        if ctx.face == "down":
            return P["glow"] if ctx.local[2] < -2 else blue(ctx)
        if ctx.face == "north":
            return P["glow"] if ctx.local[1] < 14 else white(ctx)
        return hide(ctx)

    # a ball of a cat, its rear in the air
    body = model.bone("body", (0, 16, 1), root, (LEAN, 0, 0))
    model.cube(body, (-6, 12, -5), (6, 21, 7), lit, name="body")

    head = model.bone("head", (0, 19, -3), body, (-LEAN, 0, 0))
    model.cube(head, (-5, 17, -9), (5, 25, -2), drawn(LAUGH, white), name="head")

    def side(name, s):
        bone = model.bone(f"ear_{name}", (3 * s, 24, -5), head, (0, 0, -16 * s))
        model.cube(bone, (3 * s - 2, 24, -6), (3 * s + 2, 29, -5), ear, name="ear")
        # straight front paws, down on the fire
        bone = model.bone(f"leg_front_{name}", (3 * s, 15, -5), body, (-LEAN, 0, 5 * s))
        model.cube(bone, (2 * s, 9, -6), (4 * s, 16, -4), paw((0, 13)), name="paw")
        # its back legs hanging in the air behind
        bone = model.bone(f"leg_back_{name}", (5 * s, 14, 5), body, (-LEAN - 14, 0, -8 * s))
        model.cube(bone, (4.5 * s, 6, 4), (7.5 * s, 14, 7), coat(8, 11), name="leg")

    both(side)
    chain(model, body, (0, 17, 6), 2, [(9, 24), (9, -44)], tail(4, 11, 17))
    return model


# --- the purrsnikit -----------------------------------------------------------------------------------------------

SLEEP = ["..WWWWWWWW..",
         ".WWBBWWBBWW.",
         "WWKKWPPWKKWW",
         "WWWWWPPWWWWW",
         "WWMMWKKWMMWW",
         ".WWWKWWKWWW.",
         "..WWWWWWWW.."]
CYAN = (5, 21.5, 4)  # the middle of the fire held by its tail


def purrsnikit():
    model, root = fp.frame("purrsnikit")
    cat = model.bone("cat", (0, 0, 0), root)
    body = model.bone("body", (0, 1, 0), cat)
    model.cube(body, (-9, 1, -8), (9, 15, 9), drawn(SLEEP, coat(3, 10), 4), name="body")
    model.cube(body, (-7, 15, -6), (7, 17, 7), white, name="body")
    # its mouth, hidden behind its face when it sleeps
    mouth = model.bone("mouth", (0, 7, -6), body)
    model.cube(mouth, (-2, 5, -7), (2, 8, -5), lambda ctx: P["rose"] if ctx.face == "north" and ctx.j and 0 < ctx.i < 3
               else P["gum"], name="mouth")

    def side(name, s):
        bone = model.bone(f"ear_{name}", (5 * s, 14, -6), body, (0, 0, -8 * s))
        model.cube(bone, (5 * s - 2, 14, -7), (5 * s + 2, 19, -6), ear, name="ear")
        # a fire held against its side, its paw over it
        bone = model.bone(f"arm_{name}", (8 * s, 11, -4), body)
        shape, kind, prefix = ("held_green", "high_heat", "green_") if s > 0 else ("held_lime", "bonfire", "lime_")
        fire(model, bone, (11.5 * s, 3, -5), shape, kind, prefix)
        model.cube(bone, (8 * s, 9, -8), (15 * s, 12, -4), white, name="arm")
        # tiny feet
        bone = model.bone(f"leg_{name}", (4 * s, 2, -5), body, (0, -14 * s, 0))
        model.cube(bone, (2 * s, 0, -11), (6 * s, 3, -6), foot, name="leg")

    both(side)
    # its tail: up behind it, then over the cyan fire
    chain(model, body, (5, 3, 8), 4, [(23, 18), (11, -105)], tail(3, 18, 3))
    fire(model, body, (CYAN[0], CYAN[1] - 3.5, CYAN[2]), "held_cyan", "will_o_the_wisp", "cyan_")
    return model


BUILDS = {"acrocat": acrocat, "tigrimas": tigrimas, "purrsnikit": purrsnikit}


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x tips the top of a bone forward (what hangs from it swings back, a tail that hangs
# rises behind), -x back; +z tips it to its left, +y turns it to its left; positions: +x to its left, -z forward

def sample(anim, time):
    """The pose of one of these animations at a time."""
    return kit.pose_from_animation(kit.animation_json({"a": anim})["animations"]["a"], time)


def carried(model, anim, fire_bone, holder, point, parent=None, step=0.05):
    """Moves a fire with what holds it: its position follows `point`, given at rest, of the bone `holder`."""
    length, keys, point = anim["length"], [], np.array(point, dtype=float)
    m, o = kit.bone_matrices(model, {})[holder]
    held = np.linalg.inv(m) @ (point - o)
    for t in np.linspace(0, length, max(2, int(round(length / step)) + 1)):
        matrices = kit.bone_matrices(model, sample(anim, t))
        m, o = matrices[holder]
        place = m @ held + o
        if parent:
            pm, po = matrices[parent]
            place = np.linalg.inv(pm) @ (place - po)
        dx, dy, dz = place - point
        keys.append((round(float(t), 3), [round(-float(dx), 3), round(float(dy), 3), round(float(dz), 3)], None))
    anim["bones"].setdefault(fire_bone, {})["position"] = keys
    return anim


def on_the_ground(model, anim, root, step=0.04):
    """Raises the whole mob, by its root, when something of it would go under the ground."""
    length, n = anim["length"], int(round(anim["length"] / step))
    fine = [max(0.0, -fires.lowest(model, sample(anim, length * k / n / 4))) for k in range(4 * n + 1)]
    under = [fine[0]] + [max(fine[4 * k - 2:4 * k + 3]) for k in range(1, n)] + [fine[-1]]
    if max(under) > 0.02:
        anim["bones"][root] = {"position": [(round(length * k / n, 3), [0, round(u, 2), 0], None) for k,
                                            u in enumerate(under)]}
    return anim


def wave(length, amount, phase=0.0, base=0.0, axis=0, beats=1):
    """A rotation swinging `beats` times in the loop around `base`."""
    steps = 8 * beats
    keys = []
    for k in range(steps + 1):
        vector = [0, 0, 0]
        vector[axis] = round(base + amount * float(np.sin(2 * np.pi * (k * beats / steps + phase))), 2)
        keys.append((round(length * k / steps, 3), vector, None))
    return {"rotation": keys}


def swung(length, points):
    """A channel from its points (fraction of the loop, vector), eased."""
    return [(round(length * q, 3), v, None if k == 0 else S) for k, (q, v) in enumerate(points)]


def trembling(pose, bone, channel, amount, start, end, step=0.06, axis=0):
    """Keys of a pose held from `start` to `end`, a channel of a bone shaking."""
    frames, n = [], int(round((end - start) / step))
    for k in range(n + 1):
        channels = dict(pose.get(bone, {}))
        value = list(channels.get(channel, pr.REST[channel]))
        value[axis] += amount * (1 if k % 2 else -1) if 0 < k < n else 0
        frames.append((round(start + k * (end - start) / n, 3), {**pose, bone: {**channels, channel: value}}, S))
    return frames


def sides(name, rotation, **channels):
    """The same pose for a bone of both sides, mirrored."""
    x, y, z = rotation
    return {f"{name}_right": {"rotation": [x, y, z], **channels}, f"{name}_left": {"rotation": [x, -y, -z], **channels}}


# --- of the acrocat

def reach(height, forward=0.0):
    """Its body `height` units higher than at rest under its fire, its arms longer or shorter to hold it still."""
    scale = round((13 - height) / 13, 3)
    return {"body": {"position": [0, height, 0]}, **sides("arm", [forward, 0, 0], scale=[1, scale, 1])}


def acrocat_idle(model, length=4.48):
    """It hangs and swings a little, screaming; for a moment it panics and pedals in the air."""
    L = length
    panic = [(0.5 + k * 0.03, 28 if k % 2 else -22) for k in range(1, 9)]

    def kicks(s):
        return {"rotation": [(0, [0, 0, 0], None), (L * 0.2, [12 * s, 0, 0], S), (L * 0.4, [-10 * s, 0, 0], S)]
                + [(round(L * q, 3), [a * s, 0, 0], S) for q, a in panic] + [(L * 0.82, [0, 0, 0], S),
                                                                             (L, [0, 0, 0], None)]}

    return only(model, {"length": L, "loop": "loop", "bones": merged(
        flicker("flying", L, 4),
        {"cat": {"rotation": swung(L, [(0, [0, 0, 0]), (0.15, [3, 0, 2.5]), (0.35, [-4, 0, -2.5]), (0.5, [2, 0, 2]),
                                       (0.62, [-5, 0, -3]),
                                       (0.75, [4, 0, 3]), (0.88, [-2, 0, -1]), (1, [0, 0, 0])])},
         "fire": {"position": swung(L, [(0, [0, 0, 0]), (0.25, [0, 0.4, 0]), (0.5, [0, -0.3, 0]), (0.75, [0, 0.4, 0]),
                                        (1, [0, 0, 0])])},
         "head": {"rotation": swung(L, [(0, [0, 0, 0]), (0.2, [-4, 0, 3]), (0.4, [2, 0, -3]), (0.53, [-8, 0, 5]),
                                        (0.62, [-8, 0, -5]),
                                        (0.71, [-8, 0, 5]), (0.85, [0, 0, 0]), (1, [0, 0, 0])])},
         "leg_left": kicks(1), "leg_right": kicks(-1),
         "tail_1": wave(L, 9, 0, axis=2, beats=2), "tail_2": wave(L, 10, 0.7, 3, beats=2)})})


def acrocat_walk(model, length=0.88):
    """Its fire pulls it along: it swings back and forth under it, walking in the air."""
    L = length
    return only(model, {"length": L, "loop": "loop", "sounds": [(0.0, "walk")], "bones": merged(
        flicker("flying", L, 1, back=18),
        {"cat": {"rotation": swung(L, [(0, [9, 0, 2]), (0.5, [-9, 0, -2]), (1, [9, 0, 2])])},
         "fire": {"rotation": swung(L, [(0, [5, 0, 0]), (0.5, [-3, 0, 0]), (1, [5, 0, 0])]),
                  "position": swung(L, [(0, [0, 0, 0]), (0.5, [0, 0.8, 0]), (1, [0, 0, 0])])},
         "leg_left": wave(L, 32, 0, 14), "leg_right": wave(L, 32, 0.5, 14), "head": wave(L, 5, 0.3),
         "tail_1": wave(L, 12, 0.1, 14), "tail_2": wave(L, 16, 0.85)})})


def acrocat_run(model, length=0.48):
    """It is dragged, its body behind its fire, its legs running as fast as they can, its tail straight out behind."""
    L = length
    return only(model, {"length": L, "loop": "loop", "sounds": [(0.0, "run")], "bones": merged(
        flicker("flying", L, 1, back=66),
        {"cat": {"rotation": swung(L, [(0, [17, 0, 2]), (0.5, [21, 0, -2]), (1, [17, 0, 2])])},
         "body": {"rotation": swung(L, [(0, [-8, 0, 0]), (0.5, [-12, 0, 0]), (1, [-8, 0, 0])])},
         "fire": {"rotation": swung(L, [(0, [6, 0, 0]), (0.5, [2, 0, 0]), (1, [6, 0, 0])]),
                  "scale": swung(L, [(0, [1, 1, 1]), (0.5, [0.95, 0.97, 1.15]), (1, [1, 1, 1])])},
         "leg_left": wave(L, 58, 0, 18, beats=2), "leg_right": wave(L, 58, 0.5, 18, beats=2),
         "head": wave(L, 4, 0, -4, beats=2),
         "tail_1": wave(L, 8, 0, 60), "tail_2": wave(L, 22, 0.8, -40)})})


def acrocat_attack(model, release, length):
    """Souffle Céleste, like its AnimAttaque0: it lets itself drop at the end of its arms, its tail curled up, its fire
    squashed; pulls itself up behind it, its feet forward, and the fire, stretched then swollen, blows at `release`; it
    shakes there as long as the blow lasts, then comes down."""
    down = merged(reach(-1.8), {"cat": {"rotation": [4, 0, 0]},
                                "fire": {"position": [0, -0.6, 0], "scale": [1.1, 0.84, 1.1]},
                                **sides("leg", [38, 0, 0]), "tail_1": {"rotation": [62, 0, 0]},
                                "tail_2": {"rotation": [28, 0, 0]}, "head": {"rotation": [-10, 0, 0]}})
    lower = merged(down, reach(-2.4), {"cat": {"rotation": [8, 0, 0]}})
    up = {"cat": {"position": [0, 4.5, 5.5], "rotation": [-8, 0, 0]}, "body": {"rotation": [-6, 0, 0]},
          **sides("arm", [40, 0, 0], scale=[1, 0.6, 1]), **sides("leg", [-14, 0, 0]),
          "head": {"rotation": [-14, 0, 0]},
          "fire": {"position": [0, 0.5, -1], "scale": [1.04, 1.25, 1.04]}}
    blow = {**up, "cat": {"position": [0, 4, 5], "rotation": [-20, 0, 0]}, **sides("leg", [-30, -8, 0]),
            "fire": {"position": [0, -0.5, -3], "rotation": [10, 0, 0], "scale": [1.2, 1.1, 1.2]},
            "tail_1": {"rotation": [20, 0, 0]}}
    back = {**reach(-0.8), "cat": {"rotation": [7, 0, 0]}, **sides("leg", [20, 0, 0])}
    anim = cast(model, length, [
        (0, {}, None), (0.1, reach(0.6), S), (0.34, down, S), (0.52, lower, S), (release - 0.12, up, I),
        (release, blow, O),
        *trembling(blow, "cat", "rotation", 1.6, release + 0.06, 1.16, axis=2), (length - 0.14, back, S),
        (length, {}, S)])
    anim["bones"].update(flicker("flying", length, 1))
    return anim


BALL = {**sides("arm", [125, 0, 0], scale=[1, 0.7, 1]), **sides("leg", [-35, 0, 0]), "head": {"rotation": [25, 0, 0]},
        "tail_1": {"rotation": [60, 0, 0]}, "tail_2": {"rotation": [20, 0, 0]}}


def acrocat_cast(model, release, length):
    """Particules Spirituelles, like its AnimAttaque1: it swings back, then forward, lets go, spins curled up in front
    of its fire and over it, and lands on top at `release`, its arms open; it balances there, rolls down in front and
    grabs its fire again."""
    middle = 11.0  # the height of the middle of its body at rest

    def swing(angle, legs, **more):
        return {"cat": {"rotation": [angle, 0, 0]}, **sides("leg", [legs, 0, 0]),
                "tail_1": {"rotation": [angle * 0.5, 0, 0]}, **more}

    def rolling(y, z, turn):
        return {**BALL, "cat": {"position": [0, y - middle, z]},
                "body": {"rotation": [turn, 0, 0], "scale": [0.94, 0.94, 0.94]}}

    def standing(sway, squash=1.0, drop=0.0):
        s = round(1 + (1 - squash) / 2, 3)
        return {"cat": {"position": [0, 26 - drop, 0]}, "body": {"rotation": [-360, 0, sway], "scale": [s, squash, s]},
                **sides("arm", [0, 0, -82 + sway]), **sides("leg", [52, 0, 0]), "head": {"rotation": [-8, 0, -sway]},
                "tail_1": {"rotation": [72, 0, 0]}, "tail_2": {"rotation": [10, 0, 0]},
                "fire": {"position": [0, -drop, 0], "scale": [1 + drop / 14, 1 - drop / 14, 1 + drop / 14]},
                "crown": {"scale": [1.2, 0.35, 1.2]}, "tip": {"scale": [0.5, 0.5, 0.5]}}

    off = release + 0.48
    anim = cast(model, length, [
        (0, {}, None), (0.1, swing(-8, 10), S), (0.3, swing(54, 35, fire={"rotation": [10, 0, 0]}), S),
        (0.36, swing(56, 40), S),
        (0.6, swing(-50, -20, fire={"rotation": [-8, 0, 0]}), S), (0.68, rolling(13, -13, -110), None),
        (0.76, rolling(22, -15, -190), None),
        (0.84, rolling(34, -13, -260), None), (0.92, rolling(42, -6, -320), None),
        (release - 0.06, rolling(43, 0, -350), None),
        (release, standing(0, 0.8, 2.5), I), (release + 0.12, standing(5, 1.06), S), (release + 0.24, standing(-5), S),
        (release + 0.36, standing(3), S), (off - 0.04, standing(0, 0.92, 0.8), S),
        (off + 0.04, rolling(44, -3, -330), O),
        (off + 0.14, rolling(38, -12, -240), None), (off + 0.23, rolling(25, -15, -150), None),
        (off + 0.32, rolling(15, -12, -70), None),
        (off + 0.42, swing(-46, -20, fire={"position": [0, -0.8, 0], "rotation": [-8, 0, 0]}), O),
        (off + 0.64, swing(36, 30), S),
        (length - 0.13, swing(-9, 0), S), (length, {}, S)])
    anim["bones"]["tip"] = flicker("flying", length, 2)["tip"]
    return anim


# --- of the tigrimas

def paws(model, pose):
    """Where the middle of its front paws is."""
    matrices = kit.bone_matrices(model, pose)
    return sum(matrices[bone][0] @ (x, 10.0, -5.0) + matrices[bone][1] for bone,
               x in (("leg_front_left", -3.0), ("leg_front_right", 3.0))) / 2


def holding(model, frames):
    """The frames of a spell, its fire moved with its front paws: each frame is (time, pose, easing, hold), `hold` the
    place of the fire from its paws compared with the rest, None to leave it where the pose puts it."""
    result = []
    for time, pose, easing, hold in frames:
        if hold is not None:
            dx, dy, dz = paws(model, pose) - paws(model, {}) + np.array(hold, dtype=float)
            pose = {**pose, "fire": {**pose.get("fire", {}), "position": [round(-float(dx), 3), round(float(dy), 3),
                                                                          round(float(dz), 3)]}}
        result.append((time, pose, easing))
    return result


def laughing(start, end, step=0.11, nod=-9):
    """The keys of its head shaken by its laugh."""
    n = int(round((end - start) / step))
    return [(round(start + (end - start) * k / n, 3), [nod if k % 2 else nod * 0.25, 0, 0], S) for k in range(1, n)]


def tigrimas_idle(model, length=4.8):
    """It rides its fire, swaying, its tail curling, and bursts out laughing now and then."""
    L = length
    head = [(0, [0, 0, 0], None), *laughing(0.5, 1.5), (1.6, [0, 0, 0], S), (2.4, [2, 14, 3], S),
            (2.9, [2, 14, 3], None), (3.2, [0, 0, 0], S),
            *laughing(3.3, 4.3), (4.45, [0, 0, 0], S), (L, [0, 0, 0], None)]
    return only(model, {"length": L, "loop": "loop", "bones": merged(
        flicker("ridden", L, 4),
        {"body": {"rotation": swung(L, [(0, [0, 0, 0]), (0.25, [2, 0, 2]), (0.5, [0, 0, 0]), (0.75, [2, 0, -2]),
                                        (1, [0, 0, 0])])},
         "tigrimas": {"position": swung(L, [(0, [0, 0, 0])] + [(k / 8,
                                                                [0, 0.9 if k % 2 else 0, 0]) for k in range(1, 9)])},
         "head": {"rotation": head}, "leg_back_left": wave(L, 9, 0, 4, beats=3),
         "leg_back_right": wave(L, 9, 0.5, 4, beats=3),
         "tail_1": wave(L, 8, 0, axis=2, beats=2), "tail_2": wave(L, 16, 0.75, beats=2)})})


def tigrimas_walk(model, length=0.72):
    """It is carried along, bobbing, its tail waving behind."""
    L = length
    anim = only(model, {"length": L, "loop": "loop", "sounds": [(0.0, "walk")], "bones": merged(
        flicker("ridden", L, 1, back=12),
        {"body": {"rotation": swung(L, [(0, [3, 0, 2]), (0.5, [6, 0, -2]), (1, [3, 0, 2])])},
         "tigrimas": {"position": swung(L, [(0, [0, 0, 0]), (0.5, [0, 1.4, 0]), (1, [0, 0, 0])])},
         "fire": {"rotation": swung(L, [(0, [4, 0, 0]), (0.5, [-3, 0, 0]), (1, [4, 0, 0])])},
         "head": {"rotation": swung(L, [(0, [-2, 0, 0]), (0.25, [-7, 0, 0]), (0.5, [-3, 0, 0]), (0.75, [-8, 0, 0]),
                                        (1, [-2, 0, 0])])},
         "leg_back_left": wave(L, 18, 0, 16), "leg_back_right": wave(L, 18, 0.5, 16),
         "tail_1": wave(L, 10, 0, -6), "tail_2": wave(L, 26, 0.75, -8)})})
    return carried(model, anim, "fire", "body", (0, 11, -4), "tigrimas", step=L / 12)


def tigrimas_run(model, length=0.48):
    """It leans forward over its fire, which streams behind it, its rear and its tail in the wind."""
    L = length
    anim = only(model, {"length": L, "loop": "loop", "sounds": [(0.0, "run")], "bones": merged(
        flicker("ridden", L, 1, back=70),
        {"body": {"rotation": swung(L, [(0, [12, 0, 1.5]), (0.5, [16, 0, -1.5]), (1, [12, 0, 1.5])]),
                  "position": [(0, [0, 0, -2], None)]},
         "tigrimas": {"position": swung(L, [(0, [0, 0, 0]), (0.5, [0, 1, 0]), (1, [0, 0, 0])])},
         "fire": {"scale": swung(L, [(0, [1, 1, 1]), (0.5, [0.96, 0.95, 1.15]), (1, [1, 1, 1])])},
         "head": {"rotation": swung(L, [(0, [-14, 0, 0]), (0.5, [-19, 0, 0]), (1, [-14, 0, 0])])},
         **{bone: {"rotation": [(0, v, None)]} for bone, v in (("leg_front_left", [8, 0, 0]),
                                                               ("leg_front_right", [8, 0, 0]))},
         "leg_back_left": wave(L, 10, 0, 42), "leg_back_right": wave(L, 10, 0.5, 42),
         "tail_1": wave(L, 8, 0, -48), "tail_2": wave(L, 22, 0.75, -42)})})
    # its flame is wider in the wind, it shows on both sides of the paws of the cat
    crown = anim["bones"]["crown"]
    crown["scale"] = [(t, [round(x * 1.8, 3), round(y * 1.2, 3), round(z * 1.8, 3)], e) for t, (x, y, z), e in
                      crown["scale"]]
    return carried(model, anim, "fire", "body", (0, 11, -4), "tigrimas", step=L / 12)


def upright(angle, height, reach_up, back=0.0, spread=0.0):
    """Its body stood up by `angle` degrees, `height` units higher, its front legs at `reach_up` degrees from hanging
    (180: straight up) on both sides of its head, its back legs under it, its face in front."""
    apart = round(3.4 * min(1.0, reach_up / 150), 2)
    return {"body": {"rotation": [-angle, 0, 0], "position": [0, height, back]},
            "head": {"rotation": [angle * 0.85, 0, 0]},
            "leg_front_right": {"rotation": [angle - reach_up, 0, spread], "position": [-apart, 0, 0]},
            "leg_front_left": {"rotation": [angle - reach_up, 0, -spread], "position": [apart, 0, 0]},
            **sides("leg_back", [angle * 0.9, 0, 0]),
            "tail_1": {"rotation": [angle * 0.35, 0, 0]}, "tail_2": {"rotation": [angle * 0.25, 0, 0]}}


def tigrimas_attack(model, release, length):
    """Lancer de Feu Vif, like its AnimAttaque0: it swings its fire up in front of it, stands with it over its head,
    leans back, and throws it at `release`; it drops on its four paws and laughs, then, at 1.35, a new fire pops under
    its paws and lifts it up."""
    over = (0, 10.5, 1)
    low = {"body": {"rotation": [5, 0, 0], "position": [0, -1, 0]}, "fire": {"scale": [1.1, 0.82, 1.1]}}
    gone = {"scale": [0, 0, 0]}
    throw = {"body": {"rotation": [16, 0, 0], "position": [0, -1, -4]}, "head": {"rotation": [-8, 0, 0]},
             **sides("leg_front", [-62, 0, 0]),
             **sides("leg_back", [35, 0, 0]), "tail_1": {"rotation": [-20, 0, 0]}}

    def landed(y, nod):
        return {"body": {"rotation": [-4, 0, 0], "position": [0, y, 0]}, "head": {"rotation": [nod, 0, 0]},
                **sides("leg_front", [-16, 0, -10]),
                **sides("leg_back", [66, 0, -10]), "tail_1": {"rotation": [6, 0, 0]},
                "tail_2": {"rotation": [nod, 0, 0]}}

    frames = holding(model, [
        (0, {}, None, None), (0.18, low, S, (0, 0.4, 0)), (0.3, upright(22, 1, 85), S, (0, 1.5, -5)),
        (0.37, upright(44, 2, 135), None, (0, 4, -4)), (0.44, upright(62, 3, 172), O, over),
        (0.57, upright(74, 3, 196, 2), S, over)])
    thrown = {**throw, "fire": {"position": [0, 12, -16], "scale": [1, 1, 1]}}
    frames += [(release - 0.01, thrown, I), (release, {**throw, "fire": gone}, None),
               (release + 0.12, {**landed(-8.4, 6), "fire": gone}, I)]
    times = np.linspace(release + 0.22, 1.28, 7)
    frames += [(round(float(t), 3), {**landed(-8 if k % 2 else -8.4, -12 if k % 2 else 0), "fire": gone}, S) for k,
               t in enumerate(times)]
    frames += [(1.35, {**landed(-8.4, 4), "fire": {"scale": [0, 0, 0], "position": [0, -1, 0]}}, S),
               (1.47, {"body": {"position": [0, 2.2, 0], "rotation": [-5, 0, 0]},
                       "fire": {"scale": [1.2, 1.15, 1.2], "position": [0, 0.5, 0]},
                       **sides("leg_back", [-12, 0, 0])}, O),
               (1.58, {"body": {"position": [0, -0.8, 0], "rotation": [3, 0, 0]},
                       "fire": {"scale": [0.97, 0.94, 0.97]}}, S), (length, {}, S)]
    anim = cast(model, length, frames)
    anim["bones"].update(flicker("ridden", length, 1))
    return anim


def tigrimas_cast(model, release, length):
    """Reconstitution Céleste, like its AnimAttaque2: it presses on its fire, throws it up and stands straight under it
    at `release`, arms and tail stretched, bathed in its light, the fire turning above it; at 1.35 it comes back down on
    it."""
    above = (0, 11.5, 1)
    low = {"body": {"rotation": [5, 0, 0], "position": [0, -2, 0]}, "fire": {"scale": [1.12, 0.78, 1.12]}}

    def straight(height, sway, turn, size=1.0):
        pose = upright(82, height, 172, 0, 14)
        return {**pose, "tigrimas": {"rotation": [0, 0, sway]}, "head": {"rotation": [66, 0, -sway]},
                "fire": {"rotation": [0, turn, 0], "scale": [size, size, size]},
                "tail_1": {"rotation": [-38, 0, 0]}, "tail_2": {"rotation": [-50, 0, 0]}}

    frames = [(0, {}, None, None), (0.2, low, S, (0, 0.8, 0)), (0.3, upright(30, 2, 100), S, (0, 2, -5)),
              (0.38, upright(60, 4, 150), None, (0, 6, -2)), (release, straight(6.9, 0, 0, 1.15), O, above)]
    turns = (-60, -170, -120, -30, 30, 0)
    for k, turn in enumerate(turns):
        frames.append((round(release + 0.15 * (k + 1), 3), straight(6.9 + 0.5 * (k % 2), 2 if k % 2 else -2, turn,
                                                                    1.0 + 0.12 * (k % 2)), S, above))
    frames += [(1.42, upright(55, 3, 140), I, (0, 5, -3)), (1.5, upright(20, 1, 60), None, (0, 1, -3)),
               (1.58, {"body": {"rotation": [4, 0, 0], "position": [0, -1.2, 0]}, "fire": {"scale": [1.06, 0.9, 1.06]}},
                S, (0, 0.5, 0)),
               (length, {}, S, None)]
    anim = cast(model, length, holding(model, frames))
    anim["bones"].update(flicker("ridden", length, 1))
    return anim


# --- of the purrsnikit

# how its tail stretches out behind it, from its rest
TRAILING = {"tail_1": -52, "tail_2": -62}


def tail_pose(amount=1.0):
    return {bone: {"rotation": [round(x * amount, 2), 0, 0]} for bone, x in TRAILING.items()}


def three_fires(length, green, lime, cyan, back=0.0):
    """Its three fires burning, each at its own pace."""
    return merged(flicker("held_green", length, green, "green_", back * 0.4),
                  flicker("held_lime", length, lime, "lime_", back * 0.4),
                  flicker("held_cyan", length, cyan, "cyan_", back))


def purrsnikit_burning(model, anim, cycles, back=0.0):
    """Its three fires burn, and the one of its tail follows it."""
    anim["bones"] = merged(anim["bones"], three_fires(anim["length"], *cycles, back=back))
    step = anim["length"] / (48 if anim["length"] > 3 else 12) if anim.get("loop") == "loop" else 0.05
    return carried(model, only(model, anim), "cyan_fire", "tail_2", CYAN, "body", step=step)


def purrsnikit_idle(model, length=4.8):
    """It sleeps sitting, breathing slowly, its tail swaying with its fire; it nods, an ear twitches."""
    L = length
    breath = [(0, [1, 1, 1]), (0.25, [1.03, 1.035, 1.03]), (0.5, [1, 1, 1]), (0.75, [1.03, 1.035, 1.03]),
              (1, [1, 1, 1])]
    anim = {"length": L, "loop": "loop", "bones": merged(
        {"body": {"scale": swung(L, breath), "rotation": swung(L, [
            (0, [0, 0, 0]), (0.25, [-1, 0, 1]), (0.5, [0, 0, 0]), (0.62, [3.5, 0, 1]), (0.66, [-1.5, 0, 0]),
            (0.75, [-1, 0, -1]), (1, [0, 0, 0])])},
         "ear_left": {"rotation": swung(L, [(0, [0, 0, 0]), (0.3, [0, 0, 0]), (0.315, [0, 0, 20]), (0.33, [0, 0, -5]),
                                            (0.345, [0, 0, 18]),
                                            (0.37, [0, 0, 0]), (1, [0, 0, 0])])},
         "arm_right": {"rotation": swung(L, [(0, [0, 0, 0]), (0.25, [0, 0, -3]), (0.5, [0, 0, 1]), (0.75, [0, 0, -3]),
                                             (1, [0, 0, 0])])},
         "arm_left": {"rotation": swung(L, [(0, [0, 0, 0]), (0.3, [0, 0, 3]), (0.55, [0, 0, -1]), (0.8, [0, 0, 3]),
                                            (1, [0, 0, 0])])},
         "green_fire": {"rotation": swung(L, [(0, [0, 0, 0]), (0.5, [0, -8, 0]), (1, [0, 0, 0])])},
         "cyan_fire": {"rotation": swung(L, [(0, [0, 0, 0]), (0.4, [4, 16, 0]), (0.6, [4, 16, 0]), (0.8, [0, -10, 0]),
                                             (1, [0, 0, 0])])},
         "tail_1": wave(L, 4, 0, axis=2), "tail_2": wave(L, 5, 0.8, beats=2)})}
    return purrsnikit_burning(model, anim, (4, 3, 4))


def purrsnikit_walk(model, length=0.8):
    """It waddles on its tiny feet without waking up, from one side to the other."""
    L = length

    def step(first):
        up, down = (0.25, 0.75) if first else (0.75, 0.25)
        keys = {0: ([0, 0, 0], [0, 0, 0]), up: ([-30, 0, 0], [0, 2.2, -2]), 0.5: ([0, 0, 0], [0, 0, 0]),
                down: ([0, 0, 0], [0, 0, 1]),
                1: ([0, 0, 0], [0, 0, 0])}
        return {channel: swung(L, [(q, keys[q][k]) for q in sorted(keys)]) for k,
                channel in enumerate(("rotation", "position"))}

    anim = {"length": L, "loop": "loop", "sounds": [(0.0, "walk"), (L / 2, "walk")], "bones": {
        "cat": {"rotation": swung(L, [(0, [0, 0, 0]), (0.25, [0, 4, -7]), (0.5, [0, 0, 0]), (0.75, [0, -4, 7]),
                                      (1, [0, 0, 0])]),
                "position": swung(L, [(0, [0, 0, 0]), (0.25, [0, 1.3, 0]), (0.5, [0, 0, 0]), (0.75, [0, 1.3, 0]),
                                      (1, [0, 0, 0])])},
        "body": {"scale": swung(L, [(0, [1.05, 0.93, 1.05]), (0.25, [0.98, 1.04, 0.98]), (0.5, [1.05, 0.93, 1.05]),
                                    (0.75, [0.98, 1.04, 0.98]),
                                    (1, [1.05, 0.93, 1.05])])},
        "leg_right": step(True), "leg_left": step(False),
        "arm_right": wave(L, 4, 0.1, axis=2, beats=2), "arm_left": wave(L, 4, 0.6, axis=2, beats=2),
        "tail_1": wave(L, 4, 0, -6), "tail_2": wave(L, 6, 0.8, -4, beats=2)}}
    return purrsnikit_burning(model, anim, (1, 1, 1), 18)


def purrsnikit_run(model, length=0.52):
    """It bounds, stretched flat, its fires held back and its tail streaming behind, and lands on its belly."""
    L = length
    anim = {"length": L, "loop": "loop", "sounds": [(0.0, "run")], "bones": {
        "cat": {"position": swung(L, [(0, [0, 0, 0]), (0.15, [0, 0.4, 0]), (0.5, [0, 6.5, 0]), (0.8, [0, 4, 0]),
                                      (1, [0, 0, 0])]),
                "rotation": swung(L, [(0, [4, 0, 0]), (0.2, [-5, 0, 0]), (0.5, [7, 0, 0]), (0.8, [15, 0, 0]),
                                      (1, [4, 0, 0])])},
        "body": {"scale": swung(L, [(0, [1.12, 0.8, 1.08]), (0.2, [1, 0.96, 1.06]), (0.5, [0.94, 0.94, 1.2]),
                                    (0.8, [0.97, 0.95, 1.12]),
                                    (1, [1.12, 0.8, 1.08])]), "position": [(0, [0, 0.6, 0], None)]},
        "leg_right": {**wave(L, 16, 0.1, 20), "position": [(0, [0, 1, 8], None)]},
        "leg_left": {**wave(L, 16, 0.25, 20), "position": [(0, [0, 1, 8], None)]},
        "arm_right": {"rotation": swung(L, [(0, [12, 0, 0]), (0.5, [22, 0, -14]), (1, [12, 0, 0])])},
        "arm_left": {"rotation": swung(L, [(0, [12, 0, 0]), (0.5, [22, 0, 14]), (1, [12, 0, 0])])},
        **{bone: wave(L, 4 + 2 * k, 0.9 - k * 0.2, x) for k, (bone, x) in enumerate(TRAILING.items())}}}
    return purrsnikit_burning(model, anim, (1, 1, 1), 62)


def all_fires(scale):
    """Its three fires squashed or stretched, their eyes with them."""
    return {f"{prefix}fire": {"scale": scale} for prefix in ("green_", "lime_", "cyan_")}


WIDE, SQUINT = all_fires([0.94, 1.18, 0.94]), all_fires([1.08, 0.7, 1.08])
ROAR = {"mouth": {"position": [0, 0, -2.4], "scale": [1.5, 1.4, 1]}}


def purrsnikit_attack(model, release, length):
    """Écrasement du Ronronchon, like its AnimAttaque1: it gathers, shoots up, floats high in the air, its feet and its
    tail spread, and falls flat on its belly at `release`; it bounces, roaring, then sits back."""
    squash = {"body": {"scale": [1.16, 0.74, 1.16]}, "tail_2": {"rotation": [-12, 0, 0]}, **SQUINT}
    shot = {"cat": {"position": [0, 13, 0]}, "body": {"scale": [0.82, 1.35, 0.82]}, **sides("leg", [78, 0, 0]),
            "tail_1": {"rotation": [-30, 0, 0]},
            "tail_2": {"rotation": [-40, 0, 0]}, **WIDE, **sides("arm", [0, 0, 12])}

    def floating(height, sway, tilt):
        return {"cat": {"position": [0, height, 0], "rotation": [tilt, 0, sway]}, "body": {"scale": [1.06, 0.95, 1.04]},
                **WIDE,
                **sides("leg", [-26, -20, 0], position=[0, 0.3, -1]), **sides("arm", [0, 0, 8]), **tail_pose(0.9)}

    fall = {"cat": {"position": [0, 12, 0], "rotation": [10, 0, 0]}, "body": {"scale": [0.84, 1.3, 0.84]},
            **WIDE, **sides("leg", [70, 0, 0]),
            **sides("arm", [0, 0, 24]), "tail_1": {"rotation": [25, 0, 0]}, "tail_2": {"rotation": [15, 0, 0]}}
    flat = {"body": {"scale": [1.42, 0.46, 1.42], "position": [0, -0.6, -1], "rotation": [4, 0, 0]}, **SQUINT,
            **sides("leg", [10, -30, 0]),
            **sides("arm", [0, 0, -10]), "tail_2": {"rotation": [-20, 0, 0]}}
    bounce = {"cat": {"position": [0, 6, 0], "rotation": [-9, 0, 0]}, "body": {"scale": [0.97, 1.08, 0.97]}, **ROAR,
              **WIDE, **sides("leg", [-24, -14, 0], position=[0, 0.3, -1]),
              "tail_2": {"rotation": [12, 0, 0]}}
    top = {**bounce, "cat": {"position": [0, 6.6, 0], "rotation": [-11, 0, 3]}}
    down = {"body": {"scale": [1.1, 0.84, 1.1]}, "mouth": {"position": [0, 0, -2.3], "scale": [1, 0.6, 1]},
            "tail_2": {"rotation": [-8, 0, 0]}}
    anim = cast(model, length, [
        (0, {}, None), (0.1, {"body": {"scale": [0.98, 1.05, 0.98]}}, S), (0.25, squash, S), (0.36, shot, O),
        (0.46, floating(22, 4, 6), O),
        (0.56, floating(24, -3, 8), S), (0.66, floating(24.4, 3, 10), S), (0.76, floating(23.5, 0, 12), S),
        (release - 0.06, fall, I),
        (release, flat, None), (release + 0.05, flat, None), (release + 0.16, bounce, O), (release + 0.26, top, S),
        (release + 0.4, down, I), (release + 0.52, {"cat": {"position": [0, 0.8, 0]},
                                                    "body": {"scale": [0.98, 1.05, 0.98]}}, O),
        (length, {}, S)])
    return purrsnikit_burning(model, anim, (2, 1, 1))


def purrsnikit_cast(model, release, length):
    """Ron-Ron: from its rest pose, it breathes in and swells, then purrs from `release`, its whole body vibrating, its
    fires with it."""
    swell = {"body": {"scale": [1.13, 1.14, 1.13]}, **sides("arm", [0, 0, -8]),
             **WIDE}
    frames = [(0, {}, None), (release - 0.12, swell, S), (release - 0.04, swell, None)]
    end, n = length - 0.14, 9
    for k in range(n + 1):
        s = 1 if k % 2 else -1
        fade = 1 - 0.5 * k / n
        shaken = {fire_bone: {**squashed, "rotation": [0, 0, 5 * s * fade * (1 if "green" in fire_bone else -1)]}
                  for fire_bone, squashed in SQUINT.items()}
        frames.append((round(release + (end - release) * k / n, 3), {
            "cat": {"position": [0.6 * s * fade, 0, 0], "rotation": [0, 0, 1.6 * s * fade]},
            "body": {"scale": [1.08 + 0.025 * s, 0.98 - 0.02 * s, 1.08 + 0.025 * s]},
            "tail_2": {"rotation": [4 * s * fade, 0, 0]}, **shaken}, None))
    anim = cast(model, length, frames + [(length, {}, S)])
    return purrsnikit_burning(model, anim, (1, 1, 1))


def purrsnikit_summon(model, release, length):
    """Invocation de Feu de Joie, like its AnimAttaque0: it rears up roaring on one foot, its tail and its fires thrown
    back, then bends forward, the fire at the end of its tail whipped over its head: it spits a flame ahead at
    `release`."""
    rear = {"cat": {"rotation": [-17, 0, 4], "position": [0, 1, 1]}, "body": {"scale": [0.96, 1.1, 0.96]}, **ROAR,
            "leg_left": {"rotation": [-32, 20, 0], "position": [0, 0.5, -1]}, "leg_right": {"rotation": [17, 0, 0]},
            **tail_pose(0.55),
            **sides("arm", [8, 0, -12]), **WIDE}
    roar = {**rear, "cat": {"rotation": [-20, 0, 5], "position": [0, 1.4, 1]},
            "mouth": {"position": [0, 0, -2.4], "scale": [1.7, 1.6, 1]}}
    whip = {"tail_1": {"rotation": [24, 0, 0], "position": [0, 3, -1]}, "tail_2": {"rotation": [6, 0, 0]}}
    bent = {"cat": {"rotation": [8, 0, 0]}, "body": {"scale": [1.08, 0.86, 1.08]},
            **sides("leg", [-8, 0, 0]), **whip,
            **sides("arm", [-8, 0, 0]), **SQUINT}
    spit = {"cat": {"rotation": [13, 0, 0], "position": [0, 0.4, -1]}, "body": {"scale": [1.02, 0.94, 1.05]}, **ROAR,
            **sides("leg", [-13, 0, 0]), **whip, **sides("arm", [-16, 0, -6]), **WIDE,
            "cyan_fire": {"scale": [1.2, 1.2, 1.2]}}
    anim = cast(model, length, [
        (0, {}, None), (0.07, {"body": {"scale": [1.05, 0.93, 1.05]}}, S), (0.18, rear, O), (0.33, roar, S),
        (0.44, bent, I), (release - 0.08, bent, None),
        (release, spit, I), *trembling(spit, "cat", "rotation", 1.2, release + 0.07, 1.25, axis=2),
        (length - 0.2, {"cat": {"rotation": [-4, 0, 0]}, "tail_2": {"rotation": [-6, 0, 0]}}, S), (length, {}, S)])
    return purrsnikit_burning(model, anim, (2, 1, 1))


# the times the spells leave in their animations, and their lengths (seconds)
RELEASES = {"acrocat": {"attack": (0.75, 1.5), "cast": (1.05, 2.5)},
            "tigrimas": {"attack": (0.65, 1.7), "cast": (0.45, 1.7)},
            "purrsnikit": {"attack": (0.9, 1.75), "cast": (0.4, 0.9), "summon": (0.65, 1.7)}}


def animations(model, name):
    functions = {key[len(name) + 1:]: function for key, function in globals().items() if key.startswith(name + "_")}
    anims = {f"animation.model.{loop}": functions[loop](model) for loop in ("idle", "walk", "run")}
    anims.update({f"animation.model.{spell}": functions[spell](model, *times) for spell,
                  times in RELEASES[name].items()})
    return anims if name == "tigrimas" else {key: on_the_ground(model, anim, name) for key, anim in anims.items()}


# for the sheets: how many pixels of the sprites for a unit, what the renders show, the frames of Dofus 3 and the
# moments
PIXELS = {"acrocat": 16, "tigrimas": 13.5, "purrsnikit": 17}
BOXES = {"acrocat": (((-9, 0, -9), (9, 34, 12)), ((-10, 0, -20), (10, 46, 18))),
         "tigrimas": (((-9, 0, -10), (9, 32, 14)), ((-10, 0, -16), (10, 42, 18))),
         "purrsnikit": (((-15, 0, -12), (15, 31, 15)), ((-16, 0, -16), (16, 54, 22)))}


def at(*frames, scale=1.0):
    return [(f, f / 25 * scale) for f in frames]


ROWS = {
    "acrocat": [("walk", "AnimMarche_1", at(0, 5, 11, 16)), ("run", "AnimCourse_1", at(0, 3, 6, 9)),
                ("run", "AnimCourse_5", at(0, 6)),
                ("attack", "AnimAttaque0_1", [(0, 0), (6, 0.24), (10, 0.45), (14, 0.63), (18, 0.75), (30, 1.0),
                                              (50, 1.4)]),
                ("cast", "AnimAttaque1_1", [(0, 0), (8, 0.33), (12, 0.46), (16, 0.6), (18, 0.7), (21, 0.82), (24, 0.95),
                                            (28, 1.12)]),
                ("cast", "AnimAttaque1_1", [(36, 1.4), (40, 1.58), (43, 1.7), (46, 1.83), (49, 1.95), (52, 2.05),
                                            (56, 2.2), (61, 2.42)])],
    "tigrimas": [("walk", "AnimMarche_1", at(0, 5, 9, 14)), ("run", "AnimCourse_1", at(0, 3, 6, 9)),
                 ("run", "AnimCourse_5", at(0, 6)),
                 ("attack", "AnimAttaque0_1", [(0, 0), (6, 0.2), (8, 0.31), (9, 0.37), (11, 0.44), (14, 0.57),
                                               (20, 0.8)]),
                 ("attack", "AnimAttaque0_1", [(28, 1.1), (34, 1.35), (36, 1.41), (38, 1.5), (41, 1.66)]),
                 ("cast", "AnimAttaque2_1", [(0, 0), (6, 0.2), (8, 0.31), (9, 0.38), (11, 0.46), (36, 1.45),
                                             (40, 1.6)])],
    "purrsnikit": [("walk", "AnimMarche_1", at(0, 5, 10, 15)), ("run", "AnimCourse_1", at(0, 3, 6, 9)),
                   ("run", "AnimCourse_5", at(0, 6)),
                   ("attack", "AnimAttaque1_1", [(0, 0), (6, 0.25), (9, 0.36), (15, 0.6), (21, 0.85), (22, 0.92)]),
                   ("attack", "AnimAttaque1_1", [(28, 1.1), (33, 1.3), (38, 1.45)]),
                   ("cast", "AnimStatique_1", [(0, 0), (0, 0.3), (0, 0.5)]),
                   ("summon", "AnimAttaque0_1", [(0, 0), (4, 0.16), (8, 0.32), (12, 0.48), (16, 0.65), (26, 1.05),
                                                 (38, 1.6)])],
}


def main():
    args = fires.arguments()
    for name in args.names or list(BUILDS):
        model = BUILDS[name]()
        anims = animations(model, name)
        fires.write(model, anims, name, args, 128)
        fires.comparison(model, anims, name, ROWS[name], args.preview, PIXELS[name], *BOXES[name], scale=15,
                         spell_scale=9)


if __name__ == "__main__":
    main()
