"""
A simpler boar, in the Minecraft style of the gobball and the piwi: the same mob as boar.py (same size, same
animations, same release times), in about twenty axis-aligned boxes, its face painted flat on its head, one texel per
unit, box UV.

What is kept of the boar: a massive front on tiny legs, a huge low head with a red snout, two big ivory tusks, heavy
slanting eyebrows, and a crest of dark leaves on its back.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/boar_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/boar_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/boar_simple.animation.json: idle, walk, run, charge,
  attack and charge_up, the ones of boar.py for the bones it has (RELEASES: when its spells leave, in boar.py)
- <models folder>/boar_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/boar_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import boar
import field_plants as fp
import gobball_family as fam
import sacarid as vil
from gobball_family import CLEAR, cell, noise, rgb

PALETTE = dict(boar.BOAR, **{
    "light": rgb("#c08d4c"), "hide": rgb("#b48144"), "dark": rgb("#80582e"), "darker": rgb("#734d27"),
    "leaf": rgb("#66523a"), "leaf_dark": rgb("#524129"),
    "brow": rgb("#3b2f1c"), "ivory": rgb("#fff6e4"), "ivory_shade": rgb("#e8dcc2"),
})


# --- materials ----------------------------------------------------------------------------------------------------

def soft(light, base, seed=1, share=0.5, size=2):
    """Two close tones in patches, like the wool of the gobball."""

    def paint(ctx):
        x, y, z = cell(ctx)
        return light if noise(x // size, y // size, z // size, seed) > share else base

    return paint


def coat(p, low, front=False):
    """The coat: ochre, dark brown below the height `low`, underneath and, with `front`, behind its head."""
    ochre, brown = soft(p["light"], p["hide"], 7), soft(p["dark"], p["darker"], 9)

    def paint(ctx):
        dark = ctx.model[1] < low or ctx.normal[1] < -0.5 or front and ctx.face == "north"
        return brown(ctx) if dark else ochre(ctx)

    return paint


# half of its face, from the middle to the side, top row first: B its eyebrow, W the white of the eye, P the pupil,
# D the dark of its frown, o its coat
FACE = ["oooooo",
        "oooBBB",
        "oBBBBB",
        "DBPWWo",
        "DoPWWo",
        "oooooo"]
FACE_TOP = 12


def head(p):
    """The head: its coat, its face painted in front."""
    hide = coat(p, 4)
    colors = {"B": p["brow"], "W": p["eye"], "P": p["pupil"], "D": p["dark"]}

    def paint(ctx):
        if ctx.face == "north":
            row, column = int(FACE_TOP - ctx.model[1]), int(abs(ctx.model[0]))
            if row < len(FACE) and FACE[row][column] != "o":
                return colors[FACE[row][column]]
        return hide(ctx)

    return paint


def snout(p):
    """The snout: a red disc with two nostrils in front, the muzzle behind it."""
    rows = ["LLLLLL", "LNLLNL", "RNRRNR", "RRRRRR"]

    def paint(ctx):
        c = ctx.cube
        if ctx.face == "north":
            key = rows[min(int(c.to[1] - ctx.local[1]), 3)][min(int(ctx.local[0] - c.frm[0]), 5)]
            return {"L": p["snout_light"], "R": p["snout"], "N": p["nostril"]}[key]
        if ctx.local[2] < c.frm[2] + 1:
            return p["snout"]
        return p["dark"] if ctx.normal[1] > -0.5 else p["darker"]

    return paint


def leg(p):
    """A leg: brown, an ochre band, a dark hoof."""
    brown = soft(p["dark"], p["darker"], 9)

    def paint(ctx):
        y = ctx.model[1]
        if y < 2 or ctx.face == "down":
            return p["hoof"]
        return p["band"] if y < 3 else brown(ctx)

    return paint


def leaves(p, sides, ends):
    """Leaves cut out of the sides of an open box, along its length (sides) and its width (ends): for each of them,
    (middle, height, half width)."""
    green = soft(p["leaf"], p["leaf_dark"], 5)

    def paint(ctx):
        c = ctx.cube
        if ctx.face in ("up", "down"):
            return CLEAR
        axis, shapes = (2, sides) if ctx.face in ("east", "west") else (0, ends)
        along, up = ctx.local[axis] - c.frm[axis], ctx.local[1] - c.frm[1]
        for middle, height, half in shapes:
            if up < height and abs(along - middle) <= half * min(1.0, 1.35 * (1 - up / height)) + 0.1:
                return green(ctx)
        return CLEAR

    return paint


# --- the boar -----------------------------------------------------------------------------------------------------

def build():
    p = PALETTE
    model, root = fp.frame("boar_simple")
    model.offset = boar.SHIFT
    green, ivory = soft(p["leaf"], p["leaf_dark"], 5), soft(p["ivory"], p["ivory_shade"], 3, 0.35)
    for name, (x, z) in boar.LEGS.items():
        bone = model.bone(name, (x, boar.HIP, z), root)
        model.cube(bone, (x - 2, 0, z - 1.5), (x + 2, 6, z + 1.5), leg(p), name=name)
    body = model.bone("body", boar.BODY, root)
    model.cube(body, (-7, 3, -4), (7, 15, 4), coat(p, 6, front=True), name="shoulders")
    model.cube(body, (-5, 15, -3), (5, 16, 2), coat(p, 6), name="hump")
    model.cube(body, (-6, 4, 4), (6, 12, 9), coat(p, 6), name="rump")
    ridge = model.bone("crest", (0, 14, 2), body)
    model.cube(ridge, (-2, 15, -4), (2, 18, 4), green, name="ridge")
    model.cube(ridge, (-2, 18, -4), (2, 21, 4), leaves(p, [(2, 3, 2), (6, 3, 2)], [(2, 3, 2)]), name="leaves")
    model.cube(ridge, (-2, 12, 4), (2, 14, 9), green, name="ridge")
    model.cube(ridge, (-2, 14, 4), (2, 17, 9), leaves(p, [(2.5, 3, 2.5)], [(2, 3, 2)]), name="leaves")
    neck = model.bone("head", (0, 7, -2), body)
    # deep into the shoulders: no gap when it thrusts its head forward
    model.cube(neck, (-6, 2, -11), (6, 12, -2), head(p), name="head")
    model.cube(neck, (-2, 12, -10), (2, 13, -4), green, name="mane")
    nose = model.bone("snout", (0, 3, -11), neck)
    model.cube(nose, (-3, 1, -14), (3, 5, -11), snout(p), name="snout")
    for side_name, s in (("left", -1), ("right", 1)):
        fam.chain(model, neck, (s * 6, 2, -10), [(4, 4, 4, (4, 0, -s * 8), 0), (2, 4, 2, (6, 0, s * 4), 0)], ivory,
                  "tusk")
        ear = model.bone(f"ear_{side_name}", (s * 5, 11, -6), neck)
        model.cube(ear, (s * 4, 11, -7), (s * 7, 16, -5),
                   vil.pattern({"L": p["light"], "D": p["deep"]}, ["LLL", "LDL", "LDL", "LDL", "LDL"],
                               soft(p["light"], p["hide"], 7)), name="ear")
    tail = model.bone("tail", (0, 11, 9), body)
    model.cube(tail, (-0.5, 10, 9), (0.5, 11, 11), soft(p["dark"], p["darker"], 9), name="stem")
    model.cube(tail, (-1.5, 9, 11), (1.5, 12, 14), green, name="tail")
    return model


def animations(model):
    """The animations of boar.py, without the bones this model does not have (the eyebrows, painted here)."""
    anims, poses = boar.animations(model)
    return {name: fp.only(model, animation) for name, animation in anims.items()}, poses


def main():
    attack, charge_up = boar.RELEASES["attack"][0], boar.RELEASES["charge_up"][0]
    shots = [("animation.model.walk", 0.0, "walk"), ("animation.model.run", 0.0, "run"),
             ("animation.model.charge", 0.0, "charge"), ("animation.model.charge", 0.2, "charge: landing"),
             ("animation.model.attack", attack - 0.1, "attack: draws back"),
             ("animation.model.attack", attack - 0.04, "attack: thrust"),
             ("animation.model.attack", attack + 0.06, "attack: toss (release)"),
             ("animation.model.attack", attack + 0.4, "attack: rears"),
             ("animation.model.charge_up", charge_up - 0.06, "charge_up: pressed down"),
             ("animation.model.charge_up", charge_up, "charge_up: springs up (release)"),
             ("animation.model.charge_up", charge_up + 0.3, "charge_up: bristling"),
             ("animation.model.charge_up", charge_up + 0.6, "charge_up: scrapes the ground")]
    vil.run("boar_simple", build, animations, "sanglier", 8, shots, texture_width=64, report=boar.report)


if __name__ == "__main__":
    main()
