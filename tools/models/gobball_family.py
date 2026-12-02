"""
What the models of the gobball family share (the gobblies, the black gobball, the gobball war chief), in the simple
Minecraft style of the gobball and the royal gobball: few cubes, box UV, one texel per unit, flat planes with cut out
textures for the locks of wool. Materials take their colors from a palette, so that each mob has its own.

Each mob has its script (gobbly.py, black_gobball.py, gobball_war_chief.py), which builds the model and calls main().
Needs numpy and Pillow.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import model_kit as kit

REPO = Path(__file__).resolve().parents[2]
ASSETS = REPO / "src/client/resources/assets/dofuscraft"
SPRITES = Path("E:/Desktop/dofus-tools/monstres/bouftous")
CLEAR = (0, 0, 0, 0)


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def cell(ctx):
    """Integer coordinates of the texel, in the model."""
    return tuple(int(math.floor(c)) for c in ctx.model)


def noise(x, y, z, seed=0):
    h = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 0xFFFF


# --- materials ----------------------------------------------------------------------------------------------------
# a palette: a dict of colors, e.g. {"wool_light", "wool", "wool_shadow", "wool_dark", "leg", "leg_dark", "hoof",
# "hoof_light", ...}, each script naming its own

def wool(p, patch_size=2, seed=7):
    """Wool: light patches on a base, a few curls, shadows at the bottom of the body. A cube with a "ground" param is
    shadowed below that height, like the underside of the ball of wool."""

    def paint(ctx):
        x, y, z = cell(ctx)
        patch = noise(x // patch_size, y // patch_size, z // patch_size, seed)
        fine = noise(x, y, z, 1)
        color = p["wool_light"] if patch > 0.5 else p["wool"]
        if fine > 0.93:
            color = p["wool_shadow"]
        if ctx.normal[1] > 0.5:
            color = p["wool_light"] if patch > 0.3 or fine > 0.6 else p["wool"]
        elif ctx.normal[1] < -0.5:
            color = p["wool_shadow"] if fine > 0.35 else p["wool_dark"]
        elif ctx.cube.params.get("ground") is not None and y < ctx.cube.params["ground"]:
            color = p["wool_shadow"] if fine > 0.3 else p["wool_dark"]
        return color

    return paint


def leg(p, dark_from=None):
    """A leg ending in a hoof two texels high, darker at the top (under the wool) from dark_from."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down" or y == 0:
            return p["hoof"]
        if y == 1:
            return p["hoof_light"] if ctx.face != "up" else p["hoof"]
        if ctx.face == "up":
            return p["leg_dark"]
        if dark_from is not None and y >= dark_from:
            return p["leg_dark"]
        return p["leg"] if noise(x, y, z, 6) > 0.25 else p["leg_dark"]

    return paint


def locks(p, tips, top, bottom_full, along="x"):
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
        a = x if along == "x" else z
        if not inside(a, y):
            return CLEAR
        if y < bottom_full and not (inside(a - 1, y) and inside(a + 1, y) and inside(a, y - 1)):
            return p["wool_dark"]  # outline
        return p["wool_shadow"] if y < bottom_full else p["wool"] if y < top - 1 else p["wool_light"]

    return paint


def tuft(colors, spikes, axis="x", hanging=False):
    """A tuft of pointed locks on a vertical plane, cut out: each lock (angle from the vertical in degrees, positive
    towards +axis, length, half width) leaves from the middle of the bottom edge, or of the top edge going down when
    hanging. Shaped like a leaf, light on one half and shaded on the other. colors: (light, middle, base, unused)."""
    light, middle, base, _ = colors

    def shape(a, h):
        for angle, length, half in spikes:
            rad = math.radians(angle)
            along = a * math.sin(rad) + h * math.cos(rad)
            across = a * math.cos(rad) - h * math.sin(rad)
            if 0 <= along <= length:
                t = along / length
                if abs(across) <= half * (4 * t * (1 - t)) ** 0.7 + 0.35:
                    return t, across
        return None

    def paint(ctx):
        c = ctx.cube
        a = ctx.model[0] - (c.frm[0] + c.to[0]) / 2 if axis == "x" else ctx.model[2] - (c.frm[2] + c.to[2]) / 2
        h = c.to[1] - ctx.model[1] if hanging else ctx.model[1] - c.frm[1]
        found = shape(a, h)
        if found is None:
            return CLEAR
        t, across = found
        if t < 0.15:
            return base
        return light if across < 0 else middle

    return paint


