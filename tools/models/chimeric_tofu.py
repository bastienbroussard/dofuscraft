"""
The chimeric tofu of Incarnam (Tofu Chimérique of Dofus 3, monster 970, bone 3243), made after its Dofus 3 sprites
(dofus-tools/monstres/incarnam/chimeric_tofu) in the Minecraft style of the sick tofu: one big box of a bird, all head,
its face painted on it.

What tells it apart: a pale blue ball, two huge round white eyes side by side on its front, their dark green pupils
close to its beak, a short blue beak right under them, three pointed feathers fanned from front to back on its head,
two stubby wings held out like hands, two mint green feet.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/chimeric_tofu.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/chimeric_tofu.png
- src/client/resources/assets/dofuscraft/geckolib/animations/chimeric_tofu.animation.json: idle (it looks on both sides,
  then wriggles with laughter), walk, run (it flies off, its feet too fast to be seen) and attack (Beco du Tofu)
- <models folder>/chimeric_tofu.bbmodel and .png, to edit it in Blockbench
- previews in <preview folder>/chimeric_tofu/, among them comparaison.png, next to the sprites

Run with: python tools/models/chimeric_tofu.py [--models E:/Desktop/dofuscraft_models]
[--preview E:/Desktop/dofuscraft/build/incarnam] [--no-export]. Needs numpy and Pillow. It overwrites the .bbmodel: once
edited in Blockbench, do not run it again.
"""
import math

import numpy as np

import field_plants as fp
import incarnam_gobballs as ig
import model_kit as kit
import prespic as pr
import sick_tofu as st
from gobball_family import I, S, cell, noise, rgb

# taken on the sprites
PALETTE = {
    "down_white": rgb("#e8f8fe"), "down_light": rgb("#c9eefa"), "down": rgb("#b0e2f3"), "down_dark": rgb("#97d6e9"),
    "belly": rgb("#83c6d9"), "eye": rgb("#ffffff"), "eye_shade": rgb("#f5f0e6"),
    "pupil": rgb("#46604b"), "beak_light": rgb("#c6e9f3"), "beak": rgb("#a4d8e6"), "beak_dark": rgb("#7fb9c8"),
    "feather_light": rgb("#c9ebf5"), "feather": rgb("#a2d9e8"), "feather_dark": rgb("#7dbccf"),
    "wing_light": rgb("#e0f3f7"), "wing": rgb("#bbe1eb"), "wing_dark": rgb("#8acadb"),
    "foot_light": rgb("#c3fdce"), "foot": rgb("#93f4b0"), "foot_dark": rgb("#5fe0a0"), "foot_line": rgb("#62bd80"),
}

# how long its spell lasts, and when its beak hits
RELEASES = {"attack": (0.4, 1.2)}
BEAK = (0, 4.5, -9)  # the tip of its beak


# --- materials ----------------------------------------------------------------------------------------------------

