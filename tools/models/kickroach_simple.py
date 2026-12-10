"""
A simple kickroach (Kankreblath of Dofus 3, the boss of the Cache de Kankreblath), in the Minecraft style of the
gobball and the piwi: few big boxes, a face painted flat on the front of the head, box UV, one texel per unit. Same
size, animations and releases as the detailed one it replaced (kickroach.py), whose animations it plays: it has the
same bones, its arms posed the same way.

What makes it the Kankreblath: the big golden ring round its waist, tilted, its back up, a huge diamond behind it; its
orange and red shell in two plates, the head one with a brim low over a black face, its slanting white eyes and its wide
grin; four thin arms with claws, two of them holding the ring.

The ring is eight boxes round an octagon, its bezel and its diamond are crosses of boxes: gold as on the burning glass
(kickroach.burning_glass), the same ring in the air during Effet Loupe. The front of the diamond is where it was, the
laser comes out of it.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/kickroach.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/kickroach.png and kickroach_glowmask.png (the
  light part of the diamond)
- src/client/resources/assets/dofuscraft/geckolib/animations/kickroach.animation.json: idle, walk, run, laser,
  laser_charge, laser_fire, laser_end, glass, glass_hold, glass_end, cast, curse and spawn (see kickroach.RELEASES)
- <models folder>/kickroach.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/kickroach_simple.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

import gobball_family as fam
import kickroach as detailed
import model_kit as kit
import sacarid as sc
import spell_fx
from gobball_family import CLEAR, S, cell, noise, rgb

P = dict(detailed.P, **{
    # the plates of its shell, from their tops down, each in two close tones
    "facet": rgb("#f79a30"), "top": rgb("#e27c10"), "top_patch": rgb("#d8740e"), "side": rgb("#c4500f"),
    "side_patch": rgb("#b6470d"), "low": rgb("#98300e"), "low_patch": rgb("#88290b"), "rim": rgb("#c84e18"),
    # its body, its arms and its legs
    "body": rgb("#25201a"), "body_patch": rgb("#1e1a15"), "ring_of_belly": rgb("#54432f"), "limb_patch": rgb("#383026"),
    # the diamond, from its lit top to its dark bottom
    "ice": rgb("#d4eaf2"), "ice_mid": rgb("#9fc3d6"), "ice_low": rgb("#7aa0b8"), "ice_dark": rgb("#4c6a7e"),
})

# its face, the front of its head, from above: k its black skin, W its eyes, slanting, T its teeth, D between them
FACE = ("WWWkkkkWWW",
        "kWWWkkWWWk",
        "kkkkkkkkkk",
        "TTTTTTTTTT",
        "DTDDTTDDTD")
# the front of its jaw: its pink gum, its chin
JAW = ("PPPPPPPPPP",
       "kkPPPPPPkk",
       "kkkkkkkkkk")
FACE_COLORS = {"k": P["skin_face"], "W": P["eye"], "T": P["tooth"], "D": P["mouth"], "P": P["lip"]}
# a hand seen from its back: its palm, then three claws with pale tips
HAND = ("XXXXX",
        "X.X.X",
        "X.X.X",
        "t.t.t")

# the shine on the diamond, seen from behind: (column, row) from the upper left of its middle box
SHINE = {(4, 1), (3, 1), (3, 2), (2, 2), (2, 3), (1, 3), (1, 4)}

RING = detailed.RING_CENTER
STONE = detailed.STONE_CENTER
# the front of the diamond, where the laser comes out of it
STONE_FRONT = STONE[2] + 4.5


# --- materials ----------------------------------------------------------------------------------------------------

def soft(light, base, seed=1, share=0.45):
    """Two close tones in patches of two texels, like the wool of the gobball."""

    def paint(ctx):
        x, y, z = cell(ctx)
        return P[base] if noise(x // 2, y // 2, z // 2, seed) < share else P[light]

    return paint


def plate(bottom, top, facet, scratch=None):
    """A plate of its shell between these heights: orange on top, with a lighter facet (x, z, half sizes), its sides going
    down to a dark red, a light rim at the bottom. `scratch`: the middle (z, y) of an X on its right side."""
    tones = {name: soft(name, f"{name}_patch", seed) for seed, name in enumerate(("top", "side", "low"), 3)}

    def paint(ctx):
        x, y, z = ctx.model
        if ctx.normal[1] < -0.5:
            return P["shell_deep"]
        if ctx.normal[1] > 0.5:
            fx, fz, hx, hz = facet
            return P["facet"] if abs(x - fx) < hx and abs(z - fz) < hz else tones["top"](ctx)
        if ctx.face == "east" and scratch:
            # seen from its right, its front on the left
            u, v = int(math.floor(z - scratch[0])), int(math.floor(y - scratch[1]))
            if -2 <= u <= 1 and -2 <= v <= 1 and (u == v or u == -v - 1):
                return P["scratch"]
        if y < bottom + 1:
            return P["rim"]
        share = (y - bottom) / (top - bottom)
        return tones["top" if share > 0.8 else "side" if share > 0.45 else "low"](ctx)

    return paint


def brim(ctx):
    """The brim over its face."""
    return P["shell_deep"] if ctx.normal[1] < -0.5 else P["low"] if ctx.normal[1] > 0.5 else P["rim"]


def body(ctx):
    """Its black body, two brown rings on its belly."""
    if abs(ctx.normal[1]) < 0.5 and cell(ctx)[1] in (9, 11):
        return P["ring_of_belly"]
    return soft("body", "body_patch", 5)(ctx)


def face(rows, base):
    """These rows painted on the front of a cube, its other sides `base`."""
    return lambda ctx: FACE_COLORS[rows[ctx.j][ctx.i]] if ctx.face == "north" else base(ctx)


def jaw(ctx):
    """Its jaw: its gum in front and on top, round its throat."""
    if ctx.face == "up":
        # its teeth along the edge, in front (v goes from north to south)
        edge = ctx.j == 0 or ctx.i in (0, ctx.w - 1)
        return P["lip"] if edge else P["throat"]
    return FACE_COLORS[JAW[ctx.j][ctx.i]] if ctx.face == "north" else P["skin_face"]


limb = soft("limb", "limb_patch", 9)


def hand(ctx):
    """A hand, its claws cut out of the texture."""
    if ctx.face == "up":
        return P["limb"]
    if ctx.face == "down":
        return CLEAR if ctx.i % 2 else P["claw_tip"]
    row = HAND[ctx.j]
    letter = row[ctx.i] if ctx.face in ("north", "south") else row[0]
    return CLEAR if letter == "." else P["claw_tip"] if letter == "t" else P["limb_patch"]


def foot(ctx):
    """A foot: two pale claws in front."""
    if ctx.normal[1] < -0.5:
        return P["limb_dark"]
    claw = ctx.model[2] < ctx.cube.frm[2] + 1 and ctx.i in (0, ctx.w - 1)
    return P["claw_tip"] if claw and ctx.face in ("north", "up") else limb(ctx)


def antenna(ctx):
    """An antenna, its joints darker, its tip pale."""
    up = int(math.floor(ctx.local[1] - ctx.cube.frm[1]))
    return P["claw_tip"] if up >= ctx.cube.to[1] - ctx.cube.frm[1] - 1 else P["limb_light" if up % 4 else "black_dark"]


def diamond(ctx):
    """The diamond: pale blue on top, darker and darker down, a white shine across its upper left seen from behind."""
    x, y, _ = np.array(ctx.model) - STONE
    # its texels, from the left and from the top of the middle of its back
    column, row = int(math.floor(x + 4.5)), int(math.floor(4.5 - y))
    if ctx.normal[2] < -0.5 or ctx.normal[1] < -0.5:
        return P["ice_dark"]
    if ctx.normal[2] > 0.5 and (column, row) in SHINE:
        return P["stone_hi"]
    if ctx.normal[1] > 0.5 or y > 2:
        return P["ice"]
    return P["ice_mid"] if y > -2 else P["ice_low"] if y > -4.5 else P["ice_dark"]


def diamond_glow(ctx):
    """What of the diamond glows: its shine and its light part."""
    color = diamond(ctx)
    return color if color in (P["stone_hi"], P["ice"]) else CLEAR


# --- the model ----------------------------------------------------------------------------------------------------

def arm(model, parent, side, name, shoulder, upper, upper_dir, fore_dir=None, fore=None, hand_at=None):
    """An arm, posed like the ones of the detailed kickroach (see kickroach.arm), in three boxes: from `shoulder` (+x
    side, mirrored for the left one) `upper` long toward upper_dir, the forearm `fore` long toward fore_dir (or putting
    its hand at hand_at), the hand. Its rest is given to kickroach.arms, which poses it in the animations."""
    s = "left" if side < 0 else "right"
    x, y, z = shoulder[0] * side, shoulder[1], shoulder[2]
    flip = np.array((side, 1, 1), dtype=float)
    upper_dir = np.array(upper_dir, dtype=float) * flip
    if hand_at is not None:
        reach = np.array(hand_at, dtype=float) * flip - (np.array((x, y, z)) + upper * upper_dir / np.linalg.norm(upper_dir))
        fore, fore_dir = int(round(np.linalg.norm(reach) - 1)), reach
    else:
        fore_dir = np.array(fore_dir, dtype=float) * flip
    if side > 0:
        detailed.POSE[name] = (tuple(upper_dir), tuple(fore_dir))
    turn = detailed.aim(upper_dir)
    bone = model.bone(f"{name}_{s}", (x, y, z), parent, rotation=turn)
    model.cube(bone, (x - 1, y - upper, z - 1), (x + 1, y + 1, z + 1), limb, name=name)
    turn_fore = detailed.aim(fore_dir, kit.euler_matrix(*turn))
    elbow = y - upper
    forearm = model.bone(("forearm_" if name == "arm" else "forearm_low_") + s, (x, elbow, z), bone, rotation=turn_fore)
    model.cube(forearm, (x - 1, elbow - fore, z - 1), (x + 1, elbow + 1, z + 1), limb, name="forearm")
    model.cube(forearm, (x - 2.5, elbow - fore - 4, z - 0.5), (x + 2.5, elbow - fore, z + 0.5), hand, name="hand")
    detailed.REST[bone.name], detailed.REST[forearm.name] = turn, turn_fore


def add_ring(model, parent):
    """Its ring, around an octagon: a long box on each side, a small one across each corner; the bezel and the diamond at
    its back, each a cross of two boxes, the front of the diamond a third one."""
    cy = RING[1]
    ring = model.bone("ring", RING, parent, rotation=(detailed.RING_TILT, 0, 0))
    low, high = cy - detailed.RING_HALF_HEIGHT, cy + detailed.RING_HALF_HEIGHT
    for side in (-1, 1):
        model.cube(ring, (-6, low, side * 7), (6, high, side * 11), detailed.gold_band, name="band")
        model.cube(ring, (side * 7, low, -6), (side * 11, high, 6), detailed.gold_band, name="band")
        for z in (-1, 1):
            model.cube(ring, (side * 5, low, z * 5), (side * 9, high, z * 9), detailed.gold_band, name="band_corner")
    z0, z1 = detailed.BEZEL_Z
    stone = model.bone("diamond", STONE, ring)
    for wide, tall in ((7.5, 5.5), (5.5, 7.5)):
        model.cube(ring, (-wide, cy - tall, z0), (wide, cy + tall, z1), detailed.bezel, name="bezel")
        model.cube(stone, (1 - wide, cy + 1 - tall, STONE_FRONT - 5), (wide - 1, cy + tall - 1, STONE_FRONT - 2), diamond,
                   name="diamond", glow=True)
    model.cube(stone, (-4.5, cy - 4.5, STONE_FRONT - 2), (4.5, cy + 4.5, STONE_FRONT), diamond, name="diamond", glow=True)


def kickroach_simple():
    detailed.REST.clear()
    detailed.POSE.clear()
    model = kit.Model("kickroach")
    # its root named like the one of the detailed kickroach, which its animations scale
    root = model.bone(detailed.NAME, (0, 0, 0))
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * 3.5, 8.5, 0.5), root)
        model.cube(bone, (side * 3.5 - 1.5, 2, -1), (side * 3.5 + 1.5, 9, 2), limb, name="leg")
        model.cube(bone, (side * 3.5 - 2, 0, -4), (side * 3.5 + 2, 2, 2), foot, name="foot")
    trunk = model.bone("body", (0, 8.5, 0), root)
    model.cube(trunk, (-4.5, 8, -4), (4.5, 20, 4), body, name="body")
    add_ring(model, trunk)

    # the back plate, behind the head one and higher
    shell = model.bone("shell", (0, detailed.SHELL_BASE, 3), trunk)
    paint = plate(15, 29, (-1, 4, 3, 2), scratch=(4, 22))
    model.cube(shell, (-7, 15, 0), (7, 28, 8), paint, name="shell")
    model.cube(shell, (-5, 28, 1), (5, 29, 7), paint, name="shell_top")

    # the head: its plate, a brim over its face, its jaw, its antennae
    head = model.bone("head", (0, 18, -1), trunk)
    paint = plate(21, 27, (1, -4, 2, 1))
    model.cube(head, (-6, 22, -9), (6, 26, 0), paint, name="head_plate")
    model.cube(head, (-4, 26, -7), (4, 27, -1), paint, name="head_top")
    model.cube(head, (-7, 21, -10), (7, 22, 0), brim, name="brim")
    model.cube(head, (-5, 16, -8), (5, 21, -2), face(FACE, soft("body", "body_patch", 5)), name="face")
    chin = model.bone("jaw", (0, 16, -3.5), head)
    model.cube(chin, (-5, 13, -8), (5, 16, -3), jaw, name="jaw")
    for bone_name, side in (("antenna_left", -1), ("antenna_right", 1)):
        bone = model.bone(bone_name, (side * 3, 26, -7), head, rotation=(12, 0, -side * 8))
        model.cube(bone, (side * 3 - 0.5, 25.5, -7.5), (side * 3 + 0.5, 37.5, -6.5), antenna, name="antenna")

    # its arms: the upper ones spread out, their claws forward, the lower ones holding the front of its ring
    grip = kit.euler_matrix(detailed.RING_TILT, 0, 0) @ np.array([7, detailed.RING_HALF_HEIGHT + 0.5, -6]) + RING
    for side in (-1, 1):
        arm(model, trunk, side, "arm", (5.5, 19, -1.5), 6, (1, 0.3, 0.15), (0.45, -0.15, -0.85), fore=5)
        arm(model, trunk, side, "arm_low", (5.5, 15.5, -2), 4, (1, 0.35, -0.3), hand_at=tuple(grip))
    return model


# --- animations ---------------------------------------------------------------------------------------------------

def animations(model):
    """The animations of the detailed kickroach: it has all of its bones."""
    anims, poses = detailed.animations()
    # its feet are boxes: a leg swung forward or back is lifted a little, or its foot would dig into the ground
    for name in ("walk", "run"):
        animation = anims[f"animation.model.{name}"]
        times = [animation["length"] * k / 4 for k in range(5)]
        for leg in ("leg_left", "leg_right"):
            animation["bones"][leg]["position"] = [(t, [0, 0 if k % 2 else 1, 0], S if k else None) for k, t in enumerate(times)]
    return anims, poses


def glowmask(model):
    """The texture with only what glows, for GeckoLib's AutoGlowingGeoLayer."""
    image = np.zeros((model.texture.height, model.texture.width, 4), dtype=np.uint8)
    for cube in model.cubes():
        if cube.params.get("glow"):
            material, cube.material = cube.material, diamond_glow
            for side in kit.FACES:
                kit._paint_face(image, cube, side)
            cube.material = material
    return Image.fromarray(image, "RGBA")


