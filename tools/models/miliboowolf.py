"""
The miliboowolf (Milimulou of Dofus 3, monster 159, bone 4946), the werewolf of the forest of Astrub, made after its
Dofus 3 sprites (dofus-tools/monstres/foret_astrub/milimulou) in the Minecraft style of the gobball (gobball.py) and the
piwi: few big boxes, the face painted flat on the head, patches of close tones, one texel per unit, box UV.

What tells it apart: the big mane with its saw-tooth edges over huge shoulders and arms, the beige face
thrust forward with its long muzzle and its fangs, the glowing white eyes, the two tall ears, on small legs.

See RELEASES and report() for when its spells leave and from where. A first one, much more detailed, was in the mod
until the commit 720d1ff.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/miliboowolf.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/miliboowolf.png (and _glowmask.png, its eyes)
- src/client/resources/assets/dofuscraft/geckolib/animations/miliboowolf.animation.json: idle, walk, run, attack
  (pounds the ground with its right fist) and howl (roars, its arms thrown open, its eyes red)
- <models folder>/miliboowolf.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/miliboowolf.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image

import gobball_family as fam
import model_kit as kit
import roarcher as roa
import sacarid as vil
from gobball_family import CLEAR, I, S, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/foret_astrub")

NAME = "miliboowolf"
P = {
    "fur_hi": rgb("#b86c3a"), "fur_light": rgb("#a75f31"), "fur": rgb("#8c4921"), "fur_shade": rgb("#632f12"),
    "fur_dark": rgb("#52220a"), "fur_deep": rgb("#3c1806"),
    "skin_hi": rgb("#ecd499"), "skin_light": rgb("#dbc38e"), "skin": rgb("#ad926b"), "skin_shade": rgb("#9c7d52"),
    "skin_dark": rgb("#866c44"),
    "belly_light": rgb("#8a6c2a"), "belly": rgb("#7a5e22"), "belly_dark": rgb("#5c4518"),
    "black": rgb("#17120e"), "ring": rgb("#4a4138"), "shine": rgb("#6a625a"), "hollow": rgb("#4b4234"),
    "tooth": rgb("#ffffff"), "tooth_shade": rgb("#d9cdb4"), "gum": rgb("#7c5f3c"),
    "mouth": rgb("#33100a"), "tongue": rgb("#7a2a1c"),
    "eye": rgb("#ffffff"), "rage": rgb("#c81e1e"), "rage_light": rgb("#ff9a8c"),
}
EYE, TOOTH, TOOTH_SHADE = P["eye"], rgb("#f3ecd8"), rgb("#d3c6a6")  # only the eyes are pure white: they glow
LIGHT = (rgb("#c07641"), P["fur_hi"], rgb("#ad6434"))
MIDDLE = (rgb("#904c23"), rgb("#874520"), rgb("#7b3e1b"))
FUR = (P["fur_light"], rgb("#9a5327"), P["fur"])
DARK = (rgb("#6b3517"), P["fur_shade"], rgb("#582810"))
SKIN = (P["skin_hi"], P["skin_light"], rgb("#c9b07c"))


# --- materials ----------------------------------------------------------------------------------------------------

def patches(tones, seed=7):
    """Patches of three close tones, like the wool of the gobball: lighter on top, darker below."""

    def paint(ctx):
        x, y, z = cell(ctx)
        patch, fine = noise(x // 2, y // 2, z // 2, seed), noise(x, y, z, 1)
        if ctx.normal[1] < -0.5:
            return tones[2]
        if ctx.normal[1] > 0.5:
            return tones[0] if patch > 0.35 else tones[1]
        return tones[2] if fine > 0.96 else tones[0] if patch > 0.6 else tones[1]

    return paint


def tooth(a, period=4):
    """The height of a saw-tooth at the texel a, from 0 to 2."""
    return [0, 1, 2, 1][int(a) % period]


def locks(ctx):
    """A box of the mane: three layers of fur, each a little darker and ending in a saw-tooth over the next one, the
    bottom edge of the box cut out in the same way."""
    x, y, z = cell(ctx)
    if abs(ctx.normal[1]) > 0.5:
        return patches(FUR)(ctx) if ctx.normal[1] > 0 else CLEAR
    along = x if abs(ctx.normal[2]) > 0.5 else z
    low = y - int(math.floor(ctx.cube.frm[1]))
    if low < tooth(along):
        return CLEAR
    for tones, edge, phase in ((LIGHT, 0.6, 3), (MIDDLE, 0.28, 0)):
        if low >= int(ctx.h * edge) + [0, 1, 2, 3, 2, 1][(along + phase) % 6]:  # the tips of big tufts
            return patches(tones)(ctx)
    return patches(DARK)(ctx)


def tufts(dome):
    """A flat plane of fur facing the front, its top edge in big teeth leaning outwards, `dome` texels lower at its
    sides than in its middle."""

    def paint(ctx):
        out = abs(ctx.i + 0.5 - ctx.w / 2)
        saw = int(out) if out < 2 else 3 - (int(out) - 2) % 4
        top = dome * (out / (ctx.w / 2)) ** 2 + saw
        if ctx.j < int(round(top)):
            return CLEAR
        return patches(LIGHT if ctx.j < top + 4 else FUR)(ctx)

    return paint


CREST = ((4, 9), (3, 9), (2, 9), (0, 9), (3, 9), (2, 9), (0, 9), (4, 9), (3, 9), (2, 9), (4, 8), (5, 7))


def crest(ctx):
    """A flat plane of fur seen from the side, standing on the mane and down its back: CREST is its top and its bottom
    in each column, in big teeth leaning backwards."""
    top, bottom = CREST[ctx.i if ctx.face == "west" else ctx.w - 1 - ctx.i]
    return patches(LIGHT if ctx.j < top + 3 else FUR)(ctx) if top <= ctx.j < bottom else CLEAR


def tail_fur(ctx):
    """The end of the tail, dark, its light tip in a saw-tooth."""
    x, y, z = cell(ctx)
    if abs(ctx.normal[2]) > 0.5:
        return patches(LIGHT if ctx.normal[2] > 0 else DARK)(ctx)
    along = y if abs(ctx.normal[0]) > 0.5 else x
    return patches(LIGHT if z - ctx.cube.frm[2] > 3 + tooth(along) else DARK)(ctx)


def face(ctx):
    """The front of the head: the eyes slanting in their black rings, a beige face, a brow; russet behind."""
    x, y, z = cell(ctx)
    if ctx.face == "up":
        return SKIN[0] if abs(x + 0.5) < 2 and z < ctx.cube.frm[2] + 5 else patches(FUR)(ctx)
    if ctx.face == "down":
        return P["mouth"] if z < ctx.cube.frm[2] + 3 else DARK[1]
    if ctx.face != "north":
        front = z - ctx.cube.frm[2]
        return patches(SKIN)(ctx) if front < 2 + (y % 3 == 0) * 2 else patches(FUR)(ctx)
    col, row = int(abs(x + 0.5)), int(math.floor(ctx.cube.to[1])) - 1 - y
    eye = ["SSFFF",
           "SSSRR",
           "SRRWR",
           "SRWWR",
           "SSRRS"]
    if row < len(eye):
        c = eye[row][min(col, 4)]
        if c != "S":
            return {"R": P["black"], "W": EYE, "F": FUR[1]}[c]
    return patches(SKIN)(ctx)


def rage(ctx):
    """The red eyes, on the same places as the white ones."""
    x, y, z = cell(ctx)
    col, row = int(abs(x + 0.5)), ctx.j
    if (col, row) in ((3, 0), (4, 0), (2, 1), (3, 1)):
        return P["rage_light"] if (col, row) == (3, 1) else P["rage"]
    return CLEAR


def muzzle(ctx):
    if ctx.face == "down":
        return P["mouth"]
    return patches(SKIN)(ctx)


def jaw(ctx):
    """The lower jaw: the mouth on top, a beige lip, the russet beard in a saw-tooth below."""
    x, y, z = cell(ctx)
    if ctx.face == "up":
        return P["tongue"] if abs(x + 0.5) < 2 else P["mouth"]
    if ctx.face == "down":
        return CLEAR
    low = y - int(math.floor(ctx.cube.frm[1]))
    if low == ctx.h - 1:
        return SKIN[2]
    along = x if abs(ctx.normal[2]) > 0.5 else z
    return CLEAR if low < tooth(along + 1) else patches(FUR)(ctx)


def teeth(ctx):
    """Square teeth one texel wide hanging from the muzzle, one out of two longer."""
    x, y, z = cell(ctx)
    if abs(ctx.normal[1]) > 0.5:
        return CLEAR
    along = x if abs(ctx.normal[2]) > 0.5 else z
    if along % 2:
        return CLEAR
    return CLEAR if along % 4 and ctx.j == 1 else TOOTH_SHADE if ctx.j else TOOTH


def plain(color, shade=None):
    return lambda ctx: shade if shade and ctx.normal[1] < 0.5 and ctx.j >= ctx.h - 1 else color


def nose(ctx):
    return P["ring"] if ctx.face == "up" and ctx.j == 0 else P["black"]


def ear(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "north" and ctx.w == 3 and ctx.i == 1 and ctx.j > 0:
        return P["hollow"]
    return SKIN[1] if ctx.face in ("north", "up") else SKIN[2]


def belly(ctx):
    """The body: dark fur, the olive belly in front."""
    x, y, z = cell(ctx)
    if ctx.face == "north" and abs(x + 0.5) < 3.5:
        return P["belly_light"] if noise(x // 2, y // 2, 0, 3) > 0.5 else P["belly"]
    return patches(DARK)(ctx)


def forearm(ctx):
    """Fur, ending in a saw-tooth over the beige of the paw."""
    x, y, z = cell(ctx)
    along = x if abs(ctx.normal[2]) > 0.5 else z
    low = y - int(math.floor(ctx.cube.frm[1]))
    return patches(SKIN)(ctx) if abs(ctx.normal[1]) < 0.5 and low < tooth(along) else patches(FUR)(ctx)


def claws(ctx):
    """Black claws, cut out of one box."""
    x = int(math.floor(ctx.model[0] - ctx.cube.frm[0]))
    sides = abs(ctx.normal[0]) > 0.5
    return P["black"] if sides or x % 2 == 0 and ctx.face != "south" else CLEAR


def foot(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "north" and int(math.floor(ctx.model[0] - ctx.cube.frm[0])) % 2 == 0 and y < 2:
        return P["black"]
    return patches(SKIN)(ctx)


# --- the model ----------------------------------------------------------------------------------------------------

SHOULDER, ELBOW, FIST = (12, 23, -2), (12, 14.5, -2), (12, 5, -2)
HIP = (4.5, 11, 4)


def miliboowolf():
    """Front: -z; left: -x, as in Blockbench. The second of each pair has the param `twin`: it shares the texture of
    the first one."""
    model = kit.Model(NAME)
    root = model.bone(NAME, (0, 0, 0))
    body = model.bone("body", (0, 12, 4), root)
    model.cube(body, (-5, 8, 0), (5, 18, 8), belly, name="body")
    model.cube(body, (-9, 14, -2), (9, 29, 8), locks, name="mane")
    model.cube(body, (-7, 13, 8), (7, 26, 11), locks, name="mane_back")
    model.cube(body, (-12, 24, -1.5), (12, 34, -1.5), tufts(6), name="tufts_front")
    model.cube(body, (-10, 27, 5), (10, 35, 5), tufts(5), name="tufts_back")
    model.cube(body, (0, 25, 1), (0, 34, 13), crest, name="crest")

    head = model.bone("head", (0, 21, -2), body)
    model.cube(head, (-5, 16, -11), (5, 25, -2), face, name="head")
    model.cube(head, (-3, 16, -18), (3, 20, -11), muzzle, name="muzzle")
    model.cube(head, (-1.5, 18.5, -19), (1.5, 20.5, -17), nose, name="nose")
    model.cube(head, (-3, 14, -18), (3, 16, -11), teeth, inflate=-0.05, name="teeth")
    for side in (-1, 1):
        model.cube(head, (side * 2 - 0.5, 12, -18.25), (side * 2 + 0.5, 16, -17.25), plain(TOOTH, TOOTH_SHADE), name="fang",
                   twin=side > 0)
    enraged = model.bone("eyes_rage", (0, 21, -10.5), head)
    model.cube(enraged, (-5, 21, -10.5), (5, 23, -10.5), rage, name="rage")
    for name, side in (("left", -1), ("right", 1)):
        bone = model.bone(f"ear_{name}", (side * 4, 24, -5), head, rotation=(-6, 0, -side * 8))
        model.cube(bone, (side * 4 - 1.5, 23, -6), (side * 4 + 1.5, 31, -4), ear, name="ear", twin=side > 0)
        model.cube(bone, (side * 4 - 0.5, 31, -5.5), (side * 4 + 0.5, 37, -4.5), ear, name="ear_tip", twin=side > 0)
    lower = model.bone("jaw", (0, 15, -11), head)
    model.cube(lower, (-3, 10, -17), (3, 14, -10), jaw, inflate=0.1, name="jaw")

    for name, side in (("left", -1), ("right", 1)):
        x = side * 12
        arm = model.bone(f"arm_{name}", (side * SHOULDER[0],) + SHOULDER[1:], body)
        model.cube(arm, (x - 3, 14, -5.5), (x + 3, 25, 1.5), patches(FUR), name="arm", twin=side > 0)
        fore = model.bone(f"forearm_{name}", (side * ELBOW[0],) + ELBOW[1:], arm)
        model.cube(fore, (x - 2.5, 8, -4.5), (x + 2.5, 16, 0.5), forearm, name="forearm", twin=side > 0)
        model.cube(fore, (x - 3.5, 2, -5.5), (x + 3.5, 8, 1.5), patches(SKIN), name="paw", twin=side > 0)
        model.cube(fore, (x - 3.5, 0, -5), (x + 3.5, 2, -3), claws, name="claws", twin=side > 0)

    for name, side in (("left", -1), ("right", 1)):
        x = side * HIP[0]
        leg = model.bone(f"leg_{name}", (x, HIP[1], HIP[2]), root)
        model.cube(leg, (x - 2.5, 3, 1.5), (x + 2.5, 12, 6.5), patches(DARK), name="leg", twin=side > 0)
        model.cube(leg, (x - 2.5, 0, -3), (x + 2.5, 3, 6), foot, inflate=0.1, name="foot", twin=side > 0)

    tail = model.bone("tail", (0, 11, 7), body, rotation=(-20, 0, 0))
    model.cube(tail, (-1.5, 9.5, 7), (1.5, 12.5, 13), patches(DARK), name="tail")
    model.cube(tail, (-3, 8, 12), (3, 14, 20), tail_fur, name="tail_tip")
    return model


def pack(model, width, height):
    """Box UV, the cubes put one after the other in the first place free for all their faces: the small ones fill the
    corners the box UV of the big ones leaves empty."""
    used = np.zeros((height, width), dtype=bool)

    def unfolded(cube):
        w, h, d = (b - a for a, b in zip(cube.frm, cube.to))
        return -(w + d) * (h + d)

    for cube in sorted(model.cubes(), key=unfolded):
        size = tuple(int(round(b - a)) for a, b in zip(cube.frm, cube.to))
        rects = [tuple(int(round(v)) for v in (min(u, u + w), min(v, v + h), abs(w), abs(h)))
                 for u, v, w, h in kit.box_uv_layout(0, 0, size).values() if w and h]
        right, bottom = max(u + w for u, v, w, h in rects), max(v + h for u, v, w, h in rects)
        places = ((x, y) for y in range(height - bottom + 1) for x in range(width - right + 1))
        x, y = next((x, y) for x, y in places if not any(used[y + v:y + v + h, x + u:x + u + w].any()
                                                         for u, v, w, h in rects))
        for u, v, w, h in rects:
            used[y + v:y + v + h, x + u:x + u + w] = True
        cube.box_uv, cube.uvs = (x, y), kit.box_uv_layout(x, y, size)
    image = np.zeros((height, width, 4), dtype=np.uint8)
    for cube in model.cubes():
        for side in kit.FACES:
            kit._paint_face(image, cube, side)
    model.texture, model.texture_size = Image.fromarray(image, "RGBA"), (width, height)


def paint(model):
    """Packs and paints the texture, the twins on the texture of the first of their pair; returns the glowmask."""
    cubes = {bone.name: list(bone.cubes) for bone in model.bones}
    for bone in model.bones:
        bone.cubes = [c for c in bone.cubes if not c.params.get("twin")]
    first = {c.name: c for c in model.cubes()}
    pack(model, 64, 128)
    for bone in model.bones:
        bone.cubes = cubes[bone.name]
        for cube in bone.cubes:
            if cube.params.get("twin"):
                cube.box_uv, cube.uvs = first[cube.name].box_uv, first[cube.name].uvs
    image = np.array(model.texture)
    glow = np.zeros(image.shape[:2], dtype=bool)
    for color in (EYE, P["rage"], P["rage_light"]):
        glow |= (image == np.array(color)).all(-1)
    return Image.fromarray(np.where(glow[..., None], image, 0).astype(np.uint8))


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back); positions: -z forward

# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {"attack": (0.55, 1.5), "howl": (0.6, 1.7)}


def keys(*frames):
    """Keyframes from (time, vector) pairs, eased in and out, the first without easing."""
    return [(round(t, 4), v, None if k == 0 else S) for k, (t, v) in enumerate(frames)]


def then(*frames):
    """The same, following other keyframes."""
    return [(round(t, 4), v, S) for t, v in frames]


# its stance, as in Dofus: the right arm hanging low, the left one raised in front of it. Where the middle of its paw
# is, where its elbow goes
RIGHT = ((12.5, 6.5, -6), (0.3, 0, 1))
LEFT = ((-12, 11, -13), (-0.5, 0, 1))


def moved(arm, by):
    return tuple(np.array(arm[0]) + np.array(by)), arm[1]


def reach(model, anim, name, frames):
    """Keyframes for an arm: frames of (time, (where the middle of its paw is, where its elbow goes), easing, on the
    ground or not). The points turn with the body, or are fixed on the ground. The keys of the body must already be in
    the animation."""
    side = -1 if name == "left" else 1
    shoulder, elbow, fist = (np.array((side * v[0],) + v[1:], dtype=float) for v in (SHOULDER, ELBOW, FIST))
    upper, lower = np.linalg.norm(elbow - shoulder), np.linalg.norm(fist - elbow)
    channels, before = ([], []), (None, None)
    for t, (goal, pole), easing, ground in frames:
        goal, pole = np.array(goal, dtype=float), np.array(pole, dtype=float)
        if ground:
            m, o = roa.pose_at(model, anim, t)["body"]
            goal, pole = m.T @ (goal - o), m.T @ pole
        bend, end = roa.bend(shoulder, goal, upper, lower, pole)
        hinge = np.cross(bend - shoulder, end - bend)
        a = roa.rotation_frame((0, -1, 0), (1, 0, 0), bend - shoulder, hinge)
        b = roa.rotation_frame((0, -1, 0), (1, 0, 0), end - bend, hinge)
        before = [roa.euler_anim(R, prev) for R, prev in zip((a, a.T @ b), before)]
        for channel, r in zip(channels, before):
            channel.append((round(t, 4), r, easing))
    for bone, channel in zip((f"arm_{name}", f"forearm_{name}"), channels):
        anim["bones"][bone] = {"rotation": channel}


def at(t, arm, easing=S, ground=False):
    return t, arm, easing, ground


def stand(model, anim, name, frames):
    """Keyframes for a leg: frames of (time, how far it swings back in degrees, how high its foot is, easing); the
    lowest corner of its foot is always at this height."""
    bone = next(b for b in model.bones if b.name == f"leg_{name}")
    corners = np.array([(0, y, z) for c in bone.cubes for y in (c.frm[1], c.to[1]) for z in (c.frm[2], c.to[2])])
    rotation, position = [], []
    for t, angle, lift, easing in frames:
        low = ((corners - bone.pivot) @ kit.euler_matrix(-angle, 0, 0).T)[:, 1].min() + bone.pivot[1]
        rotation.append((round(t, 4), [round(angle, 2), 0, 0], easing))
        position.append((round(t, 4), [0, round(lift - low, 3), 0], easing))
    anim["bones"][f"leg_{name}"] = {"rotation": rotation, "position": position}


def idle(model, length=3.2):
    """Crouching, ready to leap: breathes, looks around, its jaw hanging, an ear twitching, its tail swaying."""
    L, h = length, length / 2
    anim = {"length": L, "loop": "loop", "bones": {
        "body": {"position": keys((0, [0, 0, 0]), (h, [0, -0.7, 0]), (L, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (h, [2, 0, 0]), (L, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (L * 0.22, [-2, 12, 3]), (L * 0.42, [-2, 12, 3]), (L * 0.62, [3, -11, -3]),
                                  (L * 0.8, [3, -11, -3]), (L, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (L * 0.25, [7, 0, 0]), (h, [0, 0, 0]), (L * 0.75, [7, 0, 0]), (L, [0, 0, 0]))},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (L * 0.3, [0, 0, 0]), (L * 0.34, [-16, 0, 8]), (L * 0.4, [0, 0, 0]),
                                      (L, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (L * 0.66, [0, 0, 0]), (L * 0.7, [-16, 0, -8]), (L * 0.76, [0, 0, 0]),
                                       (L, [0, 0, 0]))},
        "tail": {"rotation": keys((0, [0, -10, 0]), (h, [0, 10, 0]), (L, [0, -10, 0]))},
    }}
    for name, arm, by in (("right", RIGHT, (0.3, 0.5, -0.6)), ("left", LEFT, (-0.4, 1.3, 0.3))):
        reach(model, anim, name, [at(0, arm, None), at(h, moved(arm, by)), at(L, arm)])
    return anim


def gait(model, length, swing, lift, planted, bounce, lean, sway, arm_swing, jaw, tail, ears, sound, beats=8):
    """A walk or a run: its legs swinging, its feet on the ground for `planted` of the step, its body bobbing, rolling
    and turning, its arms swinging against its legs."""
    L, times = length, [length * k / beats for k in range(beats + 1)]

    def wave(amount, beat=1, phase=0.0, base=0.0):
        return [base + amount * math.cos(2 * math.pi * (beat * k / beats + phase)) for k in range(beats + 1)]

    def channel(x=None, y=None, z=None):
        none = [0.0] * (beats + 1)
        return [(round(t, 4), [round(v, 2) for v in xyz], None) for t, xyz in zip(times, zip(x or none, y or none, z or none))]

    def step(k, start):
        phase = (k / beats + start) % 1.0
        if phase <= planted:
            return swing * (2 * phase / planted - 1), 0.0
        s = (phase - planted) / (1 - planted)
        return swing * math.cos(math.pi * s), lift * math.sin(math.pi * s)

    anim = {"length": L, "loop": "loop", "sounds": [(0.0, sound), (L / 2, sound)], "bones": {
        "body": {"position": channel(y=wave(bounce, 2, 0.4, -bounce * 0.6)),
                 "rotation": channel(wave(1.5, 2, 0.1, lean), wave(sway * 1.5, 1, 0.5), wave(sway, 1, 0.25))},
        "head": {"rotation": channel(wave(3, 2, 0.3, -lean * 0.75), wave(sway, 1, 0))},
        "jaw": {"rotation": channel(wave(jaw, 2, 0.35, jaw))},
        "ear_left": {"rotation": channel(wave(5, 2, 0.3, ears))},
        "ear_right": {"rotation": channel(wave(5, 2, 0.4, ears))},
        "tail": {"rotation": channel(wave(6, 2, 0.2, tail), wave(14, 1, 0.25))},
    }}
    for name, start in (("right", 0.0), ("left", 0.5)):
        stand(model, anim, name, [(t,) + step(k, start) + (None,) for k, t in enumerate(times)])
    for name, arm, start in (("right", RIGHT, 0.0), ("left", LEFT, 0.5)):
        reach(model, anim, name, [at(t, moved(arm, (0, 0.2 * abs(z) + lean * 0.25, z)), None)
                                  for t, z in zip(times, wave(arm_swing, 1, start))])
    return anim


# where the fist lands and where it is raised
BLOW = ((6.7, 5.7, -16.4), (1, 0.6, 0.6))
RAISED = ((15.5, 31, 2), (1, -0.4, -0.3))


def pound(model, release, length):
    """Déboyautage: straightens up, its right fist raised high behind its head, a foot leaving the ground, then pounds
    the ground in front of it at `release` with all its weight; stays bent on its fist, shaking, then straightens up."""
    up, hold, after, back = release * 0.55, release - 0.12, release + 0.45, length - 0.18
    shakes = [release + 0.05 * (k + 1) for k in range(6)]
    anim = {"length": length, "loop": "once", "bones": {
        "body": {"position": keys((0, [0, 0, 0]), (up, [0, 1, 1]), (hold, [0, 1.6, 1.5])) + [(release, [0, -3.4, -2.5], I)]
                 + then((after, [0, -3.1, -2.3]), (back, [0, 0.3, 0]), (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (up, [-20, 14, 0]), (hold, [-25, 20, 0])) + [(release, [21, -14, 0], I)]
                 + fam.shiver([20, -14, 0], shakes, 2) + then((after, [18, -12, 0]), (back, [-3, 0, 0]),
                                                              (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [14, -10, 0]), (hold, [17, -14, 0])) + [(release, [-20, 6, 0], I)]
                 + fam.shiver([-20, 6, 0], shakes, 3) + then((after, [-18, 6, 0]), (back, [2, 0, 0]),
                                                             (length, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (hold, [-4, 0, 0]), (release, [28, 0, 0]), (after, [20, 0, 0]),
                                 (back, [0, 0, 0]))},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (hold, [10, 0, 0]), (release, [0, 0, 12]), (release + 0.2, [4, 0, 0]),
                                      (length, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (hold, [10, 0, 0]), (release, [0, 0, -12]), (release + 0.2, [4, 0, 0]),
                                       (length, [0, 0, 0]))},
        "tail": {"rotation": keys((0, [0, -10, 0]), (hold, [15, 0, 0]), (release, [-5, 0, 0]), (release + 0.15, [25, 0, 0]),
                                  (after, [12, 0, 0]), (length, [0, -10, 0]))},
    }}
    stand(model, anim, "left", [(0, 0, 0, None), (up * 0.6, 0, 0, None), (hold, -25, 2.5, S), (release, -12, 0, I),
                                (after, -12, 0, None), (back, 0, 0, S)])
    reach(model, anim, "right", [at(0, RIGHT, None), at(up * 0.5, ((16, 15, -9), (1, -0.5, 0.6))), at(up, RAISED),
                                 at(hold, moved(RAISED, (0.4, 0.6, 1))), at(release, BLOW, I, True),
                                 *[at(t, BLOW, S, True) for t in shakes], at(after, BLOW, S, True),
                                 at(back, moved(RIGHT, (0, 1, -0.5))), at(length, RIGHT)])
    thrown = ((-22, 20, -7), (-0.3, 0.3, 1))
    reach(model, anim, "left", [at(0, LEFT, None), at(up, ((-9, 12, -13), LEFT[1])), at(hold, ((-9, 11.5, -13), LEFT[1])),
                                at(release, thrown, I), at(after, moved(thrown, (0.5, -1, 0))),
                                at(back, moved(LEFT, (0, -0.8, 0))), at(length, LEFT)])
    return anim


def howl(model, release, length, roar=0.6):
    """Flair: draws itself up and breathes in, its fists tucked against its chest, its head back, then lunges at
    `release`, its arms thrown wide open behind it, its mouth wide open, its eyes red, roaring for `roar` seconds, its
    head and its jaw trembling; then recovers."""
    up, full, end, back = release * 0.5, release - 0.12, release + roar, length - 0.15
    shakes = [release + 0.06 * (k + 1) for k in range(int(round((roar - 0.06) / 0.06)))]
    anim = {"length": length, "loop": "once", "bones": {
        "body": {"position": keys((0, [0, 0, 0]), (up, [0, 1, 1]), (full, [0, 1.8, 1.8])) + [(release, [0, -2.1, -3.4], I)]
                 + then((end, [0, -1.9, -3.2]), (back, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (up, [-18, 0, 0]), (full, [-26, 0, 0])) + [(release, [19, 0, 0], I)]
                 + then((end, [18, 0, 0]), (back, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [2, 0, 0]), (full, [-4, 0, 0])) + [(release, [-20, 0, 0], I)]
                 + fam.shiver([-20, 0, 0], shakes, 4) + then((end, [-18, 0, 0]), (back, [0, 0, 0]))},
        "jaw": {"rotation": keys((0, [0, 0, 0]), (full, [-4, 0, 0])) + [(release, [40, 0, 0], I)]
                + fam.shiver([38, 0, 0], shakes, 4, axis=0) + then((end, [30, 0, 0]), (back, [0, 0, 0]))},
        "eyes_rage": {"position": [(0, [0, 0, 0], None), (full, [0, 0, 0], None), (release, [0, 0, -0.7], S),
                                   (end, [0, 0, -0.7], None), (end + 0.1, [0, 0, 0], S)]},
        "ear_left": {"rotation": keys((0, [0, 0, 0]), (full, [12, 0, 0]), (release, [4, 0, 18]), (end, [4, 0, 14]),
                                      (back, [0, 0, 0]))},
        "ear_right": {"rotation": keys((0, [0, 0, 0]), (full, [12, 0, 0]), (release, [4, 0, -18]), (end, [4, 0, -14]),
                                       (back, [0, 0, 0]))},
        "tail": {"rotation": keys((0, [0, -10, 0]), (full, [18, 0, 0]), (release, [-5, 0, 0]), (release + 0.15, [22, 8, 0]),
                                  (release + 0.35, [16, -8, 0]), (end, [18, 0, 0]), (length, [0, -10, 0]))},
    }}
    stand(model, anim, "left", [(0, 0, 0, None), (full, 0, 0, None), (release, -12, 0, I), (end, -12, 0, None),
                                (back, 0, 0, S)])
    for name, side, arm in (("right", 1, RIGHT), ("left", -1, LEFT)):
        tucked = ((side * 6.5, 14, -10.5), (side * 1, -0.4, 0.4))
        wide = ((side * 25, 23, 8), (side * 0.2, 0.4, 1))
        reach(model, anim, name, [at(0, arm, None), at(up, moved(tucked, (side * 1.5, -1, 0))), at(full, tucked),
                                  at(release - 0.06, ((side * 19, 18, -11), (side * 0.5, 0, 1)), I), at(release, wide, None),
                                  at(release + roar / 2, moved(wide, (0, 1, 0.5))), at(end, wide),
                                  at(back, moved(arm, (0, -0.5, 0))), at(length, arm)])
    return anim


def animations(model):
    return {
        "animation.model.idle": idle(model),
        "animation.model.walk": gait(model, 0.9, 22, 2.2, 0.55, 0.6, 2, 3, 3, 4, 5, -4, "walk"),
        "animation.model.run": gait(model, 0.56, 36, 3.5, 0.45, 1.2, 12, 4, 5, 8, 14, -18, "run"),
        "animation.model.attack": pound(model, *RELEASES["attack"]),
        "animation.model.howl": howl(model, *RELEASES["howl"]),
    }


def report(model, anims):
    """Where the spells leave, in blocks from the feet (x to its right, y up, z forward)."""
    x, y, z = vil.impact(model, anims, "animation.model.attack", RELEASES["attack"][0], "forearm_right", "paw")
    print(f"  attack: the fist lands at x {x:+.2f}, y {y:+.2f}, z {z:+.2f} blocks from the feet")
    m, o = roa.pose_at(model, anims["animation.model.howl"], RELEASES["howl"][0])["head"]
    x, y, z = (m @ np.array([0, 14.5, -16]) + o) / 16
    print(f"  howl: the mouth at x {x:+.2f}, y {y:+.2f}, z {-z:+.2f} blocks from the feet")


# --- previews and export -------------------------------------------------------------------------------------------

def preview(model, anims, out):
    """One sheet: the model at rest from the front, its side and behind, then its key poses."""
    poses = kit.animation_json(anims)["animations"]
    attack, howling = RELEASES["attack"][0], RELEASES["howl"][0]
    shots = [("rest", "idle", 0, 150, 22), ("rest: side", "idle", 0, 90, 8), ("rest: behind", "idle", 0, 30, 22),
             ("walk", "walk", 0, 135, 16), ("run", "run", 0, 135, 16), ("attack: fist raised", "attack", attack - 0.12, 135, 16),
             ("attack: pound (release)", "attack", attack, 135, 16), ("attack: bent on its fist", "attack", attack + 0.45, 135, 16),
             ("howl: breathes in", "howl", howling - 0.12, 135, 16), ("howl: roar (release)", "howl", howling, 135, 16),
             ("howl: roar, front", "howl", howling + 0.3, 180, 8), ("howl: recovering", "howl", howling + 0.9, 135, 16)]
    Path(out).mkdir(parents=True, exist_ok=True)
    images = [kit.render(model, azimuth, elevation, 10, kit.pose_from_animation(poses[f"animation.model.{a}"], t))
              for _, a, t, azimuth, elevation in shots]
    kit.sheet(images, 4, labels=[s[0] for s in shots]).save(Path(out) / f"{NAME}_summary.png")
    texture = model.texture
    texture.resize((texture.width * 6, texture.height * 6), 0).save(Path(out) / f"{NAME}_texture.png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    model = miliboowolf()
    anims = animations(model)
    kit.separate_touching_faces(model)
    mask = paint(model)
    planes = sum(any(abs(a - b) < 1e-6 for a, b in zip(c.frm, c.to)) for c in model.cubes())
    print(f"{NAME}: {len(model.cubes())} cubes, {planes} of them planes, {len(model.bones)} bones, "
          f"texture {model.texture_size}")
    report(model, anims)
    if args.preview:
        preview(model, anims, args.preview)
    if args.no_export:
        return
    if (Path(args.models) / f"{NAME}.bbmodel").exists() and not args.force:
        print(f"  {NAME}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    fam.export(model, anims, NAME, args.models, (3, 3, (0, 1.25, 0)), (3, 3, 1.25))
    mask.save(fam.ASSETS / f"textures/entity/mob/{NAME}_glowmask.png")


if __name__ == "__main__":
    main()
