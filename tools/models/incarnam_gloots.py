"""
The three gloots of the lake of Incarnam (Gloots of Dofus 3, race 144), living water, made after their Dofus 3 sprites
(dofus-tools/monstres/incarnam) in the Minecraft style of the piwi and the evil dandelion: each is one big box of
see-through water (an alpha of 190, the renderer draws it translucent) with a smaller plate on top and a thin puddle
under it, its face painted on its front, blue low down, lighter above, its edges pale, a pink shine on a corner.
- lil_gloot (Petit Gloot, monster 4109, bone 3247): a low drop, two huge round eyes squinting at each other, ringed
  with dark; its whole body turns into a long spike lying on the ground when it strikes (bone `spike`, two boxes which
  fit inside its body, stretched);
- pliplop (Plikplok, monster 4108, bone 3248): a ball with big cream eyes, a red nose, a wide crooked mouth with two
  fangs, a drop of water on each side, which stay on the ground when it jumps;
- splatch_fountain (Grand Splatch, monster 4110, bone 3249): a tall bell, its eyes shut tight, sulking, a huge shine on
  its head, a drop on each side too; it turns into one giant arm (bone `arm`) to strike.

Writes, for each (all of them, or the ones named):
- src/client/resources/assets/dofuscraft/geckolib/models/<name>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>.animation.json: idle, walk, run and attack (see
  RELEASES for when their spells leave); the spike, the arm and the drop in the air are hidden by a scale of 0
- <models folder>/<name>.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- <preview folder>/<name>/comparaison.png: the Dofus sprites and the model at the same moments, side by side; front.png:
  the model alone

Run with: python tools/models/incarnam_gloots.py [names] [--models E:/Desktop/dofuscraft_models]
[--preview build/incarnam] [--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageOps

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import prespic as pr
from gobball_family import CLEAR, I, O, S, mix, noise, rgb

SPRITES = Path("E:/Desktop/dofus-tools/monstres/incarnam")
cast, only = pr.cast, fp.only

SHINE, RIM = rgb("#ffe7ef"), rgb("#bfeff2")
GLASS = 190  # how opaque the water is, out of 255; the faces and the shines are opaque


# --- materials ----------------------------------------------------------------------------------------------------

def bright(color, face):
    """The game darkens the sides of the cubes, water does not go dark: their texels are painted brighter."""
    factor = 1 if face == "up" else max(1.0, min(1.28, 268 / max(color[:3])))
    return tuple(min(255, int(c * factor)) for c in color[:3])


def patch(light, base, x, y, z, size=3):
    """One of two close tones, in patches of `size` texels."""
    return light if noise(x // size, y // size, z // size, 7) > 0.5 else base


def water(*bands, face=(), colors=None, shines=(), edge=False, size=3):
    """See-through water in bands from the bottom up: (the height where the band starts, its two tones), the limits
    between them wavy, with pale upper edges if `edge`. `face`: its front, row by row as it is seen, painted with
    `colors`. `shines`: (texels, color), texels being cells (x, y, z) of the model. `size`: the one of its patches.
    What stands on another box has no bottom: it would flicker with the top of the other, seen through the water."""
    bands = [(start, rgb(light), rgb(base)) for start, light, base in bands]
    colors = {key: rgb(color) for key, color in (colors or {}).items()}

    def paint(ctx):
        if ctx.face == "north" and face and face[ctx.j][ctx.i] != " ":
            return colors[face[ctx.j][ctx.i]]
        if ctx.face == "down" and ctx.cube.frm[1] > 0:
            return CLEAR
        c, at = ctx.cube, tuple(int(math.floor(v)) for v in ctx.local - np.array(kit.NORMALS[ctx.face]) * 0.5)
        x, y, z = at
        for texels, color in shines:
            if at in texels:
                return color
        wave = 1 if noise(x // size, 0, z // size, 7) > 0.5 else 0
        _, light, base = [band for band in bands if y >= band[0] + wave or band is bands[0]][-1]
        color = patch(light, base, x, y, z, size)
        if ctx.face == "up":
            color = RIM if edge and min(x - c.frm[0], c.to[0] - 1 - x, z - c.frm[2], c.to[2] - 1 - z) < 1 else light
        return bright(color, ctx.face) + (GLASS,)

    return paint


def puddle(colors, rim, alpha, reach):
    """A flat puddle seen from above, its outline uneven: `reach` gives its radius at each of 12 directions, from its
    front (-z) round by its right."""
    light, base, rim = (rgb(color)[:3] + (alpha,) for color in (*colors, rim))

    def outside(x, z):
        turn = (math.degrees(math.atan2(x, -z)) % 360) / 30
        k = int(turn) % 12
        a, b = reach[k], reach[(k + 1) % 12]
        f = turn - int(turn)
        f = f * f * (3 - 2 * f)
        return math.hypot(x, z) > a + (b - a) * f

    def paint(ctx):
        x, z = ctx.local[0], ctx.local[2]
        if ctx.face != "up" or outside(x, z):
            return CLEAR
        if any(outside(x + i, z + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            return rim
        return patch(light, base, int(math.floor(x)), 0, int(math.floor(z)))

    return paint


DROP = {"top": rgb("#58ecec"), "light": rgb("#b4f9f7"), "side": rgb("#38a9bb"), "low": rgb("#2f8ea6")}


def droplet(ctx):
    """A drop of water: its top bright, a light on it."""
    c = ctx.cube
    if ctx.face != "up":
        return DROP["side"] if ctx.local[1] > c.frm[1] + 1 else DROP["low"]
    return DROP["light"] if 1 < c.to[0] - ctx.local[0] < 3 and 1 < ctx.local[2] - c.frm[2] < 3 else DROP["top"]


def frame(name, wide, *material):
    """A model with its root and its puddle, `wide` units wide."""
    model, root = fp.frame(name)
    bone = model.bone("puddle", (0, 0, 0), root)
    model.cube(bone, (-wide / 2, 0.3, -wide / 2), (wide / 2, 0.3, wide / 2), puddle(*material), name="puddle")
    return model, root


def drops(model, root, **places):
    """A drop on the ground on each side of it: (x, z)."""
    parent = model.bone("drops", (0, 0, 0), root)
    for side, (x, z) in places.items():
        bone = model.bone(f"drops_{side}", (0, 0, 0), parent)
        model.cube(bone, (x - 2, 0, z - 2), (x + 2, 2, z + 2), droplet, name="drop")


# --- the lil gloot --------------------------------------------------------------------------------------------------

# its eyes: R their dark ring, W the white, P the pupils, on the inner side
LIL_FACE = ["            ",
            " RRRR  RRRR ",
            "RWWWWRRWWWWR",
            "RWWPPRRPPWWR",
            "RWWPPRRPPWWR",
            "RWWWWRRWWWWR",
            " RRRR  RRRR "]
# its spike, from its point back
SPIKE = [rgb(color) for color in ("#e9ffff", "#8ff4f2", "#62e6e1", "#4fd0d2", "#38b6be", "#2fa4b4", "#2f8fa6",
                                  "#2f7f9c", "#326e94", "#32658c")]


def stretched(ctx):
    """The spike, each row of texels longer than it is wide once it is stretched; its point is open at its back."""
    if ctx.face == "south" and ctx.cube.frm[2] < 0:
        return CLEAR
    at = int(math.floor(ctx.local[2] + 5)) if ctx.face not in ("north", "south") else 0 if ctx.cube.frm[2] < 0 else 5
    edge = ctx.face == "up" and min(ctx.local[0] - ctx.cube.frm[0], ctx.cube.to[0] - ctx.local[0]) < 1
    color = SPIKE[min(9, at)]
    return bright(mix(color, RIM, 0.5) if edge else color, ctx.face) + (GLASS,)


def lil_gloot():
    model, root = frame("lil_gloot", 18, ("#417f9b", "#3a7590"), "#a9ccd6", 160,
                        (9, 7.5, 7.5, 7.5, 8, 7.5, 7.5, 7, 7.5, 7.5, 7, 8))
    material = water((0, "#3a78a6", "#3670a0"), (2, "#33b9c5", "#2dadba"), (5, "#5ce6e2", "#50dcd9"),
                     edge=True, face=LIL_FACE, colors={"R": "#35707f", "W": "#ffffff", "P": "#051512"},
                     shines=[({(x, 6, z) for x in (3, 4) for z in (-6, -5)}, SHINE)])
    body = model.bone("body", (0, 0, 0), root)
    model.cube(body, (-6, 0, -6), (6, 7, 6), material, name="body")
    model.cube(body, (-4, 7, -4), (4, 9, 4), water((7, "#7ff3ef", "#6cebe7")), name="top")
    # its whole body stretched into a spike lying on the ground: LONG times as long as here, where it is inside it
    spike = model.bone("spike", (0, 0, 5), root)
    model.cube(spike, (-5, 0, 0), (5, 6, 5), stretched, name="spike")
    model.cube(spike, (-3, 1, -5), (3, 5, 0), stretched, name="spike_point")
    # the drop it spits when it spouts while waiting
    bone = model.bone("spout", (0, 3, 0), root)
    model.cube(bone, (-2, 3, -2), (2, 6, 2), droplet, name="drop")
    return model


# --- the pliplop ----------------------------------------------------------------------------------------------------

# R the rim of its eyes, C their cream, P the pupils, N its nose; K its mouth, T the tongue, W the fangs
PLI_FACE = ["        RRRR  ",
            " RRRRR RCCCCR ",
            "RCCCCCRRCCCCR ",
            "RCCCPPNNPPCCR ",
            "RCCCPPNNPPCCR ",
            "RCCCCCRRCCCCR ",
            " RRRRR  RRRR  ",
            "           KK ",
            "  KKKKKKKKKWK ",
            "  KWWKTTTTKK  ",
            "    KKKKKK    "]


def pliplop():
    model, root = frame("pliplop", 20, ("#4489a6", "#3f809c"), "#a9ccdc", 150,
                        (10.5, 8.5, 8.5, 8.5, 9, 8.5, 8.5, 8, 8.5, 9, 8, 9))
    drops(model, root, right=(9.5, 1.5), left=(-9, -8.5))
    material = water((0, "#4189a5", "#3b7f9b"), (3, "#3ab0c0", "#34a4b5"), (6, "#4cd5d9", "#43cace"), edge=True,
                     face=PLI_FACE, colors={"R": "#17918f", "C": "#fffbea", "P": "#0d2230", "N": "#e2554a",
                                            "K": "#0a0c10", "T": "#a01a16", "W": "#ffffff"},
                     shines=[({(x, 10, z) for x in (4, 5) for z in (-7, -6)}, SHINE)])
    body = model.bone("body", (0, 0, 0), root)
    model.cube(body, (-7, 0, -7), (7, 11, 7), material, name="body")
    model.cube(body, (-5, 11, -5), (5, 13, 5), water((11, "#86f6f4", "#72efed")), name="top")
    return model


# --- the splatch fountain -------------------------------------------------------------------------------------------

# K its eyes shut tight, B its brows, L the bags under its eyes, m its sulking mouth
SPL_FACE = ["                ",
            "                ",
            " KK  BB  BB  KK ",
            "  KKK      KKK  ",
            "    KKK  KKK    ",
            "  LLLL    LLLL  ",
            "                ",
            "                ",
            "    mmmmmmmm    ",
            "   mm      mm   ",
            "  mm        mm  "] + ["                "] * 9


def splatch_fountain():
    model, root = frame("splatch_fountain", 24, ("#5c8ba3", "#558299"), "#9dbdcb", 130,
                        (12, 10.5, 10.5, 11, 11.5, 10.5, 10.5, 10, 10.5, 11, 10, 11))
    drops(model, root, right=(11, -2), left=(-5, -10.5))
    # its shine, on the front right of its head
    shines = [({(x, y, z) for x in (2, 3, 4) for y in (21, 22, 23) for z in (-6, -5, -4)} - {(2, 21, -6)}, SHINE),
              ({(x, y, z) for x in range(0, 6) for y in (20, 21, 22, 23) for z in range(-6, -1)}, rgb("#a4f0f2"))]
    body = model.bone("body", (0, 0, 0), root)
    model.cube(body, (-8, 0, -8), (8, 20, 8),
               water((0, "#4489a5", "#40829e"), (5, "#3ea9ba", "#3aa1b3"), (10, "#44cdd2", "#3fc4ca"),
                     (14, "#55e3e5", "#4cdcdf"), edge=True, size=4, face=SPL_FACE,
                     colors={"K": "#06181c", "B": "#c4ffff", "L": "#a9c4ea", "m": "#0f4a56"}), name="body")
    top = model.bone("top", (0, 20, 0), body)
    model.cube(top, (-6, 20, -6), (6, 24, 6), water((20, "#5ceef1", "#4ce7ec"), shines=shines), name="top")
    giant_arm(model, root)
    return model


EDGE = rgb("#dffcff")
FINGERS = (9, 12, 13, 11)  # how long its fingers are, from the little one


def palm(ctx):
    """The palm, outlined with white, the shine of its head in its middle."""
    c = ctx.cube
    x, y = ctx.local[0], ctx.local[1]
    if ctx.face not in ("north", "south"):
        return EDGE if ctx.face == "up" else rgb("#8deaf0")
    if min(x - c.frm[0], c.to[0] - x) < 1:
        return EDGE
    if abs(x) < 1.5 and 36 < y < 38:
        return SHINE
    if abs(x) < 3.5 and 34 < y < 39 and (abs(x) < 2.5 or 35 < y < 38):
        return rgb("#a7f2f4")
    return rgb("#8ff0ec") if y < 33 else rgb("#4fd2de")


def fingers(ctx):
    """Four fingers of three texels in one box, what is between them and over them cut out."""
    x, y = int(ctx.local[0] + 7.5), int(math.floor(ctx.local[1] - 40 - (0.5 if ctx.face == "up" else 0)))
    x = {"east": 14, "west": 0}.get(ctx.face, x)
    if x % 4 == 3 or y >= FINGERS[x // 4]:
        return CLEAR
    left = FINGERS[x // 4] - y
    return EDGE if left == 1 else rgb("#92ecf5") if left < 6 else rgb("#6fdfe8")


def thumb(ctx):
    return EDGE if ctx.local[1] > 41 else rgb("#c3fef5") if ctx.local[1] > 36 else rgb("#8eeaf0")


def giant_arm(model, root):
    """The giant left arm it turns into, upright, its palm in front, its thumb on its right; blue at its foot, pale at
    its wrist, its hand cyan with a white outline."""
    flesh = water((0, "#38749a", "#326786"), (5, "#36a0b0", "#328fa4"), (10, "#45e2da", "#3fdbd3"),
                  (20, "#90f2e9", "#80ebe2"), (26, "#d2fff9", "#c3fef5"))
    arm = model.bone("arm", (0, 0, 0), root)
    model.cube(arm, (-7, 0, -6), (7, 16, 6), flesh, name="arm")
    forearm = model.bone("forearm", (0, 15, 0), arm)
    model.cube(forearm, (-5, 15, -4), (5, 31, 4), flesh, name="forearm")
    hand = model.bone("palm", (0, 30, 0), forearm)
    model.cube(hand, (-7.5, 30, -3), (7.5, 41, 3), palm, name="palm")
    model.cube(hand, (4, 33, -2), (8, 42, 2), thumb, rotation=(0, 0, -62), origin=(6, 33, 0), name="thumb")
    bone = model.bone("fingers", (0, 40, 0), hand)
    model.cube(bone, (-7.5, 40, -1), (7.5, 53, 1), fingers, name="fingers")


# --- poses ----------------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (the whole rolls forward), -x raises it; +z leans it on
# its right; positions: -z forward

GONE = {"scale": [0, 0, 0]}


def squash(tall, wide=None, deep=None, lean=0.0, roll=0.0, z=0.0, up=0.0, half=6.0):
    """A body of water `tall` times its height, wider when it is lower (or `wide`, `deep`), leaning, standing on the
    ground by its lowest edge (`half`: half its width), a hair over it, or its bottom would flicker with the block."""
    wide = tall ** -0.5 if wide is None else wide
    deep = wide if deep is None else deep
    corners = kit.euler_matrix(-lean, 0, roll) @ np.array([[x * wide, 0, d * deep] for x in (-half, half)
                                                           for d in (-half, half)]).T
    return {"scale": [round(wide, 3), round(tall, 3), round(deep, 3)], "rotation": [lean, 0, roll],
            "position": [0, round(up + 0.1 - float(corners[1].min()), 2), z]}


def loop(model, length, frames, held=()):
    """A loop from poses (time, pose, easing), like pr.cast but keying only the bones that move, and those `held`."""
    bones = {}
    for bone in {b for _, pose, _ in frames for b in pose}:
        bones[bone] = {}
        for channel in {c for _, pose, _ in frames for c in pose.get(bone, {})}:
            bones[bone][channel] = [(t, list(pose.get(bone, {}).get(channel, pr.REST[channel])), None if k == 0 else e)
                                    for k, (t, pose, e) in enumerate(frames)]
    for bone in held:
        bones[bone] = {"scale": [(0, [0, 0, 0], None)]}
    return only(model, {"length": length, "loop": "loop", "bones": bones})


def track(*keys):
    """The keys of one channel, (time, value, easing)."""
    return [(round(t, 3), list(v), None if k == 0 else e) for k, (t, v, e) in enumerate(keys)]


# --- the animations of the lil gloot --------------------------------------------------------------------------------

LONG = 5.86  # how many times its spike is stretched, its point 53.6 units ahead


def lil_idle(model, breath=2.4, length=7.2):
    """It swells and sinks twice, then spouts up (AnimAttaque1): flat, then a column, a drop flying above it."""
    low, high = {"body": squash(0.96)}, {"body": squash(1.1)}
    t = breath * 2
    column = {"body": squash(2.7, 0.62), "puddle": {"scale": [0.75, 1, 0.75]}}
    flat = {"body": squash(0.68, 1.22), "puddle": {"scale": [1.2, 1, 1.2]}}
    anim = loop(model, length, [
        (0, low, None), (breath / 2, high, S), (breath, low, S), (breath * 1.5, high, S), (t, low, S),
        (t + 0.12, flat, S), (t + 0.24, {"body": squash(0.76, 1.15)}, S), (t + 0.36, column, O),
        (t + 0.6, {**column, "body": squash(2.9, 0.58)}, S), (t + 0.72, {**column, "body": squash(2.7, 0.6)}, S),
        (t + 0.86, {"body": squash(1.5, 0.85)}, I), (t + 0.98, flat, S), (t + 1.12, {"body": squash(0.8, 1.12)}, S),
        (t + 1.3, {"body": squash(1.08)}, S), (t + 1.5, {"body": squash(0.94)}, S), (length, low, S)],
        held=("spike",))
    start, middle, end = t + 0.34, t + 0.68, t + 1.02
    anim["bones"]["spout"] = {
        "scale": track((0, [0, 0, 0], None), (start, [0, 0, 0], None), (start + 0.04, [1, 1.8, 1], None),
                       (middle, [1, 1, 1], S), (end - 0.02, [1, 1.4, 1], S), (end, [0, 0, 0], None),
                       (length, [0, 0, 0], None)),
        "position": track((0, [0, 18, 0], None), (start, [0, 18, 0], None), (middle, [0, 44, 0], O),
                          (end, [0, 6, 0], I), (length, [0, 18, 0], None))}
    return anim


def lil_slide(model, length, low, high, trail):
    """It slides, standing then stretched forward, its puddle drawn out behind it (AnimMarche, AnimCourse)."""
    def pose(tall, deep, lean, z, pool):
        return {"body": squash(tall, 1, deep, lean, z=z),
                "puddle": {"scale": [0.96, 1, pool], "position": [0, 0, (pool - 1) * 8]}}

    up, stretched = pose(*high, 1.05), pose(*low, trail)
    return loop(model, length, [(0, up, None), (length * 0.45, stretched, S), (length * 0.6, stretched, None),
                                (length, up, S)], held=("spike", "spout"))


def spear(model, release, length):
    """Glougloutte (AnimAttaque0): gathers itself backwards, low and stretched, rears up, bends forward, and its whole
    body stretches into a spike which strikes at `release`, quivers until 0.75, then snaps back."""
    away = {"spike": GONE, "spout": GONE}
    k = release / 10  # a frame of Dofus
    pool = {"puddle": {"scale": [0.95, 1, 1.2], "position": [0, 0, -1]}}
    back = {**away, **pool, "body": squash(0.85, 1, 1.35, -7, z=3.5)}
    rising = {**away, **pool, "body": squash(0.98, 0.98, 1.25, -14, z=4.5)}
    rear = {**away, "body": squash(1.75, 0.9, 0.72, -20, z=2)}
    bend = {**away, "body": squash(2.1, 0.82, 0.72, 12, z=1)}

    def struck(deep, wide=1.0):
        return {**away, "body": {"scale": [0, 0, 0], "position": [0, 0, -2]},
                "spike": {"scale": [wide * 1.12, (2 - wide) * 1.12, deep * LONG], "position": [0, 0.1, 0]},
                "puddle": {"scale": [1.05, 1, 1.05]}}

    out = {**away, "body": squash(0.82, 0.98, 1.4, -6, z=-3.5),
           "puddle": {"scale": [1, 1, 1.1], "position": [0, 0, 0.5]}}
    tip = {**away, "body": squash(0.95, 1, 1.12, -10, z=-1)}
    return cast(model, length, [
        (0, away, None), (2 * k, back, S), (4 * k, back, None), (6 * k, rising, S), (8 * k, rear, I), (9 * k, bend, S),
        (release, struck(1), I), (release + 0.06, struck(1.04, 1.04), O), (release + 0.14, struck(1.02, 0.97), S),
        (release + 0.24, struck(1.04, 1.02), S), (0.7, struck(1.02), S), (0.75, struck(0.57, 1.02), I),
        (0.79, {**out, "spike": {"scale": [0.9, 0.8, 1]}}, I), (0.8, out, None), (0.86, tip, S),
        (0.92, {**away, "body": squash(1.08, lean=-3)}, S), (1.0, {**away, "body": squash(0.95)}, S),
        (1.07, {**away, "body": squash(1.02)}, S), (length, away, S)])


# --- the animations of the pliplop ---------------------------------------------------------------------------------

def pli_idle(model, breath=3.2, length=8.0):
    """It swells and sinks, its drops barely moving (AnimStatique), then a small hop, the one of its spell."""
    low, high = {"body": squash(0.95, half=7)}, {"body": squash(1.06, 1, half=7)}
    t = breath * 2
    up = {"body": squash(1.06, 0.97, up=4.5), "puddle": {"scale": [0.6, 1, 0.6]}}
    flat = {"body": squash(0.78, 1.12, half=7), "puddle": {"scale": [1.15, 1, 1.15]},
            "drops_right": {"position": [0.6, 0, 0]}, "drops_left": {"position": [-0.6, 0, 0]}}
    return loop(model, length, [
        (0, low, None), (breath / 2, high, S), (breath, low, S), (breath * 1.5, high, S), (t, low, S),
        (t + 0.16, {"body": squash(0.74, 1.14, half=7)}, S), (t + 0.28, {"body": squash(1.2, 0.9)}, O),
        (t + 0.42, up, O), (t + 0.5, up, None), (t + 0.62, flat, I), (t + 0.76, {"body": squash(1.06, half=7)}, S),
        (t + 0.9, {"body": squash(0.94, half=7)}, S), (t + 1.1, {"body": squash(1.0)}, S), (length, low, S)])


def pli_slide(model, length):
    """It leans into its step, its drops and its puddle late behind it (AnimMarche)."""
    def pose(tall, deep, lean, z, pool, lag):
        return {"body": squash(tall, 1, deep, lean, z=z, half=7), "drops": {"position": [0, 0, lag]},
                "puddle": {"scale": [1, 1, pool], "position": [0, 0, (pool - 1) * 9]}}

    up, stretched = pose(1.02, 0.97, 2, 0.5, 1.08, -1), pose(0.86, 1.1, 8, -1.5, 1.3, 2)
    return loop(model, length, [(0, up, None), (length * 0.4, stretched, S), (length * 0.55, stretched, None),
                                (length, up, S)])


def pli_run(model, length):
    """Stretched on the ground like a fish, its drops drawn out (AnimCourse)."""
    def pose(tall, deep, z, pool, lag):
        return {"body": squash(tall, 0.98, deep, 7, z=z, half=7), "drops": {"position": [0, 0, lag]},
                "drops_right": {"scale": [1, 0.9, 1.25]}, "drops_left": {"scale": [1, 0.9, 1.25]},
                "puddle": {"scale": [0.95, 1, pool], "position": [0, 0, (pool - 1) * 9]}}

    short, far = pose(0.78, 1.25, 0, 1.35, 0.5), pose(0.7, 1.42, 1, 1.6, 2.5)
    return loop(model, length, [(0, short, None), (length * 0.4, far, S), (length * 0.6, far, None),
                                (length, short, S)])


def belly_flop(model, release, length):
    """Plouf (AnimAttaque0): flattens, shoots up into a ball 20 units up, hangs there, its drops left on the ground,
    falls stretched, its face too, splats flat at `release`, and slowly takes its shape back."""
    k = release / 17  # a frame of Dofus

    def air(height, tall, wide):
        return {"body": squash(tall, wide, up=height), "puddle": GONE}

    def flat(tall, wide, out):
        return {"body": squash(tall, wide, half=7), "puddle": {"scale": [wide * 1.06, 1, wide * 1.06]},
                "drops_right": {"position": [out, 0, 0]}, "drops_left": {"position": [-out, 0, -out * 0.6]}}

    return cast(model, length, [
        (0, {}, None), (0.05, flat(0.62, 1.16, 0), O), (0.08, flat(0.64, 1.15, 0), None),
        (3 * k, air(1, 1.42, 0.76), O), (4 * k, air(11, 1.25, 0.9), O), (6 * k, air(17, 1.02, 0.97), O),
        (9 * k, air(20, 0.96, 1.01), O), (13 * k, air(20.5, 0.95, 1.02), S), (14 * k, air(19.5, 1.0, 0.98), S),
        (15 * k, air(14, 1.28, 0.8), I), (16 * k, air(5, 1.75, 0.5), None), (release, flat(0.66, 1.1, 0.5), I),
        (release + 0.06, flat(0.6, 1.28, 2), O), (release + 0.16, flat(0.62, 1.3, 2.4), S),
        (release + 0.26, flat(0.74, 1.16, 1.5), S), (release + 0.38, flat(0.96, 1.02, 0.4), S),
        (release + 0.44, {"body": squash(1.04, half=7)}, S), (length, {}, S)])


# --- the animations of the splatch fountain ------------------------------------------------------------------------

def bell(tall, wide=None, lean=0.0, z=0.0, roll=0.0, top=(1, 1), shift=0.0):
    """Its body `tall` times its height, leaning; `top` sizes (width, height) its head, which slides by `shift`."""
    return {"body": squash(tall, wide, lean=lean, z=z, roll=roll, half=8),
            "top": {"scale": [top[0], top[1], top[0]], "position": [0, 0, shift]}}


def spl_idle(model, breath=4.0, length=8.4):
    """It sags and swells, sulking (AnimStatique); then it spouts (AnimAttaque1): flat, its head swollen like a
    mushroom, a column, back down."""
    low, high = bell(0.985, 1.01, roll=0.8), bell(1.015, 0.995, roll=-0.8)
    t = breath
    sunk = {**bell(0.66, 1.16), "puddle": {"scale": [1.08, 1, 1.08]}}
    return loop(model, length, [
        (0, low, None), (breath / 2, high, S), (t, low, S), (t + 0.2, sunk, S), (t + 0.3, sunk, None),
        (t + 0.5, bell(0.86, 0.85, top=(1.5, 1.6)), S), (t + 0.62, bell(1.5, 0.66, top=(1.3, 1.8)), O),
        (t + 0.72, bell(1.45, 0.7, top=(1.15, 1.4)), S), (t + 0.88, bell(0.8, 1.1), I), (t + 1.06, bell(0.9, 1.05), S),
        (t + 1.26, bell(1.04), S), (t + 1.5, bell(0.98), S), (t + 2.9, high, S), (length, low, S)], held=("arm",))


def spl_slide(model, length, lean, wobble, trail, drag):
    """It slides, its foot first, its head left behind, its puddle drawn out (AnimMarche, AnimCourse)."""
    def pose(tall, part, pool, lag, roll):
        return {**bell(tall, lean=-lean * part, z=-drag * part, shift=drag * 0.6 * part, roll=roll),
                "puddle": {"scale": [1, 1, pool], "position": [0, 0, (pool - 1) * 11]},
                "drops": {"position": [0, 0, lag]}}

    a, b = pose(1 + wobble, 1, 1.08, -0.5, 1), pose(1 - wobble, 0.8, trail, 1.5, -1)
    return loop(model, length, [(0, a, None), (length * 0.5, b, S), (length, a, S)], held=("arm",))


def slap(model, release, length):
    """Splotch (AnimAttaque0): sinks, rises leaning forward, turns into a giant arm and hand, which opens, bends back,
    waits, then falls on the ground ahead at `release` and melts back into its body."""
    k = release / 26  # a frame of Dofus
    away = {"arm": GONE}

    def hand(arm, forearm, wrist, spread=1.0, curl=0.0, size=(1, 1), up=0.0, z=0.0):
        return {"body": GONE, "arm": {"rotation": [arm, 0, 0], "scale": [size[0], size[1], size[0]],
                                      "position": [0, up, z]},
                "forearm": {"rotation": [forearm, 0, 0]}, "palm": {"rotation": [wrist, 0, 0]},
                "fingers": {"rotation": [curl, 0, 0], "scale": [spread, 1, 1]}}

    sunk = {**away, **bell(0.82, 1.1), "puddle": {"scale": [1.06, 1, 1.06]}}
    risen = {**away, **bell(1.15, 0.94, lean=10)}
    bud = hand(8, 12, 28, 1.1, 22, (1.05, 0.5))
    opening = hand(4, 6, 16, 1.1, 10, (1.02, 0.93))
    upright = hand(-3, -5, -8, 0.95, -8, (0.97, 1.03), up=0.3)
    bent = hand(-8, -18, -42, 1.08, -14, up=0.9)
    waiting = hand(-9, -20, -48, 1.12, -16, up=1)
    thrown = hand(22, 0, -44, 1.05, -20, (1, 1), up=2.2, z=2)
    flying = hand(50, 20, -30, 1.05, -22, (1, 1.02), up=5, z=2)
    down = hand(66, 26, 0, 1.15, -2, (1, 1), up=5.5, z=2)
    melting = {**down, "arm": {"rotation": [70, 0, 0], "scale": [1, 0.3, 0.45], "position": [0, 2, 0]},
               "body": squash(0.4, 1.12, half=8)}
    return cast(model, length, [
        (0, away, None), (3 * k, sunk, S), (6 * k, sunk, None), (8 * k, {**away, **bell(1.02, 1.0)}, S),
        (9 * k, risen, O), (9.4 * k, bud, None), (10.2 * k, opening, O), (11 * k, upright, S),
        (12.5 * k, upright, S), (16 * k, bent, S), (20 * k, waiting, S), (0.95, waiting, None), (25 * k, thrown, S),
        (25.6 * k, flying, None), (release, down, None), (release + 0.13, down, None), (release + 0.21, melting, I),
        (release + 0.22, {**away, **bell(0.5, 1.14), "puddle": {"scale": [1.1, 1, 1.1]}}, None),
        (release + 0.34, {**away, **bell(1.08, 0.97, lean=5)}, S), (release + 0.46, {**away, **bell(0.93)}, S),
        (release + 0.56, {**away, **bell(1.03)}, S), (length, away, S)])


# --- the three of them ----------------------------------------------------------------------------------------------

# the times the spells leave in their animations, and their lengths
RELEASES = {"lil_gloot": {"attack": (0.4, 1.15)}, "pliplop": {"attack": (0.7, 1.2)},
            "splatch_fountain": {"attack": (1.05, 1.7)}}
# what strikes: its bone, its point in the model at rest
POINTS = {"lil_gloot": ("the tip of its spike", "spike", (0, 2, -5)), "pliplop": ("its bottom", "body", (0, 0, 0)),
          "splatch_fountain": ("the middle of its palm", "palm", (0, 36, -3))}
BUILDS = {"lil_gloot": lil_gloot, "pliplop": pliplop, "splatch_fountain": splatch_fountain}


def animations(name, model):
    idle, walk, run, attack = {
        "lil_gloot": lambda: (lil_idle(model), lil_slide(model, 0.64, (0.86, 1.16, 9, -1.5), (1.03, 0.98, 2, 0), 1.35),
                              lil_slide(model, 0.48, (0.74, 1.34, 11, -1), (0.8, 1.12, 8, 0), 1.65), spear),
        "pliplop": lambda: (pli_idle(model), pli_slide(model, 1.04), pli_run(model, 0.48), belly_flop),
        "splatch_fountain": lambda: (spl_idle(model), spl_slide(model, 1.04, 4, 0.035, 1.2, 1),
                                     spl_slide(model, 0.6, 13, 0.05, 1.4, 2.5), slap),
    }[name]()
    # they slide: one sound at the start of each loop, not one per step
    walk["sounds"], run["sounds"] = [(0.0, "walk")], [(0.0, "run")]
    return {"animation.model.idle": idle, "animation.model.walk": walk, "animation.model.run": run,
            "animation.model.attack": attack(model, *RELEASES[name]["attack"])}


# --- previews -------------------------------------------------------------------------------------------------------

BACKGROUND = (62, 70, 86)


def render(model, pose, azimuth, scale, frame, elevation=30):
    """The model seen like the Dofus sprites, its see-through texels blended over what is behind; `frame`: how far it
    goes from its feet, in units: left, up, right, down."""
    left, over, right_, under = frame
    texture = np.asarray(model.texture, dtype=np.float32)
    matrices = kit.bone_matrices(model, pose)
    az, el = math.radians(azimuth), math.radians(elevation)
    cam = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    right = np.cross(-cam, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, -cam)
    width, height = int((left + right_) * scale), int((over + under) * scale)
    color = np.full((height, width, 3), BACKGROUND, dtype=np.float32)
    depth = np.full((height, width), -1e9, dtype=np.float32)
    quads = []
    for cube in model.cubes():
        m, o = matrices[cube.bone.name]
        if abs(np.linalg.det(m)) < 1e-7:
            continue
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        frm, to = np.array(cube.frm) - cube.inflate, np.array(cube.to) + cube.inflate
        for face in kit.FACES:
            if not cube.uvs[face][2] or not cube.uvs[face][3]:
                continue
            a, b, c = (m @ (rot @ (np.array(p) - origin) + origin) + o for p in kit.face_corners(frm, to, face))
            normal = np.cross(c - a, b - a)
            normal /= np.linalg.norm(normal) + 1e-9
            light = min(1.0, 0.4 + 0.6 * (max(0, normal @ kit.LIGHT0) + max(0, normal @ kit.LIGHT1)))
            quads.append(((a, b, c), cube.uvs[face], light, float((b + c) @ cam) / 2))
    quads.sort(key=lambda q: q[3])
    for clear in (False, True):
        for corners, (u, v, w, h), light, _ in quads:
            a, b, c = (np.array([(p @ right + left) * scale, (over - p @ up) * scale, p @ cam]) for p in corners)
            e1, e2 = b - a, c - a
            det = e1[0] * e2[1] - e1[1] * e2[0]
            if abs(det) < 1e-6:
                continue
            xs, ys = (a[0], b[0], c[0], b[0] + e2[0]), (a[1], b[1], c[1], b[1] + e2[1])
            x0, x1 = max(0, int(min(xs))), min(width, int(max(xs)) + 2)
            y0, y1 = max(0, int(min(ys))), min(height, int(max(ys)) + 2)
            if x0 >= x1 or y0 >= y1:
                continue
            py, px = np.mgrid[y0:y1, x0:x1] + 0.5
            px, py = px - a[0], py - a[1]
            s, t = (px * e2[1] - py * e2[0]) / det, (e1[0] * py - e1[1] * px) / det
            z = a[2] + s * e1[2] + t * e2[2]
            tu = np.clip(np.floor(u + s * w - (1e-4 if w < 0 else 0)).astype(int), 0, texture.shape[1] - 1)
            tv = np.clip(np.floor(v + t * h - (1e-4 if h < 0 else 0)).astype(int), 0, texture.shape[0] - 1)
            texel = texture[tv, tu]
            alpha = texel[..., 3]
            seen = (s >= 0) & (s < 1) & (t >= 0) & (t < 1) & (z > depth[y0:y1, x0:x1]) & \
                ((alpha > 8) & (alpha < 250) if clear else alpha >= 250)
            part = alpha[seen][:, None] / 255
            color[y0:y1, x0:x1][seen] = color[y0:y1, x0:x1][seen] * (1 - part) + texel[seen][:, :3] * light * part
            depth[y0:y1, x0:x1][seen] = z[seen]
    return Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")


def sprite_frames(name, animation, frames):
    """Frames of a Dofus animation on the background, all cut by the same box."""
    files = sorted((SPRITES / name / "sprites/poses" / animation).glob("*.png"))
    images = [Image.open(files[min(f, len(files) - 1)]).convert("RGBA") for f in frames]
    boxes = [i.getbbox() for i in images]
    box = tuple(f(b[k] for b in boxes) for k, f in enumerate((min, min, max, max)))
    result = []
    for image in images:
        back = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), BACKGROUND + (255,))
        back.alpha_composite(image.crop(box))
        result.append(back.convert("RGB"))
    return result


# the pixels of its sprite per unit of the model, the frames of its spell compared, and how far its model goes then
COMPARED = {
    "lil_gloot": (10.3, (3, 8, 9, 12, 18, 20), (14, 26, 46, 34), 10, 29),
    "pliplop": (10.3, (1, 2, 8, 15, 16, 19), (14, 36, 14, 12), 17, 30),
    "splatch_fountain": (11.1, (3, 9, 11, 20, 25, 27), (34, 50, 40, 30), 26, 42),
}


def front(model, anims):
    """The model alone at rest, as in the sheets of all the mobs, with 12 pixels around it."""
    rest = kit.pose_from_animation(kit.animation_json(anims)["animations"]["animation.model.idle"], 0)
    image = kit.render(model, 150, 25, 8, rest, background=BACKGROUND + (255,)).convert("RGB")
    box = ImageChops.difference(image, Image.new("RGB", image.size, BACKGROUND)).getbbox()
    return ImageOps.expand(image.crop(box), 12, BACKGROUND)


def comparison(name, model, anims, out):
    """The Dofus sprites over the model at the same moments: at rest from the front and the back, its walk, its run,
    then its spell."""
    size, spell, reach, shot, count = COMPARED[name]
    poses = kit.animation_json(anims)["animations"]
    release, length = RELEASES[name]["attack"]
    rows = []

    def at(animation, time, azimuth, frame, zoom):
        pose = kit.pose_from_animation(poses[f"animation.model.{animation}"], time)
        return render(model, pose, azimuth, size * zoom, frame)

    body = (15, 30, 15, 13) if name == "splatch_fountain" else (13, 15, 13, 11)
    big = 2.6 if name != "splatch_fountain" else 1.8
    sprites = [sprite_frames(name, f"AnimStatique_{d}", [0])[0] for d in (1, 5)]
    sprites = [s.resize((int(s.width * big), int(s.height * big)), Image.LANCZOS) for s in sprites]
    rows.append([("AnimStatique_1", sprites[0]), ("the model", at("idle", 0, 135, body, big)),
                 ("AnimStatique_5", sprites[1]), ("the model", at("idle", 0, 315, body, big)),
                 ("in front", at("idle", 0, 180, body, big)), ("from its left", at("idle", 0, 270, body, big))])
    for key, anim in (("walk", "AnimMarche_1"), ("run", "AnimCourse_1")):
        frames = len(list((SPRITES / name / "sprites/poses" / anim).glob("*.png")))
        lasts = poses[f"animation.model.{key}"]["animation_length"]
        chosen = [int(frames * k / 6) for k in range(6)]
        wide = (body[0] + 5, body[1], body[2] + 2, body[3])
        rows.append([(f"{anim} {f}", s) for f, s in zip(chosen, sprite_frames(name, anim, chosen))])
        rows.append([(f"{key} {lasts * k / 6:.2f}", at(key, lasts * k / 6, 135, wide, 1)) for k in range(6)])
    times = [f / shot * release if f <= shot else release + (f - shot) / (count - shot) * (length - release)
             for f in spell]
    rows.append([(f"AnimAttaque0_1 {f}", s) for f, s in zip(spell, sprite_frames(name, "AnimAttaque0_1", spell))])
    rows.append([(f"attack {t:.2f}", at("attack", t, 135, reach, 1)) for t in times])
    # from its left, where the Dofus sprites have no view: what lies ahead is on the left
    rows.append([(f"attack {t:.2f}", at("attack", t, 270, (reach[2] + 18, reach[1] + 4, 16, 8), 0.55)) for t in times])
    sheet(rows).save(Path(out) / "comparaison.png")


def sheet(rows):
    width = max(sum(image.width + 10 for _, image in row) for row in rows)
    result = Image.new("RGB", (width, sum(max(i.height for _, i in row) + 22 for row in rows)), BACKGROUND)
    draw = ImageDraw.Draw(result)
    y = 0
    for row in rows:
        x, high = 0, max(i.height for _, i in row)
        step = width // len(row)
        for label, image in row:
            result.paste(image, (x + (step - image.width) // 2, y + 18 + high - image.height))
            draw.text((x + 6, y + 3), label, fill=(255, 230, 120))
            x += step
        y += high + 22
    return result


# --- checks and outputs ---------------------------------------------------------------------------------------------

def corners(model, pose):
    """The corners of what is visible in a pose, the flat puddle aside."""
    matrices, points = kit.bone_matrices(model, pose), []
    for cube in model.cubes():
        m, o = matrices[cube.bone.name]
        if abs(np.linalg.det(m)) < 1e-4 or cube.name == "puddle":
            continue
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            points.append(m @ corner + o)
    return np.array(points)


def report(name, model, anims):
    """Its size, its lowest point in each animation, and where its spell strikes, in units from its feet."""
    poses = kit.animation_json(anims)["animations"]
    points = corners(model, kit.pose_from_animation(poses["animation.model.idle"], 0))
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, "
          f"{points[:, 1].max() / 16:.2f} blocks high")
    for key, animation in poses.items():
        low = min((corners(model, kit.pose_from_animation(animation, t))[:, 1].min(), round(float(t), 2))
                  for t in np.linspace(0, animation["animation_length"], 60))
        print(f"  {key}: lowest point {low[0]:+.2f} at {low[1]}")
    label, bone, point = POINTS[name]
    release = RELEASES[name]["attack"][0]
    m, o = kit.bone_matrices(model, kit.pose_from_animation(poses["animation.model.attack"], release))[bone]
    x, y, z = m @ np.array(point, dtype=float) + o
    print(f"  attack: {label} at the release ({release}): x {x:+.1f}, y {y:+.1f}, {-z:.1f} ahead")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", choices=[*BUILDS, []])
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    # once edited in Blockbench, the .bbmodel is the reference: not overwritten without it
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    for name in args.names or BUILDS:
        model = BUILDS[name]()
        anims = animations(name, model)
        kit.separate_touching_faces(model)
        kit.pack_box_uv_and_paint(model, 128)
        report(name, model, anims)
        if args.preview:
            out = Path(args.preview) / name
            out.mkdir(parents=True, exist_ok=True)
            comparison(name, model, anims, out)
            front(model, anims).save(out / "front.png")
            model.texture.resize((1024, 1024 * model.texture.height // 128), Image.NEAREST).save(out / "texture.png")
        if args.no_export:
            continue
        if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
            print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to "
                  "overwrite)")
            continue
        high = {"lil_gloot": 2.5, "pliplop": 2.5, "splatch_fountain": 4}[name]
        wide = {"lil_gloot": 7.5, "pliplop": 2.5, "splatch_fountain": 7.5}[name]
        fam.export(model, anims, name, args.models, (wide, high, (0, high / 2, 0)), (wide, high, high / 2))


if __name__ == "__main__":
    main()