def banded(colors, seed=5):
    """A smooth horn: light on top, dark below and behind, a shine on the top of its tip (a cube with param tip)."""
    light, base, dark, shine = colors

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "up":
            return shine if ctx.cube.params.get("t1", 0) >= 0.999 else light
        if ctx.face in ("down", "south"):
            return dark
        # lit from the front, smooth
        return light if ctx.face == "north" and ctx.i == 0 else base

    return paint


def solid(color):
    return lambda ctx: color


# --- shapes -------------------------------------------------------------------------------------------------------

def chain(model, bone, start, segments, material, name):
    """Cubes put end to end, each turned (degrees) around the middle of its base, starting where the previous one
    ends. segments: (width, height, depth, rotation, overlap). Each cube gets params t0 and t1, how far along the
    chain it starts and ends. Returns the end of the chain."""
    origin = np.array(start, dtype=float)
    total, done = sum(s[1] for s in segments), 0.0
    for width, height, depth, rotation, overlap in segments:
        model.cube(bone, (origin[0] - width / 2, origin[1], origin[2] - depth / 2),
                   (origin[0] + width / 2, origin[1] + height, origin[2] + depth / 2), material, rotation=rotation,
                   origin=tuple(origin), name=name, t0=done / total, t1=(done + height) / total)
        done += height
        origin = origin + kit.euler_matrix(*rotation) @ np.array([0, height - overlap, 0])
    return origin


# how the ball of wool of every gobball is rounded, by its height: for each layer around the core, from the core
# outwards, by how much it is narrower than the core on each side. The steps follow a quarter circle on each edge, its
# radius about half the height (4, 7.7, 11, 14.5 texels with 1 to 4 layers): all gobballs, from the lamb to the royal
# one, as round
ROUNDINGS = ((9, (1,)), (18, (1, 3)), (26, (1, 3, 5)), (999, (1, 2, 4, 7)))


def rounding(height):
    return next(layers for most, layers in ROUNDINGS if height <= most)


def fleece(model, bone, frm, to, material, ground=None, front=False, name="body"):
    """The ball of wool of a gobball, in the box frm-to: a core, and around it layers one texel thick on the top, the
    sides, the back, and the front if front (else hidden by the head), each narrower than the one under it, to round
    its edges (see ROUNDINGS). Returns the box of the core."""
    (x0, y0, z0), (x1, y1, z1) = frm, to
    layers = rounding(y1 - y0)
    n = len(layers)
    f = n if front else 0
    core = ((x0 + n, y0, z0 + f), (x1 - n, y1 - n, z1 - n))
    (cx0, cy0, cz0), (cx1, cy1, cz1) = core
    shade = {} if ground is None else {"ground": ground}
    model.cube(bone, core[0], core[1], material, name=name, **shade)
    for k, s in enumerate(layers):
        model.cube(bone, (cx0 + s, cy1 + k, cz0 + s), (cx1 - s, cy1 + k + 1, cz1 - s), material, name=f"{name}_top")
        for side in (1, -1):
            x = cx1 + k if side == 1 else cx0 - k - 1
            model.cube(bone, (x, cy0 + s, cz0 + s), (x + 1, cy1 - s, cz1 - s), material, name=f"{name}_side", **shade)
        model.cube(bone, (cx0 + s, cy0 + s, cz1 + k), (cx1 - s, cy1 - s, cz1 + k + 1), material, name=f"{name}_back",
                   **shade)
        if front:
            model.cube(bone, (cx0 + s, cy0 + s, cz0 - k - 1), (cx1 - s, cy1 - s, cz0 - k), material,
                       name=f"{name}_front", **shade)
    return core


