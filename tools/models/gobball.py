"""
The gobball of the mod, made after the Dofus 3 sprites in the same simple Minecraft style as the royal gobball: few
cubes, box UV, one texel per unit, flat planes with cut out textures for the locks of wool.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/gobball.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/gobball.png
- src/client/resources/assets/dofuscraft/geckolib/animations/gobball.animation.json (idle, walk, run, bite)
- <models folder>/gobball.bbmodel and .png, to edit it in Blockbench
- previews in --preview <folder>

Run with: python tools/models/gobball.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
Needs numpy and Pillow. Once the model is edited in Blockbench, the .bbmodel is the reference: running this again
would overwrite those edits.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

import model_kit as kit

REPO = Path(__file__).resolve().parents[2]
ASSETS = REPO / "src/client/resources/assets/dofuscraft"
CLEAR = (0, 0, 0, 0)


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


# palette of the Dofus 3 sprites
WOOL_LIGHT = rgb("#f8f4da")
WOOL = rgb("#f0eac6")
WOOL_SHADOW = rgb("#dcd29c")
WOOL_DARK = rgb("#c2b66a")
FACE = rgb("#baae5a")
FACE_SHADOW = rgb("#a69a4e")
HORN_LIGHT = rgb("#6a94aa")
HORN = rgb("#487284")
HORN_DARK = rgb("#2e4a58")
LEG = rgb("#66603c")
LEG_DARK = rgb("#545032")
HOOF = rgb("#243c48")
HOOF_LIGHT = rgb("#3a5666")
EYE_WHITE = rgb("#f4f0dc")
PUPIL = rgb("#1d1a16")
LID = rgb("#9c8a54")
LID_LINE = rgb("#4e3c18")
TOOTH = rgb("#fcf6d2")
TOOTH_SHADOW = rgb("#d2cc90")
MOUTH = rgb("#6c2406")
TONGUE = rgb("#a2360c")


def cell(ctx):
    """Integer coordinates of the texel, in the model."""
    return tuple(int(math.floor(c)) for c in ctx.model)


def noise(x, y, z, seed=0):
    h = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 0xFFFF


# --- materials ----------------------------------------------------------------------------------------------------

def wool(ctx):
    """Wool: light patches on a cream base, a few curls, olive shadows at the bottom of the body."""
    x, y, z = cell(ctx)
    patch = noise(x // 2, y // 2, z // 2, 7)
    fine = noise(x, y, z, 1)
    color = WOOL_LIGHT if patch > 0.5 else WOOL
    if fine > 0.93:
        color = WOOL_SHADOW
    if ctx.normal[1] > 0.5:
        color = WOOL_LIGHT if patch > 0.3 or fine > 0.6 else WOOL
    elif ctx.normal[1] < -0.5:
        color = WOOL_SHADOW if fine > 0.35 else WOOL_DARK
    elif ctx.cube.params.get("ground") is not None and y < ctx.cube.params["ground"]:
        color = WOOL_SHADOW if fine > 0.3 else WOOL_DARK
    return color


# one eye from its outer side to the nose, top row first: L lid, B its edge, W white, P pupil. Half closed: the
# sleepy look of the gobball
EYE = ["LLL",
       "BBB",
       "BPW"]
EYE_Y = 8  # bottom row


def head(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "down":
        # roof of the mouth with the upper teeth at the front
        return TOOTH if z == int(math.floor(ctx.cube.frm[2])) and x % 2 == 0 else MOUTH
    if ctx.face != "north":
        return FACE if noise(x, y, z, 3) > 0.25 else FACE_SHADOW
    for x0, step in ((-4, 1), (3, -1)):  # outer column of each eye, towards the nose
        column = (x - x0) * step
        row = y - EYE_Y
        if 0 <= column < 3 and 0 <= row < 3:
            return {"L": LID, "B": LID_LINE, "W": EYE_WHITE, "P": PUPIL}[EYE[2 - row][column]]
    return FACE if noise(x, y, z, 4) > 0.15 else FACE_SHADOW


def jaw(ctx):
    """Lower jaw: a lip in front, the mouth and the tongue on top, seen when it opens."""
    x, y, z = cell(ctx)
    c = ctx.cube
    if ctx.face == "up":
        if z == int(math.floor(c.frm[2])):
            return FACE_SHADOW
        return TONGUE if -2 <= x < 2 and z > c.frm[2] + 1 else MOUTH
    if ctx.face == "down" or y == int(math.floor(c.frm[1])):
        return FACE_SHADOW
    return FACE


def teeth(ctx):
    """Square teeth one texel wide, cut out of one cube."""
    u = int(math.floor(ctx.model[0] - ctx.cube.frm[0]))
    if u % 2 == 1:
        return CLEAR
    if ctx.face == "down" or (ctx.face not in ("up", "down") and ctx.j == ctx.h - 1):
        return TOOTH_SHADOW
    return TOOTH


def spiky(tips, top, bottom_full):
    """Cut out locks of wool hanging from `top`: full down to bottom_full, then triangles ending at each (position,
    tip height, half width)."""

    def inside(a, y):
        if y >= bottom_full:
            return True
        for position, tip, half in tips:
            if tip <= y < bottom_full and abs(a + 0.5 - position) <= half * (y - tip + 1) / (bottom_full - tip) + 0.01:
                return True
        return False

    def paint(ctx):
        x, y, z = cell(ctx)
        if not inside(x, y):
            return CLEAR
        if y < bottom_full and not (inside(x - 1, y) and inside(x + 1, y) and inside(x, y - 1)):
            return WOOL_DARK  # outline
        return WOOL_SHADOW if y < bottom_full else WOOL if y < top - 1 else WOOL_LIGHT

    return paint


def horn(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "up":
        return HORN_LIGHT
    if ctx.face == "down":
        return HORN_DARK
    # grooves across the horn
    if ctx.h >= 3 and ctx.j % 2 == 1:
        return HORN_DARK if noise(x, y, z, 5) > 0.5 else HORN
    return HORN_LIGHT if ctx.j == 0 else HORN


def leg(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "down" or y == 0:
        return HOOF
    if y == 1:
        return HOOF_LIGHT if ctx.face != "up" else HOOF
    if ctx.face == "up":
        return LEG_DARK
    return LEG if noise(x, y, z, 6) > 0.25 else LEG_DARK


# --- the model ----------------------------------------------------------------------------------------------------

def chain(model, bone, start, segments, material, name):
    """Cubes put end to end, each turned (degrees) around the middle of its base, starting where the previous one
    ends. segments: (width, height, depth, rotation, overlap)."""
    origin = np.array(start, dtype=float)
    for width, height, depth, rotation, overlap in segments:
        model.cube(bone, (origin[0] - width / 2, origin[1], origin[2] - depth / 2),
                   (origin[0] + width / 2, origin[1] + height, origin[2] + depth / 2), material, rotation=rotation,
                   origin=tuple(origin), name=name)
        origin = origin + kit.euler_matrix(*rotation) @ np.array([0, height - overlap, 0])
    return origin


HEAD_FRONT = -11

# drawn at its size: about 0.9 block wide and 1 tall like its hitbox. Its head sticks out of the wool in front: put 2
# pixels back so that the model is centered on the hitbox
OFFSET = (0, 0, 2)


def build():
    model = kit.Model("gobball", OFFSET)
    root = model.bone("gobball", (0, 0, 0))
    body = model.bone("body", (0, 9, 0), root)
    head_bone = model.bone("head", (0, 10, -7), body)
    jaw_bone = model.bone("jaw", (0, 7, -8), head_bone)
    tail = model.bone("tail", (0, 12, 8), body)

    for name, x, z in (("leg_front_left", -4, -4), ("leg_front_right", 4, -4),
                       ("leg_back_left", -4, 5), ("leg_back_right", 4, 5)):
        bone = model.bone(name, (x, 5, z), body)
        model.cube(bone, (x - 1.5, 0, z - 1.5), (x + 1.5, 5, z + 1.5), leg, name=name)

    # a ball of wool: a big cube, rounded by a smaller one on top and on each side
    model.cube(body, (-7, 4, -7), (7, 15, 8), wool, name="body", ground=7)
    model.cube(body, (-5, 15, -5), (5, 16, 6), wool, name="body_top")
    for side in (1, -1):
        x0, x1 = (7, 8) if side == 1 else (-8, -7)
        model.cube(body, (x0, 6, -5), (x1, 13, 6), wool, name="body_side", ground=7)
    model.cube(body, (-5, 6, 8), (5, 13, 9), wool, name="body_back", ground=7)

    # the face under a fringe of wool, the locks hanging over the eyes
    model.cube(head_bone, (-4, 7, HEAD_FRONT), (4, 12, -7), head, name="head")
    model.cube(head_bone, (-5, 11, HEAD_FRONT - 1), (5, 15, -7), wool, name="fringe")
    model.cube(head_bone, (-5, 9, HEAD_FRONT - 1.5), (5, 12, HEAD_FRONT - 1.5),
               spiky([(-4, 10, 1.2), (-1.5, 10, 1.2), (0, 9, 1.4), (1.5, 10, 1.2), (4, 10, 1.2)], 12, 11),
               name="fringe_locks")
    # a ram's horn curled on each side of the face, seen from the side a C open towards the front: out of the wool
    # at the top, down behind the cheek, its tip forward under the eye
    for side in (1, -1):
        x0, x1 = (5, 7) if side == 1 else (-7, -5)
        model.cube(head_bone, (x0, 12, HEAD_FRONT), (x1, 14, -7), horn, name="horn_top")
        model.cube(head_bone, (x0, 8, -9), (x1, 12, -7), horn, name="horn_back")
        model.cube(head_bone, (x0, 7, HEAD_FRONT), (x1, 9, -9), horn, name="horn_tip")

    # the lower jaw, its teeth inside the head until the mouth opens
    model.cube(jaw_bone, (-4, 5, HEAD_FRONT - 0.5), (4, 7, -7.5), jaw, name="jaw")
    model.cube(jaw_bone, (-3.5, 7, HEAD_FRONT + 0.25), (3.5, 9, HEAD_FRONT + 1.25), teeth, name="teeth")

    model.cube(tail, (-2, 11, 8.5), (2, 14, 11.5), wool, name="tail")
    # faces of two cubes in the same plane flicker in game: shrink one of them a tiny bit
    for smaller, other in kit.separate_touching_faces(model):
        print(f"  {smaller.name} shrunk a little, it touched {other.name}")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back), -x raises it (a leg swings forward);
# positions: -z forward

S, O, I = "easeInOutSine", "easeOutSine", "easeInSine"

# animation.model.bite closes the mouth at this time, like the one of Dofus (frame 9 at 25 fps), and its sound
# (GobballEntity.BITE_TICK is 2 ticks later)
BITE_SNAP = 0.35


def animations():
    # breathes, looks around, and chews a little
    idle = {
        "length": 4.0, "loop": "loop",
        "bones": {
            "body": {"position": [(0, [0, 0, 0], None), (1.0, [0, -0.3, 0], S), (2.0, [0, 0, 0], S),
                                  (3.0, [0, -0.3, 0], S), (4.0, [0, 0, 0], S)]},
            "head": {"rotation": [(0, [0, 0, 0], None), (1.2, [4, 8, 0], S), (2.0, [4, 8, 0], None),
                                  (3.2, [0, -5, 0], S), (4.0, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (2.0, [0, 0, 0], None), (2.15, [8, 0, 0], S),
                                 (2.3, [0, 0, 0], S), (2.45, [8, 0, 0], S), (2.6, [0, 0, 0], S),
                                 (2.75, [8, 0, 0], S), (2.9, [0, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, 0], None), (0.25, [0, 0, 15], S), (0.5, [0, 0, -15], S),
                                  (0.75, [0, 0, 0], S), (4.0, [0, 0, 0], None)]},
        },
    }
    # a trot, diagonal legs together, for its stroll at about 2 blocks per second (GobballEntity.WANDER_SPEED)
    forward, back = [(0, [-30, 0, 0], None), (0.2, [30, 0, 0], S), (0.4, [-30, 0, 0], S)], \
        [(0, [30, 0, 0], None), (0.2, [-30, 0, 0], S), (0.4, [30, 0, 0], S)]
    walk = {
        "length": 0.4, "loop": "loop", "sounds": [(0.0, "walk"), (0.2, "walk")],
        "bones": {
            "body": {"position": [(0, [0, 0, 0], None), (0.1, [0, 0.4, 0], O), (0.2, [0, 0, 0], I),
                                  (0.3, [0, 0.4, 0], O), (0.4, [0, 0, 0], I)],
                     "rotation": [(0, [0, 0, 2], None), (0.2, [0, 0, -2], S), (0.4, [0, 0, 2], S)]},
            "head": {"rotation": [(0, [2, 0, 0], None), (0.1, [-2, 0, 0], S), (0.2, [2, 0, 0], S),
                                  (0.3, [-2, 0, 0], S), (0.4, [2, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, 10], None), (0.2, [0, 0, -10], S), (0.4, [0, 0, 10], S)]},
            "leg_front_left": {"rotation": forward}, "leg_back_right": {"rotation": forward},
            "leg_front_right": {"rotation": back}, "leg_back_left": {"rotation": back},
        },
    }
    # a gallop, front legs together then back legs together, the whole ball bouncing, about 5 blocks per second
    # (GobballEntity.CHASE_SPEED)
    run = {
        "length": 0.3, "loop": "loop", "sounds": [(0.0, "run")],
        "bones": {
            "body": {"position": [(0, [0, 0, 0], None), (0.075, [0, 1.2, 0], O), (0.15, [0, 0.4, 0], S),
                                  (0.225, [0, 1.2, 0], S), (0.3, [0, 0, 0], I)],
                     "rotation": [(0, [4, 0, 0], None), (0.15, [-4, 0, 0], S), (0.3, [4, 0, 0], S)],
                     "scale": [(0, [1.04, 0.95, 1.04], None), (0.075, [1, 1, 1], O), (0.225, [1, 1, 1], None),
                               (0.3, [1.04, 0.95, 1.04], I)]},
            "head": {"rotation": [(0, [8, 0, 0], None), (0.15, [-2, 0, 0], S), (0.3, [8, 0, 0], S)]},
            "jaw": {"rotation": [(0, [4, 0, 0], None), (0.15, [10, 0, 0], S), (0.3, [4, 0, 0], S)]},
            "tail": {"rotation": [(0, [-20, 0, 0], None), (0.15, [-40, 0, 0], S), (0.3, [-20, 0, 0], S)]},
            "leg_front_left": {"rotation": [(0, [-50, 0, 0], None), (0.15, [40, 0, 0], S), (0.3, [-50, 0, 0], S)]},
            "leg_front_right": {"rotation": [(0, [-40, 0, 0], None), (0.15, [45, 0, 0], S), (0.3, [-40, 0, 0], S)]},
            "leg_back_left": {"rotation": [(0, [45, 0, 0], None), (0.15, [-45, 0, 0], S), (0.3, [45, 0, 0], S)]},
            "leg_back_right": {"rotation": [(0, [40, 0, 0], None), (0.15, [-50, 0, 0], S), (0.3, [40, 0, 0], S)]},
        },
    }
    # after the Dofus one: rears its head and opens its mouth wide, then snaps it shut lunging forward at BITE_SNAP,
    # shakes its head and comes back. Only the head, the jaw and the leaning of the body: the legs keep running on the
    # other controller (GobballEntity.registerControllers)
    opened, snap = 0.25, BITE_SNAP
    bite = {
        "length": 1.0, "loop": "once",
        "bones": {
            "head": {"rotation": [(0, [0, 0, 0], None), (opened, [-25, 0, 0], O), (snap, [12, 0, 0], I),
                                  (0.45, [8, 8, 4], S), (0.55, [10, -8, -4], S), (0.7, [6, 0, 0], S),
                                  (1.0, [0, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (opened, [0, 0.5, 1], O), (snap, [0, -0.5, -2], I),
                                  (0.7, [0, -0.5, -1.5], S), (1.0, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (opened, [55, 0, 0], O), (snap - 0.05, [45, 0, 0], S),
                                 (snap, [0, 0, 0], I), (0.45, [6, 0, 0], S), (0.55, [0, 0, 0], S)]},
            "body": {"rotation": [(0, [0, 0, 0], None), (opened, [-6, 0, 0], O), (snap, [5, 0, 0], I),
                                  (0.7, [3, 0, 0], S), (1.0, [0, 0, 0], S)]},
        },
    }
    return {"animation.model.idle": idle, "animation.model.walk": walk, "animation.model.run": run,
            "animation.model.bite": bite}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    args = parser.parse_args()

    model = build()
    texture = kit.pack_box_uv_and_paint(model, 64)
    anims = animations()
    anim_file = kit.animation_json(anims)
    print(f"{len(model.cubes())} cubes, texture {model.texture_size}")
    poses = {name: anim_file["animations"][name] for name in anim_file["animations"]}

    if args.preview:
        out = Path(args.preview)
        out.mkdir(parents=True, exist_ok=True)
        idle = kit.pose_from_animation(poses["animation.model.idle"], 0)
        views = [kit.render(model, az, el, 12, idle) for az, el in ((150, 22), (210, 22), (35, 22), (90, 8))]
        kit.sheet(views, 4).save(out / "gobball_views.png")
        shots = [kit.render(model, 130, 18, 10, kit.pose_from_animation(poses[name], t))
                 for name, t in (("animation.model.walk", 0.0), ("animation.model.run", 0.0),
                                 ("animation.model.run", 0.15), ("animation.model.bite", 0.3),
                                 ("animation.model.bite", BITE_SNAP), ("animation.model.idle", 2.15))]
        kit.sheet(shots, 3).save(out / "gobball_poses.png")
        texture.resize((texture.width * 6, texture.height * 6), 0).save(out / "gobball_texture.png")
    if args.no_export:
        return

    # LF line endings, like these files in the repository
    with open(ASSETS / "geckolib/models/gobball.geo.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(kit.geo_json(model, bounds=(1, 1.5, (0, 0.5, 0))), indent="\t") + "\n")
    texture.save(ASSETS / "textures/entity/mob/gobball.png")
    animation_path = ASSETS / "geckolib/animations/gobball.animation.json"
    with open(animation_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(kit.blockbench_json(anim_file))
    models = Path(args.models)
    texture.save(models / "gobball.png")
    project = kit.bbmodel(model, str(models / "gobball.png").replace("/", "\\"),
                          kit.bbmodel_animations(anims, str(animation_path).replace("/", "\\")),
                          visible_box=(1, 1.5, 0.5))
    project["name"] = "gobball"
    with open(models / "gobball.bbmodel", "w", encoding="utf-8", newline="\n") as f:
        json.dump(project, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote the geometry, the texture, the animations and", models / "gobball.bbmodel")


if __name__ == "__main__":
    main()