def down(p):
    """Its down: nearly white high on the ball, bluer and bluer below, in round patches."""
    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down":
            return p["belly"]
        wave = 1 if noise(x // 2, 0, z // 2, 3) > 0.5 else 0
        if y < 4 + wave:
            return p["down_dark"]
        if y < 7 + wave:
            return p["down"]
        if y > 9 + wave and (ctx.face == "up" or noise(x // 3, y // 2, z // 3, 5) > 0.35):
            return p["down_white"]
        return p["down_light"]

    return paint


# the front of its ball, from above: W the white of its eyes, S its shade, P their pupils, B the plain down around them
FACE = ("BBBBBBBBBBB",
        "BWWWBBBWWWB",
        "WWWWWBWWWWW",
        "WWWPWBWPWWW",
        "SWPPWBWPPWS",
        "SWPPWBWPPWS",
        "BSSSBBBSSSB",
        "...........",
        "...........",
        "...........")


def ball(p):
    """The ball, its eyes on its front."""
    colors, around = {"W": p["eye"], "S": p["eye_shade"], "P": p["pupil"], "B": p["down"]}, down(p)

    def paint(ctx):
        return (colors.get(FACE[ctx.j][ctx.i]) if ctx.face == "north" else None) or around(ctx)

    return paint


def feather(p):
    """A feather, dark at its foot, light at its end."""
    def paint(ctx):
        c = ctx.cube
        return p["feather_light"] if ctx.local[1] > c.to[1] - 2 else p["feather_dark"] if ctx.local[1] < c.frm[1] + 3 \
            else p["feather"]

    return paint


def wing(p):
    """A stubby round wing, lighter above and at its end."""
    def paint(ctx):
        c = ctx.cube
        out = abs(ctx.local[0]) - min(abs(c.frm[0]), abs(c.to[0]))
        if ctx.face == "down" or ctx.face != "up" and ctx.local[1] < c.frm[1] + 1:
            return p["wing_dark"]
        return p["wing_light"] if out > 1 and (ctx.face == "up" or ctx.local[1] > c.to[1] - 1) else p["wing"]

    return paint


def foot(p):
    """A soft mint foot, lighter in front, the crease of its toes in the middle."""
    def paint(ctx):
        c = ctx.cube
        front = ctx.local[2] - c.frm[2]
        middle = 0 < ctx.local[0] - (c.frm[0] + c.to[0]) / 2 < 1
        if ctx.face == "down":
            return p["foot_dark"]
        if middle and (ctx.face == "north" and ctx.local[1] < 1 or ctx.face == "up" and front < 1):
            return p["foot_line"]
        if ctx.face == "up" or ctx.face == "north":
            return p["foot_light"] if front < 3 else p["foot"]
        return p["foot"] if ctx.local[1] > c.frm[1] + 1 else p["foot_dark"]

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

def build(name="chimeric_tofu"):
    """About 0.7 block wide and 0.8 high without its crest."""
    p = PALETTE
    model, root = fp.frame(name)
    bird = model.bone("bird", (0, 6, 0), root)

    for bone_name, x, turn in (("leg_left", -3, 24), ("leg_right", 3, -24)):
        bone = model.bone(bone_name, (x, 2, 0), bird)
        model.cube(bone, (x - 2, 0, -5), (x + 2, 2, 1), foot(p), rotation=(0, turn, 0), origin=(x, 0, 0),
                   name=bone_name)

    body = model.bone("body", (0, 2, 0), bird)
    model.cube(body, (-5.5, 2, -5), (5.5, 12, 5), ball(p), name="body")
    model.cube(body, (-4.5, 12, -4), (4.5, 13, 4), down(p), name="body_top")

    beak = model.bone("beak", (0, 4, -5), body)
    model.cube(beak, (-1.5, 4, -9), (1.5, 6, -5), lambda ctx: p["beak_light"] if ctx.face == "up" else p["beak_dark"]
               if ctx.face == "down" or ctx.local[1] < 5 else p["beak"], name="beak")

    for bone_name, s in (("wing_left", -1), ("wing_right", 1)):
        bone = model.bone(bone_name, (5 * s, 7.5, 0), body)
        model.cube(bone, (5 * s, 6, -1.5), (9 * s, 9, 1.5), wing(p), rotation=(0, 0, -14 * s),
                   origin=(5 * s, 7.5, 0), name=bone_name)

    # its crest: the front feather straight up and the longest, the others lying back
    tuft = model.bone("tuft", (0, 13, 1), body)
    for z, height, lean, turn in ((-1, 8, 0, -3), (0.5, 8, 34, 4), (2, 7, 62, -5)):
        model.cube(tuft, (-1, 12, z - 1), (1, 12 + height, z + 1), feather(p), rotation=(lean, 0, turn),
                   origin=(0, 12, z), name="feather")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (the whole rolls forward), -x raises it; +z raises a wing
# on its right and lowers one on its left; positions: -z forward

def idle(model, length=5.2):
    """It breathes, looks on one side then on the other (AnimAttaque7), then laughs, wriggling from one foot to the
    other (AnimAttaque8)."""
    L, laugh, over = length, 3.1, 4.2
    beats = [round(laugh + 0.14 * k, 3) for k in range(1, 8)]
    wriggle = [(t, [4, -30 if k % 2 else 30, 7 if k % 2 else -7], S) for k, t in enumerate(beats)]
    squash = [(t, [1.04, 0.94, 1.04] if k % 2 else [0.98, 1.03, 0.98], S) for k, t in enumerate(
        [round(laugh + 0.07 * j, 3) for j in range(2, 15)])]

    def waving(side):
        return [(t, [0, 0, side * (35 if (k % 2 == 0) == (side > 0) else -20)], S) for k, t in enumerate(beats)]

    return {"length": L, "loop": "loop", "bones": {
        "body": {
            "rotation": [(0, [0, 0, 0], None), (0.9, [0, 0, 0], None), (1.15, [-2, 38, 0], S), (1.8, [-2, 38, 0], None),
                         (2.1, [-2, -30, 0], S), (2.7, [-2, -30, 0], None), (2.95, [0, 0, 0], S),
                         (laugh, [0, 0, 0], None)] + wriggle + [(over, [0, 0, 0], S), (L, [0, 0, 0], None)],
            "scale": [(0, [1, 1, 1], None), (0.4, [1.02, 0.96, 1.02], S), (0.8, [1, 1, 1], S),
                      (1.0, [1.04, 0.94, 1.04], S), (1.2, [1, 1, 1], S), (1.95, [1.04, 0.94, 1.04], S),
                      (2.15, [1, 1, 1], S), (2.8, [1.02, 0.96, 1.02], S), (laugh, [1.05, 0.9, 1.05], S)] + squash
            + [(over, [1, 1, 1], S), (4.75, [1.02, 0.96, 1.02], S), (L, [1, 1, 1], S)]},
        "tuft": {"rotation": [(0, [0, 0, 0], None), (1.0, [8, 0, 0], S), (1.25, [-6, 0, 0], S), (1.5, [0, 0, 0], S),
                              (2.0, [8, 0, 0], S), (2.25, [-6, 0, 0], S), (laugh, [0, 0, 0], S)]
                 + [(t, [0, 0, -12 if k % 2 else 12], S) for k, t in enumerate(beats)]
                 + [(over, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "wing_right": {"rotation": [(0, [0, 0, 0], None), (0.4, [0, 0, 6], S), (0.8, [0, 0, 0], S),
                                    (laugh, [0, 0, 0], S)] + waving(1) + [(over, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        "wing_left": {"rotation": [(0, [0, 0, 0], None), (0.4, [0, 0, -6], S), (0.8, [0, 0, 0], S),
                                   (laugh, [0, 0, 0], S)] + waving(-1) + [(over, [0, 0, 0], S), (L, [0, 0, 0], None)]},
    }}


def walk(model, length=0.64):
    """AnimMarche: great bouncing strides, one foot thrown far ahead and the other one left far behind while it is in
    the air, its wings beating."""
    anim = st.hops(model, length, 5, 44, 8, length / 2, "walk")
    h, q = length / 2, length / 4
    ahead = {"rotation": [-52, 0, 0], "position": [0, 1, -4]}
    behind = {"rotation": [62, 0, 0], "position": [0, 1.5, 4.5]}
    under = {"rotation": [0, 0, 0], "position": [0, 0, 0]}
    lifted = {"rotation": [20, 0, 0], "position": [0, 1.5, 2]}
    for bone, frames in (("leg_left", (under, behind, lifted, ahead, under)),
                         ("leg_right", (lifted, ahead, under, behind, lifted))):
        anim["bones"][bone] = {channel: [(t, frame[channel], S if t else None)
                                         for t, frame in zip((0, q, h, 3 * q, length), frames)]
                               for channel in ("rotation", "position")}
    return anim


def run(model, length=0.32):
    """AnimCourse: it flies off just over the ground, bent forward, beating its wings as fast as it can, its feet
    turning under it so fast that Dofus only draws their shadows."""
    h = length / 2
    bones = {
        "bird": {"position": [(0, [0, 3.2, 0], None), (h / 2, [0, 4.4, 0], S), (h, [0, 3.2, 0], S),
                              (1.5 * h, [0, 4.4, 0], S), (length, [0, 3.2, 0], S)]},
        "body": {"rotation": [(0, [13, 0, 2], None), (h / 2, [9, 0, 0], S), (h, [13, 0, -2], S),
                              (1.5 * h, [9, 0, 0], S), (length, [13, 0, 2], S)],
                 "scale": [(0, [1.02, 0.95, 1.04], None), (h / 2, [0.98, 1.03, 1], S), (h, [1.02, 0.95, 1.04], S),
                           (1.5 * h, [0.98, 1.03, 1], S), (length, [1.02, 0.95, 1.04], S)]},
        "tuft": {"rotation": [(0, [-22, 0, 0], None), (h / 2, [-10, 0, 0], S), (h, [-22, 0, 0], S),
                              (1.5 * h, [-10, 0, 0], S), (length, [-22, 0, 0], S)]},
    }
    # each foot goes round a circle, twice a cycle, half a turn from the other one
    for bone, phase in (("leg_left", 0), ("leg_right", 0.5)):
        rotation, position = [], []
        for k in range(9):
            angle = 2 * math.pi * (k / 4 + phase)
            position.append((round(length * k / 8, 4), [0, round(0.3 + 1.1 * math.sin(angle), 2),
                                                        round(-3.4 * math.cos(angle), 2)], None))
            rotation.append((round(length * k / 8, 4), [round(-35 * math.cos(angle) + 12, 2), 0, 0], None))
        bones[bone] = {"rotation": rotation, "position": position}
    bones.update({bone: {"rotation": [(t, v, S if t else None) for t, v, _ in keys]}
                  for bone, keys in st.flaps(0, length, h, low=-30, high=48, back=12).items()})
    return {"length": length, "loop": "loop", "sounds": [(0.0, "run"), (h, "run")], "bones": bones}


def peck(model, release, length):
    """Beco du Tofu, its AnimAttaque0: crouches, its wings thrown back, then dashes up and forward stretched in all its
    length behind its beak, which hits at `release`; it flutters up in the air beating its wings and its feet,
    stretches, and drops back on the ground, flattened, at 1.1."""
    r, drop = release, 1.1
    crouch = {"bird": {"position": [0, 0, 1]}, "body": {"rotation": [8, 0, 0], "scale": [1.07, 0.86, 1.07]},
              "tuft": {"rotation": [12, 0, 0]}, **st.wings(20, 35)}
    coiled = {"bird": {"position": [0, 0, 2.2]}, "body": {"rotation": [-6, 0, 0], "scale": [1.1, 0.8, 1.06]},
              "tuft": {"rotation": [20, 0, 0]}, **st.wings(48, 45)}
    strike = {"bird": {"position": [0, 4.5, -7]}, "body": {"rotation": [-3, 0, 0], "scale": [0.92, 0.94, 1.32]},
              "beak": {"scale": [1.3, 1.5, 2]}, "tuft": {"rotation": [-34, 0, 0]},
              **st.wings(25, 50), **st.legs(48, 66)}

    def hover(height, forward, tilt, sway, kick):
        return {"bird": {"position": [0, height, forward]}, "body": {"rotation": [tilt, 0, sway]},
                "tuft": {"rotation": [6, 0, -sway * 1.5]}, **st.legs(58 + kick, 58 - kick, position=[0, -1.5, 0])}

    frames = [(0, {}, None), (r * 0.3, crouch, S), (r * 0.7, coiled, S), (r * 0.78, coiled, None), (r, strike, I),
              (r + 0.05, {**strike, "bird": {"position": [0, 5, -7]}}, None)]
    heights = ((7.5, -4), (8.6, -2.2), (9.4, -1.2), (10, -0.5), (10.6, 0), (10, 0))
    for k, (height, forward) in enumerate(heights):
        side = 1 if k % 2 else -1
        frames.append((r + 0.14 + 0.095 * k, hover(height, forward, 2 - 5 * (k % 2), 5 * side, 26 * side), S))
    stretched = {"bird": {"position": [0, 7.5, 0]}, "body": {"rotation": [-3, 0, 0], "scale": [0.78, 1.26, 0.78]},
                 "tuft": {"rotation": [-8, 0, 0]}, **st.legs(50, position=[0, -1, 0]), **st.wings(50)}
    landed = {"body": {"rotation": [5, 0, 0], "scale": [1.18, 0.72, 1.18]}, "tuft": {"rotation": [20, 0, 0]},
              **st.wings(-22)}
    frames += [(drop - 0.07, stretched, S), (drop, landed, I), (length, {}, S)]
    anim = pr.cast(model, length, [(round(t, 3), pose, easing) for t, pose, easing in frames])
    return st.beating(anim, round(r + 0.09, 3), round(drop - 0.09, 3), 0.0744, low=-42, high=68)


def animations(model):
    anims = {"idle": idle(model), "walk": walk(model), "run": run(model), "attack": peck(model, *RELEASES["attack"])}
    return {f"animation.model.{name}": fp.only(model, animation) for name, animation in anims.items()}


def report(model, anims):
    """The lowest point of each animation, and where its beak hits, in texels from its feet."""
    poses = kit.animation_json(anims)["animations"]
    for name, animation in poses.items():
        low = min((st.lowest(model, kit.pose_from_animation(animation, t)), round(float(t), 2))
                  for t in np.linspace(0, animation["animation_length"], 60))
        print(f"  {name}: lowest {low[0]:+.2f} at {low[1]}")
    pose = kit.pose_from_animation(poses["animation.model.attack"], RELEASES["attack"][0])
    m, o = kit.bone_matrices(model, pose)["beak"]
    x, y, z = m @ np.array(BEAK, dtype=float) + o
    print(f"  attack: the tip of its beak at the release: {y:.1f} high, {-z:.1f} ahead")


# the rows of the comparison: (animation of the sprite, ours, [(frame, time)...])
ROWS = [("AnimAttaque0_1", "attack", [(2, 0.12), (6, 0.29), (8, 0.4), (11, 0.5), (16, 0.7), (21, 0.89), (25, 1.03),
                                      (27, 1.1)]),
        ("AnimAttaque0_5", "attack", [(2, 0.12), (6, 0.29), (8, 0.4), (11, 0.5), (16, 0.7), (21, 0.89), (25, 1.03),
                                      (27, 1.1)]),
        ("AnimMarche_1", "walk", [(k, 0.04 * ((k + 13) % 16)) for k in (3, 5, 7, 9, 11, 13, 15)]),
        ("AnimCourse_1", "run", [(0, 0.0), (1, 0.04), (2, 0.08), (3, 0.12)]),
        ("AnimAttaque7_1", "idle", [(4, 0.85), (14, 1.5), (20, 2.1), (28, 2.4), (36, 3.0)]),
        ("AnimAttaque8_1", "idle", [(4, 3.08), (9, 3.24), (12, 3.38), (15, 3.52), (18, 3.66), (24, 4.08)])]


def main():
    args = ig.arguments()
    model = build()
    ig.write(model, animations(model), ROWS, args, factor=1.85, extent=(38, 40), scale=7.0, check=report)


if __name__ == "__main__":
    main()
