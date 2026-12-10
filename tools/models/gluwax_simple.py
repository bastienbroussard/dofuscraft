"""
A simple gluwax (Céglumen of Dofus 3), in the Minecraft style of the gobball and the piwi: few big boxes, a face painted
flat on the front of its head, box UV, one texel per unit. Same size, animations and releases as the detailed one
(gluwax.py), whose animations it plays with fewer bones.

What makes it a gluwax: the giant cotton swab it holds upright, its top covered with yellow wax; a big dark belly under a
brown shell, a small pink ring for a mouth under its helmet, grumpy half-closed eyes.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/gluwax_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/gluwax_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/gluwax_simple.animation.json: idle, walk, run, attack, cast
  and strike (see gluwax.RELEASES for when their spells leave)
- <models folder>/gluwax_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/gluwax_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import numpy as np

import crooket as ck
import field_plants as fp
import gluwax as detailed
import model_kit as kit
import sacarid as vil
from gobball_family import cell, noise, rgb

RELEASES = detailed.RELEASES["gluwax"]

GLUWAX = {
    # its shell, from its top down, in two close tones, the pale patch on its top, the lines between its plates
    "top": rgb("#a4936a"), "top_patch": rgb("#988760"), "pale": rgb("#d3c68d"),
    "shell": rgb("#7d6c4e"), "shell_patch": rgb("#736347"), "low": rgb("#60533c"), "low_patch": rgb("#584c37"),
    "line": rgb("#352d21"),
    # its belly, its face, its limbs
    "belly": rgb("#43372d"), "belly_patch": rgb("#3c3128"), "belly_light": rgb("#54453a"), "under": rgb("#1c1712"),
    "face": rgb("#463a30"), "lid": rgb("#17120f"), "eye": rgb("#ffffff"),
    "pink": rgb("#f1a8cd"), "pink_light": rgb("#f8c6de"), "pink_dark": rgb("#cc8aab"), "slit": rgb("#4a1c30"),
    "limb_light": rgb("#6a5846"), "limb": rgb("#4b3e33"), "limb_dark": rgb("#352c24"),
    # its swab
    "stick_light": rgb("#f6f0d6"), "stick": rgb("#eadfb6"), "stick_dark": rgb("#c9b77c"),
    "cotton": rgb("#f3f6f7"), "cotton_patch": rgb("#e6ebee"), "cotton_low": rgb("#cfd1e0"),
    "wax": rgb("#f0b414"), "wax_patch": rgb("#d58f0a"), "wax_dark": rgb("#c07608"),
}

# its face, the front of its head, from above: . its skin, L the lid of its eyes, E the white left under it
FACE = ("............",
        "LLLL....LLLL",
        "LLLLL..LLLLL",
        ".EEEL..LEEE.",
        "............",
        "............",
        "............")


# --- materials ----------------------------------------------------------------------------------------------------

def shell(p, top=99, low=-99, plates=None):
    """The brown shell in soft patches: pale from the height `top` up, darker below `low`, with a dark line every four
    texels below the height `plates`, between its plates."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] < -0.5:
            return p["line"]
        if ctx.normal[1] < 0.5 and plates is not None and y < plates and (plates - y) % 4 == 1:
            return p["line"]
        tone = "top" if ctx.normal[1] > 0.5 or y >= top else "low" if y < low else "shell"
        # the pale patch in the middle of its tops
        if ctx.normal[1] > 0.5 and abs(ctx.i - (ctx.w - 1) / 2) < 2.5 and abs(ctx.j - (ctx.h - 1) / 2) < 1.6 \
                and ctx.cube.name.endswith("_top"):
            return p["pale"]
        return p[tone if noise(x // 3, y // 3, z // 3, 3) > 0.4 else f"{tone}_patch"]

    return paint


def belly(p):
    """Its big dark belly, a paler patch on its front."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] < -0.5:
            return p["under"]
        if ctx.face == "north" and 0 < ctx.i < ctx.w - 1 and 0 < ctx.j < ctx.h - 2 and ctx.w == 10:
            return p["belly_light"]
        return p["belly" if noise(x // 3, y // 3, z // 3, 5) > 0.4 else "belly_patch"]

    return paint


def face(p):
    """Its head: its grumpy eyes on the front."""
    colors = {"L": p["lid"], "E": p["eye"]}

    def paint(ctx):
        key = FACE[ctx.j][ctx.i] if ctx.face == "north" else "."
        return colors[key] if key != "." else p["face" if ctx.normal[1] > -0.5 else "under"]

    return paint


def cotton(p, wax=None):
    """A bud of cotton, shaded at its bottom; `wax`, how many of its rows from the top are covered, its drips lower."""
    drips = (1, 3, 2, 1, 2, 0)

    def paint(ctx):
        x, y, z = cell(ctx)
        patch = noise(x // 2, y // 2, z // 2, 9) < 0.35
        if wax and ctx.normal[1] > -0.5 and (ctx.normal[1] > 0.5 or ctx.j < wax + drips[(ctx.i + 2 * (x + z < 0)) % 6]):
            return p["wax_patch" if patch else "wax"]
        if ctx.normal[1] < -0.5 or ctx.normal[1] < 0.5 and ctx.j >= ctx.h - 2:
            return p["cotton_low"]
        return p["cotton_patch" if patch else "cotton"]

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

def gluwax_simple():
    p = GLUWAX
    model, root = fp.frame("gluwax_simple")
    limb = fp.lit(p["limb_light"], p["limb"], p["limb_dark"])
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 4, 3, -0.5), root)
        model.cube(bone, (side * 4 - 2, 0, -4), (side * 4 + 2, 3, 1), limb, name="leg")

    body = model.bone("body", (0, 3, 0), root)
    dark = belly(p)
    # its belly sticks out under its chin
    model.cube(body, (-7, 2, -8), (7, 11, 1), dark, name="belly")
    model.cube(body, (-5, 4, -10), (5, 10, -8), dark, name="belly_front")
    # its shell down its back, a layer one texel thick on its top and its back
    back = shell(p, top=18, low=9, plates=15)
    model.cube(body, (-8, 3, 0), (8, 20, 8), back, name="shell")
    model.cube(body, (-6, 20, 1), (6, 21, 7), back, name="shell_top")
    model.cube(body, (-6, 5, 8), (6, 18, 9), back, name="shell_back")

    head = model.bone("head", (0, 14, -3), body)
    model.cube(head, (-6, 10, -8), (6, 17, 0), face(p), name="head")
    helmet = shell(p, top=19)
    model.cube(head, (-7, 16, -9), (7, 20, 1), helmet, name="helmet")
    model.cube(head, (-5, 20, -7), (5, 21, -2), helmet, name="helmet_top")
    mouth = model.bone("mouth", (0, 12, -9), head)
    model.cube(mouth, (-1.5, 11, -10), (1.5, 15, -8), vil.pattern(
        {"P": p["pink"], "L": p["pink_light"], "S": p["slit"]}, ["PLP", "PSP", "PSP", "PPP"],
        fp.lit(p["pink_light"], p["pink"], p["pink_dark"])), name="mouth")
    for bone_name, side in (("antenna_left", -1), ("antenna_right", 1)):
        bone = model.bone(bone_name, (side * 1.5, 21, -5.5), head)
        model.cube(bone, (side * 2 - 0.5, 20, -6), (side * 2 + 0.5, 29, -5), limb, rotation=(5, 0, -side * 8),
                   origin=(side * 2, 21, -5.5), name="antenna")

    # on its left, two arms holding the swab
    arm = model.bone("arm_left", (-6.5, 14, -3.5), body)
    for y in (11, 17):
        model.cube(arm, (-14, y, -5.5), (-6, y + 2, -3.5), limb, name="arm")
    # the swab, its own bone so that it can twirl free of the arms
    swab = model.bone("swab", (-12, 20, -4.5), body)
    model.cube(swab, (-12.5, 8, -5), (-11.5, 32, -4), fp.lit(p["stick_light"], p["stick"], p["stick_dark"]), name="stick")
    model.cube(swab, (-15, 1, -7.5), (-9, 8, -1.5), cotton(p), name="cotton")
    model.cube(swab, (-15, 31, -7.5), (-9, 38, -1.5), cotton(p, wax=2), name="cotton_wax")
    model.cube(swab, (-14, 38, -6.5), (-10, 40, -2.5), fp.lit(p["wax"], p["wax_patch"], p["wax_dark"]), name="wax")

    # on its right, an arm resting on its belly and one raised
    arm = model.bone("arm_right", (6.5, 12, -3.5), body)
    model.cube(arm, (7, 8, -9), (9, 10, -2), limb, name="arm")
    arm = model.bone("arm_right_upper", (6.5, 15.5, -1), body)
    model.cube(arm, (7, 14, -2), (9, 23, 0), limb, rotation=(0, 0, -20), origin=(8, 15, -1), name="arm")
    return model


# --- animations ---------------------------------------------------------------------------------------------------

def lowest(model, animation, time):
    """The height of its lowest point at this time of an animation."""
    data = kit.animation_json({"animation": animation})["animations"]["animation"]
    return ck.world_points(model, kit.pose_from_animation(data, time))[:, 1].min()


def animations(model):
    """The animations of the detailed gluwax, those of the bones it has. Its feet and its swab end in boxes: lifted or held
    a little higher where a corner would sink into the ground."""
    anims, shots = detailed.animations(model)
    for name in ("walk", "run"):
        animation = anims[f"animation.model.{name}"]
        data = kit.animation_json(anims)["animations"][f"animation.model.{name}"]
        for leg in ("leg_left", "leg_right"):
            cubes = next(bone.cubes for bone in model.bones if bone.name == leg)
            times = [animation["length"] * k / 8 for k in range(9)]
            lows = [ck.world_points(model, kit.pose_from_animation(data, t), cubes)[:, 1].min() for t in times]
            animation["bones"][leg]["position"] = [(t, [0, max(0, -low), 0], None) for t, low in zip(times, lows)]
    length = anims["animation.model.run"]["length"]
    anims["animation.model.run"]["bones"]["swab"] = {"position": [(0, [0, 1.5, 0], None), (length, [0, 1.5, 0], None)]}
    swab = anims["animation.model.cast"]["bones"]["swab"]
    swab["position"] = [(t, [x, y + 1.2 if y < -1 else y, z], easing) for t, (x, y, z), easing in swab["position"]]
    return anims, shots


def report(model, anims):
    """Where the waxy end of its swab is when its spells leave, and whether something of it goes under the ground."""
    for key, (release, _) in RELEASES.items():
        pose = kit.pose_from_animation(kit.animation_json(anims)["animations"][f"animation.model.{key}"], release)
        m, o = kit.bone_matrices(model, pose)["swab"]
        x, y, z = (m @ np.array((-12, 39, -4.5)) + o) / 16
        print(f"  {key}: the end of its swab at the release at x {x:+.2f}, y {y:+.2f}, {-z:+.2f} forward (blocks)")
    for name, animation in anims.items():
        low = min((lowest(model, animation, t), t) for t in np.arange(0, animation["length"] + 0.001, 0.02))
        print(f"  {name}: lowest point {low[0]:+.2f} units at {low[1]:.2f} s")


def main():
    ck.run("gluwax_simple", gluwax_simple, animations, "ceglumen", 9, texture_width=64, report=report)


if __name__ == "__main__":
    main()