def crossed_planes(model, bone, center, width, height, material_x, material_z, name, rotation=(0, 0, 0)):
    """Two vertical planes crossing at `center` (the middle of their bottom edge), seen from every side."""
    x, y, z = center
    model.cube(bone, (x - width / 2, y, z), (x + width / 2, y + height, z), material_x, rotation=rotation,
               origin=center, name=name)
    model.cube(bone, (x, y, z - width / 2), (x, y + height, z + width / 2), material_z, rotation=rotation,
               origin=center, name=name)


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back), -x raises it (a leg swings forward);
# positions: -z forward

S, O, I = "easeInOutSine", "easeOutSine", "easeInSine"
LEGS = ("leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right")


def locomotion(walk_length, run_length, walk_swing, run_swing, walk_bounce, run_bounce, tail_wag=12,
               head_nod=2, idle_length=4.0, chew=True):
    """idle, walk (a trot, diagonal legs together) and run (a gallop, front legs then back legs, bouncing), for the
    bones body, head, jaw, tail and the four legs."""
    h = walk_length / 2
    forward = [(0, [-walk_swing, 0, 0], None), (h, [walk_swing, 0, 0], S), (walk_length, [-walk_swing, 0, 0], S)]
    back = [(0, [walk_swing, 0, 0], None), (h, [-walk_swing, 0, 0], S), (walk_length, [walk_swing, 0, 0], S)]
    q = walk_length / 4
    idle = {
        "length": idle_length, "loop": "loop",
        "bones": {
            "body": {"position": [(0, [0, 0, 0], None), (idle_length / 4, [0, -0.3, 0], S),
                                  (idle_length / 2, [0, 0, 0], S), (idle_length * 3 / 4, [0, -0.3, 0], S),
                                  (idle_length, [0, 0, 0], S)]},
            "head": {"rotation": [(0, [0, 0, 0], None), (idle_length * 0.3, [4, 8, 0], S),
                                  (idle_length * 0.5, [4, 8, 0], None), (idle_length * 0.8, [0, -5, 0], S),
                                  (idle_length, [0, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, 0], None), (0.25, [0, 0, 15], S), (0.5, [0, 0, -15], S),
                                  (0.75, [0, 0, 0], S), (idle_length, [0, 0, 0], None)]},
        },
    }
    if chew:
        t = idle_length / 2
        idle["bones"]["jaw"] = {"rotation": [(0, [0, 0, 0], None), (t, [0, 0, 0], None), (t + 0.15, [8, 0, 0], S),
                                             (t + 0.3, [0, 0, 0], S), (t + 0.45, [8, 0, 0], S),
                                             (t + 0.6, [0, 0, 0], S)]}
    walk = {
        "length": walk_length, "loop": "loop", "sounds": [(0.0, "walk"), (h, "walk")],
        "bones": {
            "body": {"position": [(0, [0, 0, 0], None), (q, [0, walk_bounce, 0], O), (h, [0, 0, 0], I),
                                  (3 * q, [0, walk_bounce, 0], O), (walk_length, [0, 0, 0], I)],
                     "rotation": [(0, [0, 0, 2], None), (h, [0, 0, -2], S), (walk_length, [0, 0, 2], S)]},
            "head": {"rotation": [(0, [head_nod, 0, 0], None), (q, [-head_nod, 0, 0], S), (h, [head_nod, 0, 0], S),
                                  (3 * q, [-head_nod, 0, 0], S), (walk_length, [head_nod, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, tail_wag], None), (h, [0, 0, -tail_wag], S),
                                  (walk_length, [0, 0, tail_wag], S)]},
            "leg_front_left": {"rotation": forward}, "leg_back_right": {"rotation": forward},
            "leg_front_right": {"rotation": back}, "leg_back_left": {"rotation": back},
        },
    }
    h, q = run_length / 2, run_length / 4
    s = run_swing
    run = {
        "length": run_length, "loop": "loop", "sounds": [(0.0, "run")],
        "bones": {
            "body": {"position": [(0, [0, 0, 0], None), (q, [0, run_bounce, 0], O), (h, [0, run_bounce / 3, 0], S),
                                  (3 * q, [0, run_bounce, 0], S), (run_length, [0, 0, 0], I)],
                     "rotation": [(0, [4, 0, 0], None), (h, [-4, 0, 0], S), (run_length, [4, 0, 0], S)],
                     "scale": [(0, [1.04, 0.95, 1.04], None), (q, [1, 1, 1], O), (3 * q, [1, 1, 1], None),
                               (run_length, [1.04, 0.95, 1.04], I)]},
            "head": {"rotation": [(0, [8, 0, 0], None), (h, [-2, 0, 0], S), (run_length, [8, 0, 0], S)]},
            "tail": {"rotation": [(0, [-20, 0, 0], None), (h, [-40, 0, 0], S), (run_length, [-20, 0, 0], S)]},
            "leg_front_left": {"rotation": [(0, [-s, 0, 0], None), (h, [s * 0.8, 0, 0], S), (run_length, [-s, 0, 0], S)]},
            "leg_front_right": {"rotation": [(0, [-s * 0.8, 0, 0], None), (h, [s * 0.9, 0, 0], S),
                                             (run_length, [-s * 0.8, 0, 0], S)]},
            "leg_back_left": {"rotation": [(0, [s * 0.9, 0, 0], None), (h, [-s * 0.9, 0, 0], S),
                                           (run_length, [s * 0.9, 0, 0], S)]},
            "leg_back_right": {"rotation": [(0, [s * 0.8, 0, 0], None), (h, [-s, 0, 0], S),
                                            (run_length, [s * 0.8, 0, 0], S)]},
        },
    }
    if chew:
        run["bones"]["jaw"] = {"rotation": [(0, [4, 0, 0], None), (h, [10, 0, 0], S), (run_length, [4, 0, 0], S)]}
    return {"animation.model.idle": idle, "animation.model.walk": walk, "animation.model.run": run}


