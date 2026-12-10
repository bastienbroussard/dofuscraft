"""The animations of the crooket (Mirgrillon of Dofus 3, monster 3942, bone 3052), made after the Dofus 3 sprites: its
model is the one of crooket_simple.py, which plays them. See RELEASES for when the spells leave. It also holds the
gait, the idle and the runner run() of the gluwax (gluwax.py).

Its first model, much more detailed, was built here until the commit 720d1ff, where it can still be looked at.

Needs numpy and Pillow.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import pichons as pc
from gobball_family import I, O, S, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/cache_de_kankreblath")

lit, keys, once, only, swing = fp.lit, fp.keys, fp.once, fp.only, pc.swing


# --- the crooket ------------------------------------------------------------------------------------------------------

EYE_FACE = {"eye": rgb("#f3e9bd"), "eye_light": rgb("#fffbe8"), "tooth": rgb("#efe3b4"),
            "tooth_shadow": rgb("#b9a877"), "mouth": rgb("#0b0809")}

CROOKET = {**EYE_FACE, **{
    "hex_light": rgb("#c3e0d3"), "hex": rgb("#9cc6b7"), "hex_rim": rgb("#5e7579"),
    "shell_top": rgb("#587078"), "shell_light": rgb("#4b5f66"), "shell": rgb("#3d4d53"), "shell_back": rgb("#2f3b40"),
    "shell_under": rgb("#161b1d"), "shell_rim": rgb("#647d84"), "dent": rgb("#0f1112"),
    "body_light": rgb("#4a4036"), "body": rgb("#28241c"), "body_edge": rgb("#3e362e"), "body_line": rgb("#100d0b"),
    "body_dark": rgb("#0e0c0d"),
    "face": rgb("#1d1916"), "face_light": rgb("#2e2721"), "face_dark": rgb("#0f0d0c"),
    "limb_light": rgb("#5c4f41"), "limb": rgb("#3e362e"), "limb_dark": rgb("#231e18"), "claw": rgb("#6e5c47"),
    "button_light": rgb("#9a876a"), "button_rim": rgb("#7a684f"), "button": rgb("#5d5144"),
    "button_groove": rgb("#3e362e"), "button_inner": rgb("#51473b"), "button_dark": rgb("#352e26"),
    "hole": rgb("#15110e"),
    "thread_light": rgb("#f2e392"), "thread": rgb("#d8c66a"), "thread_dark": rgb("#a8963e"),
    "wood_light": rgb("#e0a560"), "wood": rgb("#c88946"), "wood_dark": rgb("#a8662a"), "wood_cut": rgb("#efc795"),
    "wood_cut_dark": rgb("#d6a06c"), "band": rgb("#b5ebf7"), "band_dark": rgb("#82c2d2"),
}}


def pencil(p, bands):
    """The shaft of a pencil standing along y: orange wood, a light and a dark texel on each face (its facets), darker
    behind, pale blue bands at the heights `bands`, its cut ends pale."""

    def paint(ctx):
        n = ctx.normal
        if abs(n[1]) > 0.5:
            return p["wood_cut"]
        y = ctx.model[1]
        if any(b <= y < b + 1 for b in bands):
            return p["band"] if ctx.i == 0 else p["band_dark"]
        if n[2] > 0.5 or n[0] > 0.5:
            return p["wood_dark"] if ctx.i == 0 else p["wood"]
        return p["wood_light"] if ctx.i == 0 else p["wood"]

    return paint


# --- animations the Vilinsekts share ----------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back, a raised stick falls forward), -x
# raises it; +y turns its left side back; +z raises a limb on its right; positions: -z forward, +x to its left

def gait(model, length, leg_swing, bounce, arm_swing, lean=0.0, sound="walk", sway=3.0, nod=3.0, still=()):
    """A walk or a run on two short legs: legs swinging, the body bobbing and swaying, the head nodding, the antennae
    bouncing, the free arms swinging (the ones in `still` hold a weapon and barely move)."""
    h, q = length / 2, length / 4
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, bounce, 0], O), (length, [0, 0, 0], I)],
                 "rotation": [(0, [lean, 0, sway], None), (h, [lean, 0, -sway], S), (length, [lean, 0, sway], S)]},
        "head": {"rotation": [(0, [nod, 0, 0], None), (q, [-nod, 0, 0], S), (h, [nod, 0, 0], S),
                              (3 * q, [-nod, 0, 0], S), (length, [nod, 0, 0], S)]},
        "leg_left": {"rotation": swing(length, leg_swing, 0)},
        "leg_right": {"rotation": swing(length, leg_swing, 0.5)},
        "antenna_left": {"rotation": swing(length, 8 + nod, 0.5)},
        "antenna_right": {"rotation": swing(length, 8 + nod, 0)},
    }
    for bone, phase in (("arm_left", 0.5), ("arm_right", 0), ("arm_right_upper", 0.5), ("arm_left_upper", 0)):
        amount = arm_swing * (0.25 if bone in still else 1)
        if amount:
            bones[bone] = {"rotation": swing(length, amount, phase)}
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, sound), (h, sound)], "bones": bones})


def idle(model, length=3.0, extra=None):
    """Breathes, looks around, the antennae feeling the air, the free claw flexing."""
    L = length
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.3, 0], S), (L, [0, 0, 0], S)],
                 "scale": [(0, [1, 1, 1], None), (L / 2, [1.02, 0.98, 1.02], S), (L, [1, 1, 1], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.3, [-3, 10, 2], S), (L * 0.5, [-3, 10, 2], None),
                              (L * 0.8, [2, -8, -1], S), (L, [0, 0, 0], S)]},
        "antenna_left": {"rotation": [(0, [0, 0, 0], None), (L * 0.2, [-12, 0, -8], S), (L * 0.35, [6, 0, 4], S),
                                      (L * 0.6, [-6, 0, -4], S), (L, [0, 0, 0], S)]},
        "antenna_right": {"rotation": [(0, [0, 0, 0], None), (L * 0.25, [8, 0, 6], S), (L * 0.45, [-10, 0, -4], S),
                                       (L * 0.7, [4, 0, 8], S), (L, [0, 0, 0], S)]},
        "arm_right_upper": {"rotation": [(0, [0, 0, 0], None), (L * 0.4, [0, 0, 0], None), (L * 0.5, [-10, 0, 12], S),
                                         (L * 0.6, [0, 0, 0], S), (L * 0.7, [-10, 0, 12], S), (L * 0.8, [0, 0, 0], S)]},
        "arm_left": {"rotation": swing(L, 2, axis=2)},
        "arm_right": {"rotation": swing(L, 3, 0.5, axis=2)},
        "mouth": {"scale": [(0, [1, 1, 1], None), (L * 0.6, [1, 1, 1], None), (L * 0.66, [1.08, 1.2, 1], S),
                            (L * 0.75, [1, 1, 1], S)]},
    }
    if extra:
        bones.update(extra)
    return only(model, {"length": L, "loop": "loop", "bones": bones})


# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {"crooket": {"attack": (0.45, 1.0), "cast": (0.45, 0.9)}}


def impalement(model, release, length):
    """Mini empalement, like its AnimAttaque0 in Dofus: lowers its pencil forward like a lance and draws it back, then
    thrusts it far forward at `release` (a line of two cells), the pencil sliding through its claws, and pulls it
    back up."""
    back, hold = release - 0.2, release + 0.15
    return once(model, length, {
        # lowered to level (the body leaning) and aimed straight ahead (the body turning)
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (back - 0.1, [70, 10, 0]), (back, [96, 18, 0]),
                                      (release, [78, -22, 0]), (hold, [80, -18, 0]), (length - 0.2, [20, 0, 0]),
                                      (length, [0, 0, 0])),
                     "position": [(0, [0, 0, 0], None), (back, [0, 0.5, 3.5], O), (release, [0, -0.5, -6], I),
                                  (hold, [0, -0.5, -5], S), (length, [0, 0, 0], S)]},
        "pencil": {"position": [(0, [0, 0, 0], None), (back, [0, -2, 0], O), (release, [0, 6, 0], I),
                                (hold, [0, 5, 0], S), (length, [0, 0, 0], S)]},
        "body": {"rotation": keys((0, [0, 0, 0]), (back, [-8, -18, 0]), (release, [12, 22, 0]), (hold, [10, 18, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (back, [0, 0.3, 1]), (release, [0, -0.6, -2]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (back, [-8, 10, 0]), (release, [6, -12, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (back, [10, 0, 0]), (release, [-28, 0, 0]), (hold, [-25, 0, 0]),
                                      (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (back, [-8, 0, 0]), (release, [22, 0, 0]), (hold, [20, 0, 0]),
                                       (length, [0, 0, 0]))},
        "arm_right_upper": {"rotation": keys((0, [0, 0, 0]), (back, [-20, 0, 25]), (release, [10, 0, -10]),
                                             (length, [0, 0, 0]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (back, [-15, 0, 0]), (release, [25, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (back, [-15, 0, 0]), (release, [25, 0, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (back, [0.9, 0.8, 1]), (release, [1.1, 1.3, 1]), (length, [1, 1, 1]))},
    })


def shield_bash(model, release, length):
    """Coup de boutonclier, like its AnimAttaque1 in Dofus: turns its button side back, crouched behind it, then
    lunges and slams the button forward at `release` (its target pushed back a cell), and recovers."""
    back, hold = release - 0.22, release + 0.12
    return once(model, length, {
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (back, [10, -25, 10]), (release, [-25, 20, 0]),
                                       (hold, [-20, 15, 0]), (length, [0, 0, 0])),
                      "position": [(0, [0, 0, 0], None), (back, [0, 0, 2], O), (release, [1.5, 1, -5], I),
                                   (hold, [1.5, 1, -4.5], S), (length, [0, 0, 0], S)]},
        "shield": {"rotation": keys((0, [0, 0, 0]), (back, [0, -10, 0]), (release, [0, 25, 0]), (hold, [0, 22, 0]),
                                    (length, [0, 0, 0])),
                   "scale": keys((0, [1, 1, 1]), (release - 0.04, [1, 1, 1]), (release, [1.15, 1.15, 1.15]),
                                 (hold, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (back, [-6, 25, 0]), (release, [14, -25, 0]), (hold, [12, -20, 0]),
                                  (length, [0, 0, 0])),
                 "position": [(0, [0, 0, 0], None), (back, [0, -0.6, 1.5], O), (release, [0, -0.3, -3], I),
                              (hold, [0, -0.3, -2.5], S), (length, [0, 0, 0], S)]},
        "head": {"rotation": keys((0, [0, 0, 0]), (back, [8, -12, 0]), (release, [2, 15, 0]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (back, [12, 0, 0]), (release, [-30, 0, 0]), (hold, [-28, 0, 0]),
                                       (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (back, [-10, 0, 0]), (release, [20, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (back, [-6, 0, 0]), (release, [8, 0, -6]), (length, [0, 0, 0]))},
        "arm_right_upper": {"rotation": keys((0, [0, 0, 0]), (back, [10, 0, -20]), (release, [-35, 0, 30]),
                                             (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (back, [0.9, 0.8, 1]), (release, [1.12, 1.35, 1]), (length, [1, 1, 1]))},
    })


def animations(model):
    attack_release, attack_length = RELEASES["crooket"]["attack"]
    cast_release, cast_length = RELEASES["crooket"]["cast"]
    anims = {
        "animation.model.idle": idle(model, extra={"pencil": {"rotation": swing(3.0, 1.5, axis=2)}}),
        "animation.model.walk": gait(model, 0.5, 30, 0.5, 10, still=("arm_left", "arm_right")),
        "animation.model.run": gait(model, 0.32, 45, 1.0, 16, lean=10, sound="run", sway=4, nod=5,
                                    still=("arm_left", "arm_right")),
        "animation.model.attack": impalement(model, attack_release, attack_length),
        "animation.model.cast": shield_bash(model, cast_release, cast_length),
    }
    shots = [("animation.model.walk", 0.0, "walk"),
             ("animation.model.attack", attack_release - 0.2, "attack: drawn back"),
             ("animation.model.attack", attack_release, "attack: release"),
             ("animation.model.cast", cast_release - 0.22, "cast: wound up"),
             ("animation.model.cast", cast_release, "cast: release")]
    return anims, shots


# --- measures, previews, export ---------------------------------------------------------------------------------------

def world_points(model, pose=None, cubes=None):
    """The corners of the cubes (all, or the given ones) in the model, in the pose, as an array."""
    mats = kit.bone_matrices(model, pose)
    points = []
    for cube in cubes or model.cubes():
        m, o = mats[cube.bone.name]
        rot = kit.euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        frm, to = np.array(cube.frm), np.array(cube.to)
        for corner in np.array(np.meshgrid(*zip(frm, to))).T.reshape(-1, 3):
            points.append(m @ (rot @ (corner - origin) + origin) + o)
    return np.array(points)


def bounds(model):
    """The size of the model at rest, in blocks: (height, width, depth)."""
    points = world_points(model)
    size = points.max(0) - points.min(0)
    return points.max(0)[1] / 16, size[0] / 16, size[2] / 16


def tip(model, anims, animation, time, cube_names, far=(0, 1, 0)):
    """Where the end of a weapon is at `time` in an animation, in blocks from the feet: (x to its right, y up, z
    forward). The end is the corner of the named cubes furthest along `far`, a direction in the cubes' own bone at rest
    (their bone turns it in the pose)."""
    poses = kit.animation_json(anims)["animations"]
    pose = kit.pose_from_animation(poses[animation], time)
    cubes = [c for c in model.cubes() if c.name in cube_names]
    mats = kit.bone_matrices(model, pose)
    m, _ = mats[cubes[0].bone.name]
    direction = m @ np.array(far, dtype=float)
    points = world_points(model, pose, cubes)
    best = points[np.argmax(points @ direction)]
    return best[0] / 16, best[1] / 16, -best[2] / 16


def summary(model, anims, out, name, sprite_folder, shots, scale):
    """One sheet: the model from the front 3/4 (like the Dofus sprite next to it) and from behind, then its key poses."""
    poses = kit.animation_json(anims)["animations"]
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    views = [kit.render(model, 150, 22, scale, rest), kit.render(model, 330, 22, scale, rest)]
    height = max(v.height for v in views)
    sprite = fam.sprite(sprite_folder, "1")
    factor = height / sprite.height
    sprite = sprite.resize((max(1, int(sprite.width * factor)), height), Image.LANCZOS)
    reference = Image.new("RGBA", sprite.size, (46, 52, 64, 255))
    reference.alpha_composite(sprite)
    images = [views[0], reference, views[1]]
    labels = ["front 3/4", "Dofus 3", "back 3/4"]
    for animation, time, label in shots:
        images.append(kit.render(model, 120, 15, scale, kit.pose_from_animation(poses[animation], time)))
        labels.append(f"{label} ({time:.2f} s)")
    columns = 3 if len(images) <= 9 else 4
    path = Path(out) / f"{name}_summary.png"
    kit.sheet(images, columns, labels=labels).save(path)
    return path


def run(name, build, make_animations, sprite_folder, scale, texture_width=128, report=None):
    """Builds a mob, then previews and exports it as the arguments ask (like field_plants.main)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    model = build()
    anims, shots = make_animations(model)
    height, width, depth = bounds(model)
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, texture_width)
    mask = pc.glowmask(model)
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk, "
          f"{height:.2f} high, {width:.2f} wide, {depth:.2f} deep" + (", glowmask" if mask else ""))
    if report:
        report(model, anims)
    if args.preview:
        attack_poses = [(animation, time) for animation, time, _ in shots if animation != "animation.model.walk"]
        fam.preview(model, anims, args.preview, name, sprite_folder, scale, attack_poses=attack_poses)
        print("  preview", summary(model, anims, args.preview, name, sprite_folder, shots, scale))
    if args.no_export:
        return
    if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
        print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    box = (max(1.5, max(width, depth) + 0.5), height + 0.5, (0, height / 2, 0))
    fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))
    if mask:
        mask.save(fam.ASSETS / f"textures/entity/mob/{name}_glowmask.png")


def report_pencil(model, anims):
    release = RELEASES["crooket"]["attack"][0]
    x, y, z = tip(model, anims, "animation.model.attack", release, ("pencil_point",))
    print(f"  pencil tip at the attack release ({release} s): x {x:.2f}, y {y:.2f}, z {z:.2f} blocks "
          "(x to its right, y up, z forward, from its feet)")
