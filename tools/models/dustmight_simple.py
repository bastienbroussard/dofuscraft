"""
A simple dustmight (Poupoussière of Dofus 3), in the Minecraft style of the gobball and the piwi: few big boxes, a face
painted flat on its front, box UV, one texel per unit. Same size, animations and releases as the detailed one
(dustmight.py), whose animations it plays with fewer bones.

What makes it a dustmight: a box of grey dust with a layer one texel thick on its faces, like the wool of the gobball, two
huge eyes ringed with yellow in a dark mask, its mouth wide open on its red tongue, a few stray hairs. Its green twin, one
box, hides inside it until its attack.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/dustmight_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/dustmight_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/dustmight_simple.animation.json: idle, walk, run, attack
  and spawn (see dustmight.RELEASES for when its cloud bursts)
- <models folder>/dustmight_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/dustmight_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import numpy as np

import crooket as ck
import dustmight as detailed
import field_plants as fp
import model_kit as kit
import sacarid as vil
from gobball_family import CLEAR, cell, noise, rgb

RELEASES = detailed.RELEASES

DUST = {
    # its dust in two close tones, from its top down, and the dark band around its middle
    "top": rgb("#d3d4d9"), "top_patch": rgb("#c7c8ce"), "shine": rgb("#e6e7ea"),
    "high": rgb("#abacb5"), "high_patch": rgb("#a1a2ab"), "dust": rgb("#92939c"), "dust_patch": rgb("#888a93"),
    "low": rgb("#7c7e87"), "low_patch": rgb("#73757e"), "band": rgb("#666871"), "mask": rgb("#5c5e66"), "under": rgb("#5a5c62"),
    "eye": rgb("#ffe680"), "pupil": rgb("#0e0e10"), "white": rgb("#ffffff"),
    "mouth": rgb("#121214"), "tongue": rgb("#b0282a"), "hair": rgb("#c9cad0"),
    "green_top": rgb("#a9d95a"), "green": rgb("#6cb035"), "green_patch": rgb("#62a430"), "green_low": rgb("#4a8a2b"),
    "squint": rgb("#18360e"),
}

# its face, the front of its box, from above: . its dust, M the dark mask around its eyes, Y the yellow ring, K the pupil,
# W its shine, N its snout, O its mouth, R its tongue
FACE = ("............",
        "MYYYYMMYYYYM",
        "MYWKYMMYWKYM",
        "MYWKYMMYWKYM",
        "MYKKYNNYKKYM",
        ".YYYYNNYYYY.",
        "..OOONNOOO..",
        "..OOOOOOOO..",
        "..OORRRROO..")
# the face of its green twin: angry, its eyes half shut
TWIN = (".........",
        "KK.....KK",
        ".KKK.KKK.",
        ".YYK.KYY.",
        "..KKKKK..",
        "..KOOOK..")
# the hairs on its top, seen from the front and from its side
HAIRS = ("..#........",
         "..#.....##.",
         "#.#....#..#",
         "#..#...#.#.",
         ".#.#....#..")
SIDE_HAIRS = (".....#.",
              "....#..",
              "....#..")


# --- materials ----------------------------------------------------------------------------------------------------

def dust(p):
    """Grey dust in soft patches: pale on top, a dark band around its middle, darker low down."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] < -0.5:
            return p["under"]
        patch = noise(x // 2, y // 2, z // 2, 5)
        if ctx.normal[1] > 0.5:
            if abs(ctx.model[0] - 0.5) < 2 and abs(ctx.model[2] + 1) < 2 and y > 9:
                return p["shine"]
            tone = "top" if y > 8 else "high"
        else:
            tone = "high" if y >= 8 else "dust" if y >= 6 else "low"
            # large dark patches around its middle
            if ctx.cube.name.startswith("dust") and 3 <= y < 6 and noise(x // 4, 0, z // 4, 3) > 0.45:
                return p["band"]
        return p[f"{tone}_patch" if patch < 0.35 else tone]

    return paint


def drawn(rows, colors, around):
    """The front drawn by `rows` from the top (. for what is `around` it), `around` on the other faces."""

    def paint(ctx):
        key = rows[ctx.j][ctx.w - 1 - ctx.i] if ctx.face == "north" else "."
        return around(ctx) if key == "." else colors[key]

    return paint


def green(p):
    """The dust of its twin: green, lit above, darker low down."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] > 0.5:
            return p["green_top"]
        if ctx.normal[1] < -0.5 or y < 3:
            return p["green_low"]
        return p["green" if noise(x // 2, y // 2, z // 2, 7) > 0.4 else "green_patch"]

    return paint


def hairs(p, rows):
    """Stray hairs cut out of a plane."""
    return lambda ctx: p["hair"] if rows[ctx.j][ctx.i] == "#" else CLEAR


# --- the model ----------------------------------------------------------------------------------------------------

def dustmight_simple():
    p = DUST
    model, root = fp.frame("dustmight_simple")
    body = model.bone("body", (0, 0, 0), root)
    fluff = model.bone("fluff", (0, 1, 0), body)
    grey = dust(p)
    face = drawn(FACE, {"M": p["mask"], "Y": p["eye"], "K": p["pupil"], "W": p["white"], "N": p["high"],
                        "O": p["mouth"], "R": p["tongue"]}, grey)
    model.cube(fluff, (-6, 1, -6), (6, 10, 5), face, name="dust")
    model.cube(fluff, (-5, 10, -5), (5, 11, 4), grey, name="dust_top")
    model.cube(fluff, (-5, 2, 5), (5, 9, 6), grey, name="dust_back")
    for side in (-1, 1):
        model.cube(fluff, (side * 6, 3, -4), (side * 7, 9, 4), grey, name="dust_side")
        # a lump of dust low on each side of it
        model.cube(fluff, (side * 6, 1, -3), (side * 9, 5, 1), grey, name="lump")

    for bone_name, x, z in (("paw_front_left", -5, -5), ("paw_front_right", 5, -5), ("paw_back_left", -4, 4),
                            ("paw_back_right", 4, 4)):
        bone = model.bone(bone_name, (x, 2, z), fluff)
        model.cube(bone, (x - 2, 0, z - 2), (x + 2, 2, z + 2), grey, name="paw")

    hair = model.bone("hair", (0, 11, 0), fluff)
    model.cube(hair, (-5.5, 11, 0), (5.5, 16, 0), hairs(p, HAIRS), name="hair")
    model.cube(hair, (0, 11, -3.5), (0, 14, 3.5), hairs(p, SIDE_HAIRS), name="hair")

    # its green twin, hidden inside it until it swells out (see dustmight.dust_cloud)
    swell = model.bone("swell", (0, 2.5, 0), body)
    angry = drawn(TWIN, {"K": p["squint"], "Y": p["eye"], "O": p["mouth"]}, green(p))
    model.cube(swell, (-4.5, 2.5, -4.5), (4.5, 8.5, 4.5), angry, name="green")
    return model


# --- animations ---------------------------------------------------------------------------------------------------

def lowest(model, animation, time):
    """The height of its lowest point at this time of an animation."""
    data = kit.animation_json({"animation": animation})["animations"]["animation"]
    return ck.world_points(model, kit.pose_from_animation(data, time))[:, 1].min()


def animations(model):
    """The animations of the detailed dustmight, those of the bones it has. Its box is wider than the ball of dust of the
    detailed one: held a little higher where its hops lean it, so that it stays above the ground."""
    anims, poses = detailed.animations(model)
    for name in ("walk", "run"):
        animation = anims[f"animation.model.{name}"]
        animation["bones"]["body"]["position"] = [(t, [x, y + max(0, -lowest(model, animation, t)), z], easing)
                                                  for t, (x, y, z), easing in animation["bones"]["body"]["position"]]
    return anims, poses


def report(model, anims):
    """Whether something of it goes under the ground (at the start of its spawn, it comes out of it)."""
    for name, animation in anims.items():
        low = min((lowest(model, animation, t), t) for t in np.arange(0, animation["length"] + 0.001, 0.02))
        print(f"  {name}: lowest point {low[0]:+.2f} units at {low[1]:.2f} s")


def main():
    release = RELEASES["attack"][0]
    shots = [("animation.model.walk", 0.0, "walk: landing"), ("animation.model.walk", 0.25, "walk: hop"),
             ("animation.model.attack", 0.12, "attack"), ("animation.model.attack", 0.3, "attack: green"),
             ("animation.model.attack", release, "attack: burst (release)"),
             ("animation.model.attack", release + 0.45, "attack: grey again"),
             ("animation.model.spawn", 0.12, "spawn"), ("animation.model.spawn", 0.37, "spawn: landing")]
    vil.run("dustmight_simple", dustmight_simple, animations, "poupoussiere", 16, shots, texture_width=64,
            report=report)


if __name__ == "__main__":
    main()
