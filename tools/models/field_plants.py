"""
The plants of the fields of Astrub (Plantes des champs of Dofus 3, race 10) and their boss, made after the Dofus 3
sprites (dofus-tools/monstres/plantes_des_champs), in the style of the snappers (pichons.py): one texel per unit, box
UV, flat planes with cut out textures for the petals and the leaves.
- wild_sunflower (Tournesol Sauvage, bone 4934): a sunflower walking on its two leafy feet, its seed disc a grinning
  face with big eyes, its petals all around, green sepals behind;
- demonic_rose (Rose Démoniaque, 4929): a rosebud with a curled tip and two big eyes on a green collar of sepals, thin
  arms and legs ending in thorns;
- evil_dandelion (Pissenlit Diabolique, 4928): a big puffball of star shaped seeds, two eyes and a little smile, on two
  stubby feet;
- scarecro (Épouvanteur, 4935): a scarecrow on its pole, a head of cloth with red eyes and straw hair, a crossbar for
  arms holding a sickle, a sack with a red target for a robe; it hops;
- country_guardian (Gardienne Champêtre, 4927): a little seed with big eyes and a toothy grin, a sprout on its head,
  leaves for ears and a skirt of leaves;
- famished_sunflower (Tournesol Affamé, 4926): their boss, a big sunflower on fat legs, its face a maw full of fangs,
  a red rag and leaves tied on its head, dry petals sticking up behind, leaves for fists.

Writes, for each (all of them, or the ones named):
- src/client/resources/assets/dofuscraft/geckolib/models/<name>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>.animation.json: idle, walk, run, attack and cast
  (see RELEASES for when their spells leave), and for the boss summon, lash, charge and spin (its brambles) and spawn
  (its entrance)
- <models folder>/<name>.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/field_plants.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np

import gobball_family as fam
import model_kit as kit
import pichons as pc
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/plantes_des_champs")


# --- materials ----------------------------------------------------------------------------------------------------

def lit(light, base, dark, speckle=None, amount=0.0, seed=1):
    """Lit from above: light on top, dark below, a few speckles of another color on the sides."""

    def paint(ctx):
        if ctx.normal[1] > 0.5:
            color = light
        elif ctx.normal[1] < -0.5:
            color = dark
        else:
            color = base
        if speckle and ctx.normal[1] > -0.5 and noise(*cell(ctx), seed) < amount:
            color = speckle
        return color

    return paint


def local(ctx):
    """The position of the texel from the middle of its cube, before the cube is turned."""
    c = ctx.cube
    return ctx.local - (np.array(c.frm) + np.array(c.to)) / 2


def petal(p, colors=("petal_light", "petal", "petal_dark"), crease=False):
    """One pointed petal cut out of a flat plane in x y, its root at its bottom (low y), its tip at its top: narrow at
    its root, widest a third of the way, lit on its left half, its root darker (and a crease down its middle)."""
    light, base, dark = (p[c] for c in colors)

    def paint(ctx):
        c = ctx.cube
        t = (ctx.local[1] - c.frm[1]) / (c.to[1] - c.frm[1])
        off = (ctx.local[0] - (c.frm[0] + c.to[0]) / 2) / ((c.to[0] - c.frm[0]) / 2)
        half = min(1.0, t / 0.3) ** 0.6 * min(1.0, (1 - t) / 0.6) ** 0.8
        if abs(off) > half + 0.05:
            return CLEAR
        if t < 0.15 or (crease and abs(off) < 0.25 and 0.2 < t < 0.75):
            return dark
        return light if off < -0.1 else base

    return paint


def petal_ring(model, bone, center, count, inner, length, width, z, paint, phase=0.0, tilt=0, name="petal"):
    """A ring of `count` petals in x y around `center` (x, y), at depth z, from `inner` out: each one its own plane,
    turned about the middle, its tip tilted back by `tilt` degrees."""
    cx, cy = center
    for k in range(count):
        angle = 360 * (k + phase) / count
        model.cube(bone, (cx - width / 2, cy + inner, z), (cx + width / 2, cy + inner + length, z), paint,
                   rotation=(tilt, 0, round(angle, 3)), origin=(cx, cy, z), name=name)


def seed_disc(p):
    """The seed disc of a sunflower: dark brown with paler round seeds, green behind (its sepals)."""

    def paint(ctx):
        if ctx.normal[2] > 0.5:
            return p["sepal"] if noise(*cell(ctx), 8) > 0.3 else p["sepal_dark"]
        x, y, z = cell(ctx)
        blob = noise((x + 9) // 2, (y + 9) // 2, z, 5)
        color = p["seed_light"] if blob > 0.62 else p["seed"]
        if noise(x, y, z, 6) > 0.86:
            color = p["seed_dark"]
        if ctx.normal[1] < -0.5:
            color = p["seed_dark"]
        return color

    return paint


def grin(p, rows):
    """A mouth on the front face of a cube, drawn by rows from the top: L lip, D the dark inside, T the tongue, s the
    skin around (the color under it), . nothing."""
    colors = {"L": p["lip"], "D": p["mouth"], "T": p["tongue"], "s": p["skin_face"], ".": CLEAR}

    def paint(ctx):
        c = ctx.cube
        if ctx.face == "north":
            row = int(math.floor(c.to[1] - ctx.local[1]))
            column = int(math.floor(ctx.local[0] - c.frm[0]))
            return colors[rows[min(row, len(rows) - 1)][min(column, len(rows[0]) - 1)]]
        if ctx.face == "up":
            return p["lip"]
        return p["skin_face"]

    return paint


def leaf_plane(p, along, across, tip_up=True, vein=True, colors=("leaf_light", "leaf", "leaf_dark"), serrated=False):
    """A pointed leaf cut out of a flat plane: its stalk at one end of the axis `along` (the low end, or the high one
    with tip_up False), its tip at the other, widest in the middle of the axis `across` (0 1 2 for x y z); its edge
    toothed if serrated."""
    light, base, dark = (p[c] for c in colors)

    def paint(ctx):
        c = ctx.cube
        length = c.to[along] - c.frm[along]
        width = c.to[across] - c.frm[across]
        t = (ctx.local[along] - c.frm[along]) / length
        if not tip_up:
            t = 1 - t
        off = (ctx.local[across] - (c.frm[across] + c.to[across]) / 2) / (width / 2)
        half = (4 * t * (1 - t)) ** 0.6 if t > 0.02 else 0.3
        if serrated and int(math.floor(ctx.local[along] - c.frm[along])) % 2 == 1:
            half *= 0.75
        if abs(off) > half + 0.05:
            return CLEAR
        if vein and abs(off) < 0.2:
            return dark
        return light if off < 0 else base

    return paint


def zigzag(p, teeth, colors=("leaf_light", "leaf", "leaf_dark")):
    """A band of leaves cut out of a flat plane, its top edge in triangles (`teeth` per unit), dark at its bottom."""
    light, base, dark = (p[c] for c in colors)

    def paint(ctx):
        c = ctx.cube
        flat = 0 if abs(c.to[0] - c.frm[0]) < 1e-6 else 2
        along = 2 if flat == 0 else 0
        a = ctx.local[along] - c.frm[along]
        h = ctx.local[1] - c.frm[1]
        height = c.to[1] - c.frm[1]
        tooth = 1 - abs((a * teeth) % 1 * 2 - 1)
        if h > 1 + (height - 1) * tooth:
            return CLEAR
        if h < 1:
            return dark
        return light if (a * teeth) % 1 < 0.5 else base

    return paint


def thorn(p):
    """A thorn: cream, its tip brown."""

    def paint(ctx):
        return p["thorn_tip"] if ctx.cube.params.get("tip") else p["thorn"] if ctx.normal[1] > -0.5 else p["thorn_dark"]

    return paint


def puff(p, cell_size=4.2):
    """The puffball of a dandelion: star shaped seeds, cream, the gaps between them dark, paler on top."""

    def paint(ctx):
        pos = np.array(ctx.model) / cell_size
        base = np.floor(pos)
        best, second = 9.0, 9.0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    k = base + (dx, dy, dz)
                    jitter = np.array([noise(int(k[0]), int(k[1]), int(k[2]), s) for s in (1, 2, 3)])
                    d = np.linalg.norm(pos - (k + 0.2 + 0.6 * jitter))
                    if d < best:
                        best, second = d, best
                    elif d < second:
                        second = d
        if second - best < 0.06:
            return p["gap"]
        if best < 0.22:
            return p["puff_light"]
        color = p["puff"] if ctx.normal[1] > -0.3 else p["puff_shadow"]
        if ctx.normal[1] > 0.5 and best < 0.45:
            color = p["puff_light"]
        return color

    return paint


def cloth(p, frayed=0, patches=0.0, target=None, seed=3):
    """The sack of the scarecro: cream, a few brown patches, its bottom frayed (`frayed` texels of jagged edge), a red
    target on its front around `target` (x, y)."""

    def paint(ctx):
        c = ctx.cube
        x, y, z = cell(ctx)
        h = ctx.local[1] - c.frm[1]
        if frayed and h < frayed and ctx.face not in ("up", "down"):
            if noise(x, z, 0, seed) * frayed > h + 0.3:
                return CLEAR
        if ctx.face == "down":
            return p["cloth_dark"]
        if target and ctx.face == "north":
            r = math.hypot(math.floor(ctx.model[0]) + 0.5 - target[0], math.floor(ctx.model[1]) + 0.5 - target[1])
            if r < 0.8 or 1.8 < r < 3.0:
                return p["red"]
        if patches and noise(x // 2, y // 2, z // 2, seed + 1) < patches:
            return p["patch"]
        if ctx.normal[1] > 0.5:
            return p["cloth_light"]
        return p["cloth"] if noise(x, y, z, seed + 2) > 0.15 else p["cloth_shade"]

    return paint


def straw(p, seed=4):
    """A stick of straw: yellow, orange, its tip lighter."""

    def paint(ctx):
        if ctx.cube.params.get("t1", 0) > 0.85 and ctx.normal[1] > 0.5:
            return p["straw_light"]
        return p["straw"] if noise(*cell(ctx), seed) > 0.4 else p["straw_dark"]

    return paint


def painted_face(p, base, features, seed=2):
    """A round head of cloth or skin with features painted on its front: features maps (x, y) of the model, rounded
    down, to a color name."""

    def paint(ctx):
        if ctx.normal[2] < -0.5:
            key = (int(math.floor(ctx.model[0])), int(math.floor(ctx.model[1])))
            if key in features:
                return p[features[key]]
        return base(ctx)

    return paint


# --- palettes -----------------------------------------------------------------------------------------------------

EYE = {"eye_white": rgb("#fbfaf4"), "eye_shade": rgb("#d8d6cc"), "pupil": rgb("#17120e"), "eye_shine": rgb("#ffffff")}
GREEN = {"leaf_light": rgb("#7cc24a"), "leaf": rgb("#3f9a3a"), "leaf_dark": rgb("#21672c"), "spot": rgb("#9fd25a"),
         "stem_light": rgb("#58aa44"), "stem": rgb("#2f8236"), "stem_dark": rgb("#1b5526")}

SUNFLOWER = {**EYE, **GREEN, **{
    "petal_light": rgb("#ffe04a"), "petal": rgb("#ffc62a"), "petal_dark": rgb("#e0961a"),
    "petal2_light": rgb("#ffd23a"), "petal2": rgb("#f5b51e"), "petal2_dark": rgb("#d48a14"),
    "seed_light": rgb("#8c5a2c"), "seed": rgb("#5e3618"), "seed_dark": rgb("#3e220e"),
    "sepal": rgb("#3f9a3a"), "sepal_dark": rgb("#2a7a30"),
    "lip": rgb("#d9ae78"), "mouth": rgb("#2a1208"), "tongue": rgb("#b8502e"), "skin_face": rgb("#5e3618"),
    "pupil": rgb("#2a1a0e"),
}}
ROSE = {**EYE, **GREEN, **{
    "rose_light": rgb("#e8562a"), "rose": rgb("#c8321e"), "rose_dark": rgb("#8e1e16"), "rose_edge": rgb("#f6852a"),
    "rose_edge_light": rgb("#ffa040"),
    "thorn": rgb("#f2e6c4"), "thorn_dark": rgb("#cbb98e"), "thorn_tip": rgb("#8a6a3a"),
}}
DANDELION = {**EYE, **GREEN, **{
    "puff_light": rgb("#fbf4dc"), "puff": rgb("#eadcb2"), "puff_shadow": rgb("#cdbb8a"), "gap": rgb("#a8946a"),
    "lip": rgb("#3c3424"), "mouth": rgb("#3c3424"), "tongue": rgb("#3c3424"), "skin_face": rgb("#eadcb2"),
}}
SCARECRO = {**EYE, **{
    "cloth_light": rgb("#f6edcf"), "cloth": rgb("#e9dcb2"), "cloth_shade": rgb("#d6c592"), "cloth_dark": rgb("#a8935e"),
    "patch": rgb("#8a6236"), "red": rgb("#d9361c"),
    "straw_light": rgb("#ffd25a"), "straw": rgb("#f2a62a"), "straw_dark": rgb("#d27a16"),
    "wood_light": rgb("#9a6a3c"), "wood": rgb("#7a4e2a"), "wood_dark": rgb("#553419"),
    "rope": rgb("#8a6a48"),
    "blade_light": rgb("#8c8a7e"), "blade": rgb("#55524a"), "blade_dark": rgb("#34312c"),
}}
FAMISHED = {**SUNFLOWER, **{
    "seed_light": rgb("#9a6436"), "seed": rgb("#74461f"), "seed_dark": rgb("#4a2a12"), "skin_face": rgb("#74461f"),
    "lip": rgb("#4a2a12"), "mouth": rgb("#3a0e0a"), "tongue": rgb("#b23a22"), "fang": rgb("#f4ead0"),
    "red_light": rgb("#e0542a"), "red": rgb("#c23a1c"), "red_dark": rgb("#8a2414"),
    "dry_light": rgb("#c27a26"), "dry": rgb("#a45e1c"), "dry_dark": rgb("#7a4216"),
    "stem_light": rgb("#62b04a"), "stem": rgb("#2f8a4e"), "stem_dark": rgb("#1d6038"), "spot": rgb("#a8cc4a"),
    "hand_light": rgb("#c4dc5a"), "hand": rgb("#96c040"), "hand_dark": rgb("#5e8e2c"),
}}
GUARDIAN = {**EYE, **GREEN, **{
    "skin_light": rgb("#e9cf9a"), "skin": rgb("#d6b47c"), "skin_dark": rgb("#a8824e"),
    "coat_light": rgb("#b08850"), "coat": rgb("#8e6a3a"), "coat_dark": rgb("#6a4c26"),
    "tooth": rgb("#fffdf4"), "tooth_shadow": rgb("#cfc8b4"), "mouth": rgb("#3a2614"),
    "leaf_light": rgb("#a8dc48"), "leaf": rgb("#6cbc34"), "leaf_dark": rgb("#3c8a2a"),
}}


# --- the plants ---------------------------------------------------------------------------------------------------

def frame(name):
    model = kit.Model(name)
    root = model.bone(name, (0, 0, 0))
    return model, root


def feet(model, root, p, x, height, z0, z1, width=3, name="leg"):
    """Two stubby feet of leaves, their pivots at their tops (children of the root: they stay on the ground)."""
    paint = lit(p["stem_light"], p["stem"], p["stem_dark"], p["spot"], 0.25, seed=12)
    for bone_name, side in ((f"{name}_left", -1), (f"{name}_right", 1)):
        bone = model.bone(bone_name, (side * x, height, (z0 + z1) / 2), root)
        model.cube(bone, (side * x - width / 2, 0, z0), (side * x + width / 2, height, z1), paint, name=bone_name)


def wild_sunflower():
    p = SUNFLOWER
    model, root = frame("wild_sunflower")
    feet(model, root, p, 2, 3, -2, 2)
    body = model.bone("body", (0, 3, 0), root)
    model.cube(body, (-2, 2, -1.5), (2, 7, 2.5), lit(p["stem_light"], p["stem"], p["stem_dark"], p["spot"], 0.2, 3),
               name="stem")
    # the long leaf down its back
    leaf = model.bone("leaf", (0, 7, 2.5), body)
    model.cube(leaf, (0, 1, 2.5), (0, 8, 5.5), leaf_plane(p, 1, 2, tip_up=False), rotation=(18, 0, 0),
               origin=(0, 7, 2.5), name="leaf")
    head = model.bone("head", (0, 7, 0), body)
    pc.rounded(model, head, (0, 11, -0.5), (9, 9, 4), seed_disc(p), power=2.2, name="disc")
    for side in (1, -1):
        pc.rounded(model, head, (side * 2, 12.5, -2.5), (3, 4, 3),
                   pc.eyeball(p, (side * 0.45, 0.25, -1), pupil=30, shine=18), power=2.2, name="eye")
    mouth = model.bone("mouth", (0, 9, -2.5), head)
    model.cube(mouth, (-2.5, 7.5, -3), (2.5, 10.5, -2), grin(p, ["LLLLL", "LDDDL", "sDTDs"]), name="mouth")
    # the petals: a ring of long ones behind, a ring of shorter ones between them, and the sepals behind the disc
    petals_bone = model.bone("petals", (0, 11, 0), head)
    petal_ring(model, petals_bone, (0, 11), 8, 3.5, 5, 5, 0.6, petal(p), tilt=12)
    petal_ring(model, petals_bone, (0, 11), 8, 3.5, 4, 5, -0.2, petal(p, ("petal2_light", "petal2", "petal2_dark")),
               phase=0.5, tilt=5)
    petal_ring(model, head, (0, 11), 8, 1.5, 4, 3, 1.9, petal(p, ("leaf_light", "leaf", "leaf_dark")), phase=0.25,
               tilt=35, name="sepal")
    return model


def rosebud(p, center):
    """A closed rose: red, the edges of its petals orange in a spiral around its top, darker below."""
    cx, cy, cz = center

    def paint(ctx):
        dx, dy, dz = ctx.model[0] - cx, ctx.model[1] - cy, ctx.model[2] - cz
        if ctx.normal[1] < -0.5 or dy < -2.6:
            return p["rose_dark"]
        angle = math.atan2(dz, dx) / (2 * math.pi)
        r = math.hypot(dx, dz)
        band = (angle * 2 + r * 0.3 - dy * 0.22) % 1
        if dy > -1.5 and band < 0.2:
            return p["rose_edge_light"] if ctx.normal[1] > 0.5 else p["rose_edge"]
        if ctx.normal[1] > 0.5:
            return p["rose_light"]
        return p["rose"] if band < 0.75 else p["rose_dark"]

    return paint


def demonic_rose():
    p = ROSE
    model, root = frame("demonic_rose")
    leg_paint = lit(p["stem_light"], p["stem"], p["stem_dark"], p["spot"], 0.2, 14)
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 1.5
        bone = model.bone(bone_name, (x, 5, 0), root)
        model.cube(bone, (x - 1, 1, -1), (x + 1, 5, 1), leg_paint, name=bone_name)
        model.cube(bone, (x - 1, 0, -2), (x + 1, 1, 1), leg_paint, name="foot")
        model.cube(bone, (x - 0.5, 0, -4), (x + 0.5, 1, -2), thorn(p), name="toe")
        model.cube(bone, (x + side * 1, 0, -2.5), (x + side * 2, 1, -1.5), thorn(p), rotation=(0, -side * 30, 0),
                   origin=(x + side * 1, 0.5, -2), name="toe")
    body = model.bone("body", (0, 5, 0), root)
    model.cube(body, (-1.5, 4, -1.5), (1.5, 8, 1.5), leg_paint, name="body")
    # thin arms hanging out from the shoulders, three thorns for claws
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        shoulder = (side * 1.5, 7.5, 0)
        bone = model.bone(bone_name, shoulder, body)
        turn = (0, 0, side * 50)
        model.cube(bone, (shoulder[0] - 0.5, 2.5, -0.5), (shoulder[0] + 0.5, 7.5, 0.5), leg_paint, rotation=turn,
                   origin=shoulder, name=bone_name)
        end = np.array(shoulder) + kit.euler_matrix(*turn) @ np.array([0, -5, 0])
        ex, ey, ez = (round(v * 2) / 2 for v in end)
        model.cube(bone, (ex - 0.5, ey - 1, ez - 0.5), (ex + 0.5, ey + 1, ez + 0.5), leg_paint, name="hand")
        for dx, rot in ((0, (0, 0, side * 10)), (-0.5, (-35, 0, side * 25)), (0.5, (35, 0, side * 25))):
            model.cube(bone, (ex + dx - 0.5, ey - 3, ez - 0.5), (ex + dx + 0.5, ey - 1, ez + 0.5), thorn(p),
                       rotation=rot, origin=(ex, ey - 1, ez), name="claw")
            model.cube(bone, (ex + dx - 0.5, ey - 4, ez - 0.5), (ex + dx + 0.5, ey - 3, ez + 0.5), thorn(p),
                       rotation=rot, origin=(ex, ey - 1, ez), name="claw_tip", tip=True)
    head = model.bone("head", (0, 8, 0), body)
    center = (0, 11.5, 0)
    pc.rounded(model, head, center, (7, 7, 7), rosebud(p, center), power=2.3, name="bud")
    pc.rounded(model, head, (0, 15.5, 0.5), (5, 3, 5), rosebud(p, center), power=2.2, name="bud_top")
    curl = model.bone("curl", (0, 16.5, 0.5), head)
    fam.chain(model, curl, (0, 16.5, 0.5), [(1, 2, 1, (-10, 0, 0), 0.2), (1, 2, 1, (-50, 0, 0), 0.3),
                                            (1, 2, 1, (-110, 0, 0), 0.3), (1, 2, 1, (-170, 0, 0), 0.3)],
              lit(p["rose_edge_light"], p["rose_edge"], p["rose"]), "curl")
    # big eyes, the left one bigger, looking a bit up
    pc.rounded(model, head, (-1.5, 11.5, -3), (4, 4, 3), pc.eyeball(p, (-0.2, 0.15, -1), pupil=16, shine=14),
               power=2.2, name="eye")
    pc.rounded(model, head, (2, 11.5, -2.5), (3, 3, 3), pc.eyeball(p, (0.3, 0.15, -1), pupil=16, shine=14),
               power=2.2, name="eye")
    # the collar of sepals under the bud, turned out
    collar = model.bone("collar", (0, 8.5, 0), head)
    teeth = zigzag(p, 0.7)
    for frm, to, rot, origin in (((-4, 7.5, -3.5), (4, 10.5, -3.5), (-30, 0, 0), (0, 7.5, -3.5)),
                                 ((-4, 7.5, 3.5), (4, 10.5, 3.5), (30, 0, 0), (0, 7.5, 3.5)),
                                 ((3.5, 7.5, -4), (3.5, 10.5, 4), (0, 0, -30), (3.5, 7.5, 0)),
                                 ((-3.5, 7.5, -4), (-3.5, 10.5, 4), (0, 0, 30), (-3.5, 7.5, 0))):
        model.cube(collar, frm, to, teeth, rotation=rot, origin=origin, name="sepal")
    return model


def evil_dandelion():
    p = DANDELION
    model, root = frame("evil_dandelion")
    feet(model, root, p, 2, 3, -1.5, 1.5)
    body = model.bone("body", (0, 3, 0), root)
    model.cube(body, (-1.5, 2, -1.5), (1.5, 5, 1.5), lit(p["stem_light"], p["stem"], p["stem_dark"]), name="stem")
    head = model.bone("head", (0, 5, 0), body)
    pc.rounded(model, head, (0, 11.5, 0), (14, 13, 14), puff(p), power=2.1, name="puff")
    # a big eye and a smaller one, a little smile between
    pc.rounded(model, head, (-2.5, 12.5, -6.5), (5, 5, 3), pc.eyeball(p, (0.1, 0, -1), pupil=14, shine=14),
               power=2.2, name="eye")
    pc.rounded(model, head, (3, 13, -6.5), (4, 4, 3), pc.eyeball(p, (0.2, 0, -1), pupil=14, shine=14),
               power=2.2, name="eye")
    mouth = model.bone("mouth", (0.5, 9.5, -7), head)
    model.cube(mouth, (-1.5, 8.5, -7.5), (2.5, 10.5, -6.5), grin(p, ["D..D", ".DD."]), name="mouth")
    return model


def scarecro():
    p = SCARECRO
    model, root = frame("scarecro")
    # the whole of it hops on its pole: the body, its pivot at the foot of the pole
    body = model.bone("body", (0, 0, 0), root)
    wood = lit(p["wood_light"], p["wood"], p["wood_dark"], p["wood_dark"], 0.25, 5)
    model.cube(body, (-1, 0, -1), (1, 4, 1), wood, name="pole")
    model.cube(body, (-4, 3, -3), (4, 11, 3), cloth(p, frayed=2, patches=0.12, target=(0, 8)), name="robe")
    model.cube(body, (-3, 11, -2.5), (3, 12, 2.5), cloth(p, patches=0.1, seed=7), name="chest")
    model.cube(body, (-2, 12, -1.5), (2, 13, 1.5), lit(p["rope"], p["rope"], p["wood_dark"]), name="neck")
    # the crossbar, its two halves the arms, tufts of straw at their ends; the sickle in the right hand
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        bone = model.bone(bone_name, (side * 2, 11.5, 0), body)
        x0, x1 = (2, 8) if side == 1 else (-8, -2)
        model.cube(bone, (x0, 11, -0.5), (x1, 12, 0.5), wood, name=bone_name)
        tip = side * 7.5
        for k, angle in enumerate((-35, 0, 35)):
            model.cube(bone, (tip - 0.5, 11.5, -0.5), (tip + 0.5, 14.5, 0.5), straw(p), rotation=(angle, 0, -side * 60),
                       origin=(tip, 11.5, 0), name="straw", t1=1)
        model.cube(bone, (side * 3.5 - 0.5, 11, -2), (side * 3.5 + 0.5, 14, 2),
                   pc.fin(dict(p, fin_rib=p["straw"], fin_tip=p["straw_light"], fin_web=p["straw_dark"],
                               fin_web_dark=p["straw_dark"]), [(1, 3, 0.6, -20), (2, 3, 0.6, 0), (3, 3, 0.6, 20)], 2, 1,
                          web=0.2), rotation=(0, 0, -side * 30), origin=(side * 3.5, 11.5, 0), name="tuft")
        if side == 1:
            sickle = model.bone("sickle", (6.5, 11.5, 0), bone)
            model.cube(sickle, (6, 12, -0.5), (7, 15, 0.5), wood, name="handle")
            steel = dict(p, leaf_light=p["blade_light"], leaf=p["blade"], leaf_dark=p["blade_dark"])
            model.cube(sickle, (4.5, 15, 0), (8.5, 21, 0), leaf_plane(steel, 1, 0, vein=False), rotation=(0, 0, 12),
                       origin=(6.5, 15, 0), name="blade")
    head = model.bone("head", (0, 13, 0), body)
    # red rings for eyes, a little smile
    eyes = {}
    for ex in (-3, 1):
        for dx in range(3):
            for dy in range(3):
                if (dx, dy) != (1, 1):
                    eyes[(ex + dx, 16 + dy)] = "red"
    mouth_px = {(-2, 14): "red", (-1, 13): "red", (0, 13): "red", (1, 14): "red"}
    head_paint = painted_face(p, cloth(p, seed=9), {**eyes, **mouth_px})
    pc.rounded(model, head, (0, 16, -0.5), (7, 7, 6), head_paint, power=2.3, name="head")
    hair = model.bone("hair", (0, 19, 0), head)
    for k, (angle, height, x, z) in enumerate(((-28, 3, -2, 0), (-12, 4, -1, -1), (0, 5, 0, 0), (12, 4, 1, -1),
                                                (28, 3, 2, 0), (-18, 3, -1, 1.5), (18, 3, 1, 1.5))):
        model.cube(hair, (x - 0.5, 18.5, z - 0.5), (x + 0.5, 18.5 + height, z + 0.5), straw(p, seed=k), rotation=(0, 0, -angle),
                   origin=(x, 18.5, z), name="straw", t1=1)
    return model


def country_guardian():
    p = GUARDIAN
    model, root = frame("country_guardian")
    skin = lit(p["skin_light"], p["skin"], p["skin_dark"])
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 1.5, 3, 0), root)
        model.cube(bone, (side * 1.5 - 1, 0, -1.5), (side * 1.5 + 1, 3, 0.5), skin, name=bone_name)
    body = model.bone("body", (0, 3, 0), root)
    model.cube(body, (-2.5, 2.5, -2), (2.5, 6.5, 2), skin, name="body")
    skirt = zigzag(p, 0.6)
    for frm, to, rot, origin in (((-3, 1.5, -2.5), (3, 5.5, -2.5), (35, 0, 0), (0, 5.5, -2.5)),
                                 ((-3, 1.5, 2.5), (3, 5.5, 2.5), (-35, 0, 0), (0, 5.5, 2.5)),
                                 ((3, 1.5, -2.5), (3, 5.5, 2.5), (0, 0, 35), (3, 5.5, 0)),
                                 ((-3, 1.5, -2.5), (-3, 5.5, 2.5), (0, 0, -35), (-3, 5.5, 0))):
        model.cube(body, frm, to, lambda ctx: _flipped(ctx, skirt), rotation=rot, origin=origin, name="skirt")
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        shoulder = (side * 2.5, 6, 0)
        bone = model.bone(bone_name, shoulder, body)
        model.cube(bone, (shoulder[0] - 0.5 + side * 0.5, 3, -0.5), (shoulder[0] + 0.5 + side * 0.5, 6, 0.5), skin,
                   rotation=(0, 0, side * 20), origin=shoulder, name=bone_name)
        model.cube(bone, (shoulder[0] + side * 1.5, 1, -1.5), (shoulder[0] + side * 1.5, 4, 1.5),
                   leaf_plane(p, 1, 2, tip_up=False), rotation=(0, 0, side * 20), origin=shoulder, name="hand")
    head = model.bone("head", (0, 6.5, 0), body)
    coat = lit(p["coat"], p["coat"], p["coat_dark"], p["coat_light"], 0.15, 6)

    def seed_head(ctx):
        # the coat of the seed on its top and its back, its face pale
        if ctx.model[1] > 12.5 or ctx.normal[2] > 0.3 or (ctx.model[1] > 11 and abs(ctx.model[0]) > 3.5):
            return coat(ctx)
        return skin(ctx)

    pc.rounded(model, head, (0, 11, 0), (10, 9, 9), seed_head, power=2.2, name="head")
    pc.eyes(model, head, p, (2.3, 11.5, -3.5), 4, look=(0.15, 0.05, -1), pupil=26, shine=16)
    mouth = model.bone("mouth", (0, 8.5, -4.5), head)
    model.cube(mouth, (-2.5, 8, -5), (2.5, 9, -4), pc.teeth(p, gap=0), name="teeth")
    model.cube(mouth, (-2, 7, -4.8), (2, 8, -3.8), lit(p["mouth"], p["mouth"], p["mouth"]), name="mouth")
    sprout = model.bone("sprout", (0, 15, 0.5), head)
    for angle, length in ((0, 5), (60, 4), (-60, 4)):
        model.cube(sprout, (0, 15, -1), (0, 15 + length, 3), leaf_plane(p, 1, 2), rotation=(-25, angle, 0),
                   origin=(0, 15, 0.5), name="sprout")
    for side in (1, -1):
        model.cube(head, (side * 5, 9, -2), (side * 5, 13, 2), leaf_plane(p, 1, 2), rotation=(0, side * 15, -side * 45),
                   origin=(side * 5, 9, 0), name="ear")
    return model


def maw(p, rows):
    """A big mouth on the front face of a cube, drawn by rows from the top: L lip, F fang, D the dark inside, R the
    tongue, s the skin around."""
    colors = {"L": p["lip"], "F": p["fang"], "D": p["mouth"], "R": p["tongue"], "s": p["skin_face"]}

    def paint(ctx):
        c = ctx.cube
        if ctx.face == "north":
            row = int(math.floor(c.to[1] - ctx.local[1]))
            column = int(math.floor(ctx.local[0] - c.frm[0]))
            return colors[rows[min(row, len(rows) - 1)][min(column, len(rows[0]) - 1)]]
        return p["lip"] if ctx.face in ("up", "down") else p["skin_face"]

    return paint


def famished_disc(p, top):
    """The face of the boss: its seed disc, a band of leaves over a red rag tied around its top (from `top` - 3 up)."""
    disc = seed_disc(p)
    rag = lit(p["red_light"], p["red"], p["red_dark"])
    leaves = lit(p["leaf_light"], p["leaf"], p["leaf_dark"], p["spot"], 0.2, 9)

    def paint(ctx):
        if ctx.normal[2] < 0.5:
            if ctx.model[1] > top - 1:
                return leaves(ctx)
            if ctx.model[1] > top - 3:
                return rag(ctx)
        return disc(ctx)

    return paint


def famished_sunflower():
    """The boss: a big sunflower on two legs, its face a grinning maw, leaves for fists, a red rag on its head."""
    p = FAMISHED
    model, root = frame("famished_sunflower")
    green = lit(p["stem_light"], p["stem"], p["stem_dark"], p["spot"], 0.2, 21)
    red = lit(p["red_light"], p["red"], p["red_dark"])
    # fat legs, red at their knees, behind the face (its stem rises from them to the back of the flower)
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 3
        bone = model.bone(bone_name, (x, 9, 2.5), root)
        model.cube(bone, (x - 2, 5, 0.5), (x + 2, 9, 4.5), green, name=bone_name)
        model.cube(bone, (x - 2.5, 2, 0), (x + 2.5, 5, 5), red, name="knee")
        model.cube(bone, (x - 2, 0, -1.5), (x + 2, 2, 4.5), lit(p["stem"], p["stem_dark"], p["stem_dark"]), name="foot")
    body = model.bone("body", (0, 9, 2.5), root)
    model.cube(body, (-3, 8, 0), (3, 13, 5), green, name="belly")
    model.cube(body, (-2, 13, 1), (2, 20, 4), green, name="stem")
    # thin arms, leaves for fists, hanging forward in front of the petals
    hand_colors = ("hand_light", "hand", "hand_dark")
    for bone_name, side in (("arm_left", -1), ("arm_right", 1)):
        shoulder = (side * 2, 18, 2.5)
        bone = model.bone(bone_name, shoulder, body)
        turn = (30, 0, side * 35)
        model.cube(bone, (shoulder[0] - 1, 10, 1.5), (shoulder[0] + 1, 18, 3.5), green, rotation=turn, origin=shoulder,
                   name=bone_name)
        end = np.array(shoulder) + kit.euler_matrix(*turn) @ np.array([0, -8, 0])
        ex, ey, ez = (round(v * 2) / 2 for v in end)
        for frm, to, across in (((ex - 3, ey - 7, ez), (ex + 3, ey + 1, ez), 0), ((ex, ey - 7, ez - 3), (ex, ey + 1, ez + 3), 2)):
            model.cube(bone, frm, to, leaf_plane(p, 1, across, tip_up=False, colors=hand_colors, serrated=True),
                       rotation=(0, 0, side * 15), origin=(ex, ey, ez), name="fist")
    head = model.bone("head", (0, 20, 2.5), body)
    center = (0, 24, -3)
    pc.rounded(model, head, center, (13, 13, 6), famished_disc(p, 30.5), power=2.0, name="disc")
    for x, y in ((-4, 26.5), (4, 27)):
        pc.rounded(model, head, (x, y, -5.5), (3, 3, 3), pc.eyeball(p, (x * 0.05, 0.1, -1), pupil=14, shine=16),
                   power=2.2, name="eye")
    # the rag's knot, on its right
    model.cube(head, (5.5, 27, -4.5), (7.5, 30, -2.5), red, name="knot")
    model.cube(head, (6.5, 24, -3.5), (7.5, 27, -2.5), red, rotation=(0, 0, 20), origin=(7, 27, -3), name="knot")
    mouth = model.bone("mouth", (0, 24, -6), head)
    model.cube(mouth, (-5.5, 18.5, -7), (5.5, 25.5, -5),
               maw(p, ["sLLLLLLLLLs", "LFDFDDDFDFL", "LFDDDDDDDFL", "LDDDRRRDDDL", "LDDRRRRRDDL", "LDFDDFDDFDL",
                       "sLLLLLLLLLs"]), name="mouth")
    # the petals in two rings, dry ones sticking out on top behind them, the sepals behind the disc
    petals_bone = model.bone("petals", (0, 24, -0.5), head)
    petal_ring(model, petals_bone, (0, 24), 12, 5, 8, 5, -0.2, petal(p, crease=True), phase=0.5, tilt=12)
    petal_ring(model, petals_bone, (0, 24), 12, 5, 6, 5, -1, petal(p, ("petal2_light", "petal2", "petal2_dark"),
                                                                    crease=True), tilt=6)
    for angle in (-30, 0, 30):
        model.cube(petals_bone, (-2, 30, 0.4), (2, 39, 0.4), petal(p, ("dry_light", "dry", "dry_dark"), crease=True),
                   rotation=(15, 0, angle), origin=(0, 24, 0.4), name="crest")
    petal_ring(model, head, (0, 24), 10, 2, 6, 4, 0.8, petal(p, ("leaf_light", "leaf", "leaf_dark")), phase=0.25,
               tilt=35, name="sepal")
    return model


def _flipped(ctx, paint):
    """The skirt hangs: its teeth at the bottom (the zigzag painted upside down)."""
    c = ctx.cube
    flipped = kit.TexelContext(c, ctx.face, np.array([ctx.local[0], c.frm[1] + c.to[1] - ctx.local[1], ctx.local[2]]),
                               ctx.model, ctx.normal, ctx.i, ctx.j, ctx.w, ctx.h)
    return paint(flipped)


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back), -x raises it; positions: -z forward

swing = pc.swing


def only(model, animation):
    animation["bones"] = {b: c for b, c in animation["bones"].items() if pc.has(model, b)}
    return animation


def gait(model, length, leg_swing, bounce, arm_swing=0.0, sway=3.0, nod=3.0, lean=0.0, sound="walk", hop=False):
    """A walk or a run on two legs (or hops on a pole): legs swinging, the body bobbing and swaying, the head
    nodding, the arms swinging against the legs."""
    h, q = length / 2, length / 4
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, bounce, 0], O), (length, [0, 0, 0], I)],
                 "rotation": [(0, [lean, 0, sway], None), (h, [lean, 0, -sway], S), (length, [lean, 0, sway], S)]},
        "head": {"rotation": [(0, [nod, 0, 0], None), (q, [-nod, 0, 0], S), (h, [nod, 0, 0], S),
                              (3 * q, [-nod, 0, 0], S), (length, [nod, 0, 0], S)]},
        "leg_left": {"rotation": swing(length, leg_swing, 0)},
        "leg_right": {"rotation": swing(length, leg_swing, 0.5)},
        "arm_left": {"rotation": swing(length, arm_swing, 0.5)},
        "arm_right": {"rotation": swing(length, arm_swing, 0)},
        "petals": {"rotation": swing(length, 4, 0.5, axis=2)},
        "leaf": {"rotation": swing(length, 10, 0.5)},
        "curl": {"rotation": swing(length, 8, 0.5)},
        "hair": {"rotation": swing(length, 8, 0.5, axis=2)},
        "sprout": {"rotation": swing(length, 10, 0.5)},
        "collar": {"rotation": swing(length, 3, 0.5, axis=2)},
    }
    if hop:
        bones["body"]["scale"] = [(0, [1.08, 0.9, 1.08], None), (q, [0.96, 1.06, 0.96], O), (h, [1.08, 0.9, 1.08], I),
                                  (3 * q, [0.96, 1.06, 0.96], O), (length, [1.08, 0.9, 1.08], I)]
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, sound), (h, sound)], "bones": bones})


def idle(model, length=3.0):
    L = length
    return only(model, {"length": L, "loop": "loop", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.3, 0], S), (L, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.3, [-3, 8, 2], S), (L * 0.5, [-3, 8, 2], None),
                              (L * 0.8, [2, -6, -1], S), (L, [0, 0, 0], S)]},
        "petals": {"rotation": [(0, [0, 0, 0], None), (L / 2, [0, 0, 6], S), (L, [0, 0, 0], S)]},
        "leaf": {"rotation": swing(L, 6)},
        "curl": {"rotation": swing(L, 6)},
        "hair": {"rotation": swing(L, 5, axis=2)},
        "sprout": {"rotation": swing(L, 8, axis=2)},
        "arm_left": {"rotation": swing(L, 5, axis=2)},
        "arm_right": {"rotation": swing(L, 5, 0.5, axis=2)},
        "mouth": {"scale": [(0, [1, 1, 1], None), (L * 0.6, [1, 1, 1], None), (L * 0.66, [1.1, 1.3, 1], S),
                            (L * 0.75, [1, 1, 1], S)]},
    }})


def locomotion(model, walk=(0.5, 30, 0.5, 25), run=(0.32, 45, 1.0, 40), hop=False):
    """idle, walk and run: (length, leg swing, bounce, arm swing) of each."""
    wl, ws, wb, wa = walk
    rl, rs, rb, ra = run
    return {"animation.model.idle": idle(model),
            "animation.model.walk": gait(model, wl, ws, wb, wa, hop=hop),
            "animation.model.run": gait(model, rl, rs, rb, ra, sway=4, nod=5, lean=8, sound="run", hop=hop)}


def keys(*frames):
    """Keyframes from (time, vector) pairs, eased in and out, the first without easing."""
    return [(t, list(v), None if k == 0 else S) for k, (t, v) in enumerate(frames)]


def once(model, length, bones):
    return only(model, {"length": length, "loop": "once", "bones": bones})


# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {
    "wild_sunflower": {"attack": (0.45, 1.0), "cast": (0.35, 0.9)},
    "demonic_rose": {"attack": (0.35, 0.8), "cast": (0.4, 0.9)},
    "evil_dandelion": {"attack": (0.35, 0.8), "cast": (0.35, 0.85)},
    "scarecro": {"attack": (0.4, 1.0), "cast": (0.5, 1.2)},
    "country_guardian": {"attack": (0.4, 1.0), "cast": (0.5, 1.3)},
    "famished_sunflower": {"attack": (0.4, 1.0), "cast": (0.5, 1.3), "summon": (0.6, 1.4), "lash": (0.45, 1.1),
                           "charge": (1.6, 2.3), "spin": (0.3, 1.5), "spawn": (1.2, 2.8)},
}


def sunflower_root(model, release, length):
    """Racine Pivotante: rears its head, lifts its right foot, stamps and twists it into the ground at `release`, its
    head thrown forward (a root bursts under its target)."""
    up = release - 0.2
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-22, 0, 0]), (release, [18, 0, 0]), (release + 0.25, [10, 0, 0]),
                                  (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-6, -15, 0]), (release, [6, 20, 0]), (release + 0.25, [4, 15, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.8, 0]), (release, [0, -0.6, 0]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (up, [-50, 0, 0]), (release, [5, 0, 0]), (release + 0.25, [0, 0, 0]),
                                       (length, [0, 0, 0])),
                      "position": keys((0, [0, 0, 0]), (up, [0, 2, 0]), (release, [0, 0, 0]))},
        "petals": {"rotation": keys((0, [0, 0, 0]), (release, [0, 0, 0]), (release + 0.1, [0, 0, 12]),
                                    (release + 0.25, [0, 0, -8]), (length, [0, 0, 0]))},
    })


def spit(model, release, length, rear=20, thrust=20):
    """Rears its head, then thrusts it forward and spits at `release`, its mouth puckered then wide."""
    up = release - 0.15
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-rear, 0, 0]), (release, [thrust, 0, 0]),
                                  (release + 0.2, [thrust * 0.6, 0, 0]), (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.5, 1]), (release, [0, -0.3, -1.5]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [0.7, 0.7, 1]), (release, [1.4, 1.6, 1.2]),
                                (release + 0.2, [1.2, 1.3, 1]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-6, 0, 0]), (release, [8, 0, 0]), (length, [0, 0, 0]))},
        "petals": {"scale": keys((0, [1, 1, 1]), (up, [0.92, 0.92, 1]), (release, [1.12, 1.12, 1]), (length, [1, 1, 1]))},
    })


def claw_swipe(model, release, length):
    """Rose Épineuse: both thorny arms raised behind, then swiped forward and down across its target at `release`."""
    up = release - 0.17
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [-140, 25, -20]), (release, [40, -30, 15]),
                                      (release + 0.2, [30, -20, 10]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [-140, -25, 20]), (release, [40, 30, -15]),
                                       (release + 0.2, [30, 20, -10]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-12, 0, 0]), (release, [18, 0, 0]), (release + 0.2, [12, 0, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.5, 1]), (release, [0, -0.4, -1.5]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-10, 0, 0]), (release, [10, 0, 0]), (length, [0, 0, 0]))},
    })


def head_flick(model, release, length):
    """Pétale Empoisonné: throws its head back, then flicks it forward at `release`, a petal flying off its top."""
    up = release - 0.18
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, 0]), (release, [28, 0, 0]), (release + 0.2, [14, 0, 0]),
                                  (length, [0, 0, 0]))},
        "curl": {"rotation": keys((0, [0, 0, 0]), (up, [-25, 0, 0]), (release, [40, 0, 0]), (release + 0.15, [-15, 0, 0]),
                                  (release + 0.3, [10, 0, 0]), (length, [0, 0, 0]))},
        "collar": {"scale": keys((0, [1, 1, 1]), (release, [1.25, 1, 1.25]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-8, 0, 0]), (release, [10, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, -30]), (release, [0, 0, 10]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, 30]), (release, [0, 0, -10]), (length, [0, 0, 0]))},
    })


def headbutt(model, release, length):
    """Zizou: rears back, then lunges its puffball forward into its target at `release`, squashed by the blow."""
    up = release - 0.17
    return once(model, length, {
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-22, 0, 0]), (release, [28, 0, 0]), (release + 0.2, [18, 0, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.5, 1.5]), (release, [0, -0.5, -3]),
                                  (release + 0.2, [0, -0.3, -2]), (length, [0, 0, 0]))},
        "head": {"scale": keys((0, [1, 1, 1]), (up, [0.95, 1.06, 0.95]), (release, [1.1, 0.9, 0.85]),
                               (release + 0.15, [0.96, 1.04, 1.02]), (length, [1, 1, 1]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, 0]), (release, [-25, 0, 0]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, 0]), (release, [-25, 0, 0]), (length, [0, 0, 0]))},
    })


def bow_and_glow(model, release, length):
    """Herbe Sauvage, like its AnimAttaque1 in Dofus: leans back, bows down low, squashed, then springs up at
    `release` in a flash of light (particles: EvilDandelionEntity#savageGrass), swollen, and settles."""
    back, low = release - 0.25, release - 0.1
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (back, [-14, 0, 0]), (low, [50, 0, 0]), (release - 0.04, [55, 0, 0]),
                                  (release + 0.06, [-10, 0, 0]), (release + 0.2, [4, 0, 0]), (length, [0, 0, 0])),
                 "scale": keys((0, [1, 1, 1]), (back, [1, 1.05, 1]), (low, [1.1, 0.85, 1.1]), (release, [1.15, 1.15, 1.15]),
                               (release + 0.25, [1, 1, 1]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (back, [-6, 0, 0]), (low, [22, 0, 0]), (release + 0.06, [-5, 0, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (low, [0, -1, 0]), (release + 0.06, [0, 0.6, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (low, [0.7, 0.7, 1]), (release, [1.4, 1.5, 1]), (length, [1, 1, 1]))},
    })


def hook(model, release, length):
    """Protection des Champs: swings its sickle back, flings it forward at its target at `release`, and yanks it back
    toward itself, leaning back."""
    up = release - 0.2
    yank = release + 0.2
    return once(model, length, {
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [0, 40, 25]), (release, [0, -75, -10]),
                                       (yank, [0, 25, 15]), (length, [0, 0, 0]))},
        "sickle": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, 0]), (release, [70, 0, 0]), (yank, [-20, 0, 0]),
                                    (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [0, 25, 0]), (release, [12, -25, 0]), (yank, [-15, 10, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 1, 0]), (release, [0, 0, -1]), (yank, [0, 0.5, 1]),
                                  (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-8, 10, 0]), (release, [10, -15, 0]), (length, [0, 0, 0]))},
    })


