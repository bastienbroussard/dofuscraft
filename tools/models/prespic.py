"""
The prespic (Prespic of Dofus 3, monster 103, bone 4945, look 120 %), a mob of the forest of Astrub, made after the
Dofus 3 sprites (dofus-tools/monstres/foret_astrub/prespic) in the style of the field plants (field_plants.py): one
texel per unit, box UV, flat planes with cut out textures for the thin parts.

A little hedgehog hunched on its hind legs: a pointed beige face with a brown mask around a big angry eye on each side,
a black nose, a beige belly, short dark brown arms and feet with lighter pads; and its mane, most of it: layers of big
leaf-shaped quills swept back from its nose over its back like a cape, bright orange on its head, browner and browner
down its back, ending in a fan of quills, its tail. Each quill is a leaf folded along its middle (quill()).

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/prespic.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/prespic.png
- src/client/resources/assets/dofuscraft/geckolib/animations/prespic.animation.json: idle, walk, run (rolled up in a
  ball of quills, as in Dofus), attack (Moquerie: stands up, then whips its body down, a quill flung from its tail over
  its head) and hide (Cache-cache: jumps and curls into a spinning ball of quills); see RELEASES for when they leave
- <models folder>/prespic.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/prespic.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as pc
import sacarid as sc
from gobball_family import CLEAR, I, O, S, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/foret_astrub")

lit, only, swing = fp.lit, fp.only, pc.swing


# --- palette (the flat tones of the sprites) ----------------------------------------------------------------------

PRESPIC = {
    "fur_light": rgb("#b08d50"), "fur": rgb("#9c7a42"), "fur_dark": rgb("#6f552c"),
    "face_light": rgb("#f2d9a6"), "face": rgb("#e2c792"), "face_dark": rgb("#b99a66"),
    "mask": rgb("#302010"), "mask_light": rgb("#74482e"), "lid": rgb("#deb284"),
    "eye": rgb("#fffaf0"), "pupil": rgb("#0a0604"), "nose": rgb("#120c0a"), "nose_shine": rgb("#4a4448"),
    "limb_light": rgb("#5a402a"), "limb": rgb("#4a321c"), "limb_dark": rgb("#24180c"), "pad": rgb("#a5694a"),
    # the quills: (light, its shade, base) of each layer
    "brow": (rgb("#ff8c22"), rgb("#f07a18"), rgb("#c06008")),
    "crest": (rgb("#ff9a2c"), rgb("#f88c20"), rgb("#c8680c")),
    "mane": (rgb("#fc8620"), rgb("#ea7618"), rgb("#9c5418")),
    "cape": (rgb("#f08228"), rgb("#d87020"), rgb("#8e4c16")),
    "tail": (rgb("#f48c32"), rgb("#e07a28"), rgb("#9c5418")),
    "brow_rim": rgb("#b45a08"), "hide_orange": rgb("#d87616"), "hide": rgb("#b4641e"), "hide_dark": rgb("#9a521a"),
}


# --- materials ----------------------------------------------------------------------------------------------------

def leaf(colors):
    """One half of a quill: a right triangle cut out of a flat plane in x y along its diagonal, the fold of the quill;
    the tip at the corner of its origin, its long side the edge of the quill. Light toward its tip, dark at its root."""
    light, shade, base = colors

    def paint(ctx):
        c = ctx.cube
        width, length = c.to[0] - c.frm[0], c.to[1] - c.frm[1]
        a, r = abs(ctx.local[0] - c.origin[0]), c.origin[1] - ctx.local[1]
        # all the texels touching its half, and only one half at the tip
        if (a - 0.5) / width > (r + 0.5) / length - 1e-6 or (r < 1 and c.params["side"] == -1):
            return CLEAR
        along = (a * width + r * length) / (width ** 2 + length ** 2)  # from the tip (0) to the root (1)
        if along > 0.66:
            return base
        return shade if c.params.get("shade") else light

    return paint


def eyebrow(light, rim):
    """A quill lying flat over an eye: a square seen as a diamond, its edges darker but at its side corners."""
    def paint(ctx):
        c = ctx.cube
        i, j, n = int(ctx.local[0] - c.frm[0]), int(ctx.local[1] - c.frm[1]), int(c.to[0] - c.frm[0]) - 1
        return rim if (0 in (i, j) or n in (i, j)) and i + j != n else light

    return paint


def solid(color):
    return lambda ctx: color


# --- shapes -------------------------------------------------------------------------------------------------------

def euler(R):
    """The rotation of a cube (degrees, Euler ZYX) of the rotation matrix R."""
    y = -math.asin(max(-1.0, min(1.0, R[2, 0])))
    return tuple(round(math.degrees(a), 2) for a in (math.atan2(R[2, 1], R[2, 2]), y, math.atan2(R[1, 0], R[0, 0])))


def placed(model, bone, at, axes, size, corner, paint, **params):
    """A cube of this size turned so that its x, y and z follow `axes`, the point `corner` of it (0 to 1 along each
    axis) at `at`."""
    at = np.array(at, dtype=float)
    frm = at - np.array(size) * np.array(corner)
    return model.cube(bone, tuple(frm), tuple(frm + np.array(size)), paint, rotation=euler(np.column_stack(axes)),
                      origin=tuple(at), **params)


def quill(model, bone, tip, direction, out, size, colors, fold=35, name="quill", **params):
    """A pointed quill, its tip at `tip`, pointing toward `direction`: a kite of two right triangles meeting along its
    middle, hollow toward `out`, its edges raised by `fold` degrees. size: the sides (width, length) of the triangles:
    the quill is as long as their diagonal, its tip twice as wide as their small angle."""
    d = np.array(direction, dtype=float)
    d /= np.linalg.norm(d)
    n = np.array(out, dtype=float)
    n -= (n @ d) * d
    n /= np.linalg.norm(n)
    s = np.cross(d, n)
    width, length = size
    half = math.atan2(width, length)
    lift = math.radians(fold)
    for side in (1, -1):
        q = side * math.cos(lift) * s + math.sin(lift) * n  # from the middle of the quill to its edge
        lower = side * (s[1] + 0.01 * s[0]) < 0
        edge = math.cos(half) * d - math.sin(half) * q  # along the edge, to the tip
        inward = -math.cos(half) * q - math.sin(half) * d
        flip = 1 if np.cross(inward, edge) @ n < 0 else -1  # its painted face outside
        axes = (flip * inward, edge, np.cross(flip * inward, edge))
        placed(model, bone, np.round(tip, 3), axes, (width, length, 0), (0 if flip == 1 else 1, 1, 0), leaf(colors),
               name=name, side=side, shade=lower, **params)


def row(model, bone, center, radius, quills, colors, name, flare=20, size=(3, 6), tilt=0.35, fold=22):
    """An arch of quills over the mane, around the point `center` (y, z), `radius` (sideways, upwards) away from it.
    quills: for each one, its angle around the arch (0: on top, the others on both sides) and how many degrees above
    the horizontal it points, backward, then its size if it isn't `size`. They lean out of the arch by `flare` degrees;
    `tilt`: how much the ones on the sides face up."""
    for angle, rise, *own in quills:
        shape = own[0] if own else size
        u, lean = math.radians(rise), math.radians(flare)
        for side in ((1,) if angle == 0 else (-1, 1)):
            t = side * math.radians(angle)
            along = np.array([0, math.sin(u), math.cos(u)])
            over = np.array([0, math.cos(u), -math.sin(u)])
            out = math.cos(t) * over + math.sin(t) * np.array([1.0, 0, 0])
            root = np.array([radius[0] * math.sin(t), center[0] + radius[1] * math.cos(t), center[1]])
            d = math.cos(lean) * along + math.sin(lean) * out
            quill(model, bone, root + d * math.hypot(*shape), d, out + np.array([0, tilt, 0]), shape, colors, name=name,
                  fold=fold)


# --- the prespic --------------------------------------------------------------------------------------------------

CENTER = (0, 8, 0.4)  # the middle of the ball of quills: what it spins around


def cheek(p):
    """A side of its face: the brown mask around its angry eye, on the light beige of its cheek (drawn from its back,
    on the left, to its nose)."""
    colors = {"F": p["face"], "L": p["face_light"], "D": p["mask"], "B": p["mask_light"], "T": p["lid"],
              "W": p["eye"], "K": p["pupil"], "O": p["fur"]}
    rows = ["FDDDDF",
            "DTTWKD",
            "BWWWKB",
            "FBBBBF",
            "OLLLLL"]

    def paint(ctx):
        c = ctx.cube
        if ctx.face in ("east", "west"):
            return colors[rows[int(c.to[1] - ctx.local[1])][int(c.to[2] - ctx.local[2])]]
        return p["face_dark"] if ctx.face == "down" else p["face"]

    return paint


def forearm(p):
    """The lower half of an arm, a lighter pad on its outer side."""
    dark = lit(p["limb_light"], p["limb"], p["limb_dark"])
    return lambda ctx: p["pad"] if ctx.face == "east" and ctx.j in (1, 2) else dark(ctx)


def frame_of(x, z):
    """The axes of a cube: its x toward `x`, its z as near as it can to `z`."""
    x = np.array(x, dtype=float) / np.linalg.norm(x)
    z = np.array(z, dtype=float)
    z -= (z @ x) * x
    z /= np.linalg.norm(z)
    return x, np.cross(z, x), z


def prespic():
    p = PRESPIC
    model, root = fp.frame("prespic")
    ball = model.bone("ball", CENTER, root)
    dark = lit(p["limb_light"], p["limb"], p["limb_dark"])

    # its hind legs: round thighs with a lighter pad outside, flat feet
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 3, 4.5, 1), ball)
        pc.rounded(model, bone, (side * 3.1, 3.1, 1.2), (3, 4, 4), dark, power=2.6, name="thigh")
        model.cube(bone, (side * 4.65, 2.2, 0.2), (side * 4.65, 4.2, 2.2), solid(p["pad"]), name="pad")
        model.cube(bone, (side * 3 - 1.5, 0, -2), (side * 3 + 1.5, 1, 1), dark, name="foot")

    # its body: a beige egg, and the hide of its back under the quills
    body = model.bone("body", (0, 4, 1), ball)
    fur = lit(p["fur_light"], p["fur"], p["fur_dark"])
    belly = model.bone("belly", (0, 6, 0.5), body)
    pc.rounded(model, belly, (0, 6, 0.5), (8, 8, 7), fur, power=2.3, name="belly")
    hide = lit(p["hide"], p["hide"], p["hide_dark"])
    for frm, to in (((-4, 4, 0), (4, 11, 5)), ((-3, 10, -1), (3, 13, 3.0))):
        model.cube(body, frm, to, hide, rotation=(-12, 0, 0), origin=(0, 8, 2), name="back")

    # its arms, held in front of its belly
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        shoulder = np.array([side * 4.2, 7.8, 0.6])
        bone = model.bone(bone_name, tuple(shoulder), body)
        for start, end, paint, name in ((shoulder, (side * 4.9, 4.6, 0.8), dark, "upper_arm"),
                                        ((side * 4.8, 5, 1.2), (side * 3.9, 4.3, -3), forearm(p), "forearm")):
            up = np.array(start, dtype=float) - end
            up /= np.linalg.norm(up)
            x = np.array([side, 0, 0]) - side * up[0] * up
            x /= np.linalg.norm(x)
            if name == "upper_arm":
                placed(model, bone, start, (x, up, np.cross(x, up)), (2, 4, 2), (0.5, 0.9, 0.5), paint, name=name)
            else:
                placed(model, bone, start, (x, np.cross(up, x), up), (2, 2, 4), (0.5, 0.5, 1), paint, name=name)

    # its head: cheeks closing toward its nose like a wedge, turned up a little, its snout, its nose
    head = model.bone("head", (0, 9, 0), body)
    muzzle = model.bone("muzzle", (0, 9, -2), head)
    face = cheek(p)
    for side in (-1, 1):
        x, y, z = frame_of((0.84, 0.28 * side, -0.46 * side), (side * 0.5, -0.12, 1.0))
        placed(model, muzzle, (side * 2.9, 8.8, -4), (x, y, z), (1, 5, 6), (1 if side == 1 else 0, 0.5, 0.5), face,
               name="cheek", inflate=0 if side == 1 else -0.03)
    model.cube(muzzle, (-1.5, 6.5, -6.2), (1.5, 9.5, -1.2), solid(p["face"]), name="face")
    model.cube(muzzle, (-1, 8.2, -8), (1, 10.2, -6), lit(p["fur_light"], p["face_light"], p["face_dark"]), name="snout")
    model.cube(muzzle, (-1, 8.6, -9.2), (1, 10.6, -7.2), lit(p["nose_shine"], p["nose"], p["nose"]), inflate=-0.2,
               name="nose")
    for frm, to in (((-2.5, 9.4, -4), (2.5, 13.4, 1)), ((-3.5, 9.6, -2.4), (3.5, 12.6, 1.6))):
        model.cube(head, frm, to, solid(p["hide_orange"]), name="skull")

    # its mane: quills swept back from its nose, over its head and down its back; its brow first, heavy over its eyes
    brow = model.bone("brow", (0, 10.5, -5), head)
    for side in (-1, 1):
        n, _, d = frame_of((-side * 0.1, 0.95, -0.3), (side * 0.38, 0.2, 0.9))
        q = np.cross(n, d)
        x, y = (d + q) / math.sqrt(2), (d - q) / math.sqrt(2)
        placed(model, brow, (side * 0.2, 10.8, -8.2), (x, y, np.cross(x, y)), (4, 4, 0), (0, 0, 0),
               eyebrow(p["brow"][0], p["brow_rim"]), name="eyebrow")
    row(model, brow, (9.2, -4.8), (2.2, 1.4), [(0, 46), (58, 34)], p["brow"], "brow")
    crest = model.bone("crest", (0, 11, -2), head)
    row(model, crest, (9.8, -3.2), (3.4, 2.3), [(32, 38), (76, 18)], p["crest"], "crest")
    row(model, crest, (10.2, -0.8), (3.8, 2.6), [(0, 21), (62, 12)], p["crest"], "crest")
    mane = model.bone("mane", (0, 9.5, 2), body)
    row(model, mane, (10, 0.3), (4, 2.7), [(31, 4), (92, -14)], p["mane"], "mane", flare=18)
    row(model, mane, (9.5, 1.6), (4.2, 2.7), [(0, -12, (4, 7)), (64, -26)], p["mane"], "mane", flare=18)
    row(model, mane, (8.2, 2.6), (4.2, 2.8), [(0, -36, (4, 7)), (48, -36), (92, -40)], p["mane"], "mane", flare=15)
    cape = model.bone("cape", (0, 6.5, 3.5), body)
    row(model, cape, (7.2, 3.4), (3.6, 2), [(28, -52), (74, -56)], p["cape"], "cape", flare=12)

    # its tail: a stump and a fan of quills near the ground
    tail = model.bone("tail", (0, 4, 3), body)
    model.cube(tail, (-2, 2.2, 2), (2, 5.2, 6), hide, rotation=(-8, 0, 0),
               origin=(0, 3.5, 3), name="tail_root")
    for angle, rise, size in ((0, 14, (4, 7)), (38, 5, (4, 7)), (78, 2, (3, 5))):
        for side in ((1,) if angle == 0 else (-1, 1)):
            t, u = side * math.radians(angle), math.radians(rise)
            d = np.array([math.sin(t) * math.cos(u), math.sin(u), math.cos(t) * math.cos(u)])
            quill(model, tail, np.array([math.sin(t) * 1.5, 3.5, 4.2]) + d * math.hypot(*size), d, (0, 1, 0), size,
                  p["tail"], name="tail", fold=22)
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (the tail rises, the whole rolls forward), -x raises it;
# positions: -z forward

REST = {"rotation": [0, 0, 0], "position": [0, 0, 0], "scale": [1, 1, 1]}


def about(model, bone, angle, point, target):
    """The rotation of a bone by `angle` around x, and the position that takes its `point` to `target` (both given in
    the model at rest)."""
    pivot = np.array(next(b for b in model.bones if b.name == bone).pivot)
    moved = pivot + kit.euler_matrix(-angle, 0, 0) @ (np.array(point, dtype=float) - pivot)
    x, y, z = np.array(target, dtype=float) - moved
    return {"rotation": [angle, 0, 0], "position": [round(-x, 2), round(y, 2), round(z, 2)]}


def curled(model):
    """The ball of quills, every bone folded around CENTER: its head rolled down in front, its tail under it, its
    face, its belly and its limbs shrunk inside."""
    return {
        "head": about(model, "head", 86, (0, 11, -1), (0, 8.6, -2)),
        "muzzle": {"scale": [0.4, 0.4, 0.3]},
        "belly": {"scale": [0.8, 0.7, 0.8], "position": [0, 1.5, 0.5]},
        "mane": {"rotation": [16, 0, 0]},
        "cape": {"rotation": [-48, 0, 0], "position": [0, 0.5, 0]},
        "tail": about(model, "tail", -162, (0, 3.7, 4), (0, 4.4, 2.2)),
        "arm_left": {"scale": [0.3, 0.3, 0.3]}, "arm_right": {"scale": [0.3, 0.3, 0.3]},
        "leg_left": {"scale": [0.4, 0.4, 0.4], "position": [-1.5, 2, 0]},
        "leg_right": {"scale": [0.4, 0.4, 0.4], "position": [1.5, 2, 0]},
        "ball": {"scale": [0.88, 0.88, 0.88]},
    }


def cast(model, length, frames):
    """A spell: keyframes from the poses `frames`, (time, pose, easing), a pose giving the channels of some bones, the
    others at rest. Every channel of every bone is keyed, so that a spell cast while it runs unrolls it."""
    bones = {}
    for bone in (b.name for b in model.bones if b.name != model.name):
        bones[bone] = {}
        for channel, rest in REST.items():
            values = [list(pose.get(bone, {}).get(channel, rest)) for _, pose, _ in frames]
            bones[bone][channel] = [(0, rest, None)] if all(v == rest for v in values) else [
                (t, v, None if k == 0 else easing) for k, ((t, _, easing), v) in enumerate(zip(frames, values))]
    return {"length": length, "loop": "once", "bones": bones}


def both(name, rotation, **channels):
    """A pose of its two arms or legs, mirrored, from the one of the right."""
    x, y, z = rotation
    return {f"{name}_right": {"rotation": [x, y, z], **channels}, f"{name}_left": {"rotation": [x, -y, -z], **channels}}


def idle(model, length=3.2):
    """It breathes, looks around and sniffs, its quills bristling a moment, its tail sweeping the ground."""
    L = length
    return only(model, {"length": L, "loop": "loop", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.35, 0], S), (L, [0, 0, 0], S)],
                 "rotation": [(0, [0, 0, 0], None), (L / 2, [2, 0, 0], S), (L, [0, 0, 0], S)]},
        "belly": {"scale": [(0, [1, 1, 1], None), (L / 2, [1.05, 1, 1.05], S), (L, [1, 1, 1], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.22, [-4, 14, 3], S), (L * 0.42, [-4, 14, 3], None),
                              (L * 0.58, [2, -12, -2], S), (L * 0.78, [2, -12, -2], None), (L, [0, 0, 0], S)]},
        "muzzle": {"rotation": [(0, [0, 0, 0], None), (L * 0.28, [0, 0, 0], None), (L * 0.31, [-5, 0, 0], S),
                                (L * 0.34, [0, 0, 0], S), (L * 0.37, [-5, 0, 0], S), (L * 0.4, [0, 0, 0], S),
                                (L, [0, 0, 0], None)]},
        "crest": {"rotation": [(0, [0, 0, 0], None), (L * 0.6, [0, 0, 0], None), (L * 0.66, [7, 0, 0], S),
                               (L * 0.8, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "mane": {"rotation": [(0, [0, 0, 0], None), (L * 0.62, [0, 0, 0], None), (L * 0.69, [7, 0, 0], S),
                              (L * 0.84, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "cape": {"rotation": swing(L, 2, 0.5)},
        "tail": {"rotation": swing(L, 9, axis=1)},
        "arm_left": {"rotation": swing(L, 4)},
        "arm_right": {"rotation": swing(L, 4, 0.5)},
    }})


def walk(model, length=0.6):
    """Its big steps, after its AnimMarche: hunched forward, its back leg lifted behind it, its arms swinging a little,
    its tail beating up and down."""
    def twice(frames):
        return frames + [(length / 2 + t, value, easing) for t, value, easing in frames[1:]]

    anim = fp.gait(model, length, 30, 0.7, 14, sway=4, nod=3, lean=7, sound="walk")
    anim["bones"].update({
        "leg_left": sc.knuckles(length, 32, 0, 1.6, 0, base=2),
        "leg_right": sc.knuckles(length, 32, 0, 1.6, 0.5, base=2),
        "crest": {"rotation": twice(swing(length / 2, 2, 0.5))},
        "mane": {"rotation": twice(swing(length / 2, 3))},
        "cape": {"rotation": swing(length, 4, axis=2)},
        "tail": {"rotation": [(0, [12, 8, 0], None), (length / 4, [-2, 0, 0], S), (length / 2, [12, -8, 0], S),
                              (length * 3 / 4, [-2, 0, 0], S), (length, [12, 8, 0], S)]},
    })
    return anim


def roll(model, length=0.45):
    """Its run, as in Dofus: rolled up in its ball of quills, spinning along the ground with small bounces."""
    h = length / 2
    bones = {bone: {channel: [(0, value, None)] for channel, value in channels.items()}
             for bone, channels in curled(model).items()}
    bones["ball"]["rotation"] = [(0, [0, 0, 0], None), (length, [360, 0, 0], None)]
    bones["ball"]["position"] = [(0, [0, 0.4, 0], None), (h / 2, [0, 1.6, 0], O), (h, [0, 0.4, 0], I),
                                 (h * 1.5, [0, 1.6, 0], O), (length, [0, 0.4, 0], I)]
    return {"length": length, "loop": "loop", "sounds": [(0.0, "run"), (h, "run")], "bones": bones}


def mockery(model, release, length):
    """Moquerie, after its AnimAttaque0: crouches a little, stands up arching its back, its belly out and its arms
    back (its tail glows red-hot), then whips its whole body forward and down at `release`, its tail lashing over its
    head: the flaming quill leaves from there. It stays curled up, only its quills showing, then stands up, its tail
    falling back last."""
    crouch = {"body": {"position": [0, -1, 0], "rotation": [6, 0, 0]}, "head": {"rotation": [4, 0, 0]},
              "tail": {"rotation": [8, 0, 0]}, **both("arm", (-12, 0, 0))}
    arch = {"body": {"position": [0, 1.2, 0.6], "rotation": [-24, 0, 0]}, "head": {"rotation": [14, 0, 0]},
            "belly": {"position": [0, 0.3, -0.5]}, "mane": {"rotation": [-5, 0, 0]}, "crest": {"rotation": [6, 0, 0]},
            "cape": {"rotation": [10, 0, 0]}, "tail": {"rotation": [30, 0, 0]},
            **both("arm", (42, 0, 16)), **both("leg", (0, 0, 4))}
    whipped = {"body": {"position": [0, -2, 0], "rotation": [20, 0, 0]},
               "head": {"rotation": [20, 0, 0], "position": [0, 0, 0.8]}, "belly": {"scale": [1, 0.8, 1]},
               "muzzle": {"rotation": [10, 0, 0], "position": [0, 1.2, 1.6], "scale": [0.85, 0.8, 0.8]},
               "crest": {"rotation": [10, 0, 0]}, "mane": {"rotation": [5, 0, 0]}, "cape": {"rotation": [12, 0, 0]},
               "tail": about(model, "tail", 128, (0, 3.7, 4), (0, 11.5, 2.5)),
               **both("arm", (-30, 0, -8)), **both("leg", (0, 0, 6))}
    held = {**whipped, "body": {"position": [0, -2.3, 0.1], "rotation": [18, 0, 0]},
            "crest": {"rotation": [2, 0, 0]}, "mane": {"rotation": [1, 0, 0]}}
    breath = {**held, "body": {"position": [0, -2, 0.1], "rotation": [16, 0, 0]}}
    rising = {"body": {"position": [0, -1, 0], "rotation": [10, 0, 0]}, "head": {"rotation": [8, 0, 0]},
              "cape": {"rotation": [16, 0, 0]},
              "tail": about(model, "tail", 80, (0, 3.7, 4), (0, 7, 6)), **both("arm", (-20, 0, 0))}
    up = {"body": {"position": [0, 0.3, 0], "rotation": [-3, 0, 0]}, "tail": {"rotation": [-8, 0, 0]}}
    return cast(model, length, [(0, {}, None), (0.14, crouch, S), (release - 0.1, arch, S), (release, whipped, I),
                                (release + 0.12, held, S), (release + 0.42, breath, S), (release + 0.6, rising, S),
                                (length - 0.12, up, S), (length, {}, S)])


def hide_away(model, release, length):
    """Cache-cache, after its AnimAttaque1: crouches, jumps up, its limbs dangling, curls up, and is a ball of quills
    at `release`, spinning in the air (quills burst all around it); it opens up, lands crouched and stands up."""
    ball = curled(model)

    def at(pose, height):
        return {**pose, "ball": {**pose.get("ball", {}), "position": [0, height, 0]}}

    crouch = {"body": {"position": [0, -1.8, -0.4], "rotation": [14, 0, 0]}, "head": {"rotation": [8, 0, 0]},
              "belly": {"scale": [1.04, 0.85, 1.04]}, "tail": {"rotation": [8, 0, 0]}, **both("arm", (-15, 0, 8)),
              **both("leg", (0, 0, 5))}
    leap = {"body": {"position": [0, 0.6, 0], "rotation": [-12, 0, 0]}, "head": {"rotation": [4, 0, 0]},
            "tail": {"rotation": [-62, 0, 0]}, "cape": {"rotation": [-10, 0, 0]}, **both("arm", (25, 0, 10)),
            **both("leg", (28, 0, 0))}
    folding = {"body": {"rotation": [4, 0, 0]}, "head": {"rotation": [34, 0, 0], "position": [0, -0.5, 0.5]},
               "tail": {"rotation": [-115, 0, 0], "position": [0, 0, 1]}, "cape": {"rotation": [-22, 0, 0]},
               **both("arm", (-40, 0, -10)), **both("leg", (-40, 0, 0), position=[0, 1.5, 0])}
    opening = {"body": {"position": [0, 0.5, 0], "rotation": [-8, 0, 0]}, "head": {"rotation": [0, 0, 0]},
               "tail": {"rotation": [35, 0, 0]}, **both("arm", (-30, 0, 30)), **both("leg", (-15, 0, 4))}
    landed = {**crouch, "tail": {"rotation": [-6, 0, 0]}}
    top, spun = 12, 720
    out = release + 0.48  # when it opens up
    anim = cast(model, length, [
        (0, {}, None), (0.2, crouch, S), (0.28, at(leap, 4), O), (release - 0.1, at(folding, 9.5), None),
        (release, at(ball, top), None), (out - 0.08, at(ball, top - 0.5), S), (out, at(opening, top - 4), None),
        (out + 0.12, landed, I), (out + 0.22, {"body": {"position": [0, -1, 0], "rotation": [6, 0, 0]}}, S),
        (length, {}, S)])
    # two turns in the air, dropped at once when it opens up (or it would unwind them)
    anim["bones"]["ball"]["rotation"] = [(0, [0, 0, 0], None), (release - 0.1, [0, 0, 0], None),
                                         (out, [spun, 0, 0], None), (round(out + 0.001, 3), [0, 0, 0], None),
                                         (length, [0, 0, 0], None)]
    return anim


# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {"attack": (0.5, 1.4), "hide": (0.5, 1.4)}


def animations(model):
    anims = {"animation.model.idle": idle(model), "animation.model.walk": walk(model),
             "animation.model.run": roll(model),
             "animation.model.attack": mockery(model, *RELEASES["attack"]),
             "animation.model.hide": hide_away(model, *RELEASES["hide"])}
    attack, hide = RELEASES["attack"][0], RELEASES["hide"][0]
    poses = [("animation.model.attack", 0.14), ("animation.model.attack", attack - 0.1),
             ("animation.model.attack", attack), ("animation.model.attack", attack + 0.3),
             ("animation.model.hide", 0.2), ("animation.model.hide", hide - 0.1), ("animation.model.hide", hide),
             ("animation.model.hide", hide + 0.6)]
    return anims, poses


def report(model, anims):
    """Where the spells leave, in blocks from the feet: x to its right, y up, z forward."""
    poses = kit.animation_json(anims)["animations"]

    def show(label, animation, time, bone, point):
        m, o = kit.bone_matrices(model, kit.pose_from_animation(poses[animation], time))[bone]
        x, y, z = m @ np.array(point, dtype=float) + o
        print(f"  {label}: x {x / 16:+.2f}, y {y / 16:+.2f}, z {-z / 16:+.2f} blocks from the feet")

    attack, hide = RELEASES["attack"][0], RELEASES["hide"][0]
    show("attack: the middle of its tail, glowing", "animation.model.attack", attack - 0.1, "tail", (0, 4.5, 8))
    show("attack: the tip of its tail, at the release", "animation.model.attack", attack, "tail", (0, 5.5, 12))
    show("hide: the middle of the ball, at the release", "animation.model.hide", hide, "ball", CENTER)


def main():
    attack, hide = RELEASES["attack"][0], RELEASES["hide"][0]
    shots = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.1, "run: rolling"),
             ("animation.model.attack", attack - 0.1, "attack: arching"),
             ("animation.model.attack", attack, "attack: whip (release)"),
             ("animation.model.attack", attack + 0.3, "attack: curled up"),
             ("animation.model.hide", hide - 0.1, "hide: jump"),
             ("animation.model.hide", hide, "hide: ball (release)"),
             ("animation.model.hide", hide + 0.6, "hide: landing")]
    sc.run("prespic", prespic, animations, "prespic", 14, shots, report=report)


if __name__ == "__main__":
    main()