def legs(front, back):
    """The rotations of both front legs together, and both back legs together."""
    return {"leg_front_left": {"rotation": front}, "leg_front_right": {"rotation": front},
            "leg_back_left": {"rotation": back}, "leg_back_right": {"rotation": back}}


def shiver(base, times, amount, axis=2):
    """Keyframes shaking around base on one axis, one way then the other at each time."""
    keys = []
    for k, t in enumerate(times):
        v = list(base)
        v[axis] += amount if k % 2 == 0 else -amount
        keys.append((t, v, S))
    return keys


def bite(snap, length=1.0, lunge=2.0, gape=55):
    """After the bite of the gobball of Dofus: rears its head and opens its mouth wide, then snaps it shut lunging
    forward at `snap` (when the entity bites, a couple of ticks later on the server), shakes its head and comes back.
    Only the head, the jaw and the leaning of the body: the legs keep walking or running on the other controller.
    lunge: how far the head goes forward, in texels."""
    opened, shake = snap - 0.1, snap + 0.1
    return {
        "length": length, "loop": "once",
        "bones": {
            "head": {"rotation": [(0, [0, 0, 0], None), (opened, [-25, 0, 0], O), (snap, [12, 0, 0], I),
                                  (shake, [8, 8, 4], S), (shake + 0.1, [10, -8, -4], S), (snap + 0.35, [6, 0, 0], S),
                                  (length, [0, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (opened, [0, lunge / 4, lunge / 2], O),
                                  (snap, [0, -lunge / 4, -lunge], I), (snap + 0.35, [0, -lunge / 4, -lunge * 0.75], S),
                                  (length, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (opened, [gape, 0, 0], O), (snap - 0.05, [gape - 10, 0, 0], S),
                                 (snap, [0, 0, 0], I), (shake, [6, 0, 0], S), (shake + 0.1, [0, 0, 0], S)]},
            "body": {"rotation": [(0, [0, 0, 0], None), (opened, [-6, 0, 0], O), (snap, [5, 0, 0], I),
                                  (snap + 0.35, [3, 0, 0], S), (length, [0, 0, 0], S)]},
        },
    }


# --- previews and export ------------------------------------------------------------------------------------------

def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    # once edited in Blockbench, the .bbmodel is the reference: not overwritten without it
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def sprite(folder, view, anim="AnimStatique", frame=0):
    """A pose of the Dofus 3 sprites of a mob, cropped."""
    image = Image.open(SPRITES / folder / f"sprites/poses/{anim}_{view}/frame_{frame:02d}.png").convert("RGBA")
    return image.crop(image.getbbox())


def preview(model, anims, out, name, sprite_folder, scale, texture_scale=6, attack_poses=()):
    """The model at rest from 4 sides, next to the Dofus sprites from the front and the back; its walk, its run, its
    texture, and its attacks at the given (animation, time)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    anim_file = kit.animation_json(anims)
    poses = anim_file["animations"]
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    views = [kit.render(model, az, el, scale, rest) for az, el in ((150, 25), (210, 22), (35, 22), (90, 8))]
    height = max(v.height for v in views)
    refs = []
    for view in ("1", "5"):
        image = sprite(sprite_folder, view)
        factor = height / image.height
        image = image.resize((max(1, int(image.width * factor)), height), Image.LANCZOS)
        background = Image.new("RGBA", image.size, (46, 52, 64, 255))
        background.alpha_composite(image)
        refs.append(background)
    kit.sheet(views[:1] + refs[:1] + views[1:3] + refs[1:] + views[3:], 3).save(out / f"{name}_views.png")
    shots = [kit.render(model, 130, 18, scale, kit.pose_from_animation(poses[anim], t))
             for anim, t in (("animation.model.walk", 0.0), ("animation.model.run", 0.0),
                             ("animation.model.run", poses["animation.model.run"]["animation_length"] / 2))]
    kit.sheet(shots, 3).save(out / f"{name}_poses.png")
    if attack_poses:
        shots = [kit.render(model, 100, 12, scale, kit.pose_from_animation(poses[anim], t)) for anim, t in attack_poses]
        kit.sheet(shots, 4).save(out / f"{name}_attacks.png")
    texture = model.texture
    texture.resize((texture.width * texture_scale, texture.height * texture_scale), 0).save(out / f"{name}_texture.png")


def export(model, anims, name, models_folder, bounds, visible_box):
    """The geometry, the texture and the animations in the mod, and a Blockbench project in the models folder,
    exporting its animations to the mod."""
    anim_file = kit.animation_json(anims)
    # LF line endings, like these files in the repository
    with open(ASSETS / f"geckolib/models/{name}.geo.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(kit.geo_json(model, bounds=bounds), indent="\t") + "\n")
    model.texture.save(ASSETS / f"textures/entity/mob/{name}.png")
    animation_path = ASSETS / f"geckolib/animations/{name}.animation.json"
    with open(animation_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(kit.blockbench_json(anim_file))
    models = Path(models_folder)
    model.texture.save(models / f"{name}.png")
    project = kit.bbmodel(model, str(models / f"{name}.png").replace("/", "\\"),
                          kit.bbmodel_animations(anims, str(animation_path).replace("/", "\\")), visible_box=visible_box)
    project["name"] = name
    with open(models / f"{name}.bbmodel", "w", encoding="utf-8", newline="\n") as f:
        json.dump(project, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote the geometry, the texture, the animations and", models / f"{name}.bbmodel")


def finish(model, anims, name, sprite_folder, texture_width, preview_scale, bounds, visible_box, attack_poses=()):
    """Shrinks the faces that would flicker, paints the texture, then previews and exports as asked."""
    args = arguments()
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, texture_width)
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk")
    if args.preview:
        preview(model, anims, args.preview, name, sprite_folder, preview_scale, attack_poses=attack_poses)
    if not args.no_export:
        if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
            print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
            return
        export(model, anims, name, args.models, bounds, visible_box)