def scare(model, release, length):
    """Fuyez ! Pauvres fous !: crouches, then springs up spinning at `release`, arms flung up, head thrown back, its
    straw bristling, and lands."""
    down, land = release - 0.2, release + 0.35
    return once(model, length, {
        "body": {"position": keys((0, [0, 0, 0]), (down, [0, -1.2, 0]), (release, [0, 4, 0]), (land, [0, -0.6, 0]),
                                  (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (down, [0, -30, 0]), (release, [0, 180, 0]), (land, [0, 360, 0]),
                                  (length, [0, 360, 0])),
                 "scale": keys((0, [1, 1, 1]), (down, [1.12, 0.85, 1.12]), (release, [0.95, 1.1, 0.95]),
                               (land, [1.1, 0.9, 1.1]), (land + 0.15, [1, 1, 1]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (down, [0, 0, 20]), (release, [0, 0, -35]), (land, [0, 0, -30]),
                                      (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (down, [0, 0, -20]), (release, [0, 0, 35]), (land, [0, 0, 30]),
                                       (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (down, [12, 0, 0]), (release, [-25, 0, 0]), (land, [-15, 0, 0]),
                                  (length, [0, 0, 0]))},
        "hair": {"scale": keys((0, [1, 1, 1]), (down, [0.9, 0.85, 0.9]), (release, [1.35, 1.3, 1.35]),
                               (land, [1.2, 1.2, 1.2]), (length, [1, 1, 1]))},
    })


def throw(model, release, length):
    """Désherbant: winds its right arm back, then throws overhand at `release`, leaning into it."""
    up = release - 0.2
    return once(model, length, {
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [60, 0, 20]), (release, [-150, 0, 10]),
                                       (release + 0.2, [-100, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, 0]), (release, [30, 0, 0]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-10, -25, 0]), (release, [15, 20, 0]), (release + 0.2, [10, 10, 0]),
                                  (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-10, 0, 0]), (release, [10, 0, 0]), (length, [0, 0, 0]))},
        "sprout": {"rotation": keys((0, [0, 0, 0]), (up, [-20, 0, 0]), (release, [30, 0, 0]), (release + 0.2, [-10, 0, 0]),
                                    (length, [0, 0, 0]))},
    })


