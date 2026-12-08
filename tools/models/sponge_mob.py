"""
Mob l'Éponge of Dofus 3 (Sponge Mob, monster 928, bone 1058), the boss of the snappers, made after its sprites: a
yellow sponge standing on two little legs, a tall box full of holes, big round eyes, brown ragged shorts, a bucket of
water in its right hand and a spade in its left one.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/sponge_mob.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/sponge_mob.png
- src/client/resources/assets/dofuscraft/geckolib/animations/sponge_mob.animation.json: idle, walk, run, swim,
  attack (Dégraissage: the spade raised, then slammed down in front of it), cast (Rinçage: the spade held up and
  shaken, the bucket swung, water thrown around), heal (Régénération Spontanée: it squeezes itself and springs up),
  soak, wring and recover (its Essorage: it swells with water, wrings itself out and stays shrunk, then puffs up), spawn
  (its entrance: it springs out of the ground, shakes the water off itself and shows off its bucket and spade)
- <models folder>/sponge_mob.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/sponge_mob.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math
from pathlib import Path

import gobball_family as fam
import model_kit as kit
from gobball_family import I, O, S, cell, noise, rgb
from pichons import eyeball, rounded

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/pichons")

P = {
    "sponge_light": rgb("#fff48a"), "sponge": rgb("#f7e04a"), "sponge_shade": rgb("#e4c634"),
    "sponge_dark": rgb("#c9a92a"), "hole": rgb("#b39a22"), "hole_deep": rgb("#8f7a18"),
    "arm": rgb("#f2d640"), "arm_dark": rgb("#cdb02c"), "glove": rgb("#ffe866"), "glove_dark": rgb("#d8b838"),
    "shorts_light": rgb("#c9783a"), "shorts": rgb("#a85e26"), "shorts_dark": rgb("#7a3e16"), "belt": rgb("#4e2a10"),
    "leg": rgb("#e0bc48"), "leg_dark": rgb("#b08a2c"),
    "mouth": rgb("#6a4416"),
    "bucket_light": rgb("#ff8a4a"), "bucket": rgb("#ec6a2c"), "bucket_dark": rgb("#b8461a"), "rim": rgb("#c84a1c"),
    "water": rgb("#7cd0f0"), "water_light": rgb("#c8f0ff"), "handle": rgb("#8a2a12"),
    "blade_light": rgb("#ff8a3a"), "blade": rgb("#f06a1c"), "blade_dark": rgb("#b8420e"),
    "stick": rgb("#c8341c"), "stick_dark": rgb("#8a2010"),
    "eye_white": rgb("#fbfbf2"), "eye_shade": rgb("#dcdccc"), "iris": rgb("#2a7ad8"), "pupil": rgb("#10203a"),
    "eye_shine": rgb("#ffffff"),
}

# the body, a box of sponge: from its shorts up
BODY_X, BODY_Z = 6, 4.5
SHORTS_TOP = 8
BODY_TOP = 23
# where its arms leave the body, and its hands
SHOULDER_Y = 16
HAND_X = 9.5
HAND_Y = 10.5


# --- materials ----------------------------------------------------------------------------------------------------

def sponge(mouth=None):
    """The sponge: lit on top, full of holes (a darker pit, its deepest texel in the middle of the bigger ones), a
    smile on its front (texels of `mouth`, (x, y) in the model)."""
    smile = set(mouth or ())

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "north" and (x, y) in smile:
            return P["mouth"]
        if ctx.face == "down":
            return P["sponge_dark"]
        fine = noise(x, y, z, 11)
        color = P["sponge_light"] if ctx.face == "up" and fine > 0.3 else P["sponge"]
        # holes of 2x2 texels on a coarse grid, some of them 1 texel
        hx, hy, hz = x // 2, y // 2, z // 2
        if noise(hx, hy, hz, 12) < 0.14:
            deep = noise(hx, hy, hz, 13) < 0.5
            corner = (x % 2, y % 2, z % 2)
            if deep and corner in ((0, 0, 0), (0, 1, 0), (0, 0, 1), (0, 1, 1)) and ctx.face != "up":
                return P["hole_deep"] if (y % 2 == 1) else P["hole"]
            return P["hole"] if deep or corner == (0, 0, 0) or corner == (0, 0, 1) else color
        if fine > 0.9:
            return P["sponge_shade"]
        if ctx.face != "up" and y >= BODY_TOP - 1:
            return P["sponge_light"]
        return color

    return paint


def shorts():
    """Brown shorts, a dark belt at their top, their legs ragged at the bottom."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down":
            return P["shorts_dark"]
        if ctx.face == "up":
            return P["belt"]
        top = int(math.floor(ctx.cube.to[1])) - 1
        if y == top:
            return P["belt"]
        if y == int(math.floor(ctx.cube.frm[1])):
            return P["shorts_dark"] if noise(x, 0, z, 21) < 0.5 else P["shorts"]
        return P["shorts_light"] if noise(x, y, z, 22) > 0.75 else P["shorts"]

    return paint


