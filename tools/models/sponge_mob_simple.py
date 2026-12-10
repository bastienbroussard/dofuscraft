"""
A simple Mob l'Éponge (Sponge Mob of Dofus 3, the boss of the snappers), in the Minecraft style of the gobball and the
piwi: few big boxes, box UV, one texel per unit. Same size, animations and releases as the detailed one (sponge_mob.py),
whose animations it plays: it has the same bones.

What makes it the Sponge Mob: one tall box of yellow sponge with a few big holes painted on it, two big bulging eyes low
on its front, its tiny blue pupils looking at each other, over a sulky little mouth; ragged brown shorts; a bucket of
water in its right hand, a spade in its left one.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/sponge_mob_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/sponge_mob_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/sponge_mob_simple.animation.json: idle, walk, run, swim,
  attack, cast, heal, soak, wring, recover and spawn (see sponge_mob.py for when its spells leave)
- <models folder>/sponge_mob_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/sponge_mob_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import numpy as np

import model_kit as kit
import sacarid as sc
import sponge_mob as detailed
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

P = dict(detailed.P, **{
    # the sponge: its top, its front and its back, its sides (warmer), each in two close tones
    "top": rgb("#fff78e"), "top_patch": rgb("#fbee74"), "front": rgb("#ffea4c"), "front_patch": rgb("#f8df40"),
    "side": rgb("#fbd040"), "side_patch": rgb("#f3c436"), "below": rgb("#c9a92a"),
    "hole": rgb("#b8a233"), "hole_deep": rgb("#97831f"),
    "arm": rgb("#ffe45a"), "arm_patch": rgb("#f6d548"), "glove": rgb("#fff07c"), "glove_patch": rgb("#f7e060"),
    "shorts": rgb("#c4681f"), "shorts_patch": rgb("#b25a18"), "belt": rgb("#54300f"),
    "foot": rgb("#b98838"), "foot_patch": rgb("#a87a2e"), "foot_dark": rgb("#80590f"),
    "eye": rgb("#f6f3da"), "eye_shade": rgb("#d9d4b2"), "pupil": rgb("#0f6fd0"),
    "bucket": rgb("#fb7a38"), "bucket_patch": rgb("#ee6c2c"), "bucket_dark": rgb("#b8461a"), "rim": rgb("#7c160c"),
    "stick": rgb("#c8341c"), "stick_patch": rgb("#b02c16"),
})

# the holes of the sponge on each side of its box: (column, row, width, height) from the upper left of the side, seen
# from outside, the ones of its top on the layer over it. Its eyes leave a dark hollow over them
HOLES = {
    "north": ((2, 2, 2, 3), (5, 3, 1, 2), (8, 1, 3, 3)),
    "south": ((1, 2, 2, 3), (4, 3, 1, 2), (8, 4, 3, 3), (3, 9, 2, 2), (7, 12, 2, 2)),
    "east": ((1, 1, 2, 2), (3, 5, 3, 4), (6, 10, 2, 2), (1, 11, 1, 2)),
    "west": ((6, 1, 2, 2), (3, 5, 3, 4), (1, 10, 2, 2), (7, 11, 1, 2)),
    "up": ((1, 1, 2, 1), (4, 2, 3, 2), (1, 4, 1, 1)),
}
# the hollows over its eyes and its sulky mouth, on its front: (x, y) of their texels
HOLLOWS = {(x, 16) for x in (1, 2, 3, 4)} | {(x, 17) for x in (-4, -3, -2, -1)} | {(5, 15), (-5, 16)}
MOUTH = {(-1, 9), (0, 9), (1, 9), (2, 8), (-2, 8)}
# the bottom of its shorts, ragged
RAGS = "XXX.XX.XXXX.X"

SPONGE = ((-6, 4, -4.5), (6, 23, 4.5))
HAND_X, HAND_Y = 10, detailed.HAND_Y - 0.5


# --- materials ----------------------------------------------------------------------------------------------------

def soft(name, seed=1, share=0.35):
    """Two close tones in patches of two texels, like the wool of the gobball."""

    def paint(ctx):
        x, y, z = cell(ctx)
        return P[f"{name}_patch"] if noise(x // 2, y // 2, z // 2, seed) < share else P[name]

    return paint


def sponge(ctx):
    """The sponge, its holes darker at their tops, and what is painted of its face."""
    x, y, _ = cell(ctx)
    if ctx.face == "down":
        return P["below"]
    if ctx.face == "north" and ctx.cube.name == "sponge":
        if (x, y) in MOUTH:
            return P["mouth"]
        if (x, y) in HOLLOWS:
            return P["hole"]
    if (ctx.cube.name == "sponge") != (ctx.face == "up"):
        for column, row, width, height in HOLES[ctx.face]:
            if column <= ctx.i < column + width and row <= ctx.j < row + height:
                return P["hole_deep" if ctx.j == row and height > 1 else "hole"]
    return SPONGE_TONES[ctx.face](ctx)


SPONGE_TONES = {"up": soft("top", 2), "north": soft("front", 3), "south": soft("front", 3), "east": soft("side", 4),
                "west": soft("side", 4)}


def shorts(ctx):
    """Its shorts: a dark belt, ragged at the bottom."""
    if ctx.face in ("up", "down"):
        return P["belt"] if ctx.face == "up" else CLEAR
    if ctx.j == ctx.h - 1 and RAGS[(ctx.i + (4 if ctx.face in ("east", "west") else 0)) % len(RAGS)] == ".":
        return CLEAR
    return P["belt"] if ctx.j == 0 else soft("shorts", 5, 0.45)(ctx)


def foot(ctx):
    return P["foot_dark"] if ctx.face == "down" or ctx.face != "up" and ctx.j == ctx.h - 1 else soft("foot", 6)(ctx)


def eye(pupil):
    """A big eye: cream, a white shine, its tiny blue pupil at `pupil` (column, row, from the upper left)."""

    def paint(ctx):
        if ctx.face == "north":
            if 0 <= ctx.i - pupil[0] < 2 and 0 <= ctx.j - pupil[1] < 2:
                return P["pupil"]
            if ctx.i in (3, 4) and ctx.j < 2:
                return P["eye_shine"]
        return P["eye_shade"] if ctx.face == "down" or ctx.face != "up" and ctx.j == ctx.h - 1 else P["eye"]

    return paint


def bucket(ctx):
    """The bucket: orange, its rim dark; water in it."""
    if ctx.face == "up":
        if ctx.i in (0, ctx.w - 1) or ctx.j in (0, ctx.h - 1):
            return P["rim"]
        return P["water_light"] if ctx.i in (2, 3) and ctx.j == 2 else P["water"]
    if ctx.face == "down" or ctx.j == ctx.h - 1:
        return P["bucket_dark"]
    return soft("bucket", 8)(ctx)


def handle(ctx):
    """The handle of the bucket, cut out: up from its sides, through the hand."""
    return P["stick"] if ctx.j == 0 or ctx.i in (0, ctx.w - 1) else CLEAR


def blade(ctx):
    """The blade of the spade, one half in the light."""
    if ctx.face in ("up", "down"):
        return P["blade_light" if ctx.model[0] < -HAND_X + 0.5 else "blade"] if ctx.face == "up" else P["blade_dark"]
    return P["blade_dark"]


# --- the model ----------------------------------------------------------------------------------------------------

def sponge_mob_simple():
    model = kit.Model("sponge_mob_simple")
    # its root named like the one of the detailed sponge, which its entrance moves
    root = model.bone("sponge_mob", (0, 0, 0))
    body = model.bone("body", (0, 3, 0), root)
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 3, 4, 0), root)
        model.cube(bone, (side * 3 - 1.5, 0, -3), (side * 3 + 1.5, 4, 1), foot, name="foot")

    model.cube(body, *SPONGE, sponge, name="sponge")
    model.cube(body, (-5, 23, -3.5), (3, 24, 2.5), sponge, name="sponge_top")
    model.cube(body, (-6.5, 3, -5), (6.5, 8, 5), shorts, name="shorts")
    # its eyes, the right one lower and in front
    model.cube(body, (0, 11, -7.5), (5, 16, -4.5), eye((2, 2)), name="eye")
    model.cube(body, (-5, 12, -6.5), (0, 17, -4.5), eye((1, 2)), name="eye")

    # its arms: out of its sides, then down to its big hands; the bucket hangs from the right one
    hands = {}
    for bone_name, side in (("arm_right", 1), ("arm_left", -1)):
        bone = hands[side] = model.bone(bone_name, (side * 6, detailed.SHOULDER_Y, 0), body)
        x = side * HAND_X
        model.cube(bone, (side * 6, 15, -1), (side * 11, 17, 1), soft("arm", 7), name="arm")
        model.cube(bone, (x - 1, HAND_Y, -1), (x + 1, 16, 1), soft("arm", 7), name="forearm")
        model.cube(bone, (x - 1.5, HAND_Y - 1.5, -1.5), (x + 1.5, HAND_Y + 1.5, 1.5), soft("glove", 7), name="hand")
    pail = model.bone("bucket", (HAND_X, HAND_Y, 0), hands[1])
    model.cube(pail, (HAND_X - 3, 2, -3), (HAND_X + 3, 7, 3), bucket, name="bucket")
    model.cube(pail, (HAND_X - 3, 7, 0), (HAND_X + 3, 10, 0), handle, name="handle")

    # the spade, as long as the one of the detailed sponge: it hits the ground at the same place
    spade = model.bone("spade", (-HAND_X, HAND_Y, 0), hands[-1], rotation=(-35, 0, 0))
    model.cube(spade, (-HAND_X - 0.5, HAND_Y - 0.5, -9), (-HAND_X + 0.5, HAND_Y + 0.5, 4), soft("stick", 9), name="stick")
    model.cube(spade, (-HAND_X - 2.5, HAND_Y - 0.5, -14), (-HAND_X + 2.5, HAND_Y + 0.5, -9), blade, name="blade")
    return model


# --- animations ---------------------------------------------------------------------------------------------------

def animations(model):
    """The animations of the detailed sponge: it has all of its bones."""
    anims, poses = detailed.animations()
    # its feet are boxes: a leg swung forward or back is lifted a little, or its foot would dig into the ground; its
    # spade too, carried higher
    for name in ("walk", "run"):
        animation = anims[f"animation.model.{name}"]
        times = [animation["length"] * k / 4 for k in range(5)]
        for leg in ("leg_left", "leg_right"):
            animation["bones"][leg]["position"] = [(t, [0, 0 if k % 2 else 0.8, 0], S if k else None) for k, t in enumerate(times)]
        animation["bones"]["spade"] = {"rotation": [(0, [-10, 0, 0], None)]}
    # wrung out, its spade hangs to the ground, not into it
    wrung = [-12, 0, 0]
    for name, key in (("wring", -1), ("recover", 0)):
        frames = anims[f"animation.model.{name}"]["bones"]["spade"]["rotation"]
        frames[key] = (frames[key][0], wrung, frames[key][2])
    # its legs hop with it as it springs back up
    hop = detailed.REGENERATE_RELEASE
    for leg in ("leg_left", "leg_right"):
        anims["animation.model.heal"]["bones"][leg]["position"] = [(0, [0, 0, 0], None), (hop, [0, 0, 0], None),
                                                                  (hop + 0.1, [0, 2.5, 0], O), (hop + 0.3, [0, 0, 0], I)]
    return anims, poses


def report(model, anims):
    """Where its spade hits the ground and whether something goes under it."""
    data = kit.animation_json(anims)["animations"]
    matrix, offset = kit.bone_matrices(model, kit.pose_from_animation(data["animation.model.attack"],
                                                                     detailed.DEGREASE_RELEASE))["spade"]
    x, y, z = (matrix @ np.array((-HAND_X, HAND_Y, -14)) + offset) / 16
    print(f"  attack: the tip of its spade at x {x:+.2f}, y {y:+.2f}, {-z:+.2f} forward (blocks) at the release")
    for name, animation in data.items():
        low = min((lowest(model, kit.pose_from_animation(animation, t)) + (t,)
                   for t in np.arange(0, animation["animation_length"] + 0.001, 0.02)))
        print(f"  {name}: lowest point {low[0]:+.2f} units ({low[1]}) at {low[2]:.2f} s")


def lowest(model, pose):
    """The height of the lowest point of the model in a pose, and the bone it belongs to."""
    matrices = kit.bone_matrices(model, pose)
    return min((min((matrices[cube.bone.name][0] @ corner + matrices[cube.bone.name][1])[1]
                    for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3)), cube.bone.name)
               for cube in model.cubes())


def main():
    shots = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.0, "run"), ("animation.model.swim", 0.5, "swim")] \
            + [(name, t, f"{name.split('.')[-1]} {t:.2f}") for name, t in detailed.animations()[1]]
    sc.run("sponge_mob_simple", sponge_mob_simple, animations, "mob_l_eponge", 8, shots, texture_width=64, report=report)


if __name__ == "__main__":
    main()