def sprinkle(model, release, length):
    """Engrais: arms spread, spins around with a little hop, sprinkling at `release`, its sprout shaking."""
    start, end = release - 0.25, release + 0.35
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (start, [0, 0, -80]), (end, [0, 0, -80]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (start, [0, 0, 80]), (end, [0, 0, 80]), (length, [0, 0, 0]))},
        "body": {"rotation": [(0, [0, 0, 0], None), (start, [0, 0, 0], S), (end, [0, 360, 0], None),
                              (length, [0, 360, 0], None)],
                 "position": keys((0, [0, 0, 0]), (start, [0, -0.5, 0]), (release, [0, 2, 0]), (end, [0, 0, 0]),
                                  (length, [0, 0, 0]))},
        "sprout": {"rotation": [(0, [0, 0, 0], None)]
                   + fam.shiver([0, 0, 0], [release, release + 0.08, release + 0.16, release + 0.24], 20, axis=2)
                   + [(length, [0, 0, 0], S)]},
        "head": {"rotation": keys((0, [0, 0, 0]), (start, [-10, 0, 0]), (end, [-10, 0, 0]), (length, [0, 0, 0]))},
    })


def chomp(model, release, length):
    """Goinfrage: rears its head, its maw wide open, then lunges and snaps it shut on its target at `release`, and
    chews."""
    up = release - 0.2
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-25, 0, 0]), (release, [14, 0, 0]), (release + 0.25, [6, 0, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 1, 2]), (release, [0, -1, -3]), (release + 0.25, [0, -0.5, -1.5]),
                                  (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.15, 1.45, 1.1]), (release, [1.05, 0.6, 1]),
                                (release + 0.12, [1.05, 1.2, 1]), (release + 0.24, [1, 0.7, 1]),
                                (release + 0.36, [1, 1.1, 1]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-8, 0, 0]), (release, [12, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, -25]), (release, [-30, 0, 10]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, 25]), (release, [-30, 0, -10]), (length, [0, 0, 0]))},
        "petals": {"scale": keys((0, [1, 1, 1]), (up, [0.92, 0.92, 1]), (release, [1.1, 1.1, 1]), (length, [1, 1, 1]))},
    })