def two_tone(light, dark, dark_below=None):
    """Light, darker on its underside (and below the height `dark_below`)."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down" or (dark_below is not None and y < dark_below):
            return P[dark]
        return P[light] if noise(x, y, z, 31) > 0.15 else P[dark]

    return paint


def bucket():
    """The bucket: orange, its rim darker, water in it."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "up":
            return P["water_light"] if noise(x, 0, z, 41) > 0.8 else P["water"]
        if ctx.face == "down":
            return P["bucket_dark"]
        top = int(math.floor(ctx.cube.to[1])) - 1
        if y == top:
            return P["rim"]
        if y == int(math.floor(ctx.cube.frm[1])):
            return P["bucket_dark"]
        return P["bucket_light"] if ctx.face in ("north", "west") and noise(x, y, z, 42) > 0.6 else P["bucket"]

    return paint


def blade():
    """The blade of the spade: lighter on its top, a ridge down its middle."""

    def paint(ctx):
        if ctx.face == "down":
            return P["blade_dark"]
        if ctx.face == "up":
            middle = (ctx.cube.frm[0] + ctx.cube.to[0]) / 2
            return P["blade_dark"] if abs(ctx.model[0] - middle) < 0.5 else P["blade_light"]
        return P["blade"]

    return paint


def solid(name):
    return lambda ctx: P[name]


# --- the model ----------------------------------------------------------------------------------------------------

def cylinder(model, bone, center, y0, y1, diameter, material, name):
    """A round upright cylinder of whole texels: a cross of boxes reaching its edge."""
    cx, cz = center
    r = diameter / 2
    steps = [(r, r - 1.5), (r - 0.5, r - 0.5), (r - 1.5, r)] if diameter >= 5 else [(r, r - 1), (r - 1, r)]
    for hx, hz in steps:
        model.cube(bone, (cx - hx, y0, cz - hz), (cx + hx, y1, cz + hz), material, name=name)


