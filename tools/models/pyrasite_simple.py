"""
A simple pyrasite (Pyrasite of Dofus 3), in the Minecraft style of the gobball and the piwi: few big boxes, box UV, one
texel per unit. Same size, animations and releases as the detailed one (pyrasite.py), whose animations it plays with fewer
bones.

What makes it a pyrasite: a huge match carried over it, its red head on its left; a grey-beige shell; no eyes, only a wide
pink mouth full of teeth under its helmet, its jaw a box of its own. The flame of the match is the bone "flame", glowing,
hidden (scaled to 0) but in its attack, as in the detailed one.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/pyrasite_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/pyrasite_simple.png, and pyrasite_simple_glowmask.png (the
  flame)
- src/client/resources/assets/dofuscraft/geckolib/animations/pyrasite_simple.animation.json: idle, walk, run, attack and
  cast (see pyrasite.RELEASES for when their spells leave)
- <models folder>/pyrasite_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/pyrasite_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import field_plants as fp
import pyrasite as detailed
import roarcher as rc
import roarcher_simple as simple
import sacarid as sc
from boar_simple import soft
from gobball_family import CLEAR, rgb

PALETTE = dict(detailed.PILL, **{
    "chitin_light": rgb("#453b2f"), "chitin": rgb("#332b22"), "chitin_patch": rgb("#2c251d"), "chitin_dark": rgb("#211b15"),
    "limb_light": rgb("#4a4034"), "limb": rgb("#352d24"), "limb_dark": rgb("#241e18"),
    "shell_light": rgb("#c3bba8"), "shell_light_patch": rgb("#cfc9ba"), "shell": rgb("#a2967f"),
    "shell_patch": rgb("#978b75"), "shell_dark": rgb("#736853"),
    "match_light": rgb("#a8140e"), "match_light_patch": rgb("#9c110b"), "match_patch": rgb("#8c0a08"),
})

GRIP = (-7.5, 17.5, 0.5)  # its upper left fist on the match
# its mouth from above, its upper half and its jaw: P its pink lips, T its teeth, D the dark between them
UPPER = ("PPPPPPPPPP",
         "PTTTTTTTTP",
         "PTTDTTDTTP")
JAW = ("PDDTDDTDDP",
       "PTTTTTTTTP",
       "PPPPPPPPPP")
# the flame, on its two planes, from above: O orange, Y yellow, W white
FLAME = ("...O....",
         "...OO...",
         "..OOO...",
         "..OYO..O",
         "O.OYYO.O",
         "OOYYYOOO",
         "OYYWYYYO",
         "OYWWWWYO",
         "OYWWWWYO",
         ".OYYYYO.")


# --- materials ----------------------------------------------------------------------------------------------------

def plates(p):
    """The shell on its back: three plates overlapping, a dark line under each."""
    plate = simple.shell(p, "shell", 0)
    return lambda ctx: p["shell_dark"] if abs(ctx.normal[1]) < 0.5 and int(ctx.model[1]) % 3 == 0 else plate(ctx)


def mouth(p, rows, inside):
    """Half of its mouth: its lips and its teeth on its front, dark on the face `inside` its mouth."""
    colors = {"P": p["pink"], "T": p["tooth"], "D": p["mouth"]}
    lips = fp.lit(p["pink_light"], p["pink"], p["pink_dark"])
    return sc.pattern(colors, rows, lambda ctx: p["mouth"] if ctx.face == inside else lips(ctx))


def flame(p):
    """A plane of the flame, cut out."""
    colors = {"O": p["flame_dark"], "Y": p["flame_light"], "W": p["flame_core"], ".": CLEAR}
    return lambda ctx: colors[FLAME[ctx.j][ctx.i]]


def ember(p):
    """The fire around the head of the match: a box open below, its lower edge in big teeth."""
    core = soft(p["flame_light"], p["flame"], 4)

    def paint(ctx):
        if ctx.face == "up":
            return core(ctx)
        deep = 3 if ctx.i // 2 % 2 == 0 else 2
        if ctx.face == "down" or ctx.j > deep:
            return CLEAR
        return p["flame_dark"] if ctx.j == deep else core(ctx)

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

def pyrasite_simple():
    p = PALETTE
    model, root = fp.frame("pyrasite_simple")
    body = model.bone("body", (0, 3.5, 0), root)
    simple.legs(model, body, p, 2.5, 4, -2, 1)
    model.cube(body, (-5, 3, -5), (5, 11, 2), simple.chitin(p), inflate=-0.05, name="belly")
    model.cube(body, (-6, 3, 0), (6, 12, 6), plates(p), name="shell")
    model.cube(body, (-5, 3, 6), (5, 11, 7), plates(p), name="shell_back")

    # its head: a dark face under its helmet, and its mouth sticking out of it
    head = model.bone("head", (0, 10, -1), body)
    grey = simple.shell(p, "shell")
    model.cube(head, (-4, 6, -6), (4, 12, 0), lambda ctx: p["mouth"], name="face")
    model.cube(head, (-6, 11, -8), (6, 14, 5), grey, name="helmet")
    model.cube(head, (-5, 14, -7), (5, 15, 4), simple.shell(p, "shell", 0), name="helmet_top")
    model.cube(head, (-5, 8, -7), (5, 11, -5), mouth(p, UPPER, "down"), name="mouth")
    jaw = model.bone("jaw", (0, 8, -6), head)
    model.cube(jaw, (-5, 5, -7), (5, 8, -5), mouth(p, JAW, "up"), name="jaw")
    simple.antennae(model, head, p, 2, 15, -5)

    # the match over its head, and its flame, glowing: two crossed planes, and the fire around its red head
    match = model.bone("match", tuple(detailed.MATCH_PIVOT), body)
    _, my, mz = detailed.MATCH_PIVOT
    hx, hy, hz = detailed.MATCH_HEAD
    model.cube(match, (hx + 2.5, my - 1.5, mz - 1.5), (9, my + 1.5, mz + 1.5), detailed.match_stick(p), name="match")
    model.cube(match, (hx - 3.5, hy - 3, hz - 3), (hx + 3.5, hy + 3, hz + 3), simple.shell(p, "match"), name="match_head")
    # the fist of its upper left arm: it never lets go of it
    gx, gy, gz = GRIP
    model.cube(match, (gx - 1, gy - 2, gz - 2), (gx + 1, gy + 2, gz + 2), simple.limb(p), name="fist")
    fire = model.bone("flame", tuple(detailed.MATCH_HEAD), match)
    model.cube(fire, (hx - 4, hy + 0.5, hz - 4), (hx + 4, hy + 4.5, hz + 4), ember(p), name="ember", glow=True)
    jet = model.bone("flame_jet", tuple(detailed.MATCH_HEAD), fire)
    for frm, to in (((hx - 4, hy, hz), (hx + 4, hy + 10, hz)), ((hx, hy, hz - 4), (hx, hy + 10, hz + 4))):
        model.cube(jet, frm, to, flame(p), name="flame", glow=True)

    # its arms: the upper ones out then up, their fists around the match, the lower ones out
    model.arms = {}
    for name, side, fist in (("arm_left", -1, None), ("arm_right", 1, (2, 4, 4))):
        # (the arm without a fist stops in the match, on whole texels)
        model.arms[name] = simple.arm(model, body, name, [(side * 4, 9, gz), (side * 7.5, 9, gz),
                                                          (side * 7.5, gy if fist else gy - 1, gz)], p, fist)
        model.arms[f"{name}_lower"] = simple.arm(model, body, f"{name}_lower", [(side * 3, 6.5, -3), (side * 10, 6.5, -3)], p)
    return model


def animations(model):
    """The animations of the detailed pyrasite, its arms aiming at the hands of that one."""
    other = detailed.pyrasite()
    anims, poses = detailed.pyrasite_animations(other)
    attack = "animation.model.attack"
    # its match is bigger: held higher as it strikes the ground, and once it has blown
    blow_end, length = detailed.RELEASES["pyrasite"]["blow_end"], detailed.RELEASES["pyrasite"]["attack"][1]
    higher = {0.34: 1.5, 0.44: 1.5, round(blow_end + 0.1, 2): 4}
    match = anims[attack]["bones"]["match"]
    match["position"] = [(t, [x, y + higher.get(round(t, 2), 0), z], easing) for t, (x, y, z), easing in match["position"]]
    other_anims = {name: dict(anim, bones=dict(anim["bones"])) for name, anim in anims.items()}
    simple.follow(anims, model.arms, other, other_anims, {
        (attack, "arm_left"): [(0, length, rc.at("match", GRIP))],
        (attack, "arm_left_lower"): [(0.34, blow_end + 0.1, rc.at("match", detailed.GRIP_LOWER))]})
    return {name: fp.only(model, anim) for name, anim in anims.items()}, poses


def report(model, anims):
    for label, point in detailed.release_points(model, anims).items():
        print(f"  {label}: {rc.blocks(point)} blocks (x right, y up, z forward)")


def main():
    blow, cry = detailed.RELEASES["pyrasite"]["attack"][0], detailed.RELEASES["pyrasite"]["cast"][0]
    shots = [("animation.model.walk", 0.125, "walk"), ("animation.model.run", 0.0, "run"),
             ("animation.model.attack", 0.18, "attack: swings"), ("animation.model.attack", 0.34, "attack: strikes"),
             ("animation.model.attack", 0.58, "attack: lit"), ("animation.model.attack", blow - 0.08, "attack: breathes in"),
             ("animation.model.attack", blow + 0.1, "attack: blows"), ("animation.model.cast", cry, "cast (release)")]
    sc.run("pyrasite_simple", pyrasite_simple, animations, "pyrasite", 12, shots, texture_width=64, report=report)


if __name__ == "__main__":
    main()
