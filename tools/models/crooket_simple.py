"""
A simple crooket (Mirgrillon of Dofus 3), in the Minecraft style of the gobball and the piwi: few big boxes, a face
painted flat on the front of the head, box UV, one texel per unit. Same size, animations and releases as the detailed one
(crooket.py), whose animations it plays.

What makes it a crooket: a round button for a shield, a yellow cross of thread on it; a long pencil held upright like a
spear; a blue-green shell and helmet, a pale facet on their tops; a wide grin under angry eyes.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/crooket_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/crooket_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/crooket_simple.animation.json: idle, walk, run, attack and
  cast (see crooket.RELEASES for when their spells leave)
- <models folder>/crooket_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/crooket_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math

import crooket as detailed
import field_plants as fp
import roarcher as rc
import roarcher_simple as simple
import sacarid as sc
from gobball_family import CLEAR, rgb

PALETTE = dict(detailed.CROOKET, **{
    "chitin_light": rgb("#42382e"), "chitin": rgb("#2c261e"), "chitin_patch": rgb("#262019"), "chitin_dark": rgb("#1c1712"),
    "limb_light": rgb("#54483b"), "limb": rgb("#3a3128"), "limb_dark": rgb("#271f18"),
    "face": rgb("#1b1713"),
    "shell_light": rgb("#5f858c"), "shell_light_patch": rgb("#587c83"), "shell": rgb("#3d5a63"),
    "shell_patch": rgb("#38535c"), "shell_dark": rgb("#25383f"), "facet": rgb("#a5d0c0"), "facet_light": rgb("#c3e4d6"),
})

PENCIL = (-8.5, 10, -2.5)  # the bone of its pencil, at its middle
HANDS = (12, 7)  # how high its fists hold it
BUTTON = (8, 6.5, -4.5)  # the middle of its shield
# its eyes on the front of its head, from above: K black, E its eyes
FACE = ("KKKKKKKKKK",
        "KEEKKKKEEK",
        "KKEEKKEEKK",
        "KKKKKKKKKK")
# its grin, a plane of its own just before its face: T its teeth
GRIN = ("T........T",
        "TTTTTTTTTT",
        ".TT.TT.TT.")


# --- materials ----------------------------------------------------------------------------------------------------

def dome(p, middle):
    """The flat top of a shell, a pale facet in its middle (x, z)."""
    shell = simple.shell(p, "shell", 0)

    def paint(ctx):
        x, z = abs(ctx.model[0] - middle[0]), abs(ctx.model[2] - middle[1])
        if ctx.normal[1] > 0.5 and x < 3 and z < 2 and not (x > 2 and z > 1):
            return p["facet_light"] if ctx.model[0] < middle[0] else p["facet"]
        return shell(ctx)

    return paint


def plates(p):
    """The shell on its back: a dark line under each of its plates."""
    plate = simple.shell(p, "shell", 0)
    return lambda ctx: p["shell_dark"] if abs(ctx.normal[1]) < 0.5 and int(ctx.model[1]) in (4, 7) else plate(ctx)


def button(p, center):
    """The button: a light round rim, darker inside, and in its middle a cross of thread between its four holes."""

    def paint(ctx):
        x, y = abs(ctx.model[0] - center[0]), abs(ctx.model[1] - center[1])
        if abs(ctx.normal[2]) < 0.5:
            return p["button_rim"]
        if math.hypot(x, y) > 4:
            return p["button_light"] if ctx.face == "north" else p["button_rim"]
        if ctx.face == "north" and max(x, y) < 2:
            return p["thread_light"] if abs(x - y) < 0.5 else p["hole"]
        return p["button"]

    return paint


def pencil(p):
    """Its pencil: orange wood with two pale blue bands at each end, its top sharpened."""
    wood = detailed.pencil(p, (7, 9, 23, 25))
    return lambda ctx: p["wood_cut"] if ctx.model[1] > 28 else wood(ctx)


# --- the model ----------------------------------------------------------------------------------------------------

def crooket_simple():
    p = PALETTE
    model, root = fp.frame("crooket_simple")
    simple.legs(model, root, p, 2.5, 3, -2, 1)
    body = model.bone("body", (0, 3, 0), root)
    # (narrower than its head, not to come through its face as it turns)
    model.cube(body, (-4, 2, -4), (4, 9, 2), simple.chitin(p), name="belly")
    model.cube(body, (-6, 3, 0), (6, 15, 7), plates(p), inflate=-0.05, name="shell")
    model.cube(body, (-5, 15, 1), (5, 16, 6), dome(p, (0, 4)), name="shell_top")
    model.cube(body, (-5, 4, 7), (5, 14, 8), plates(p), name="shell_back")

    # its head: its face under its helmet, and its grin
    head = model.bone("head", (0, 9.5, -1.5), body)
    model.cube(head, (-5, 4, -6), (5, 12, 0), sc.pattern({"K": p["face"], "E": p["eye_light"]}, FACE, lambda ctx: p["face"]),
               name="face")
    grin = model.bone("mouth", (0, 7, -5.5), head)
    model.cube(grin, (-5, 5, -6.1), (5, 8, -6.1), sc.pattern({"T": p["tooth"]}, GRIN, lambda ctx: CLEAR), name="grin")
    model.cube(head, (-6, 11, -8), (6, 13, 2), simple.shell(p, "shell"), name="helmet")
    model.cube(head, (-5, 13, -7), (5, 14, 1), dome(p, (0, -3)), name="helmet_top")
    simple.antennae(model, head, p, 3, 14, -5)

    # on its left its pencil, its two fists around it, and the two arms holding them
    px, _, pz = PENCIL
    hold = model.bone("arm_left", (-4.5, 9, -1.5), body)
    for y in HANDS:
        model.cube(hold, (px - 1.5, y - 1, pz - 1.5), (px + 1.5, y + 1, pz + 1.5), simple.limb(p), name="fist")
    stick = model.bone("pencil", PENCIL, hold)
    model.cube(stick, (px - 1, 5, pz - 1), (px + 1, 30, pz + 1), pencil(p), name="pencil")
    model.cube(stick, (px - 0.5, 30, pz - 0.5), (px + 0.5, 33, pz + 0.5), rc.solid(p["wood_cut"]), name="pencil_point")
    model.cube(stick, (px - 0.5, 2, pz - 0.5), (px + 0.5, 5, pz + 0.5), rc.solid(p["wood"]), name="pencil_end")
    model.arms = {}
    for name, y in (("arm_left_upper", HANDS[0]), ("arm_left_lower", HANDS[1])):
        model.arms[name] = simple.arm(model, body, name, [(-3.5, y, pz), (px, y, pz)], p, None)

    # on its right its button, turned a little outward, the arm holding it, and another one raised
    x, y, z = BUTTON
    hold = model.bone("arm_right", (4.5, 7, -1.5), body)
    shield = model.bone("shield", BUTTON, hold, rotation=(0, -35, 0))
    # (three boxes for a disc)
    for w, h in ((5, 2), (4, 4), (2, 5)):
        model.cube(shield, (x - w, y - h, z - 1), (x + w, y + h, z + 1), button(p, (x, y)), name="button")
    model.arms["arm_right_lower"] = simple.arm(model, body, "arm_right_lower", [(3, y, z + 1.5), (x, y, z + 1.5)], p, None)
    simple.arm(model, body, "arm_right_upper", [(4, 10.5, 1.5), (7.5, 10.5, 1.5), (7.5, 16, 1.5)], p)
    return model


def animations(model):
    """The animations of the detailed crooket, its arms aiming at its pencil and at its button."""
    anims, shots = detailed.animations(model)
    px, _, pz = PENCIL
    x, y, z = BUTTON
    for anim in anims.values():
        for bone, holder, point in (("arm_left_upper", "arm_left", (px, HANDS[0], pz)),
                                    ("arm_left_lower", "arm_left", (px, HANDS[1], pz)),
                                    ("arm_right_lower", "shield", (x, y, z + 1.5))):
            frames = {}
            for part in {holder, "arm_right" if holder == "shield" else holder}:
                for channel in anim["bones"].get(part, {}).values():
                    frames.update({t: easing for t, _, easing in channel})
            if frames:
                simple.aim(anim, bone, model.arms[bone], [(t, rc.at(holder, point), frames[t]) for t in sorted(frames)],
                           model, anim)
    return anims, [(name, time) for name, time, _ in shots]


def main():
    stab, bash = detailed.RELEASES["crooket"]["attack"][0], detailed.RELEASES["crooket"]["cast"][0]
    shots = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.0, "run"),
             ("animation.model.attack", stab - 0.2, "attack: draws back"),
             ("animation.model.attack", stab, "attack: thrust (release)"),
             ("animation.model.cast", bash - 0.22, "cast: winds up"), ("animation.model.cast", bash, "cast: bash (release)")]
    sc.run("crooket_simple", crooket_simple, animations, "mirgrillon", 12, shots, texture_width=64,
           report=detailed.report_pencil)


if __name__ == "__main__":
    main()