def sponge_mob():
    model = kit.Model("sponge_mob")
    root = model.bone("sponge_mob", (0, 0, 0))
    body = model.bone("body", (0, 3, 0), root)

    # legs, under the shorts
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        leg = model.bone(bone_name, (side * 2.5, 4, 0), root)
        model.cube(leg, (side * 2.5 - 1, 0, -1), (side * 2.5 + 1, 4, 1), two_tone("leg", "leg_dark", 1), name=bone_name)
        # a little foot pointing forward
        model.cube(leg, (side * 2.5 - 1.5, 0, -2), (side * 2.5 + 1.5, 1, 1), solid("leg_dark"), name="foot")

    model.cube(body, (-BODY_X - 0.5, 3, -BODY_Z - 0.5), (BODY_X + 0.5, SHORTS_TOP, BODY_Z + 0.5), shorts(), name="shorts")
    # the smile under its eyes, a little crooked
    smile = [(-2, 12), (-1, 11), (0, 11), (1, 11), (2, 12), (3, 12)]
    model.cube(body, (-BODY_X, SHORTS_TOP, -BODY_Z), (BODY_X, BODY_TOP, BODY_Z), sponge(smile), name="sponge")
    # a few lumps on its edges: no sponge is a perfect box
    for frm, to in (((-BODY_X - 1, 18, -2), (-BODY_X, 21, 1)), ((BODY_X, 10, 0), (BODY_X + 1, 13, 3)),
                    ((-3, BODY_TOP, -2), (1, BODY_TOP + 1, 2)), ((2, 15, BODY_Z), (5, 19, BODY_Z + 1))):
        model.cube(body, frm, to, sponge(), name="lump")
    # a little nose
    model.cube(body, (-0.5, 13.5, -BODY_Z - 1), (0.5, 14.5, -BODY_Z), sponge(), name="nose")

    # big round eyes on its face, looking a bit aside
    for side in (1, -1):
        rounded(model, body, (side * 2.8, 17, -BODY_Z - 0.6), (6, 6, 4), eyeball(P, (0.25 * side, 0.0, -1), pupil=12, iris=26),
                power=2.2, name="eye")

    # its right arm (+x) holds the bucket, its left one the spade: out of its sides, then down to the hand
    for bone_name, side in (("arm_right", 1), ("arm_left", -1)):
        arm = model.bone(bone_name, (side * BODY_X, SHOULDER_Y, 0), body)
        x0, x1 = sorted((side * BODY_X, side * (HAND_X + 0.5)))
        model.cube(arm, (x0, SHOULDER_Y - 0.5, -0.5), (x1, SHOULDER_Y + 0.5, 0.5), two_tone("arm", "arm_dark"), name="arm")
        model.cube(arm, (side * HAND_X - 0.5, HAND_Y, -0.5), (side * HAND_X + 0.5, SHOULDER_Y - 0.5, 0.5),
                   two_tone("arm", "arm_dark"), name="forearm")
        rounded(model, arm, (side * HAND_X, HAND_Y - 0.5, 0), (3, 3, 3), two_tone("glove", "glove_dark"), power=2.6,
                name="hand")

    # the bucket, hanging from the right hand
    bucket_bone = model.bone("bucket", (HAND_X, HAND_Y - 0.5, 0), model.bones[[b.name for b in model.bones].index("arm_right")])
    top = HAND_Y - 3
    cylinder(model, bucket_bone, (HAND_X, 0), top - 5, top, 6, bucket(), "bucket")
    for x in (HAND_X - 3, HAND_X + 2):
        model.cube(bucket_bone, (x, top, -0.5), (x + 1, top + 1, 0.5), solid("handle"), name="handle")
    model.cube(bucket_bone, (HAND_X - 3, top + 1, -0.5), (HAND_X + 3, top + 2, 0.5), solid("handle"), name="handle")

    # the spade, in the left hand: its stick going forward and down, its blade at the end
    arm_left = model.bones[[b.name for b in model.bones].index("arm_left")]
    spade = model.bone("spade", (-HAND_X, HAND_Y - 0.5, 0), arm_left, rotation=(-35, 0, 0))
    model.cube(spade, (-HAND_X - 0.5, HAND_Y - 1, -9), (-HAND_X + 0.5, HAND_Y, 1), two_tone("stick", "stick_dark"),
               name="stick")
    model.cube(spade, (-HAND_X - 2.5, HAND_Y - 1.25, -14), (-HAND_X + 2.5, HAND_Y - 0.25, -9), blade(), name="blade")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back, an arm forward and down), -x raises
# it; +z raises an arm on the right (+x) and lowers one on the left; positions: -z forward

def swing(length, amount, phase=0.0, axis=0, base=(0, 0, 0)):
    sign = -1 if phase == 0 else 1
    keys = []
    for k, t in enumerate((0, length / 2, length)):
        v = list(base)
        v[axis] += amount * sign * (1 if k % 2 == 0 else -1)
        keys.append((t, v, None if k == 0 else S))
    return keys