def report(model, anims):
    """Where its laser leaves the diamond, where its ring is as it throws it, and whether something goes under the
    ground."""
    releases = detailed.RELEASES[detailed.NAME]
    front = (0, STONE[1], STONE_FRONT)
    for name, t, what, point in (("laser_charge", 0, "the front of the diamond", front),
                                 ("laser_fire", 0, "the front of the diamond", front),
                                 ("glass", releases["glass"][0], "the middle of the diamond", STONE),
                                 ("glass_end", releases["glass_end"][0], "the middle of the diamond", STONE)):
        x, y, z = detailed.bone_at(model, anims, name, t, "diamond", point)
        print(f"  {name}: {what} at x {x:+.2f}, y {y:+.2f}, {z:+.2f} forward at {t:.2f} s (blocks)")
    for name, animation in kit.animation_json(anims)["animations"].items():
        low = min((detailed.points(model, kit.pose_from_animation(animation, t))[:, 1].min(), t)
                  for t in np.arange(0, animation["animation_length"] + 0.001, 0.04))
        print(f"  {name}: lowest point {low[0]:+.2f} units at {low[1]:.2f} s")


def main():
    args = fam.arguments()
    model = kickroach_simple()
    anims, poses = animations(model)
    height, width, along_x, along_z = detailed.bounds(model)
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, 128)
    mask = glowmask(model)
    print(f"{model.name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk, "
          f"{height:.2f} high, {width:.2f} wide ({along_x:.2f} across, {along_z:.2f} deep), glowmask")
    report(model, anims)
    if args.preview:
        shots = [(name, t, f"{name.split('.')[-1]} {t:.2f}") for name, t in
                 [("animation.model.walk", 0.0), ("animation.model.run", 0.0)] + poses]
        fam.preview(model, anims, args.preview, model.name, detailed.SPRITE_FOLDER, 8, attack_poses=poses)
        sc.summary(model, anims, args.preview, model.name, shots, 7)
    if args.no_export:
        return
    if (Path(args.models) / f"{model.name}.bbmodel").exists() and not args.force:
        print(f"  {model.name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
        return
    box = (max(1.5, width + 0.5), height + 0.5, (0, height / 2, 0))
    fam.export(model, anims, model.name, args.models, box, (box[0], box[1], height / 2))
    mask.save(fam.ASSETS / f"textures/entity/mob/{model.name}_glowmask.png")
    spell_fx.finish(args, detailed.burning_glass(), {"animation.model.play": detailed.turning(detailed.GLASS_TURN)},
                    detailed.GLASS, 128, (3, 3, (0, 0, 0)), (3, 3, 0))


if __name__ == "__main__":
    main()
