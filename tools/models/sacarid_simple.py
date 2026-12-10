"""
A simple sacarid (Sakarien of Dofus 3), in the Minecraft style of the gobball and the piwi: few big boxes, a face painted
flat on the front of its head, box UV, one texel per unit. Same size, animations and releases as the detailed one
(sacarid.py), whose animations it plays with fewer bones.

What makes it a sacarid: four arms with huge brown fists, two resting on the ground and two raised with their claws out, a
mossy green shell like a hood over its head, a toothy grin under its helmet; the rest of its body is small.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/sacarid_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/sacarid_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/sacarid_simple.animation.json: idle, walk, run, attack and
  summon (see sacarid.RELEASES for when their spells leave)
- <models folder>/sacarid_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/sacarid_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import numpy as np

import crooket as ck
import field_plants as fp
import model_kit as kit
import sacarid as detailed
from gobball_family import cell, noise, rgb

RELEASES = detailed.RELEASES

SACARID = {
    # its shell, from its top down, in two close tones, and the dark hollow of its hood
    "top": rgb("#7d9a1a"), "top_patch": rgb("#708c14"), "shell": rgb("#5a720e"), "shell_patch": rgb("#50670c"),
    "low": rgb("#42550a"), "low_patch": rgb("#394a08"), "hollow": rgb("#232d05"),
    # its arms, its body, its face
    "fist_top": rgb("#6f5a4b"), "fist": rgb("#574639"), "fist_patch": rgb("#4e3f34"), "fist_low": rgb("#3c3028"),
    "body": rgb("#5d4c3e"), "body_dark": rgb("#42362c"), "stick": rgb("#463a30"), "stick_dark": rgb("#372d25"),
    "face": rgb("#352b24"), "face_dark": rgb("#241d18"), "claw": rgb("#857060"), "claw_dark": rgb("#5f4f42"),
    "eye": rgb("#fff4d6"), "tooth": rgb("#fff4d6"), "mouth": rgb("#0f0a07"),
}

# its face, the front of its head, from above: . its skin, B its frown, E its eyes, T its teeth, M its mouth
FACE = ("BB....BB",
        "EEB..BEE",
        ".EE..EE.",
        "........",
        "TMTMMTMT",
        "TTTTTTTT")


# --- materials ----------------------------------------------------------------------------------------------------

def shell(p, top=99, low=-99, hollow=-99):
    """The green shell in soft patches: pale from the height `top` up, dark below `low`; its front, below `hollow`, is
    the dark hollow under its hood."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] < -0.5 or ctx.face == "north" and y < hollow:
            return p["hollow"]
        tone = "top" if ctx.normal[1] > 0.5 or y >= top else "low" if y < low else "shell"
        return p[tone if noise(x // 3, y // 3, z // 3, 3) > 0.4 else f"{tone}_patch"]

    return paint


def plates(p):
    """The green plates down its back, three texels high each."""

    def paint(ctx):
        if abs(ctx.normal[1]) > 0.5:
            return p["low"]
        return p[("low_patch", "shell", "top_patch")[cell(ctx)[1] % 3]]

    return paint


def fist(p, knuckles=False):
    """A big fist in soft patches, darker low down, with `knuckles` four fingers at the bottom of its front."""

    def paint(ctx):
        x, y, z = cell(ctx)
        row = ctx.cube.to[1] - ctx.local[1]
        height = ctx.cube.to[1] - ctx.cube.frm[1]
        if ctx.normal[1] > 0.5:
            return p["fist_top"]
        if ctx.normal[1] < -0.5:
            return p["fist_low"]
        if knuckles and ctx.face == "north" and row > height - 3:
            return p["fist_low" if ctx.i % 2 else "fist_top"]
        if row > height - 2:
            return p["fist_low"]
        return p["fist" if noise(x // 3, y // 3, z // 3, 11) > 0.4 else "fist_patch"]

    return paint


def face(p):
    """Its head: its eyes and its grin on the front."""
    colors = {"B": p["mouth"], "E": p["eye"], "T": p["tooth"], "M": p["mouth"]}

    def paint(ctx):
        key = FACE[ctx.j][ctx.i] if ctx.face == "north" else "."
        return colors[key] if key != "." else p["face" if ctx.normal[1] > -0.5 else "face_dark"]

    return paint


def claw(p):
    """A claw, pale at its end."""
    return lambda ctx: p["claw" if ctx.normal[1] > 0.5 or ctx.face not in ("up", "down") and ctx.j == 0 else "claw_dark"]


# --- the model ----------------------------------------------------------------------------------------------------

def sacarid_simple():
    p = SACARID
    model, root = fp.frame("sacarid_simple")
    brown = fp.lit(p["body"], p["stick"], p["stick_dark"])
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 3, 7, 3.5), root)
        model.cube(bone, (side * 3 - 1.5, 0, 2), (side * 3 + 1.5, 7, 5), brown, name="leg")
        model.cube(bone, (side * 3 - 2, 0, 0), (side * 3 + 2, 2, 5), fp.lit(p["claw_dark"], p["body_dark"], p["stick"]),
                   name="foot")

    body = model.bone("body", (0, 7, 3), root)
    bands = lambda ctx: p["body" if cell(ctx)[1] % 3 else "body_dark"]
    model.cube(body, (-4, 5, -1), (4, 11, 7), bands, name="belly")
    # its shell: a box with a layer one texel thick on its faces, like the wool of the gobball, flared at its rim
    green = shell(p, top=21, low=14, hollow=19)
    model.cube(body, (-6, 12, -4), (6, 22, 9), green, name="shell")
    model.cube(body, (-5, 22, -2), (5, 23, 7), green, name="shell_top")
    model.cube(body, (-5, 14, 9), (5, 21, 10), green, name="shell_back")
    model.cube(body, (-7, 10, -3), (7, 12, 11), green, name="rim")
    model.cube(body, (-5, 4, 7), (5, 10, 10), plates(p), name="plates")

    head = model.bone("head", (0, 12, -3), body)
    model.cube(head, (-4, 9, -11), (4, 15, -3), face(p), name="head")
    helmet = shell(p, top=17)
    model.cube(head, (-5, 15, -12), (5, 18, -3), helmet, name="helmet")
    model.cube(head, (-4, 18, -10), (4, 19, -3), helmet, name="helmet_top")
    for bone_name, side in (("antenna_left", -1), ("antenna_right", 1)):
        bone = model.bone(bone_name, (side * 2.5, 19, -7), head)
        model.cube(bone, (side * 2.5 - 0.5, 18, -7.5), (side * 2.5 + 0.5, 24, -6.5), brown, rotation=(15, 0, -side * 15),
                   origin=(side * 2.5, 19, -7), name="antenna")

    # its lower arms, their huge fists resting on their knuckles
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        bone = model.bone(bone_name, (side * 5, 12, -1), body)
        model.cube(bone, (side * 5, 8, -5), (side * 8, 13, -2), brown, name="arm")
        model.cube(bone, (side * 5, 0, -8), (side * 11, 9, -1), fist(p, knuckles=True), name="fist")
    # its upper arms, raised, three claws on each hand
    for bone_name, side in (("claw_left", -1), ("claw_right", 1)):
        shoulder = (side * 5.5, 18, 4)
        bone = model.bone(bone_name, shoulder, body)
        model.cube(bone, (side * 5.5 - 1, 17, 3), (side * 5.5 + 1, 24, 5), brown, rotation=(0, 0, -side * 40),
                   origin=shoulder, name="arm")
        hand = model.bone(bone_name.replace("claw", "hand"), (side * 9, 21, 3.5), bone, rotation=(0, 0, -side * 20))
        model.cube(hand, (side * 9 - 3, 21, 0.5), (side * 9 + 3, 28, 6.5), fist(p), name="hand")
        for x, z in ((-2, 2), (2, 2), (-side * 2, 5)):
            model.cube(hand, (side * 9 + x - 1, 28, z - 1), (side * 9 + x + 1, 31, z + 1), claw(p), name="claw")
    return model


# --- animations ---------------------------------------------------------------------------------------------------

def lowest(model, animation, time):
    """The height of its lowest point at this time of an animation."""
    data = kit.animation_json({"animation": animation})["animations"]["animation"]
    return ck.world_points(model, kit.pose_from_animation(data, time))[:, 1].min()


def animations(model):
    """The animations of the detailed sacarid, those of the bones it has. Its fists are boxes: held a little higher when
    they land, so that their corners do not sink into the ground."""
    anims, poses = detailed.animations(model)
    release, length = RELEASES["attack"]
    strike, summon = (anims[f"animation.model.{name}"]["bones"] for name in ("attack", "summon"))
    for arm in ("arm_left", "arm_right"):
        strike[arm]["position"] += fp.keys((0, [0, 0, 0]), (release, [0, 1, 0]), (release + 0.25, [0, 0.8, 0]),
                                           (length, [0, 0, 0]))[1:]
    release, length = RELEASES["summon"]
    summon["arm_right"]["position"] += fp.keys((0, [0, 0, 0]), (release, [0, 1.6, 0]), (release + 0.25, [0, 1.4, 0]),
                                               (length, [0, 0, 0]))[1:]
    return anims, poses


def report(model, anims):
    """Where its fists land, and whether something of it goes under the ground."""
    detailed.report_fists(model, anims)
    for name, animation in anims.items():
        low = min((lowest(model, animation, t), t) for t in np.arange(0, animation["length"] + 0.001, 0.02))
        print(f"  {name}: lowest point {low[0]:+.2f} units at {low[1]:.2f} s")


def main():
    attack, summon = RELEASES["attack"][0], RELEASES["summon"][0]
    shots = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.25, "run"),
             ("animation.model.attack", attack - 0.35, "attack: crouch"),
             ("animation.model.attack", attack - 0.17, "attack: jump"),
             ("animation.model.attack", attack, "attack: slam (release)"),
             ("animation.model.summon", 0.4, "summon: charging"),
             ("animation.model.summon", summon - 0.12, "summon: fist up"),
             ("animation.model.summon", summon, "summon: thrust (release)")]
    detailed.run("sacarid_simple", sacarid_simple, animations, "sakarien", 8, shots, texture_width=128,
                 report=report)


if __name__ == "__main__":
    main()