def locomotion():
    L = 3.0
    idle = {"length": L, "loop": "loop", "bones": {
        "body": {"scale": [(0, [1, 1, 1], None), (L / 2, [1.02, 1.03, 1.02], S), (L, [1, 1, 1], S)]},
        "arm_right": {"rotation": swing(L, 3, axis=2)},
        "arm_left": {"rotation": swing(L, 3, 0.5, axis=2)},
        "bucket": {"rotation": swing(L, 4)},
        "spade": {"rotation": swing(L / 2, 3, base=(0, 0, 0))},
    }}
    W = 0.5
    h, q = W / 2, W / 4
    walk = {"length": W, "loop": "loop", "sounds": [(0.0, "walk"), (h, "walk")], "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, 0.5, 0], O), (h, [0, 0, 0], I), (3 * q, [0, 0.5, 0], O),
                              (W, [0, 0, 0], I)],
                 "rotation": swing(W, 4, axis=2)},
        "leg_left": {"rotation": swing(W, 32)},
        "leg_right": {"rotation": swing(W, 32, 0.5)},
        "arm_right": {"rotation": swing(W, 12, 0.5)},
        "arm_left": {"rotation": swing(W, 12)},
        "bucket": {"rotation": swing(W, 14)},
    }}
    R = 0.34
    h, q = R / 2, R / 4
    run = {"length": R, "loop": "loop", "sounds": [(0.0, "run"), (h, "run")], "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, 1.2, 0], O), (h, [0, 0, 0], I), (3 * q, [0, 1.2, 0], O),
                              (R, [0, 0, 0], I)],
                 "rotation": [(0, [8, 0, 3], None), (h, [8, 0, -3], S), (R, [8, 0, 3], S)]},
        "leg_left": {"rotation": swing(R, 48)},
        "leg_right": {"rotation": swing(R, 48, 0.5)},
        "arm_right": {"rotation": swing(R, 25, 0.5, base=(0, 0, 15))},
        "arm_left": {"rotation": swing(R, 25, base=(0, 0, -15))},
        "bucket": {"rotation": swing(R, 22)},
    }}
    M = 1.0
    swim = {"length": M, "loop": "loop", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (M / 2, [0, 0.8, 0], S), (M, [0, 0, 0], S)],
                 "rotation": [(0, [12, 0, 0], None)]},
        "leg_left": {"rotation": swing(M, 30, base=(20, 0, 0))},
        "leg_right": {"rotation": swing(M, 30, 0.5, base=(20, 0, 0))},
        "arm_right": {"rotation": swing(M, 30, axis=2, base=(0, 0, 30))},
        "arm_left": {"rotation": swing(M, 30, 0.5, axis=2, base=(0, 0, -30))},
        "bucket": {"rotation": [(0, [0, 0, -20], None)]},
    }}
    return {"animation.model.idle": idle, "animation.model.walk": walk, "animation.model.run": run,
            "animation.model.swim": swim}


def degrease(release=0.5, length=1.2):
    """Dégraissage: the spade raised high behind its head, then slammed down in front of it at `release`, the whole
    sponge leaning into it, squashed by the blow."""
    up = release - 0.25
    return {"length": length, "loop": "once", "bones": {
        "arm_left": {"rotation": [(0, [0, 0, 0], None), (up, [-170, 0, 20], O), (release - 0.08, [-180, 0, 20], None),
                                  (release, [-35, 0, 10], I), (release + 0.3, [-35, 0, 10], None),
                                  (length, [0, 0, 0], S)]},
        "spade": {"rotation": [(0, [0, 0, 0], None), (up, [-20, 0, 0], O), (release, [25, 0, 0], I),
                               (release + 0.3, [25, 0, 0], None), (length, [0, 0, 0], S)]},
        "body": {"rotation": [(0, [0, 0, 0], None), (up, [-12, 0, 0], O), (release, [18, 0, 0], I),
                              (release + 0.3, [14, 0, 0], S), (length, [0, 0, 0], S)],
                 "scale": [(0, [1, 1, 1], None), (up, [0.96, 1.06, 0.96], O), (release, [1.1, 0.9, 1.1], I),
                           (release + 0.15, [1, 1, 1], S)]},
        "arm_right": {"rotation": [(0, [0, 0, 0], None), (up, [0, 0, 15], O), (release, [0, 0, -5], I),
                                   (length, [0, 0, 0], S)]},
        "bucket": {"rotation": [(0, [0, 0, 0], None), (up, [10, 0, 0], O), (release, [-15, 0, 0], I),
                                (release + 0.2, [8, 0, 0], S), (length, [0, 0, 0], S)]},
    }}