def leafy_pulse(model, release, length):
    """Soin Feuillu: spreads its leafy arms, lifts its face to the sun, and its petals swell out in a pulse at
    `release` (its allies healed)."""
    up = release - 0.25
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [-40, 0, -100]), (release, [-20, 0, -70]),
                                      (release + 0.3, [-30, 0, -90]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [-40, 0, 100]), (release, [-20, 0, 70]),
                                       (release + 0.3, [-30, 0, 90]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-22, 0, 0]), (release, [-12, 0, 0]), (length, [0, 0, 0]))},
        "petals": {"scale": keys((0, [1, 1, 1]), (up, [0.9, 0.9, 1]), (release, [1.3, 1.3, 1]), (release + 0.2, [1.05, 1.05, 1]),
                                 (release + 0.35, [1.15, 1.15, 1]), (length, [1, 1, 1])),
                   "rotation": keys((0, [0, 0, 0]), (release, [0, 0, 20]), (length, [0, 0, 0]))},
        "body": {"position": keys((0, [0, 0, 0]), (up, [0, 1, 0]), (release, [0, 1.5, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (release, [1, 1.3, 1]), (length, [1, 1, 1]))},
    })


def call_of_the_fields(model, release, length):
    """Appel des Champs: crouches, raises both leafy fists high and roars, then slams them down with a stamp at
    `release`, calling the plants of the fields out of the ground."""
    down, up = release - 0.4, release - 0.15
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (down, [-20, 0, -60]), (up, [-10, 0, -100]), (release, [20, 0, -10]),
                                      (release + 0.3, [10, 0, -5]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (down, [-20, 0, 60]), (up, [-10, 0, 100]), (release, [20, 0, 10]),
                                       (release + 0.3, [10, 0, 5]), (length, [0, 0, 0]))},
        "body": {"position": keys((0, [0, 0, 0]), (down, [0, -1, 0]), (up, [0, 1.5, 0]), (release, [0, -1.5, 0]),
                                  (release + 0.3, [0, 0, 0]), (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (up, [-10, 0, 0]), (release, [12, 0, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-25, 0, 0]), (release, [15, 0, 0]), (release + 0.3, [5, 0, 0]),
                                  (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.15, 1.45, 1.1]), (release, [1.1, 1.25, 1.05]), (release + 0.3, [1, 1, 1]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (up, [-35, 0, 0]), (release, [0, 0, 0])),
                      "position": keys((0, [0, 0, 0]), (up, [0, 2, 0]), (release, [0, 0, 0]))},
        "petals": {"rotation": [(0, [0, 0, 0], None), (release, [0, 0, 0], None)]
                   + fam.shiver([0, 0, 0], [release + 0.06, release + 0.12, release + 0.18, release + 0.24], 6, axis=2)
                   + [(length, [0, 0, 0], S)]},
    })


