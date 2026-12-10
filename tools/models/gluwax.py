"""
The gluwax (Céglumen of Dofus 3, monster 3944, bone 3061, look 105 %), a Vilinsekt of the Cache de Kankreblath, made
after the Dofus 3 sprites (dofus-tools/monstres/cache_de_kankreblath/ceglumen) in the style of the crooket
(crooket.py, whose shapes, paints, gait and runner it uses): one texel per unit, box UV, restrained colors lit from
above.

A stocky armored bug: a big round dark brown belly on two stubby clawed legs, layered brown-grey plates down its back
under a domed shell, a beige-brown helmet with a pale hexagon on its top; under its brim, half-closed grumpy eyes, puffy
cheeks and a pink puckered snout; two antennae. Four thin arms: on its left the two of them hold a long cotton swab
upright (a cream stick, a white cotton bud at each end, the top one smeared with orange-yellow ear wax), on its right
the lower one rests its claw on its belly, the upper one leans on its shell.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/gluwax.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/gluwax.png
- src/client/resources/assets/dofuscraft/geckolib/animations/gluwax.animation.json: idle, walk, run, attack (Attrape
  coton-tige: twirls the swab over its head like a rotor, harpoons it forward and pulls it back), cast (Badigeonnage
  de cérumen: flips the swab over and smears its waxy end on the ground in front of itself) and strike (Coup de
  coton-tige, not in Dofus: lifts the swab over its head and brings it down in front of itself, waxy end first); see
  RELEASES for when their spells leave
- <models folder>/gluwax.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/gluwax.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import crooket as ck
import gobball_family as fam
import model_kit as kit
import pichons as pc
from crooket import keys, limb, lit, once, swing
from gobball_family import I, O, S, cell, noise, rgb

GLUWAX = {**ck.EYE_FACE, **{
    "hex_light": rgb("#e6dab0"), "hex": rgb("#d3c68d"), "hex_rim": rgb("#a8986c"),
    "shell_top": rgb("#8c7b59"), "shell_light": rgb("#76674b"), "shell": rgb("#62563f"), "shell_back": rgb("#4f4535"),
    "shell_under": rgb("#29231b"), "shell_rim": rgb("#7d6e50"), "dent": rgb("#1c1812"),
    "body_light": rgb("#4e4236"), "body": rgb("#2e2720"), "body_edge": rgb("#43372d"), "body_line": rgb("#17130f"),
    "body_dark": rgb("#110f0d"),
    "face": rgb("#3f342b"), "face_light": rgb("#4f4236"), "face_dark": rgb("#221c17"), "lid": rgb("#120f0d"),
    "eye": rgb("#eeedea"), "eye_light": rgb("#ffffff"),
    "pink_light": rgb("#f8c6de"), "pink": rgb("#f1a8cd"), "pink_dark": rgb("#cc8aab"), "slit": rgb("#4a1c30"),
    "limb_light": rgb("#5c4c3d"), "limb": rgb("#42362e"), "limb_dark": rgb("#2a241c"), "claw": rgb("#6a5846"),
    "stick_light": rgb("#f6f0d6"), "stick": rgb("#e8dcb0"), "stick_dark": rgb("#c9b77c"),
    "cotton_light": rgb("#ffffff"), "cotton": rgb("#e9eef0"), "cotton_shade": rgb("#d3d4e2"), "fuzz": rgb("#a2a2b2"),
    "wax_light": rgb("#f6eeb4"), "wax_yellow": rgb("#e8b20c"), "wax": rgb("#cf8608"), "wax_dark": rgb("#ad6206"),
}}


def stick(p):
    """The stick of the swab: cream, lit from above."""
    return lit(p["stick_light"], p["stick"], p["stick_dark"])


def cotton(p, wax_from=None, seed=7):
    """A bud of cotton: white, lit on top, lavender in its shadow below and behind, a few grey fuzz texels on its
    sides; above the height `wax_from` smeared with ear wax in blobs of orange, yellow and cream."""

    def paint(ctx):
        x, y, z = cell(ctx)
        n = ctx.normal
        if wax_from is not None and ctx.model[1] > wax_from + noise(x, 0, z, seed) * 1.5:
            blob = noise(x // 2, y // 2, z // 2, seed + 1)
            if n[1] < -0.5:
                return p["wax_dark"]
            if blob < 0.3:
                return p["wax_light"]
            if blob < 0.65:
                return p["wax_yellow"]
            return p["wax"] if n[1] < 0.5 else p["wax_yellow"]
        if n[1] > 0.5:
            return p["cotton_light"]
        if n[1] < -0.5 or ctx.model[1] < ctx.cube.params.get("shade_below", -99):
            return p["cotton_shade"]
        if noise(x, y, z, seed + 2) > 0.93:
            return p["fuzz"]
        return p["cotton"] if n[2] < 0.5 else p["cotton_shade"]

    return paint


def wax_blob(p):
    return lit(p["wax_yellow"], p["wax"], p["wax_dark"])


def gluwax():
    p = GLUWAX
    model = kit.Model("gluwax")
    root = model.bone("gluwax", (0, 0, 0))
    limbs = ck.limb_paint(p)
    tips = lit(p["claw"], p["limb"], p["limb_dark"])
    # two stubby legs under its belly, clawed feet
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 4
        bone = model.bone(bone_name, (x, 3, -0.5), root)
        model.cube(bone, (x - 1.5, 1, -2), (x + 1.5, 3, 1), limbs, name=bone_name)
        model.cube(bone, (x - 2, 0, -3), (x + 2, 1, 1), ck.pattern(
            {"c": p["claw"], "l": p["limb"]}, ["clcl" if side < 0 else "lclc"], lit(p["limb_light"], p["limb"],
                                                                                   p["limb_dark"])), name="foot")

    body = model.bone("body", (0, 3, 0), root)
    pc.rounded(model, body, (0, 8, -1.5), (15, 12, 13), ck.belly(p, 6, 2), power=2.3, name="belly")
    # the layered plates down its back, under the domed shell with its hexagon
    plates = ck.shell(p, crest=0, light_from=None)
    ck.slab(model, body, (0, 5, 2.5), (14, 4, 10), plates, power=2.4, name="plate")
    ck.slab(model, body, (0, 9, 2.5), (16, 4, 11), plates, power=2.4, name="plate")
    ck.slab(model, body, (0, 13, 2.5), (17, 4, 12), plates, power=2.4, name="plate")
    ck.dome(model, body, (0, 14.5, 3), (16, 7, 11),
            ck.shell(p, (0, 4), 2.4, dents=((-7.5, 17.5, 2), (-6.5, 16.5, 4.5), (7, 16.5, 5))), power=2.8,
            name="back_shell")

    head = model.bone("head", (0, 14, -3), body)
    # grumpy half-closed eyes under the brim: a black lid over a white crescent
    eyes = ck.mirrored({(-5, 15): "lid", (-4, 15): "lid", (-3, 15): "lid", (-5, 14): "lid", (-4, 14): "eye",
                        (-3, 14): "eye_light", (-2, 14): "lid"})
    face = lit(p["face_light"], p["face"], p["face_dark"])
    pc.rounded(model, head, (0, 13, -4.5), (12, 8, 8), ck.features(face, eyes, p), power=2.6, name="face")
    for side in (-1, 1):
        pc.rounded(model, head, (side * 3, 11.5, -8), (5, 4, 3), face, power=2.2, name="cheek")
    mouth = model.bone("mouth", (0, 12, -9), head)
    model.cube(mouth, (-1.5, 10.5, -10.5), (1.5, 14.5, -8.5), ck.pattern(
        {"P": p["pink"], "p": p["pink_dark"], "L": p["pink_light"], "S": p["slit"]}, ["pLp", "PSP", "PSP", "pPp"],
        lit(p["pink_light"], p["pink"], p["pink_dark"])), name="snout")
    helmet = ck.shell(p, (0, -4), 2.2, dents=((-6.5, 18.5, -6), (-5.5, 19.5, -7.5)))
    pc.rounded(model, head, (0, 16.5, -3.5), (15, 1, 12), helmet, power=2.6, name="brim", bottom=16, top=17)
    ck.dome(model, head, (0, 17, -3.5), (13, 5, 10), helmet, power=2.8, name="helmet", rim=False)
    for bone_name, side in (("antenna_left", -1), ("antenna_right", 1)):
        base = (side * 1.5, 21, -5.5)
        bone = model.bone(bone_name, base, head)
        end = limb(model, bone, [base, (side * 2, 25.5, -6.5), (side * 3, 29.5, -6)], limbs, name=bone_name)
        model.cube(bone, tuple(end - (0.5, 0.5, 0.5)), tuple(end + (0.5, 0.5, 0.5)), tips, name="antenna_tip")

    # its left: two arms holding the swab upright
    arm_left = model.bone("arm_left", (-6.5, 14, -3.5), body)
    limb(model, arm_left, [(-6.5, 15.5, -3), (-9.5, 18.5, -3.5), (-11, 18, -4.5)], limbs, name="arm")
    limb(model, arm_left, [(-6.5, 11.5, -4.5), (-9.5, 10.5, -6), (-11, 12.5, -5)], limbs, name="arm")
    ck.fist(model, arm_left, (-12, 18, -4.5), tips)
    ck.fist(model, arm_left, (-12, 12.5, -4.5), tips)
    # the swab: held by the arms but its own bone, so that it can twirl free of them
    swab = model.bone("swab", (-12, 20, -4.5), body)
    model.cube(swab, (-12.5, 8, -5), (-11.5, 32, -4), stick(p), name="stick")
    pc.rounded(model, swab, (-12, 5, -4.5), (5, 7, 5), cotton(p), power=2.2, name="cotton", shade_below=3.5)
    pc.rounded(model, swab, (-12, 34.5, -4.5), (5, 7, 5), cotton(p, wax_from=35.5), power=2.2, name="cotton_wax",
               shade_below=33)
    model.cube(swab, (-13.5, 37, -6), (-11.5, 39, -4), wax_blob(p), name="wax")
    model.cube(swab, (-12, 36, -5), (-10, 38, -3), lit(p["wax_light"], p["wax_yellow"], p["wax"]), name="wax")

    # its right: the lower claw on its belly, the upper one leaning on its shell
    arm_right = model.bone("arm_right", (6.5, 12, -3.5), body)
    wrist = limb(model, arm_right, [(6.5, 12, -3.5), (9.5, 9.5, -4.5), (7, 6.5, -6.5)], limbs, name="arm")
    ck.fist(model, arm_right, wrist, tips, size=(2, 2, 2))
    upper = model.bone("arm_right_upper", (6.5, 15.5, -1), body)
    wrist = limb(model, upper, [(6.5, 15.5, -1), (10, 18, -1), (8.5, 21, 0)], limbs, name="arm")
    ck.claw(model, upper, wrist, limbs, tips, up=(-0.5, 1, 0.2), spread=30)
    return model


# --- animations -------------------------------------------------------------------------------------------------------

RELEASES = {"gluwax": {"attack": (0.55, 1.2), "cast": (0.6, 1.3), "strike": (0.5, 1.0)}}


def cotton_bud_catch(model, release, length):
    """Attrape coton-tige, like its AnimAttaque0 in Dofus: lifts the swab over its head, lays it flat and twirls it
    like a rotor, then harpoons it forward at `release`, its waxy end first, and pulls it back toward itself (its
    target pulled in), and stands it up again."""
    up, spun, pulled = 0.1, release - 0.1, release + 0.3
    return once(model, length, {
        # two turns while it twirls, the same as none: back to 0 at once
        "swab": {"rotation": [(0, [0, 0, 0], None), (up, [90, 0, 0], O), (spun, [90, 720, 0], None),
                              (spun + 0.001, [90, 0, 0], None), (pulled, [90, 0, 0], None),
                              (length - 0.05, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (up, [-12, 3.5, 2.5], O), (spun, [-12, 3.5, 2.5], None),
                              (release, [-1, -6, -10], I), (release + 0.08, [-1, -6, -9], S), (pulled, [-1, -5, -1.5], S),
                              (length - 0.05, [0, 0, 0], S)]},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, -55]), (spun, [0, 0, -60]), (release, [-10, 55, 10]),
                                      (pulled, [0, 15, 0]), (length, [0, 0, 0])),
                     "position": keys((0, [0, 0, 0]), (up, [0, 1, 0]), (release, [0, -1, -4]), (pulled, [0, 0, 1]),
                                      (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, 70]), (spun, [0, 0, 75]), (release, [-10, -45, 10]),
                                       (pulled, [0, -10, 0]), (length, [0, 0, 0]))},
        "arm_right_upper": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, 40]), (spun, [0, 0, 45]), (release, [10, 0, 0]),
                                             (length, [0, 0, 0]))},
        "body": {"rotation": [(0, [0, 0, 0], None), (up, [-6, 0, 0], O)]
                 + fam.shiver([-6, 0, 0], [up + 0.09, up + 0.18, up + 0.27], 2)
                 + [(release, [14, 15, 0], I), (release + 0.08, [12, 12, 0], S), (pulled, [-10, -5, 0], S),
                    (length, [0, 0, 0], S)],
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.8, 0]), (spun, [0, 0.8, 0]), (release, [0, -0.6, -1.5]),
                                  (pulled, [0, 0, 1]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-15, 0, 0]), (spun, [-15, 0, 0]), (release, [10, 0, 0]),
                                  (pulled, [-5, 0, 0]), (length, [0, 0, 0]))},
        # the antennae laid back out of the way of the rotor
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (up, [-75, 0, -20]), (spun, [-75, 0, -20]),
                                          (release, [10, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (up, [-75, 0, 20]), (spun, [-75, 0, 20]),
                                           (release, [10, 0, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (spun, [0, 0, 0]), (release, [-25, 0, 0]), (pulled, [5, 0, 0]),
                                      (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (spun, [0, 0, 0]), (release, [15, 0, 0]), (pulled, [-5, 0, 0]),
                                       (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.1, 1.1, 1.2]), (release, [0.8, 0.8, 1.3]), (length, [1, 1, 1]))},
    })


def smear_wax(model, release, length):
    """Badigeonnage de cérumen, like its AnimAttaque1 in Dofus: flips the swab over, its waxy end coming forward and
    down, lowers it to the ground in front of itself at `release`, smears it there to and fro, and flips it back up."""
    over, done = release - 0.3, release + 0.35
    low = [-2, -2.5, 0]
    strokes = [release + 0.1, release + 0.2, release + 0.3]
    return once(model, length, {
        "swab": {"rotation": [(0, [0, 0, 0], None), (over, [95, 0, 10], O), (release, [125, 0, 20], I),
                              (strokes[0], [125, 12, 20], S), (strokes[1], [125, -12, 20], S), (strokes[2], [125, 8, 20], S),
                              (done, [125, 0, 20], S), (length, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (over, [-1, 1, 0], O), (release, low, I),
                              (strokes[0], [low[0] - 1.5, low[1], low[2] - 0.5], S),
                              (strokes[1], [low[0] + 1.5, low[1], low[2]], S),
                              (strokes[2], [low[0] - 1, low[1], low[2] - 0.5], S),
                              (done, [low[0], low[1] + 0.5, low[2]], S), (length, [0, 0, 0], S)]},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (over, [-20, 20, 0]), (release, [10, 40, 20]),
                                      (strokes[1], [10, 50, 20]), (done, [10, 40, 20]), (length, [0, 0, 0])),
                     "position": keys((0, [0, 0, 0]), (release, [0, -1, -2]), (done, [0, -1, -2]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (over, [0, 0, 20]), (release, [10, -35, -10]),
                                       (done, [10, -35, -10]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (over, [-6, -6, 0]), (release, [14, 8, 0]), (strokes[1], [14, 4, 0]),
                                  (done, [12, 8, 0]), (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (over, [0, 0.5, 0]), (release, [0, -1, -1]), (done, [0, -1, -1]),
                                  (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (over, [-10, 0, 0]), (release, [14, 0, 0]), (done, [12, 0, 0]),
                                  (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (over, [1.15, 1.15, 1.2]), (release, [0.85, 0.85, 1.3]),
                                (length, [1, 1, 1]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (over, [-15, 0, 0]), (release, [20, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (over, [-15, 0, 0]), (release, [20, 0, 0]),
                                           (length, [0, 0, 0]))},
    })


def cotton_bud_blow(model, release, length):
    """Coup de coton-tige, not in Dofus, its gesture the one of the start of its AnimAttaque1: lifts the swab over its
    head, its waxy end tipped back, leaning back with it, holds it there a moment, then brings it down in front of
    itself at `release`, waxy end first, at the height of a player at its feet, bounces off and stands it up again."""
    up, drawn, bounce, hold = 0.3, release - 0.1, release + 0.06, release + 0.22
    return once(model, length, {
        "swab": {"rotation": [(0, [0, 0, 0], None), (up, [-35, 0, 0], O), (drawn, [-42, 0, 0], S),
                              (release, [68, 0, 0], I), (bounce, [58, 0, 0], O), (hold, [62, 0, 0], S),
                              (length - 0.05, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (up, [-6, 5, 3], O), (drawn, [-6, 5.5, 3.5], S),
                              (release, [-6, -1, -6], I), (bounce, [-6, -0.5, -5.5], O), (hold, [-6, -0.5, -5.5], S),
                              (length - 0.05, [0, 0, 0], S)]},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, -50]), (drawn, [-35, 0, -55]), (release, [30, 20, 10]),
                                      (hold, [25, 15, 5]), (length, [0, 0, 0])),
                     "position": keys((0, [0, 0, 0]), (up, [0, 1, 1]), (release, [0, -1, -3]), (hold, [0, -1, -2.5]),
                                      (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [-10, 0, 30]), (release, [15, -20, 0]), (length, [0, 0, 0]))},
        "arm_right_upper": {"rotation": keys((0, [0, 0, 0]), (up, [-20, 0, 25]), (release, [10, 0, -5]),
                                             (length, [0, 0, 0]))},
        "body": {"rotation": [(0, [0, 0, 0], None), (up, [-8, -10, 0], O), (drawn, [-10, -12, 0], S),
                              (release, [16, 8, 0], I), (bounce, [13, 6, 0], O), (hold, [14, 6, 0], S),
                              (length, [0, 0, 0], S)],
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.6, 1]), (drawn, [0, 0.8, 1.2]), (release, [0, -0.8, -1.5]),
                                  (hold, [0, -0.6, -1.2]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-12, 0, 0]), (drawn, [-14, 0, 0]), (release, [12, 0, 0]),
                                  (hold, [10, 0, 0]), (length, [0, 0, 0]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, -10]), (release, [20, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, 10]), (release, [20, 0, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (up, [8, 0, 0]), (release, [-20, 0, 0]), (hold, [-18, 0, 0]),
                                      (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (up, [-6, 0, 0]), (release, [12, 0, 0]), (hold, [10, 0, 0]),
                                       (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.1, 1.1, 1.2]), (release, [0.85, 0.85, 1.3]), (length, [1, 1, 1]))},
    })


def animations(model):
    attack_release, attack_length = RELEASES["gluwax"]["attack"]
    cast_release, cast_length = RELEASES["gluwax"]["cast"]
    strike_release, strike_length = RELEASES["gluwax"]["strike"]
    anims = {
        "animation.model.idle": ck.idle(model, extra={
            "swab": {"rotation": swing(3.0, 1.5, axis=2)},
            "arm_right": {"rotation": [(0, [0, 0, 0], None), (1.2, [0, 0, 0], None), (1.3, [-8, 0, 0], S),
                                       (1.4, [0, 0, 0], S), (1.5, [-8, 0, 0], S), (1.6, [0, 0, 0], S)]}}),
        "animation.model.walk": ck.gait(model, 0.55, 25, 0.6, 12, sway=4, still=("arm_left",)),
        "animation.model.run": ck.gait(model, 0.36, 40, 1.2, 20, lean=10, sound="run", sway=5, nod=5,
                                       still=("arm_left",)),
        "animation.model.attack": cotton_bud_catch(model, attack_release, attack_length),
        "animation.model.cast": smear_wax(model, cast_release, cast_length),
        "animation.model.strike": cotton_bud_blow(model, strike_release, strike_length),
    }
    shots = [("animation.model.walk", 0.0, "walk"),
             ("animation.model.attack", 0.28, "attack: twirl"),
             ("animation.model.attack", attack_release, "attack: release"),
             ("animation.model.attack", attack_release + 0.3, "attack: pulled back"),
             ("animation.model.cast", cast_release - 0.3, "cast: flipping over"),
             ("animation.model.cast", cast_release, "cast: release"),
             ("animation.model.strike", strike_release - 0.1, "strike: lifted"),
             ("animation.model.strike", strike_release, "strike: release")]
    return anims, shots


def report_swab(model, anims):
    for key in ("attack", "cast", "strike"):
        release = RELEASES["gluwax"][key][0]
        x, y, z = ck.tip(model, anims, f"animation.model.{key}", release, ("cotton_wax", "wax"))
        print(f"  swab tip (waxy end) at the {key} release ({release} s): x {x:.2f}, y {y:.2f}, z {z:.2f} blocks "
              "(x to its right, y up, z forward, from its feet)")


def main():
    ck.run("gluwax", gluwax, animations, "ceglumen", 9, texture_width=256, report=report_swab)


if __name__ == "__main__":
    main()
