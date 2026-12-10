"""
A simple roarcher (Cafarcher of Dofus 3), in the Minecraft style of the gobball and the piwi: few big boxes, a face
painted flat on the front of the head, box UV, one texel per unit. Same size, animations and releases as the detailed one
(roarcher.py), whose animations it plays with fewer bones.

What makes it a roarcher: a flat dark red helmet over a black face with two sly white eyes, a cream scarf across its
body, its big bow (a bent paperclip, a cream band for its string), a toothpick like a spear and a bundle of others on its
back, two antennae. The arrow on its bow is the bone "arrow", hidden (scaled to 0) but in its shot, as in the detailed one.

This file also holds what the simple Vilinsekts share: their shells, their antennae, and their arms, of one bone each
that aims at what the hand of the detailed one holds (follow()).

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/roarcher_simple.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/roarcher_simple.png
- src/client/resources/assets/dofuscraft/geckolib/animations/roarcher_simple.animation.json: idle, walk, run, attack and
  cast (see roarcher.RELEASES for when their spells leave)
- <models folder>/roarcher_simple.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/roarcher_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import roarcher as detailed
import sacarid as sc
from boar_simple import soft
from gobball_family import rgb

# (boar_simple set the sprites of the forest)
fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/cache_de_kankreblath")

PALETTE = dict(detailed.ROACH, **{
    "chitin_light": rgb("#423629"), "chitin": rgb("#2f271e"), "chitin_patch": rgb("#292219"), "chitin_dark": rgb("#1f1913"),
    "face": rgb("#211b15"), "limb_light": rgb("#4a3c30"), "limb": rgb("#352b21"), "limb_dark": rgb("#241d16"),
    "red_light": rgb("#952e1e"), "red_light_patch": rgb("#8a281a"), "red": rgb("#701d13"), "red_patch": rgb("#661910"),
    "red_dark": rgb("#47110b"),
})


# --- what the simple Vilinsekts share -----------------------------------------------------------------------------

def shell(p, name, rim=1):
    """A shell of the color `name`: light on top, its own color in soft patches on its sides, its lowest `rim` rows and
    its underside dark. Reads name_light, name_light_patch, name, name_patch and name_dark in the palette."""
    top, side = soft(p[f"{name}_light"], p[f"{name}_light_patch"], 3), soft(p[name], p[f"{name}_patch"], 5)

    def paint(ctx):
        if ctx.normal[1] > 0.5:
            return top(ctx)
        if ctx.normal[1] < -0.5 or ctx.local[1] < ctx.cube.frm[1] + rim:
            return p[f"{name}_dark"]
        return side(ctx)

    return paint


def chitin(p):
    """The black body: two close tones in patches, dark underneath and low down."""
    side = soft(p["chitin"], p["chitin_patch"], 9)

    def paint(ctx):
        if ctx.normal[1] > 0.5:
            return p["chitin_light"]
        return p["chitin_dark"] if ctx.normal[1] < -0.5 or ctx.model[1] < 1 else side(ctx)

    return paint


def limb(p):
    """Its arms and its antennae: lit on top, dark below."""
    return fp.lit(p["limb_light"], p["limb"], p["limb_dark"])


def legs(model, body, p, x, y, z0, z1, width=3):
    """Two boxes for legs, under the body, their pivots at their tops."""
    for name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(name, (side * x, y, (z0 + z1) / 2), body)
        model.cube(bone, (side * x - width / 2, 0, z0), (side * x + width / 2, y, z1), chitin(p), name=name)


def antennae(model, head, p, x, y, z, lower=5, upper=5):
    """Two antennae standing on the head, their upper half bent outward."""
    for name, side in (("antenna_left", -1), ("antenna_right", 1)):
        bone = model.bone(name, (side * x, y, z), head)
        model.cube(bone, (side * x - 0.5, y, z - 0.5), (side * x + 0.5, y + lower, z + 0.5), limb(p), name="antenna")
        model.cube(bone, (side * x - 0.5, y + lower - 0.5, z - 0.5), (side * x + 0.5, y + lower - 0.5 + upper, z + 0.5),
                   limb(p), rotation=(0, 0, -side * 45), origin=(side * x, y + lower - 0.5, z), name="antenna_tip")


@dataclass
class Arm:
    """An arm of one bone, from its shoulder, inside the body, to the middle of its fist."""
    shoulder: np.ndarray
    hand: np.ndarray


def arm(model, body, name, points, p, fist=(2, 2, 2)):
    """Adds an arm (the bone `name`) through `points`, its shoulder, its elbow if it has one, the middle of its fist:
    thin boxes, each along one axis, and the block of its fist (None: the weapon it never lets go of has it)."""
    points = [np.array(point, dtype=float) for point in points]
    half = np.array(fist or (0, 0, 0)) / 2
    bone = model.bone(name, tuple(points[0]), body)
    for k, (a, b) in enumerate(zip(points, points[1:])):
        way = np.sign(np.round(b - a, 6))
        across = np.where(way == 0, 0.5, 0)
        a, b = a + way * (0.5 if k else 0), b - way * half if k == len(points) - 2 else b + way * 0.5
        # a hair thinner than one texel, not to flicker with the string of a bow it passes
        model.cube(bone, tuple(np.minimum(a, b) - across), tuple(np.maximum(a, b) + across), limb(p), inflate=-0.04, name=name)
    if fist:
        model.cube(bone, tuple(points[-1] - half), tuple(points[-1] + half), limb(p), name="fist")
    return Arm(points[0], points[-1])


def aim(anim, bone, arm_, targets, posed, posed_anim):
    """The keyframes of an arm, turned and stretched to put its fist on a point at each of the targets (time, a function
    of the bone matrices giving the point or None at rest, easing), the bones posed by an animation of a model."""
    rest = arm_.hand - arm_.shoulder
    # stretched along itself if it is straight, else as a whole
    along = np.abs(rest) > 1e-6 if np.count_nonzero(np.abs(rest) > 1e-6) == 1 else np.array([True] * 3)
    rotation, scale, turn = [], [], None
    for t, target, easing in targets:
        stretch = 1.0
        if target is None:
            turn = [0, 0, 0]
        else:
            mats = detailed.pose_at(posed, posed_anim, t)
            reach = detailed.to_parent(posed, mats, bone, target(mats)) - arm_.shoulder
            turn = detailed.euler_anim(detailed.rotation_between(rest, reach), turn)
            stretch = np.linalg.norm(reach) / np.linalg.norm(rest)
        rotation.append((t, turn, easing))
        scale.append((t, [round(float(v), 3) for v in np.where(along, stretch, 1)], easing))
    anim["bones"][bone] = {"rotation": rotation, "scale": scale}


def follow(anims, arms, other, other_anims, grips=None):
    """The keyframes of the arms, from those of the arms of two bones of the detailed model: at each of them the arm
    aims at the hand of the detailed one; at rest when that one is. `grips` says where the hand is instead,
    {(animation, arm): [(first time, last time, target)]}. The other bones must hold the same animations in both models,
    the body at the same place."""
    for name, anim in anims.items():
        for bone, arm_ in arms.items():
            upper = other_anims[name]["bones"].get(bone, {}).get("rotation")
            if upper is None:
                continue
            fore = dict((t, r) for t, r, _ in other_anims[name]["bones"].get(f"{bone}_fore", {}).get("rotation", []))
            hand = detailed.at(f"{bone}_fore", other.arms[bone].hand)
            targets = []
            for t, r, easing in upper:
                held = [target for first, last, target in (grips or {}).get((name, bone), ()) if first <= t <= last]
                moved = any(r) or any(fore.get(t, (0, 0, 0)))
                targets.append((t, (held or [hand])[0] if moved else None, easing))
            aim(anim, bone, arm_, targets, other, other_anims[name])


# --- the materials of the roarcher --------------------------------------------------------------------------------

# its face, the front of its head under its helmet, from above: K black, W white
FACE = ("KKKKKKKKKK",
        "KWWKKKKWWK",
        "KWWWKKWWWK",
        "KKKKKKKKKK",
        "KKKKKKKKKK")


def scarf(p, base):
    """The cream scarf painted across the body, from its right shoulder down to its left side."""

    def paint(ctx):
        x, y = ctx.model[0], ctx.model[1]
        # a step every two texels
        d = y - (6.5 + 0.4 * (2 * math.floor(x / 2) + 1))
        if abs(ctx.normal[1]) > 0.5 or not -1.5 <= d < 1.5:
            return base(ctx)
        return p["cream"] if d < -0.5 else p["cream_light"]

    return paint


def toothpick(p, axis=1):
    """A wooden stick along an axis, its two ends pale."""

    def paint(ctx):
        c = ctx.cube
        if abs(ctx.normal[axis]) > 0.5 or min(ctx.local[axis] - c.frm[axis], c.to[axis] - ctx.local[axis]) < 3:
            return p["wood_tip"]
        return p["wood_light"] if ctx.face in ("north", "east", "up") else p["wood"]

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

def roarcher_simple():
    p = PALETTE
    model, root = fp.frame("roarcher_simple")
    body = model.bone("body", (0, 4, 0.5), root)
    legs(model, body, p, 2.5, 4, -2, 1)
    model.cube(body, (-5, 3, -4), (5, 9, 2), scarf(p, chitin(p)), inflate=-0.05, name="body")
    # its wing cases, a layer one texel thick on their back
    red = shell(p, "red")
    model.cube(body, (-6, 3, 1), (6, 12, 6), scarf(p, red), name="wings")
    model.cube(body, (-5, 4, 6), (5, 11, 7), scarf(p, red), name="wings_back")

    # its head, black, and its helmet, flat, wider than it
    head = model.bone("head", (0, 11.5, -0.5), body)
    model.cube(head, (-5, 9, -5.5), (5, 14, 3.5), sc.pattern({"K": p["face"], "W": p["eye_white"]},
                                                           FACE, lambda ctx: p["face"]), name="head")
    model.cube(head, (-6, 13, -6.5), (6, 16, 5.5), red, name="helmet")
    model.cube(head, (-5, 16, -5.5), (5, 17, 4.5), shell(p, "red", 0), name="helmet_top")
    antennae(model, head, p, 2, 17, -3)

    # the toothpicks on its back, on its right, leaning out, tied by the end of its scarf
    foot, top = (np.array(v) for v in detailed.QUIVER_PICK)
    lean = -math.degrees(math.atan2(top[0] - foot[0], top[1] - foot[1]))
    quiver = model.bone("quiver", (4.5, 10, 7.5), body, rotation=(0, 0, round(lean, 1)))
    for x, z, y in ((4, 8, 25), (6, 8, 23), (5, 9, 27)):
        model.cube(quiver, (x - 0.5, y - 22, z - 0.5), (x + 0.5, y, z + 0.5), toothpick(p), name="quiver_pick")
    cream = fp.lit(p["cream_light"], p["cream_light"], p["cream"])
    model.cube(quiver, (3, 9, 6.5), (7, 12, 10.5), cream, name="knot")

    # the one it holds like a spear, its foot just over the ground: it leans as it walks
    sx, _, sz = detailed.SPEAR_PIVOT
    spear = model.bone("spear", detailed.SPEAR_PIVOT, body)
    model.cube(spear, (sx - 0.5, 0.3, sz - 0.5), (sx + 0.5, 0.3 + detailed.SPEAR_LENGTH, sz + 0.5), toothpick(p), name="spear")

    # its bow: the wire in three straight pieces, the string in two halves (drawn into a V), the arrow on it
    gx, gy, gz = detailed.BOW_GRIP
    half = detailed.BOW_HALF
    bow = model.bone("bow", detailed.BOW_GRIP, body)
    wire = fp.lit(p["wire_light"], p["wire_light"], p["wire"])
    model.cube(bow, (gx - 0.5, gy - 5, gz - 0.5), (gx + 0.5, gy + 5, gz + 0.5), wire, name="wire")
    for side in (-1, 1):
        end = gy + side * 4.5
        model.cube(bow, (gx - 0.5, end - 0.5, gz - 0.5), (gx + 6.5, end + 0.5, gz + 0.5), wire,
                   rotation=(0, 0, side * 32), origin=(gx, end, gz), name="wire")
    string = gx + detailed.BOW_STRING
    for name, side in (("string_top", 1), ("string_bottom", -1)):
        bone = model.bone(name, (string, gy + side * half, gz), bow)
        model.cube(bone, (string - 1, gy, gz - 0.5), (string + 1, gy + side * 9, gz + 0.5), cream, name="string")
    arrow = model.bone("arrow", (string, gy, gz), bow)
    model.cube(arrow, (string + 1 - detailed.ARROW_LENGTH, gy - 0.5, gz - 0.5), (string + 1, gy + 0.5, gz + 0.5),
               toothpick(p, 0), name="arrow")

    # its arms, two on the wire, two on the toothpick
    model.arms = {
        "arm_left": arm(model, body, "arm_left", [(-3.5, 11.5, gz), (gx, 11.5, gz)], p),
        "arm_left_lower": arm(model, body, "arm_left_lower", [(-3.5, 7, gz), (gx, 7, gz)], p),
        "arm_right": arm(model, body, "arm_right", [(3.5, 11.5, sz), (sx, 11.5, sz)], p),
        "arm_right_lower": arm(model, body, "arm_right_lower", [(3.5, 7, sz), (sx, 7, sz)], p),
    }
    return model


def animations(model):
    """The animations of the detailed roarcher, its arms aiming at the hands of that one."""
    other = detailed.roarcher()
    anims, poses = detailed.roarcher_animations(other)
    other_anims = {name: dict(anim, bones=dict(anim["bones"])) for name, anim in anims.items()}
    # its right hand on the string while it draws it, on the other side of its head, then on the new toothpick it pulls
    # out of the bundle
    gx, gy, gz = detailed.BOW_GRIP
    sx, _, sz = detailed.SPEAR_PIVOT
    release = detailed.RELEASES["roarcher"]["cast"][0]
    follow(anims, model.arms, other, other_anims, {("animation.model.cast", "arm_right"): [
        (0.34, release, detailed.at("arrow", (gx + detailed.BOW_STRING, gy, gz))),
        (release + 0.3, release + 0.6, detailed.at("spear", (sx, 12, sz)))]})
    return {name: fp.only(model, anim) for name, anim in anims.items()}, poses


def report(model, anims):
    for label, point in detailed.release_points(model, anims).items():
        print(f"  {label}: {detailed.blocks(point)} blocks (x right, y up, z forward)")


def main():
    stab, shot = detailed.RELEASES["roarcher"]["attack"][0], detailed.RELEASES["roarcher"]["cast"][0]
    shots = [("animation.model.walk", 0.125, "walk"), ("animation.model.run", 0.0, "run"),
             ("animation.model.attack", stab - 0.14, "attack: draws back"),
             ("animation.model.attack", stab, "attack: stab (release)"), ("animation.model.cast", 0.26, "cast: carries"),
             ("animation.model.cast", 0.34, "cast: nocked"), ("animation.model.cast", shot, "cast: drawn (release)"),
             ("animation.model.cast", shot + 0.32, "cast: to the bundle"),
             ("animation.model.cast", shot + 0.44, "cast: a new one"), ("animation.model.cast", shot + 0.58, "cast: over")]
    sc.run("roarcher_simple", roarcher_simple, animations, "cafarcher", 12, shots, texture_width=64, report=report)


if __name__ == "__main__":
    main()