def lash(model, release, length):
    """Haie d'Épines: raises its right leafy fist high behind it, then whips it down to the ground in front of it at
    `release`, leaning into it, a line of brambles creeping out toward its target."""
    up = release - 0.2
    return once(model, length, {
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [-165, 0, 25]), (release, [45, 0, 5]), (release + 0.25, [35, 0, 5]),
                                       (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, -40]), (release, [-15, 0, -20]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-10, -25, 0]), (release, [20, 15, 0]), (release + 0.25, [14, 8, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.8, 1]), (release, [0, -1, -1.5]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-15, 0, 0]), (release, [12, 0, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.1, 1.35, 1.05]), (release, [1.05, 0.8, 1]), (length, [1, 1, 1]))},
        "petals": {"rotation": [(0, [0, 0, 0], None), (release, [0, 0, 0], None)]
                   + fam.shiver([0, 0, 0], [release + 0.06, release + 0.12, release + 0.18], 6, axis=2)
                   + [(length, [0, 0, 0], S)]},
    })


def charge(model, release, length):
    """Étoile de Ronces: plants its feet wide, raises both leafy fists to the sky and gathers its strength, trembling,
    its maw wide open and its petals turning, then slams both fists into the ground at `release`: brambles burst out
    all around it."""
    rise, up = 0.4, release - 0.15
    trembles = [rise + 0.1 * (k + 1) for k in range(int(round((up - rise) / 0.1)) - 1)]
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (rise, [-150, 0, -40]), (up, [-170, 0, -30]), (release, [40, 0, -10]),
                                      (release + 0.3, [30, 0, -5]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (rise, [-150, 0, 40]), (up, [-170, 0, 30]), (release, [40, 0, 10]),
                                       (release + 0.3, [30, 0, 5]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (rise, [0, 0, -12]), (release + 0.3, [0, 0, -12]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (rise, [0, 0, 12]), (release + 0.3, [0, 0, 12]), (length, [0, 0, 0]))},
        "body": {"position": [(0, [0, 0, 0], None), (rise, [0, -1.5, 0], S), (up, [0, 1.5, 0], S), (release, [0, -2, 0], I),
                              (release + 0.3, [0, -0.5, 0], S), (length, [0, 0, 0], S)],
                 "rotation": [(0, [0, 0, 0], None), (rise, [-12, 0, 0], S)] + fam.shiver([-12, 0, 0], trembles, 3)
                 + [(up, [-15, 0, 0], S), (release, [18, 0, 0], I), (release + 0.3, [10, 0, 0], S), (length, [0, 0, 0], S)]},
        "head": {"rotation": keys((0, [0, 0, 0]), (rise, [-30, 0, 0]), (up, [-35, 0, 0]), (release, [18, 0, 0]),
                                  (release + 0.3, [8, 0, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (rise, [1.2, 1.5, 1.1]), (up, [1.2, 1.6, 1.1]), (release, [1.05, 0.7, 1]),
                                (release + 0.2, [1, 1.1, 1]), (length, [1, 1, 1]))},
        # a full turn of its petals while it gathers its strength, the same as none: back to 0 at once
        "petals": {"rotation": [(0, [0, 0, 0], None), (rise, [0, 0, 0], None), (up, [0, 0, 360], None),
                                (up + 0.001, [0, 0, 0], None)],
                   "scale": keys((0, [1, 1, 1]), (up, [1.15, 1.15, 1]), (release, [0.9, 0.9, 1]), (release + 0.2, [1.1, 1.1, 1]),
                                 (length, [1, 1, 1]))},
    })


def spin(model, start, length):
    """Tournoiement: crouches, its leafy fists spread wide, then spins twice on itself from `start`, its petals
    flying: brambles burst all around it."""
    end = start + 0.8
    root = model.name
    return once(model, length, {
        # two full turns, the same as none: back to 0 at once
        root: {"rotation": [(0, [0, 0, 0], None), (start, [0, -30, 0], S), (end, [0, 720, 0], O), (end + 0.001, [0, 0, 0], None)],
               "position": keys((0, [0, 0, 0]), (start, [0, -1.5, 0]), (start + 0.2, [0, 1.5, 0]), (end, [0, 0.5, 0]),
                                (end + 0.15, [0, -0.5, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (start, [-30, 0, -85]), (end, [-30, 0, -85]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (start, [-30, 0, 85]), (end, [-30, 0, 85]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (start, [12, 0, 0]), (start + 0.2, [-15, 0, 0]), (end, [-15, 0, 0]),
                                  (length, [0, 0, 0]))},
        "petals": {"scale": keys((0, [1, 1, 1]), (start, [0.9, 0.9, 1]), (start + 0.2, [1.2, 1.2, 1]), (end, [1.2, 1.2, 1]),
                                 (length, [1, 1, 1]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (start + 0.2, [1.15, 1.4, 1.1]), (end, [1.15, 1.4, 1.1]), (length, [1, 1, 1]))},
    })


def sprout_out(model, cry, length):
    """Its entrance: buried to its petals, it heaves itself out of the ground, unfolds its petals, spreads its arms
    and cries out at `cry`, its maw wide open, then snaps it twice."""
    root = model.name
    risen, unfold = 0.6, 0.9
    snap1, snap2 = cry + 0.8, cry + 1.1
    return once(model, length, {
        root: {"position": [(0, [0, -24, 0], None), (0.15, [0, -24, 0], None), (risen, [0, 2, 0], O), (risen + 0.15, [0, 0, 0], I)],
               "rotation": [(0, [0, 0, 0], None)] + fam.shiver([0, 0, 0], [0.1, 0.2, 0.3, 0.4, 0.5], 6)
               + [(risen, [0, 0, 0], S)]},
        "head": {"rotation": keys((0, [45, 0, 0]), (risen, [40, 0, 0]), (unfold, [-10, 0, 0]), (cry, [-35, 0, 0]),
                                  (cry + 0.5, [-30, 0, 0]), (snap1 - 0.1, [-10, 0, 0]), (snap1, [8, 0, 0]), (snap2, [8, 0, 0]),
                                  (length, [0, 0, 0]))},
        "petals": {"scale": [(0, [0.3, 0.3, 1], None), (risen, [0.4, 0.4, 1], None), (unfold, [1.25, 1.25, 1], O),
                             (unfold + 0.2, [1, 1, 1], S), (length, [1, 1, 1], None)],
                   "rotation": [(0, [0, 0, 0], None), (cry, [0, 0, 0], None)]
                   + fam.shiver([0, 0, 0], [cry + 0.08 * (k + 1) for k in range(7)], 7, axis=2)
                   + [(cry + 0.75, [0, 0, 0], S)]},
        "mouth": {"scale": keys((0, [0.7, 0.6, 1]), (unfold, [0.8, 0.7, 1]), (cry, [1.25, 1.7, 1.15]), (cry + 0.5, [1.2, 1.6, 1.1]),
                                (snap1, [1.05, 0.6, 1]), (snap1 + 0.15, [1.1, 1.3, 1]), (snap2, [1.05, 0.6, 1]),
                                (snap2 + 0.2, [1, 1, 1]))},
        "arm_left": {"rotation": keys((0, [40, 0, 0]), (risen, [30, 0, 0]), (unfold, [-20, 0, -60]), (cry, [-40, 0, -100]),
                                      (cry + 0.5, [-40, 0, -100]), (snap1, [0, 0, -10]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [40, 0, 0]), (risen, [30, 0, 0]), (unfold, [-20, 0, 60]), (cry, [-40, 0, 100]),
                                       (cry + 0.5, [-40, 0, 100]), (snap1, [0, 0, 10]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [20, 0, 0]), (risen, [10, 0, 0]), (cry, [-12, 0, 0]), (cry + 0.5, [-10, 0, 0]),
                                  (snap1, [8, 0, 0]), (snap2 + 0.2, [5, 0, 0]), (length, [0, 0, 0]))},
    })

# --- the six of them ------------------------------------------------------------------------------------------------

PLANTS = {
    # name: (build, sprite folder)
    "wild_sunflower": (wild_sunflower, "tournesol_sauvage"),
    "demonic_rose": (demonic_rose, "rose_demoniaque"),
    "evil_dandelion": (evil_dandelion, "pissenlit_diabolique"),
    "scarecro": (scarecro, "epouvanteur"),
    "country_guardian": (country_guardian, "gardienne_champetre"),
    "famished_sunflower": (famished_sunflower, "tournesol_affame"),
}


def animations(name, model):
    attack_release, attack_length = RELEASES[name]["attack"]
    cast_release, cast_length = RELEASES[name]["cast"]
    if name == "wild_sunflower":
        anims = locomotion(model, walk=(0.5, 28, 0.6, 0), run=(0.32, 42, 1.2, 0))
        attack = sunflower_root(model, attack_release, attack_length)
        cast = spit(model, cast_release, cast_length)
    elif name == "demonic_rose":
        anims = locomotion(model, walk=(0.45, 30, 0.4, 30), run=(0.3, 45, 0.9, 45))
        attack = claw_swipe(model, attack_release, attack_length)
        cast = head_flick(model, cast_release, cast_length)
    elif name == "evil_dandelion":
        anims = locomotion(model, walk=(0.45, 30, 0.6, 0), run=(0.3, 45, 1.2, 0))
        attack = headbutt(model, attack_release, attack_length)
        cast = bow_and_glow(model, cast_release, cast_length)
    elif name == "scarecro":
        anims = locomotion(model, walk=(0.6, 0, 1.6, 12), run=(0.4, 0, 2.6, 20), hop=True)
        attack = hook(model, attack_release, attack_length)
        cast = scare(model, cast_release, cast_length)
    elif name == "country_guardian":
        anims = locomotion(model, walk=(0.4, 35, 0.4, 30), run=(0.28, 50, 0.9, 45))
        attack = throw(model, attack_release, attack_length)
        cast = sprinkle(model, cast_release, cast_length)
    else:
        anims = locomotion(model, walk=(0.7, 25, 0.8, 25), run=(0.45, 38, 1.6, 40))
        attack = chomp(model, attack_release, attack_length)
        cast = leafy_pulse(model, cast_release, cast_length)
    anims["animation.model.attack"] = attack
    anims["animation.model.cast"] = cast
    poses = [("animation.model.attack", attack_release - 0.2), ("animation.model.attack", attack_release),
             ("animation.model.cast", cast_release - 0.25), ("animation.model.cast", cast_release)]
    if "summon" in RELEASES[name]:
        summon_release, summon_length = RELEASES[name]["summon"]
        anims["animation.model.summon"] = call_of_the_fields(model, summon_release, summon_length)
        poses += [("animation.model.summon", summon_release - 0.15), ("animation.model.summon", summon_release)]
    if name == "famished_sunflower":
        for key, make in (("lash", lash), ("charge", charge), ("spin", spin), ("spawn", sprout_out)):
            release, length = RELEASES[name][key]
            anims[f"animation.model.{key}"] = make(model, release, length)
        poses += [("animation.model.lash", 0.25), ("animation.model.lash", 0.45), ("animation.model.charge", 1.4),
                  ("animation.model.charge", 1.6), ("animation.model.spin", 0.6), ("animation.model.spawn", 0.2),
                  ("animation.model.spawn", 0.9), ("animation.model.spawn", 1.4), ("animation.model.spawn", 2.05)]
    return anims, poses


def bounds(model):
    """The size of the model at rest, in blocks: (height, width)."""
    points = []
    for cube in model.cubes():
        rot = kit.euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            points.append(rot @ (corner - origin) + origin)
    points = np.array(points)
    size = points.max(0) - points.min(0)
    return points.max(0)[1] / 16, max(size[0], size[2]) / 16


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
    for name in args.names or PLANTS:
        build, sprite_folder = PLANTS[name]
        model = build()
        anims, poses = animations(name, model)
        height, width = bounds(model)
        shrunk = kit.separate_touching_faces(model)
        model.texture = kit.pack_box_uv_and_paint(model, 256 if name == "famished_sunflower" else 128)
        mask = pc.glowmask(model)
        print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk, "
              f"{height:.2f} high, {width:.2f} wide" + (", glowmask" if mask else ""))
        if args.preview:
            fam.preview(model, anims, args.preview, name, sprite_folder, 8 if name == "famished_sunflower" else 14,
                        attack_poses=poses)
        if args.no_export:
            continue
        if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
            print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
            continue
        box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
        fam.export(model, anims, name, args.models, box, (box[0], box[1], height / 2))
        if mask:
            mask.save(fam.ASSETS / f"textures/entity/mob/{name}_glowmask.png")


if __name__ == "__main__":
    main()
