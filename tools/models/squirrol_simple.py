"""
A simple squirrol (Écurouille of Dofus 3), in the Minecraft style of the gobball and the piwi: few big boxes, a face
painted flat on the front of the head, box UV, one texel per unit. Same size, animations and releases as the detailed one
(squirrol.py), whose animations it plays with fewer bones.

What makes it a squirrol: a big square tail as tall as it on an upright stalk, a spiral painted on its sides; a big head
with sly eyes; two tall ears. Its acorn is a bone of its own, hidden (scaled to 0) but in its attack.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/squirrol_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/squirrol_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/squirrol_simple.animation.json: idle, walk, run, attack
  and gust (see squirrol.RELEASES for when their spells leave)
- <models folder>/squirrol_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/squirrol_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import numpy as np

import field_plants as fp
import model_kit as kit
import sacarid as sc
import squirrol as detailed
from gobball_family import cell, noise, rgb

RELEASES = detailed.RELEASES

SQUIRROL = {
    # its fur: the light top of its tail and of its head, its patches, below, and low down
    "light": rgb("#fb9a2f"), "light_patch": rgb("#f28f28"), "fur": rgb("#d2721f"), "fur_patch": rgb("#c86a1b"),
    "dark": rgb("#b45c1a"), "dark_patch": rgb("#a85417"),
    # the sides of its tail and the spiral on them
    "side": rgb("#c96b26"), "spiral": rgb("#843f12"),
    "body": rgb("#a75218"), "body_dark": rgb("#8a4010"), "foot": rgb("#7a390f"),
    "lid": rgb("#1a0e08"), "white": rgb("#ffffff"), "beige": rgb("#cdb07c"), "nose": rgb("#1c0f09"),
    "ear": rgb("#70300a"),
    "nut": rgb("#b87434"), "nut_dark": rgb("#8a5422"), "cup": rgb("#6b561f"), "cup_light": rgb("#7f6a2a"),
}

# its face, the front of its head, from above: L light fur, F fur, K its heavy lid and its pupils, B the shade of the
# lid, W white. Its lids go down towards its nose: sly
FACE = ("LLLLLLLLLL",
        "LLLLLLLLLL",
        "KKLLLLLLKK",
        "BKKLLLLKKB",
        "WWKKLLKKWW",
        "WWWKFFKWWW",
        "FWWFFFFWWF",
        "FFFFFFFFFF")
# the spiral on the sides of its tail, seen from its right (its front on the right)
SPIRAL = (".......",
          ".#####.",
          ".#...#.",
          ".#.#.#.",
          ".#.###.",
          ".#.....",
          ".......")


# --- materials ----------------------------------------------------------------------------------------------------

def fur(p, light_from, dark_below, points=False):
    """Its fur in soft patches: light down to `light_from` (ending in two big points in front and behind if `points`),
    darker below `dark_below`."""

    def paint(ctx):
        x, y, z = cell(ctx)
        # the texels of a top belong to the row below it
        y -= ctx.normal[1] > 0.5
        edge = light_from
        if points and abs(ctx.normal[2]) > 0.5:
            edge -= {1: 2, 2: 1}.get(round(abs(ctx.model[0])), 0)
        tone = "light" if y >= edge else "dark" if y < dark_below else "fur"
        return p[tone if noise(x // 2, y // 2, z // 2, 7) < 0.75 else f"{tone}_patch"]

    return paint


def face(p):
    """Its head: its face on the front, fur on the other sides."""
    hair = fur(p, 8, 5)
    colors = {"K": p["lid"], "B": p["beige"], "W": p["white"]}

    def paint(ctx):
        drawn = FACE[ctx.j][ctx.i] if ctx.face == "north" else "L"
        return colors[drawn] if drawn in colors else hair(ctx)

    return paint


def spiral(p, hair):
    """The plates on the sides of its tail: brown, the spiral on their outside."""

    def paint(ctx):
        if abs(ctx.normal[0]) < 0.5:
            return p["side"]
        # seen from its left, the front is on the left
        column = ctx.i if ctx.face == "east" else ctx.w - 1 - ctx.i
        return p["spiral" if SPIRAL[ctx.j][ctx.w - 1 - column] == "#" else "side"]

    return paint


def ear(p):
    """An ear: dark inside, its edges light."""

    def paint(ctx):
        inside = ctx.face == "north" and 0 < ctx.i < ctx.w - 1 and ctx.cube.name == "ear"
        return p["ear"] if inside else p["fur"] if ctx.face == "south" else p["light"]

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

def squirrol_simple():
    p = SQUIRROL
    model, root = fp.frame("squirrol_simple")
    whole = model.bone("whole", (0, 7, 0), root)
    stalk = fur(p, 99, 99)
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 2, 2, -3.5), whole)
        leg = lambda ctx: p["foot"] if cell(ctx)[1] < 1 else p["fur"]
        model.cube(bone, (side * 1, 0, -6), (side * 3, 2, -2), leg, name="leg")
    body = model.bone("body", (0, 2, -3), whole)
    chest = lambda ctx: p["body_dark"] if cell(ctx)[1] > 2 else p["body"]
    model.cube(body, (-2, 1, -6.5), (2, 5, -2.5), chest, name="body")

    # its head, a box; only its nose sticks out of its face
    head = model.bone("head", (0, 4.5, -3), body)
    model.cube(head, (-5, 4, -9.5), (5, 12, -2.5), face(p), name="head")
    model.cube(head, (-1, 4.5, -10.5), (1, 5.5, -9.5), detailed.solid(p["nose"]), name="nose")
    for bone_name, side in (("ear_left", -1), ("ear_right", 1)):
        bone = model.bone(bone_name, (side * 3, 12, -5), head, rotation=(10, 0, -side * 18))
        model.cube(bone, (side * 3 - 2, 11.5, -5.5), (side * 3 + 2, 16.5, -4.5), ear(p), name="ear")
        model.cube(bone, (side * 3 - 1, 16.5, -5.5), (side * 3 + 1, 18.5, -4.5), ear(p), name="ear_tip")

    # its tail: a square stalk coming out low behind it, then upright, and the big box on it, a layer one texel thick
    # on each of its faces like the wool of the gobball
    model.cube(body, (-1, 1, -3), (1, 3, 5), stalk, name="tail")
    stem = model.bone("stem", (0, 2, 4), body)
    model.cube(stem, (-1, 1, 3), (1, 7, 5), stalk, name="stem")
    curl = model.bone("curl", (0, 7, 4), stem)
    hair = fur(p, 12, 9, points=True)
    model.cube(curl, (-3.5, 7, 0.5), (3.5, 16, 8.5), hair, name="curl")
    model.cube(curl, (-2.5, 16, 1.5), (2.5, 17, 7.5), hair, name="curl_top")
    model.cube(curl, (-2.5, 6, 2), (2.5, 7, 7), hair, name="curl_bottom")
    for z in (-0.5, 8.5):
        model.cube(curl, (-2.5, 8, z), (2.5, 15, z + 1), hair, name="curl_front" if z < 0 else "curl_back")
    for side in (-1, 1):
        model.cube(curl, (side * 3.5, 8, 1), (side * 4.5, 15, 8), spiral(p, hair), name="spiral")

    # the acorn it tosses, under its chin
    acorn = model.bone("acorn", (0, 3.5, -8), root)
    model.cube(acorn, (-1, 2, -9), (1, 4, -7), fp.lit(p["nut"], p["nut"], p["nut_dark"]), name="nut")
    model.cube(acorn, (-1.5, 4, -9.5), (1.5, 5, -6.5), fp.lit(p["cup_light"], p["cup"], p["cup"]), name="cup")
    return model


# --- animations ---------------------------------------------------------------------------------------------------

def animations(model):
    """The animations of the detailed squirrol, those of the bones it has."""
    anims, poses = detailed.animations(model)
    # its face is further forward: it tosses the acorn from before its nose
    frames = anims["animation.model.attack"]["bones"]["acorn"]["position"]
    anims["animation.model.attack"]["bones"]["acorn"]["position"] = [
        (t, [x, y, z - 3.5 if t < 0.1 else z], easing) for t, (x, y, z), easing in frames]
    return anims, poses


def report(model, anims):
    """Where the acorn is when its tail hits it, where its tail is, and whether something goes under the ground."""
    data = kit.animation_json(anims)["animations"]
    pose = kit.pose_from_animation(data["animation.model.attack"], RELEASES["attack"][0])
    matrices = kit.bone_matrices(model, pose)
    for name, bone, point in (("the acorn", "acorn", (0, 3.5, -8)), ("the back of its tail", "curl", (0, 11.5, 9.5))):
        m, o = matrices[bone]
        x, y, z = (m @ np.array(point, dtype=float) + o) / 16
        print(f"  attack: {name} at the release at x {x:+.2f}, y {y:+.2f}, {-z:+.2f} forward (blocks)")
    for name, animation in data.items():
        low = min((detailed.lowest(model, kit.pose_from_animation(animation, t)), t)
                  for t in np.arange(0, animation["animation_length"] + 0.001, 0.02))
        print(f"  {name}: lowest point {low[0]:+.2f} units at {low[1]:.2f} s")


def main():
    attack, gust = RELEASES["attack"][0], RELEASES["gust"][0]
    shots = [("animation.model.walk", 0.22, "walk"), ("animation.model.run", 0.18, "run"),
             ("animation.model.attack", 0.2, "attack: toss"), ("animation.model.attack", attack, "attack: hit (release)"),
             ("animation.model.attack", attack + 0.25, "attack: hang"), ("animation.model.gust", 0.25, "gust: tall"),
             ("animation.model.gust", gust, "gust: whip (release)"), ("animation.model.gust", gust + 0.22, "gust: landing")]
    sc.run("squirrol_simple", squirrol_simple, animations, "ecurouille", 12, shots, texture_width=64, report=report)


if __name__ == "__main__":
    main()
