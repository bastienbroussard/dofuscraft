"""
The prespic (Prespic of Dofus 3, monster 103, bone 4945), made after its Dofus 3 sprites (dofus-
tools/monstres/foret_astrub/prespic) in the Minecraft style of the gobball and of the piwi: few big boxes, axis
aligned, its face painted flat, two or three close tones per material.

What tells it apart: the orange mass of its quills, three boxes over one another like the wool of the gobball, browner
and browner down its back, their lower edges cut in big teeth, with a few square spikes sticking out; under it a small
beige face with a brown mask, angry eyes and a black nose; small dark legs.

A first one, much more detailed, was in the mod until the commit 720d1ff.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/prespic.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/prespic.png
- src/client/resources/assets/dofuscraft/geckolib/animations/prespic.animation.json: idle, walk, run (rolled up
  in a ball), attack (Moquerie) and hide (Cache-cache)
- <models folder>/prespic.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/prespic.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as pc
import sacarid as sc
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/foret_astrub")

only, swing = fp.only, pc.swing

PALETTE = {
    "fur": rgb("#9c7a42"), "fur_dark": rgb("#86683a"), "face": rgb("#e2c792"), "face_light": rgb("#f2d9a6"),
    "mask": rgb("#5c3826"), "brow": rgb("#302010"), "eye": rgb("#fffaf0"), "pupil": rgb("#0a0604"),
    "nose": rgb("#1a1210"), "nose_shine": rgb("#4a4448"),
    "limb": rgb("#4a321c"), "limb_dark": rgb("#38240f"), "foot": rgb("#24180c"),
    # its quills: (light, base, dark, tips) of each layer, from its head to its tail
    "crest": (rgb("#ff9a2c"), rgb("#f88820"), rgb("#d8700f"), rgb("#ffac48")),
    "mane": (rgb("#e87a1e"), rgb("#d66a18"), rgb("#b45814"), rgb("#ff9a34")),
    "cape": (rgb("#b8601c"), rgb("#a25418"), rgb("#8c4814"), rgb("#f48c32")),
}


# --- materials ----------------------------------------------------------------------------------------------------

def patches(light, base, dark, seed=7):
    """Two close tones in patches of two texels, like the wool of the gobball, a darker one here and there and below."""
    def paint(ctx):
        x, y, z = cell(ctx)
        if noise(x, y, z, 1) > 0.95:
            return dark
        return light if noise(x // 2, y // 2, z // 2, seed) > (0.35 if ctx.normal[1] > 0.5 else 0.55) else base

    return paint


def quills(colors, depth=3, tooth=4):
    """A layer of quills: a box open below, its lower edge cut in teeth `tooth` wide and `depth` high."""
    light, base, dark, tip = colors
    hide = patches(light, base, dark)

    def paint(ctx):
        c = ctx.cube
        if ctx.face == "down":
            return CLEAR
        row = int(ctx.local[1] - c.frm[1])
        if ctx.face == "up" or row >= depth:
            return hide(ctx)
        axis = 0 if ctx.face in ("north", "south") else 2
        size = c.to[axis] - c.frm[axis]
        across = (ctx.local[axis] - c.frm[axis]) / size * max(1, round(size / tooth))
        if abs(across % 1 - 0.5) * 2 > (row + 1) / depth - 0.01:
            return CLEAR
        return tip if row == 0 else hide(ctx)

    return paint


def spike(colors, up=True):
    """A square spike, upright or lying backward, its end lighter."""
    light, base, dark, tip = colors

    def paint(ctx):
        c = ctx.cube
        if ctx.local[1] > c.to[1] - 1.5 if up else ctx.local[2] > c.to[2] - 1.5:
            return tip
        return dark if ctx.normal[1] < -0.5 else light if ctx.normal[1] > 0.5 else base

    return paint


# one half of its face from its side to its nose, top row first: D its heavy brow, M the mask, W white, P pupil, F, L
# its fur
EYE = ["FFFFF",
       "DDDFF",
       "MWDDF",
       "MWWPF",
       "FMMMF",
       "LLFFF",
       "LLLFF"]
# a side of its face, from its front
CHEEK = ["FFFF", "DDFF", "MMFF", "MMFF", "FFFF", "LLLF", "LLLL"]


def face(p):
    colors = {"D": p["brow"], "M": p["mask"], "W": p["eye"], "P": p["pupil"], "F": p["face"], "L": p["face_light"]}

    def paint(ctx):
        c = ctx.cube
        row = int(c.to[1] - ctx.local[1])
        if ctx.face == "north":
            column = int(ctx.local[0] - c.frm[0])
            return colors[EYE[row][min(column, 9 - column)]]
        if ctx.face in ("east", "west"):
            return colors[CHEEK[row][min(3, int(ctx.local[2] - c.frm[2]))]]
        return p["face"]

    return paint


def limb(p):
    """A dark leg or arm, its last texels darker."""
    return lambda ctx: p["foot"] if ctx.face == "down" or ctx.local[1] - ctx.cube.frm[1] < 1 else \
        p["limb_dark"] if noise(*cell(ctx), 6) > 0.75 else p["limb"]


# --- the model ----------------------------------------------------------------------------------------------------

CENTER = (0, 8, 0.4)  # the middle of the ball of quills


def build():
    p = PALETTE
    model, root = fp.frame("prespic")
    ball = model.bone("ball", CENTER, root)

    for name, x in (("leg_left", -2.75), ("leg_right", 2.75)):
        bone = model.bone(name, (x, 4, 0), ball)
        model.cube(bone, (x - 1.5, 0, -2), (x + 1.5, 4, 2), limb(p), name=name)

    body = model.bone("body", (0, 4, 1), ball)
    # its belly, quills below: the underside of the ball
    fur, hide = patches(p["fur"], p["fur"], p["fur_dark"]), patches(*p["cape"][:3])
    belly = model.bone("belly", (0, 5, 0), body)
    model.cube(belly, (-4, 2, -3), (4, 9, 4), lambda ctx: hide(ctx) if ctx.face in ("down", "south") else fur(ctx),
               name="belly")
    for name, x in (("arm_left", -5), ("arm_right", 5)):
        bone = model.bone(name, (x, 7, -2), body)
        model.cube(bone, (x - 1, 3, -3.5), (x + 1, 8, -1.5), limb(p), name=name)

    # its head: a box with its face painted on it, its snout, its nose
    head = model.bone("head", (0, 9, -1), body)
    front = model.bone("face", (0, 8, -3), head)
    model.cube(front, (-5, 5, -8), (5, 12, -2), face(p), name="head")
    model.cube(front, (-2, 5, -10), (2, 7, -8), lambda ctx: p["face_light"] if ctx.face == "up" else p["face"],
               name="snout")
    model.cube(front, (-1, 6, -11), (1, 8, -9), lambda ctx: p["nose_shine"] if ctx.face == "up" else p["nose"],
               name="nose")

    # its quills: three boxes, one over the other, and their spikes, the ones on its head leaning back
    crest = model.bone("crest", (0, 11, -2), head)
    model.cube(crest, (-6, 10, -9), (6, 15, 3), quills(p["crest"]), name="crest")
    for x, z in ((0, -6), (-4, -2), (4, -2)):
        model.cube(crest, (x - 1, 14, z - 1), (x + 1, 18, z + 1), spike(p["crest"]), rotation=(40, 0, 0),
                   origin=(x, 14, z), name="spike")
    for x in (-4, 0, 4):
        model.cube(crest, (x - 1, 12, 2), (x + 1, 14, 6), spike(p["crest"], up=False), name="spike")
    mane = model.bone("mane", (0, 9, 1), body)
    model.cube(mane, (-5.5, 5, -3), (5.5, 12, 6), quills(p["mane"]), name="mane")
    for x in (-3.5, 3.5):
        model.cube(mane, (x - 1, 8, 5), (x + 1, 10, 9), spike(p["mane"], up=False), name="spike")
    model.cube(mane, (-4.5, 1, 0), (4.5, 8, 8), quills(p["cape"]), name="cape")

    # its tail: three spikes, the middle one longer and raised
    tail = model.bone("tail", (0, 3, 6), body)
    model.cube(tail, (-1, 2, 6), (1, 4, 13), spike(p["mane"], up=False), rotation=(-15, 0, 0), origin=(0, 3, 6),
               name="tail")
    for x in (-2, 2):
        model.cube(tail, (x - 1, 2, 6), (x + 1, 4, 10), spike(p["mane"], up=False), name="tail")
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


# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {"attack": (0.5, 1.4), "hide": (0.5, 1.4)}


# rotations like in Blockbench: +x lowers the front of a bone (the tail rises, the whole rolls forward), -x raises it;
# positions: -z forward

def curled(model):
    """The ball of quills: the crest folded down in front of the mane, its face, its belly and its limbs inside, its
    tail under it."""
    inside = {"scale": [0.1, 0.1, 0.1]}
    return {
        "crest": about(model, "crest", 90, (0, 12, -3), (0, 8, -4)),
        "face": {"scale": [0.3, 0.3, 0.3], "position": [0, 1, 4]},
        "body": {"position": [0, 0.6, 1.1]},  # its middle on CENTER
        "belly": {"position": [0, -0.2, -0.3], "scale": [0.95, 0.7, 1.15]},
        "mane": {"rotation": [-12, 0, 0], "position": [0, 1, -2]},
        "tail": about(model, "tail", -165, (0, 3, 6), (0, 3.5, 3)),
        "arm_left": inside, "arm_right": inside,
        "leg_left": {**inside, "position": [0, 3, 0]}, "leg_right": {**inside, "position": [0, 3, 0]},
    }


def idle(model, length=3.2):
    """It breathes, looks around, its quills bristling a moment, its tail wagging slowly."""
    L = length
    return only(model, {"length": L, "loop": "loop", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.4, 0], S), (L, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.22, [-3, 14, 0], S), (L * 0.42, [-3, 14, 0], None),
                              (L * 0.58, [3, -12, 0], S), (L * 0.78, [3, -12, 0], None), (L, [0, 0, 0], S)]},
        "mane": {"rotation": [(0, [0, 0, 0], None), (L * 0.62, [0, 0, 0], None), (L * 0.69, [7, 0, 0], S),
                              (L * 0.84, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "tail": {"rotation": swing(L, 12, axis=1)},
        "arm_left": {"rotation": swing(L, 5)}, "arm_right": {"rotation": swing(L, 5, 0.5)},
    }})


def walk(model, length=0.6):
    """It waddles, its tail beating up and down."""
    anim = fp.gait(model, length, 35, 0.7, 20, sway=5, nod=3, lean=3, sound="walk")
    anim["bones"]["tail"] = {"rotation": [(0, [14, 8, 0], None), (length / 4, [-2, 0, 0], S),
                                          (length / 2, [14, -8, 0], S), (length * 3 / 4, [-2, 0, 0], S),
                                          (length, [14, 8, 0], S)]}
    return anim


def roll(model, length=0.45):
    """Its run, as in Dofus: rolled up in a ball, spinning along the ground with small bounces."""
    h = length / 2
    bones = {bone: {channel: [(0, value, None)] for channel, value in channels.items()}
             for bone, channels in curled(model).items()}
    bones["ball"] = {"rotation": [(0, [0, 0, 0], None), (length, [360, 0, 0], None)],
                     "position": [(0, [0, 0.5, 0], None), (h / 2, [0, 2.5, 0], O), (h, [0, 0.5, 0], I),
                                  (h * 1.5, [0, 2.5, 0], O), (length, [0, 0.5, 0], I)]}
    return {"length": length, "loop": "loop", "sounds": [(0.0, "run"), (h, "run")], "bones": bones}


def mockery(model, release, length):
    """Moquerie: stands up arching its back, its arms back, then whips its body forward and down at `release`, its tail
    lashing over its head: the flaming quill leaves from there. It stays curled up, then stands up."""
    crouch = {"body": {"position": [0, -1, 0], "rotation": [8, 0, 0]}, "tail": {"rotation": [10, 0, 0]}}
    arch = {"body": {"position": [0, 1.5, 0.5], "rotation": [-26, 0, 0]}, "head": {"rotation": [10, 0, 0]},
            "tail": {"rotation": [40, 0, 0]}, **both("arm", (50, 0, 15))}
    whipped = {"body": {"position": [0, -1, 0], "rotation": [20, 0, 0]}, "head": {"rotation": [16, 0, 0]},
               "face": {"position": [0, 2, 3.5]}, "mane": {"rotation": [8, 0, 0]},
               "tail": about(model, "tail", 130, (0, 3, 6), (0, 13.5, 1)), **both("arm", (-35, 0, 0))}
    held = {**whipped, "body": {"position": [0, -1.3, 0], "rotation": [17, 0, 0]}, "mane": {}}
    rising = {"body": {"position": [0, -1, 0], "rotation": [10, 0, 0]}, "head": {"rotation": [8, 0, 0]},
              "tail": about(model, "tail", 80, (0, 3, 6), (0, 8, 7))}
    return cast(model, length, [(0, {}, None), (0.14, crouch, S), (release - 0.1, arch, S), (release, whipped, I),
                                (release + 0.12, held, S), (release + 0.42, held, S), (release + 0.6, rising, S),
                                (length, {}, S)])


def hide_away(model, release, length):
    """Cache-cache: crouches, jumps up, and is a ball at `release`, making two turns in the air (quills burst all around
    it); it opens up, lands crouched and stands up."""
    def at(pose, height):
        return {**pose, "ball": {"position": [0, height, 0]}}

    crouch = {"body": {"position": [0, -1.2, 0], "rotation": [13, 0, 0]}, "head": {"rotation": [6, 0, 0]},
              **both("arm", (-20, 0, 0))}
    leap = {"body": {"rotation": [-12, 0, 0]}, "tail": {"rotation": [-50, 0, 0]}, **both("arm", (30, 0, 15)),
            **both("leg", (30, 0, 0))}
    opening = {"body": {"rotation": [-10, 0, 0]}, "tail": {"rotation": [35, 0, 0]}, **both("arm", (-30, 0, 35)),
               **both("leg", (-20, 0, 0))}
    ball, top, out = curled(model), 12, release + 0.48
    anim = cast(model, length, [
        (0, {}, None), (0.2, crouch, S), (release - 0.18, at(leap, 5), O), (release - 0.05, at(ball, top - 1), None),
        (release, at(ball, top), None), (out - 0.08, at(ball, top - 0.5), S), (out, at(opening, top - 4), None),
        (out + 0.12, crouch, I), (length, {}, S)])
    # two turns in the air, dropped at once when it opens up (or it would unwind them)
    anim["bones"]["ball"]["rotation"] = [(0, [0, 0, 0], None), (release - 0.1, [0, 0, 0], None),
                                         (out, [720, 0, 0], None), (round(out + 0.001, 3), [0, 0, 0], None),
                                         (length, [0, 0, 0], None)]
    return anim


def animations(model):
    anims = {"animation.model.idle": idle(model), "animation.model.walk": walk(model),
             "animation.model.run": roll(model),
             "animation.model.attack": mockery(model, *RELEASES["attack"]),
             "animation.model.hide": hide_away(model, *RELEASES["hide"])}
    return anims, [(animation, time) for animation, time, _ in SHOTS]


def report(model, anims):
    """Where the spells leave, in blocks from the feet: x to its right, y up, z forward."""
    poses = kit.animation_json(anims)["animations"]
    for label, spell, bone, point in (("attack: the tip of its tail", "attack", "tail", (0, 4.8, 12.5)),
                                      ("hide: the middle of the ball", "hide", "ball", CENTER)):
        pose = kit.pose_from_animation(poses[f"animation.model.{spell}"], RELEASES[spell][0])
        m, o = kit.bone_matrices(model, pose)[bone]
        x, y, z = (m @ np.array(point, dtype=float) + o) / 16
        print(f"  {label} at the release: x {x:+.2f}, y {y:+.2f}, z {-z:+.2f} blocks from the feet")


ATTACK, HIDE = RELEASES["attack"][0], RELEASES["hide"][0]
SHOTS = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.1, "run: rolling"),
         ("animation.model.attack", ATTACK - 0.1, "attack: arching"),
         ("animation.model.attack", ATTACK, "attack: whip (release)"),
         ("animation.model.hide", 0.2, "hide: crouch"), ("animation.model.hide", HIDE - 0.18, "hide: jump"),
         ("animation.model.hide", HIDE, "hide: ball (release)"),
         ("animation.model.hide", HIDE + 0.6, "hide: landing")]


def main():
    sc.run("prespic", build, animations, "prespic", 14, SHOTS, texture_width=64, report=report)


if __name__ == "__main__":
    main()
