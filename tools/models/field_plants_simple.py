"""
Three plants of the fields of Astrub (Plantes des champs of Dofus 3) in the simple, Minecraft style of the gobball and
the piwi: few big boxes, a face painted flat on the front of the head, box UV, one texel per unit. Same sizes,
animations and releases as the detailed ones (field_plants.py), whose animations they play with fewer bones.
- evil_dandelion (Pissenlit Diabolique): one huge cream box of a head, a layer one texel thick on each of its faces,
  covered with stars, two tall white eyes ringed with black; a tiny green body on two feet;
- scarecro (Épouvanteur): a box of cloth with a red target on one pole, a head with red rings for eyes, a fan of straw
  for hair, two branches for arms, one of them holding its dark blade;
- country_guardian (Gardienne Champêtre): a wide brown seed of a head wrapped in leaves (one layer per face, a crest
  falling on its forehead), big white eyes frowning, its teeth, a small body with a belt of leaves.

Writes, for each (all of them, or the ones named):
- src/client/resources/assets/dofuscraft/geckolib/models/<name>_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>_simple.animation.json: idle, walk, run, attack and
  cast (see field_plants.RELEASES for when their spells leave)
- <models folder>/<name>_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/field_plants_simple.py [names] [--models E:/Desktop/dofuscraft_models]
[--preview <folder>] [--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import sacarid as sc
from gobball_family import CLEAR, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/plantes_des_champs")

GREEN = {"green_light": rgb("#86a82c"), "green": rgb("#2f7a48"), "green_dark": rgb("#1d5a3a")}
DANDELION = {**GREEN, **{
    "light": rgb("#fff8da"), "puff": rgb("#f2e4bf"), "shade": rgb("#dccaa0"), "dark": rgb("#c6b184"),
    "ground": rgb("#d8c69a"), "gap": rgb("#a58c5c"), "black": rgb("#17110c"), "white": rgb("#ffffff"),
}}
SCARECRO = {
    "cloth_light": rgb("#f8ecc2"), "cloth": rgb("#eadba8"), "cloth_shade": rgb("#cfbc82"), "cloth_dark": rgb("#a8935a"),
    "patch": rgb("#6a4a22"), "red": rgb("#e8391a"),
    "straw_light": rgb("#ffcb42"), "straw": rgb("#f7b02c"), "straw_dark": rgb("#df7d1c"),
    "wood_light": rgb("#8a5c34"), "wood": rgb("#70471f"), "wood_dark": rgb("#55301c"), "rope": rgb("#8f6f46"),
    "blade": rgb("#4b4334"), "blade_dark": rgb("#352f25"), "edge": rgb("#b5a88c"),
}
GUARDIAN = {
    "skin_light": rgb("#ecd39c"), "skin": rgb("#dfc389"), "skin_shade": rgb("#c9a66b"), "brown": rgb("#a0743a"),
    "brown_dark": rgb("#7c5526"), "black": rgb("#1a120a"), "white": rgb("#ffffff"), "tooth": rgb("#e2e4e2"),
    "leaf_light": rgb("#9fca34"), "leaf": rgb("#7fb92f"), "leaf_dark": rgb("#4f9429"), "vein": rgb("#3c8526"),
}


# --- materials ----------------------------------------------------------------------------------------------------

def drawn(rows, colors, base):
    """A face drawn by rows from above on the front of a box, as seen from in front of it; `base` where the drawing has
    no color and on its other sides."""

    def paint(ctx):
        color = colors.get(rows[ctx.j][ctx.i]) if ctx.face == "north" else None
        return color or base(ctx)

    return paint


def patches(p, tones, steps, seed=1, size=2, amount=0.25):
    """Soft patches: the tones from the top down, changing below the heights `steps`, some patches of the tone next to
    it."""

    def paint(ctx):
        x, y, z = cell(ctx)
        # the texels of a top belong to the row below it
        y -= int(ctx.normal[1] > 0.5)
        tone = sum(y < step for step in steps) if ctx.normal[1] > -0.5 else len(tones) - 1
        if noise(x // size, y // size, z // size, seed) < amount:
            tone += 1 if tone < len(tones) - 1 else -1
        return p[tones[tone]]

    return paint


def puffball(p, star=False):
    """The puffball of a dandelion: cream, lighter on top and darker low down, in little crosses of 5 texels (they pave
    its faces); with a big pale star in the middle of its outside if `star`, the dark of its inside in its notches."""
    tones = ("light", "puff", "shade", "dark")

    def paint(ctx):
        if star and ctx.face == star:
            return p[{"L": "light", ".": "ground", "g": "gap"}[STAR[ctx.j][ctx.i]]]
        x, y, z = cell(ctx)
        flat = int(np.argmax(np.abs(ctx.normal)))
        a, b = ((z, y), (x, z), (x, y))[flat]
        # the place of this texel in its cross gives the middle of it
        da, db = {0: (0, 0), 1: (1, 0), 2: (0, 1), 3: (0, -1), 4: (-1, 0)}[(a + 2 * b) % 5]
        a, b = a - da, b - db
        height = b if flat != 1 else 16 if ctx.normal[1] > 0 else 5
        tone = 1 + (height < 10) + (height < 6)
        return p[tones[tone - 1 if noise(a, b, flat, 11) < 0.3 else tone]]

    return paint


def straw(p, seed=4):
    """Stalks of straw standing side by side, their tops lighter."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "up":
            return p["straw_light"] if noise(x // 2, 0, z // 2, seed) < 0.6 else p["straw"]
        column = noise(int(np.floor(ctx.local[0])), 0, int(np.floor(ctx.local[2])), seed)
        return p["straw_dark"] if column < 0.35 else p["straw_light"] if column > 0.65 else p["straw"]

    return paint


def leaves(p, rib=(), seed=3):
    """Leaves: soft patches of light greens, darker along their bottom edge in a saw-tooth, a vein down the middle of
    the faces named in `rib`."""

    def paint(ctx):
        if ctx.face in rib and ctx.i in ((ctx.w - 1) // 2, ctx.w // 2):
            return p["vein"]
        if ctx.face == "down" or (ctx.face != "up" and ctx.j >= ctx.h - 1 - ctx.i // 2 % 2):
            return p["leaf_dark"]
        return p["leaf_light" if noise(ctx.i // 2, ctx.j // 3, 0, seed) < 0.45 else "leaf"]

    return paint


# --- the evil dandelion -------------------------------------------------------------------------------------------

# the big star on its top, its back and its sides, from above: L pale on its ground, g the dark of its inside
STAR = ("....LL....",
        "....LL....",
        "...LLLL...",
        "LLLLLLLLLL",
        ".LLLLLLLL.",
        "..LLLLLL..",
        "..LLLLLL..",
        ".LLL..LLL.",
        ".LL.gg.LL.",
        "..........")
# the layer on the front of its head, from above: K black, W white
DANDELION_FACE = ("..........",
                  ".KK....KK.",
                  "KWWK..KWWK",
                  "KWWK..KWWK",
                  "KWWK..KWWK",
                  "KWWK..KWWK",
                  ".KK....KK.",
                  "...K..K...",
                  "....KK....")


def evil_dandelion():
    p = DANDELION
    model, root = fp.frame("evil_dandelion_simple")
    green = patches(p, ("green", "green_dark"), (1,), seed=5, amount=0)
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 2, 3, 0), root)
        toe = drawn(("...", ".L."), {"L": p["green_light"]}, green)
        model.cube(bone, (side * 2 - 1.5, 0, -3), (side * 2 + 1.5, 2, 1), toe, name="leg")
    body = model.bone("body", (0, 3, 0), root)
    belly = drawn((".LL.", ".LL.", "...."), {"L": p["green_light"]}, green)
    model.cube(body, (-2, 2, -2), (2, 5, 2), belly, name="body")

    # its head, a layer on each of its faces like the wool of the gobball, its face on the front one
    head = model.bone("head", (0, 5, 0), body)
    puff = puffball(p)
    face = drawn(DANDELION_FACE, {"K": p["black"], "W": p["white"]}, puff)
    model.cube(head, (-6, 6, -6), (6, 17, 6), puff, name="head")
    model.cube(head, (-5, 7, -7), (5, 16, -6), face, name="face")
    model.cube(head, (-5, 7, 6), (5, 16, 7), puffball(p, "south"), name="head_back")
    for side in (-1, 1):
        model.cube(head, (side * 6, 7, -5), (side * 7, 16, 5), puffball(p, "east" if side > 0 else "west"),
                   name="head_side")
    model.cube(head, (-5, 17, -5), (5, 18, 5), puffball(p, "up"), name="head_top")
    model.cube(head, (-5, 5, -5), (5, 6, 5), puff, name="head_bottom")
    return model


# --- the scarecro -------------------------------------------------------------------------------------------------

# the front of its robe, from above: r the rope around its neck, R the red target, P a patch, x a hole at its frayed
# bottom
TARGET = ("rrrrrrr",
          "...R...",
          "..RRR..",
          ".R.R.R.",
          "RR...RR",
          ".R.R.R.",
          "..RRRPP",
          "x..R.PP",
          "xxx...x")
# the front of its head: its red rings, its smile
SCARECRO_FACE = (".......",
                 "RRR.RRR",
                 "R.R.R.R",
                 "RRR.RRR",
                 ".......",
                 "..R.R..",
                 "...R...")


def blade(p):
    """Its blade: dark, its outer edge light."""

    def paint(ctx):
        if abs(ctx.normal[2]) < 0.5:
            return p["edge"] if ctx.face == "east" else p["blade_dark"]
        # seen from its two sides, the outer edge is on the left then on the right
        column = ctx.i if ctx.face == "north" else ctx.w - 1 - ctx.i
        return p["edge" if column == 0 else "blade_dark" if column == ctx.w - 1 else "blade"]

    return paint


def robe(p, cloth):
    """Its robe: a rope around its top, the target on its front, its bottom edge frayed on its other sides, open below."""
    front = drawn(TARGET, {"r": p["rope"], "R": p["red"], "P": p["patch"], "x": CLEAR}, cloth)

    def paint(ctx):
        if ctx.face in ("up", "down"):
            return p["rope"] if ctx.face == "up" else CLEAR
        if ctx.face != "north":
            if ctx.j == 0:
                return p["rope"]
            if ctx.j == ctx.h - 1 and noise(ctx.i // 2, 0, 0, 8) < 0.5:
                return CLEAR
        return front(ctx)

    return paint


def scarecro():
    p = SCARECRO
    model, root = fp.frame("scarecro_simple")
    # the whole of it hops on its pole: the body, its pivot at the foot of the pole
    body = model.bone("body", (0, 0, 0), root)
    wood = patches(p, ("wood", "wood_dark"), (2,), seed=5)
    branch = patches(p, ("wood_light", "wood"), (0,), seed=6)
    cloth = patches(p, ("cloth_light", "cloth", "cloth_shade"), (9, 5), seed=3, amount=0.15)
    model.cube(body, (-1, 0, -1), (1, 8, 1), wood, name="pole")
    model.cube(body, (-3.5, 3, -2.5), (3.5, 12, 2.5), robe(p, cloth), name="robe")
    for side in (-1, 1):
        model.cube(body, (side * 3.5, 3, -2), (side * 4.5, 9, 2), patches(p, ("cloth", "cloth_shade"), (5,), seed=2, amount=0.15),
                   name="robe_side")
    # its arms, two branches coming out of cuffs of straw, the left one hanging, the right one raised, its blade in it
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        bone = model.bone(bone_name, (side * 2, 10.5, 0), body, rotation=(0, 0, 12))
        model.cube(bone, (side * 3.5, 9, -1.5), (side * 5.5, 12, 1.5), straw(p), name="cuff")
        model.cube(bone, (side * 5.5, 9.5, -1), (side * 9.5, 11.5, 1), branch, name="arm")
        if side == 1:
            sickle = model.bone("sickle", (8, 10.5, 0), bone, rotation=(0, 0, -20))
            dark = fp.lit(p["blade"], p["blade"], p["blade_dark"])
            model.cube(sickle, (5.5, 12, -1), (10.5, 13, 1), dark, name="guard")
            model.cube(sickle, (6, 13, -0.5), (10, 20, 0.5), blade(p), name="blade")
            # its point: a square standing on its corner, a little thinner than the blade it comes out of
            model.cube(sickle, (6.5, 18.5, -0.5), (9.5, 21.5, 0.5), blade(p), rotation=(0, 0, 45), inflate=-0.08,
                       name="blade_tip")
    head = model.bone("head", (0, 12, 0), body)
    skin = patches(p, ("cloth_light", "cloth", "cloth_shade"), (15, 13), seed=9, amount=0.15)
    rings = drawn(SCARECRO_FACE, {"R": p["red"]}, skin)
    model.cube(head, (-3.5, 12, -3.5), (3.5, 19, 3.5), rings, name="head")
    # a fan of straw out of a band of rope
    hair = model.bone("hair", (0, 19, 0), head)
    model.cube(hair, (-3, 19, -3), (3, 20, 3), fp.lit(p["rope"], p["rope"], p["wood"]), name="band")
    model.cube(hair, (-1.5, 20, -2), (1.5, 24, 2), straw(p, 5), name="straw")
    for side in (-1, 1):
        model.cube(hair, (side * 1, 19.5, -1.5), (side * 3, 23.5, 1.5), straw(p, 6 + side), rotation=(0, 0, -side * 20),
                   origin=(side * 1.5, 19.5, 0), name="straw_side")
    return model


# --- the country guardian -----------------------------------------------------------------------------------------

# the front of its head, from above: G and g the edge of its leaves, B brown, K black, W white, T and t its teeth
GUARDIAN_FACE = ("GgGGgBBgGGgG",
                 ".KKBBBBBBKK.",
                 "KWWKBBBBKWWK",
                 "KWWWKBBKWWWK",
                 "KWWWK..KWWWK",
                 "KWWWK..KWWWK",
                 ".KKK....KKK.",
                 "..TtTtTtTt..",
                 "B..tTtTtT..B")


def country_guardian():
    p = GUARDIAN
    model, root = fp.frame("country_guardian_simple")
    skin = patches(p, ("skin_light", "skin", "skin_shade"), (13, 8), seed=4, amount=0.2)
    brown = patches(p, ("brown", "brown_dark"), (1,), seed=6, amount=0.15)
    hand = lambda ctx: p["skin_light"] if ctx.model[1] < 4.5 else brown(ctx)
    foot = lambda ctx: p["skin_light"] if ctx.face == "north" or ctx.model[1] < 1 else brown(ctx)
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 1.5, 3, 0), root)
        model.cube(bone, (side * 1.5 - 1, 0, -2), (side * 1.5 + 1, 3, 1), foot, name="leg")
    body = model.bone("body", (0, 3, 0), root)
    belly = drawn(("B....B", "......", "......", "......"), {"B": p["brown"], ".": p["skin_light"]}, brown)
    model.cube(body, (-3, 3, -2), (3, 7, 2), belly, name="body")
    model.cube(body, (-3.5, 3, -2.5), (3.5, 5, 2.5), leaves(p), name="belt")
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        bone = model.bone(bone_name, (side * 3, 6.5, 0), body)
        model.cube(bone, (side * 3, 2.5, -1), (side * 5, 6.5, 1), hand, name="arm")

    # its head, its leaves one layer on its top, its back and its sides, the latter turned out like ears
    head = model.bone("head", (0, 6.5, 0), body)
    face = {"G": p["leaf_light"], "g": p["leaf"], "B": p["brown"], "K": p["black"], "W": p["white"], "T": p["white"],
            "t": p["tooth"]}
    # the top of it is all leaves, one texel down its sides
    under = lambda ctx: p["leaf"] if ctx.model[1] > 15 else skin(ctx)
    model.cube(head, (-6, 7, -5), (6, 16, 4), drawn(GUARDIAN_FACE, face, under), name="head")
    model.cube(head, (-5, 16, -4), (5, 17, 4), leaves(p, ("up",)), name="leaf_top")
    model.cube(head, (-5, 8, 4), (5, 16, 5), leaves(p, ("south",)), name="leaf_back")
    for side in (-1, 1):
        model.cube(head, (side * 6, 9, -2), (side * 7, 16, 4), leaves(p, ("east", "west")), rotation=(0, 0, side * 20),
                   origin=(side * 6, 16, 0), name="leaf_side")
    # the crest: a big leaf on its top, rising to the front, then falling on its forehead in a point
    sprout = model.bone("sprout", (0, 17, 2), head)
    light = patches(p, ("leaf_light", "leaf"), (0,), seed=9)
    model.cube(sprout, (-3, 16, -6), (3, 19, 2), leaves(p, ("up",), seed=7), name="crest")
    model.cube(sprout, (-2, 19, -6), (2, 20, -1), leaves(p, ("up",), seed=7), name="crest_top")
    model.cube(sprout, (-2, 14, -6), (2, 16, -5), light, name="crest_front")
    model.cube(sprout, (-1, 12, -6), (1, 14, -5), light, name="crest_point")
    return model


# --- the three of them --------------------------------------------------------------------------------------------

PLANTS = {
    # name: (build, sprite folder, (animation, time, label) of its key poses)
    "evil_dandelion": (evil_dandelion, "pissenlit_diabolique", [
        ("walk", 0.0, "walk"), ("run", 0.075, "run"), ("attack", 0.18, "attack: rears"),
        ("attack", 0.35, "attack: headbutt (release)"), ("cast", 0.1, "cast: leans back"), ("cast", 0.28, "cast: bows"),
        ("cast", 0.35, "cast: springs up (release)"), ("cast", 0.41, "cast: swollen")]),
    "scarecro": (scarecro, "epouvanteur", [
        ("walk", 0.0, "walk: lands"), ("walk", 0.15, "walk: hops"), ("attack", 0.2, "attack: swings back"),
        ("attack", 0.4, "attack: hook (release)"), ("attack", 0.6, "attack: yanks"), ("cast", 0.3, "cast: crouches"),
        ("cast", 0.5, "cast: springs (release)"), ("cast", 0.85, "cast: lands")]),
    "country_guardian": (country_guardian, "gardienne_champetre", [
        ("walk", 0.0, "walk"), ("run", 0.07, "run"), ("attack", 0.2, "attack: winds up"),
        ("attack", 0.4, "attack: throws (release)"), ("attack", 0.6, "attack: follows"), ("cast", 0.25, "cast: spreads"),
        ("cast", 0.5, "cast: sprinkles (release)"), ("cast", 0.7, "cast: turns")]),
}


def animations(plant, model):
    """The animations of the detailed plant, those of the bones it has, fitted to its bigger boxes."""
    anims, poses = fp.animations(plant, model)
    attack, cast = anims["animation.model.attack"], anims["animation.model.cast"]
    if plant == "evil_dandelion":
        # it bows less low: its face would go into the ground
        head = cast["bones"]["head"]
        head["rotation"] = [(t, [x * 0.6 if x > 20 else x, y, z], easing) for t, (x, y, z), easing in head["rotation"]]
    if plant == "country_guardian":
        # its crest only goes up from its rest, where it lies on its head
        for name, animation in anims.items():
            crest = animation["bones"]["sprout"]
            high = max(v[0] for _, v, _ in crest["rotation"])
            shift = high if name.endswith(("walk", "run")) else 0
            crest["rotation"] = [(t, [min(0, x - shift), y, z], easing) for t, (x, y, z), easing in crest["rotation"]]
        # it throws from before its chin, its arm not hidden in its wide head
        release, length = fp.RELEASES[plant]["attack"]
        attack["bones"]["arm_right"] = {
            "rotation": fp.keys((0, [0, 0, 0]), (release - 0.2, [60, 0, 40]), (release, [-95, 0, 10]),
                                (release + 0.2, [-75, 0, 0]), (length, [0, 0, 0])),
            "position": fp.keys((0, [0, 0, 0]), (release - 0.2, [0, 0, 1]), (release, [0, -0.5, -3]),
                                (release + 0.2, [0, -0.5, -2]), (length, [0, 0, 0]))}
        # the whole of it hops and spins as it sprinkles, its legs too
        whole = cast["bones"].pop("body")
        whole["position"] = [(t, [x, max(0, y), z], easing) for t, (x, y, z), easing in whole["position"]]
        cast["bones"][model.name] = whole
    stand(model, anims)
    return anims, poses


def corners(cube):
    """The corners of a cube, at rest."""
    turn, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
    return [turn @ (corner - origin) + origin for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3)]


def stand(model, anims):
    """Their feet are longer than the ones of the detailed plants: lifted by as much as their tips would go under the
    ground when their legs swing."""
    for name, data in kit.animation_json(anims)["animations"].items():
        length, bones = data["animation_length"], anims[name]["bones"]
        for bone in (b for b in model.bones if b.name.startswith("leg_") and b.name in bones):
            channel = data["bones"][bone.name]["rotation"]
            times = sorted({0, length, *(float(t) for t in channel if t != "vector")})
            times = sorted({*times, *((a + b) / 2 for a, b in zip(times, times[1:]))})
            lifts = []
            for t in times:
                turn = kit.euler_matrix(*(kit.sample_channel(channel, t) * np.array([-1, -1, 1])))
                low = min((turn @ (corner - bone.pivot))[1] + bone.pivot[1] for cube in bone.cubes for corner in corners(cube))
                lifts.append((round(t, 4), [0, round(max(0.0, -low), 2), 0], None))
            bones[bone.name]["position"] = lifts


def lowest(model, animation):
    """The lowest point of the model in an animation and its time."""
    low = (9.0, 0.0)
    for t in np.arange(0, animation["animation_length"] + 0.001, 0.02):
        matrices = kit.bone_matrices(model, kit.pose_from_animation(animation, t))
        for cube in model.cubes():
            m, o = matrices[cube.bone.name]
            low = min(low, min((float((m @ corner + o)[1]), float(t)) for corner in corners(cube)))
    return low


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="some of " + ", ".join(PLANTS))
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    unknown = [n for n in args.names if n not in PLANTS]
    if unknown:
        parser.error(f"unknown {unknown}")
    for plant in args.names or PLANTS:
        name = f"{plant}_simple"
        build, sprite_folder, shots = PLANTS[plant]
        model = build()
        anims, poses = animations(plant, model)
        height, width = fp.bounds(model)
        shrunk = kit.separate_touching_faces(model)
        model.texture = kit.pack_box_uv_and_paint(model, 64)
        print(f"{name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {model.texture_size}, "
              f"{len(shrunk)} faces shrunk, {height:.2f} high, {width:.2f} wide")
        for key, animation in kit.animation_json(anims)["animations"].items():
            low, t = lowest(model, animation)
            print(f"  {key}: {animation['animation_length']} s, lowest point {low:+.2f} units at {t:.2f} s")
        if args.preview:
            fam.preview(model, anims, args.preview, name, sprite_folder, 14, attack_poses=poses)
            sc.summary(model, anims, args.preview, name, [(f"animation.model.{a}", t, label) for a, t, label in shots], 12)
        if args.no_export:
            continue
        if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
            print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
            continue
        box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
        fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))


if __name__ == "__main__":
    main()