def rinse(release=0.8, length=1.6):
    """Rinçage: the spade held straight up and shaken, the bucket swung up and around at `release`, water thrown all
    around."""
    up = 0.35
    shake = [release - 0.3, release - 0.2, release - 0.1, release]
    return {"length": length, "loop": "once", "bones": {
        "arm_left": {"rotation": [(0, [0, 0, 0], None), (up, [-160, 0, 10], O)]
                     + fam.shiver([-160, 0, 10], shake, 12, axis=2)
                     + [(length - 0.3, [-160, 0, 10], S), (length, [0, 0, 0], S)]},
        # straight up, the arm raised beside its head
        "spade": {"rotation": [(0, [0, 0, 0], None), (up, [30, 0, 0], O), (length - 0.3, [30, 0, 0], None),
                               (length, [0, 0, 0], S)]},
        # the bucket swung out to its side, tipped: the water thrown around
        "arm_right": {"rotation": [(0, [0, 0, 0], None), (release - 0.3, [0, 0, -10], O), (release, [0, 0, 75], I),
                                   (release + 0.25, [0, 0, 60], S), (length, [0, 0, 0], S)]},
        "bucket": {"rotation": [(0, [0, 0, 0], None), (release - 0.3, [0, 0, 10], O), (release, [0, 0, 70], I),
                                (release + 0.25, [0, 0, 55], S), (length, [0, 0, 0], S)]},
        "body": {"rotation": [(0, [0, 0, 0], None), (up, [-6, 0, 0], O), (release - 0.3, [-6, 0, 4], S),
                              (release, [-4, 0, -8], I), (length, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (release - 0.1, [0, 0, 0], None), (release + 0.05, [0, 1.5, 0], O),
                              (release + 0.25, [0, 0, 0], I)]},
    }}


def regenerate(release=0.7, length=1.3):
    """Régénération Spontanée: it squeezes itself, water dripping, then springs back up with a hop at `release`."""
    squeeze = release - 0.3
    return {"length": length, "loop": "once", "bones": {
        "body": {"scale": [(0, [1, 1, 1], None), (squeeze, [1.16, 0.78, 1.16], O),
                           (release - 0.1, [1.18, 0.75, 1.18], None), (release, [0.9, 1.18, 0.9], I),
                           (release + 0.2, [1.05, 0.95, 1.05], S), (release + 0.4, [1, 1, 1], S)],
                 "position": [(0, [0, 0, 0], None), (release - 0.1, [0, 0, 0], None), (release + 0.1, [0, 4, 0], O),
                              (release + 0.3, [0, 0, 0], I)]},
        "arm_right": {"rotation": [(0, [0, 0, 0], None), (squeeze, [0, 0, -40], O), (release, [0, 0, 70], I),
                                   (release + 0.4, [0, 0, 0], S)]},
        "arm_left": {"rotation": [(0, [0, 0, 0], None), (squeeze, [0, 0, 40], O), (release, [0, 0, -70], I),
                                  (release + 0.4, [0, 0, 0], S)]},
        "leg_left": {"rotation": [(0, [0, 0, 0], None), (release, [0, 0, 0], None), (release + 0.1, [25, 0, -10], O),
                                  (release + 0.3, [0, 0, 0], I)]},
        "leg_right": {"rotation": [(0, [0, 0, 0], None), (release, [0, 0, 0], None), (release + 0.1, [25, 0, 10], O),
                                   (release + 0.3, [0, 0, 0], I)]},
    }}


def soak(length=3.0):
    """Imbibition, before its Essorage: arms spread, it swells with the water it soaks up, trembling at the end, and
    stays swollen until it wrings itself out."""
    full = [1.3, 1.22, 1.3]
    return {"length": length, "loop": "hold", "bones": {
        "body": {"scale": [(0, [1, 1, 1], None), (length - 0.4, full, O), (length, full, None)],
                 "rotation": [(0, [0, 0, 0], None), (length - 0.9, [-4, 0, 0], O)]
                 + fam.shiver([-4, 0, 0], [length - 0.75, length - 0.6, length - 0.45, length - 0.3, length - 0.15], 4)
                 + [(length, [-4, 0, 0], S)]},
        "arm_right": {"rotation": [(0, [0, 0, 0], None), (0.6, [0, 0, 55], O)]},
        "arm_left": {"rotation": [(0, [0, 0, 0], None), (0.6, [0, 0, -55], O)]},
        "bucket": {"rotation": [(0, [0, 0, 0], None), (0.6, [0, 0, -40], O)]},
        "spade": {"rotation": [(0, [0, 0, 0], None), (0.6, [-20, 0, 0], O)]},
    }}


def wring(release=0.2, length=0.8):
    """Essorage: it twists itself like a cloth being wrung, the water bursting out of it at `release`, and stays
    there wrung out: shrunk, arms hanging."""
    dry = [0.82, 0.8, 0.82]
    return {"length": length, "loop": "hold", "bones": {
        "body": {"scale": [(0, [1.3, 1.22, 1.3], None), (release, [0.8, 1.12, 0.8], I), (length, dry, S)],
                 "rotation": [(0, [-4, 0, 0], None), (release, [0, 60, 0], I), (release + 0.2, [0, -25, 0], S),
                              (length, [8, -10, 0], S)]},
        "arm_right": {"rotation": [(0, [0, 0, 55], None), (release, [0, 0, 130], I), (length, [15, 0, -8], S)]},
        "arm_left": {"rotation": [(0, [0, 0, -55], None), (release, [0, 0, -130], I), (length, [15, 0, 8], S)]},
        "bucket": {"rotation": [(0, [0, 0, -40], None), (release, [0, 0, -120], I), (length, [0, 0, 0], S)]},
        "spade": {"rotation": [(0, [-20, 0, 0], None), (length, [25, 0, 0], S)]},
    }}


def recover(length=0.6):
    """Back from wrung out: it puffs up again, a little bounce."""
    return {"length": length, "loop": "once", "bones": {
        "body": {"scale": [(0, [0.82, 0.8, 0.82], None), (0.35, [1.06, 1.08, 1.06], O), (length, [1, 1, 1], S)],
                 "rotation": [(0, [8, -10, 0], None), (0.35, [-4, 0, 0], O), (length, [0, 0, 0], S)]},
        "arm_right": {"rotation": [(0, [15, 0, -8], None), (length, [0, 0, 0], S)]},
        "arm_left": {"rotation": [(0, [15, 0, 8], None), (length, [0, 0, 0], S)]},
        "spade": {"rotation": [(0, [25, 0, 0], None), (length, [0, 0, 0], S)]},
    }}


def spring_out(pop=0.35, length=2.4):
    """Its entrance: squashed flat under the ground, it springs out of it at `pop`, lands squashed, shakes the water
    off itself like a wet dog, then shows off its bucket and its spade, puffed up, and comes back to rest."""
    land, shake, show = pop + 0.2, pop + 0.6, pop + 1.35
    return {"length": length, "loop": "once", "bones": {
        "sponge_mob": {"position": [(0, [0, -14, 0], None), (pop - 0.1, [0, -14, 0], None), (pop, [0, 6, 0], O),
                                    (land, [0, 0, 0], I)],
                       "scale": [(0, [1.2, 0.5, 1.2], None), (pop - 0.1, [1.25, 0.45, 1.25], S), (pop, [0.85, 1.25, 0.85], O),
                                 (land, [1.2, 0.8, 1.2], I), (land + 0.15, [0.95, 1.06, 0.95], S), (land + 0.3, [1, 1, 1], S)]},
        "body": {"rotation": [(0, [0, 0, 0], None), (shake, [0, 0, 0], None)]
                 + fam.shiver([0, 0, 0], [shake + 0.08 * (k + 1) for k in range(7)], 25, axis=1)
                 + [(shake + 0.7, [0, 0, 0], S)],
                 "scale": [(0, [1, 1, 1], None), (show - 0.1, [1, 1, 1], None), (show + 0.15, [1.08, 1.1, 1.08], O),
                           (length - 0.2, [1.06, 1.08, 1.06], None), (length, [1, 1, 1], S)]},
        "arm_right": {"rotation": [(0, [0, 0, -20], None), (land, [0, 0, -20], None), (shake, [0, 0, 40], S)]
                      + fam.shiver([0, 0, 40], [shake + 0.08 * (k + 1) for k in range(7)], 15)
                      + [(show, [0, 0, 130], O), (length - 0.25, [0, 0, 125], None), (length, [0, 0, 0], S)]},
        "arm_left": {"rotation": [(0, [0, 0, 20], None), (land, [0, 0, 20], None), (shake, [0, 0, -40], S)]
                     + fam.shiver([0, 0, -40], [shake + 0.08 * (k + 1) for k in range(7)], 15)
                     + [(show, [0, 0, -130], O), (length - 0.25, [0, 0, -125], None), (length, [0, 0, 0], S)]},
        # hanging down from the raised hand
        "bucket": {"rotation": [(0, [0, 0, 0], None), (shake, [0, 0, -30], S), (show, [0, 0, -125], O),
                                (length - 0.25, [0, 0, -120], None), (length, [0, 0, 0], S)]},
        "spade": {"rotation": [(0, [0, 0, 0], None), (show, [-30, 0, 0], O), (length - 0.25, [-30, 0, 0], None),
                               (length, [0, 0, 0], S)]},
        "leg_left": {"rotation": [(0, [0, 0, 0], None), (pop, [25, 0, -10], O), (land, [0, 0, 0], I)]},
        "leg_right": {"rotation": [(0, [0, 0, 0], None), (pop, [25, 0, 10], O), (land, [0, 0, 0], I)]},
    }}


# the times of the spells in their animations: the entity casts them 2 ticks later, see SpongeMobEntity
DEGREASE_RELEASE = 0.5
RINSE_RELEASE = 0.8
REGENERATE_RELEASE = 0.7
WRING_RELEASE = 0.2


def animations():
    anims = locomotion()
    anims["animation.model.attack"] = degrease(DEGREASE_RELEASE)
    anims["animation.model.cast"] = rinse(RINSE_RELEASE)
    anims["animation.model.heal"] = regenerate(REGENERATE_RELEASE)
    anims["animation.model.soak"] = soak()
    anims["animation.model.wring"] = wring(WRING_RELEASE)
    anims["animation.model.recover"] = recover()
    anims["animation.model.spawn"] = spring_out()
    poses = [("animation.model.attack", DEGREASE_RELEASE - 0.1), ("animation.model.attack", DEGREASE_RELEASE),
             ("animation.model.cast", RINSE_RELEASE), ("animation.model.heal", REGENERATE_RELEASE - 0.15),
             ("animation.model.soak", 2.9), ("animation.model.wring", WRING_RELEASE), ("animation.model.wring", 0.8),
             ("animation.model.recover", 0.35), ("animation.model.spawn", 0.1), ("animation.model.spawn", 0.35),
             ("animation.model.spawn", 1.1), ("animation.model.spawn", 1.9)]
    return anims, poses


def main():
    model = sponge_mob()
    anims, poses = animations()
    fam.finish(model, anims, "sponge_mob", "mob_l_eponge", 128, 12, (2, 2.2, (0, 0.8, 0)), (2, 2.2, 0.8),
               attack_poses=poses)


if __name__ == "__main__":
    main()
