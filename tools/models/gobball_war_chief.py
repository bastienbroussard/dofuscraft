"""
The gobball war chief of the mod (Chef de Guerre Bouftou of Dofus 3, monster 148, bone 570), made after the Dofus 3
sprites: a bigger gobball in cream wool, two big ram's horns of carved grey stone, an angry face with a pointed beard,
scars on its forehead and pointed tufts sticking up from it, a long tail ending in a plume.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/gobball_war_chief.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/gobball_war_chief.png
- src/client/resources/assets/dofuscraft/geckolib/animations/gobball_war_chief.animation.json (idle, walk, run, bite,
  charge_windup, ram, bump, rally)
- <models folder>/gobball_war_chief.bbmodel and .png, to edit it in Blockbench
- previews in --preview <folder>

Run with: python tools/models/gobball_war_chief.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export]
"""
import math

import gobball_family as fam
import model_kit as kit
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

P = {
    "wool_light": rgb("#fbf8e0"), "wool": rgb("#f1edc8"), "wool_shadow": rgb("#d6d1a0"), "wool_dark": rgb("#bdb35d"),
    "face": rgb("#bdb35d"), "face_shadow": rgb("#a89a53"), "face_dark": rgb("#766b40"),
    "brow": rgb("#4c3516"), "eye_white": rgb("#f4f0dc"), "pupil": rgb("#1d1a16"),
    "scar": rgb("#533c19"), "stitch": rgb("#988462"),
    "stone_light": rgb("#a9ad97"), "stone": rgb("#7d8070"), "stone_dark": rgb("#5a5f59"), "groove": rgb("#3c4242"),
    "leg": rgb("#766b40"), "leg_dark": rgb("#5c5233"), "hoof": rgb("#283f4a"), "hoof_light": rgb("#2e4854"),
    "stem": rgb("#8a7a46"), "stem_dark": rgb("#655832"),
    "mouth": rgb("#7a2a12"), "tongue": rgb("#b0452a"), "tooth": rgb("#fbf8e6"), "tooth_shadow": rgb("#d2cc98"),
}
TUFT = (rgb("#fffde6"), rgb("#f6eeb0"), rgb("#e0d58a"), None)

HEAD_FRONT = -14
# angry eyes, from the outer side to the nose, top row first: B the brow slanting down to the nose, W white, P pupil,
# . skin
EYE = ["BB..",
       "WWBB",
       ".WPW"]
EYE_Y = 11  # bottom row
EYE_X = -5  # outer column of the left eye, the right one mirrored


def head(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "down":
        return P["tooth"] if z == HEAD_FRONT and x % 2 == 0 else P["mouth"]
    if ctx.face == "north":
        for x0, step in ((EYE_X, 1), (-EYE_X - 1, -1)):
            column, row = (x - x0) * step, y - EYE_Y
            if 0 <= column < 4 and 0 <= row < 3:
                pixel = EYE[2 - row][column]
                if pixel != ".":
                    return {"B": P["brow"], "W": P["eye_white"], "P": P["pupil"]}[pixel]
        # wrinkles of anger between the brows
        if y == EYE_Y + 2 and x in (-1, 0):
            return P["face_dark"]
    return P["face"] if noise(x, y, z, 3) > 0.25 else P["face_shadow"]


def jaw(ctx):
    x, y, z = cell(ctx)
    c = ctx.cube
    if ctx.face == "up":
        if z == int(math.floor(c.frm[2])):
            return P["face_shadow"]
        return P["tongue"] if -2 <= x < 2 and z > c.frm[2] + 1 else P["mouth"]
    if ctx.face == "down" or y == int(math.floor(c.frm[1])):
        return P["face_shadow"]
    return P["face"]


def teeth(ctx):
    u = int(math.floor(ctx.model[0] - ctx.cube.frm[0]))
    if u % 2 == 1:
        return CLEAR
    if ctx.face == "down" or (ctx.face not in ("up", "down") and ctx.j == ctx.h - 1):
        return P["tooth_shadow"]
    return P["tooth"]


def scarred(material, scars):
    """Wool with stitched scars: each scar a line of cells (x, z) on the top face, stitched across every other cell."""
    lines, stitches = set(), set()
    for (x0, z0), (x1, z1) in scars:
        n = max(abs(x1 - x0), abs(z1 - z0))
        for k in range(n + 1):
            x, z = round(x0 + (x1 - x0) * k / n), round(z0 + (z1 - z0) * k / n)
            lines.add((x, z))
            if k % 2 == 1:
                # across the line
                dx, dz = (z1 - z0) / n, -(x1 - x0) / n
                stitches.add((round(x + dx), round(z + dz)))
                stitches.add((round(x - dx), round(z - dz)))

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "up":
            if (x, z) in lines:
                return P["scar"]
            if (x, z) in stitches:
                return P["stitch"]
        return material(ctx)

    return paint


MEANDER = ["1111110", "0000010", "0111010", "0100010", "0101110", "0100000", "0111111"]


def stone(ctx):
    """Grey stone, a meander carved on the big sides of the horns."""
    x, y, z = cell(ctx)
    if ctx.face == "up":
        return P["stone_light"]
    if ctx.face == "down":
        return P["stone_dark"]
    if ctx.w >= 6 and ctx.h >= 6:
        if 0 < ctx.i < ctx.w - 1 and 0 < ctx.j < ctx.h - 1 and MEANDER[(ctx.j - 1) % 7][(ctx.i - 1) % 7] == "1":
            return P["groove"]
    if ctx.j == 0:
        return P["stone_light"]
    return P["stone"] if noise(x, y, z, 5) > 0.2 else P["stone_dark"]


def stem(ctx):
    return P["stem_dark"] if ctx.j % 3 == 0 else P["stem"]


def tufts(model, bone, center, spray, rotation=(0, 0, 0), name="tuft"):
    spikes, width, height = spray
    fam.crossed_planes(model, bone, center, width, height, fam.tuft(TUFT, spikes, "x"), fam.tuft(TUFT, spikes, "z"),
                       name, rotation)


# tufts of fat pointed locks: their spikes (angle from the vertical, length, half width), the width and height of
# their planes
SPRAY = ([(-50, 6, 2), (-17, 8, 2.3), (17, 8, 2.3), (50, 6, 2)], 12, 8)
SMALL_SPRAY = ([(-38, 5, 1.8), (0, 6, 2), (38, 5, 1.8)], 10, 6)
BEARD = [(-28, 5, 1.8), (0, 8, 2.2), (28, 5, 1.8)]

# drawn at its size: a big gobball about 1.25 block wide and 1.3 tall without its tufts and horns. Put 3 pixels back so
# that the model is centered on the hitbox
OFFSET = (0, 0, 3)


def build():
    model = kit.Model("gobball_war_chief", OFFSET)
    root = model.bone("gobball_war_chief", (0, 0, 0))
    body = model.bone("body", (0, 13, 0), root)
    head_bone = model.bone("head", (0, 14, -9), body)
    jaw_bone = model.bone("jaw", (0, 9, -10), head_bone)
    tail = model.bone("tail", (0, 18, 9.5), body)

    leg = fam.leg(P, dark_from=5)
    for name, x, z in (("leg_front_left", -5.5, -5), ("leg_front_right", 5.5, -5),
                       ("leg_back_left", -5.5, 6.5), ("leg_back_right", 5.5, 6.5)):
        bone = model.bone(name, (x, 6, z), body)
        model.cube(bone, (x - 2, 0, z - 2), (x + 2, 6, z + 2), leg, name=name)

    wool = fam.wool(P, patch_size=3)
    fam.fleece(model, body, (-10, 6, -9), (10, 21, 11), scarred(wool, [((1, -5), (4, -2)), ((-4, 1), (-1, 4))]),
               ground=9)

    # the angry face under a fringe of wool, scarred, tufts sticking up from it
    model.cube(head_bone, (-5, 8, HEAD_FRONT), (5, 15, -9), head, name="head")
    model.cube(head_bone, (-6, 14, HEAD_FRONT - 1), (6, 19, -9),
               scarred(wool, [((-4, -14), (-1, -11)), ((1, -15), (4, -12))]), name="fringe")
    for side in (1, -1):
        tufts(model, head_bone, (3.5 * side, 19, -11), SMALL_SPRAY, rotation=(0, 0, -20 * side), name="head_tuft")

    # a ram's horn of carved stone on each side of the head, seen from the side a C open towards the front: out of the
    # wool at the top, back and down round the side of the head, then forward under the eye, its tip curling up
    for side in (1, -1):
        def span(a, b):
            return (a, b) if side == 1 else (-b, -a)

        model.cube(head_bone, (span(6, 11)[0], 17, -14), (span(6, 11)[1], 21, -8), stone, name="horn_root")
        model.cube(head_bone, (span(9, 14)[0], 10, -10), (span(9, 14)[1], 20, -4), stone, name="horn_back")
        model.cube(head_bone, (span(9, 14)[0], 7, -14), (span(9, 14)[1], 11, -6), stone, name="horn_bottom")
        model.cube(head_bone, (span(9, 13)[0], 11, -16), (span(9, 13)[1], 14, -13), stone, name="horn_tip")

    # the lower jaw, its teeth inside the head until the mouth opens, and a pointed beard hanging from the chin
    model.cube(jaw_bone, (-4, 7, HEAD_FRONT - 0.5), (4, 9, -10.5), jaw, name="jaw")
    model.cube(jaw_bone, (-3.5, 9, HEAD_FRONT + 0.25), (3.5, 11, HEAD_FRONT + 1.25), teeth, name="teeth")
    model.cube(jaw_bone, (-5, 0, HEAD_FRONT - 0.75), (5, 8, HEAD_FRONT - 0.75), fam.tuft(TUFT, BEARD, "x", hanging=True),
               name="beard")

    # a long tail curving up behind it, ending in a plume of pointed tufts
    model.cube(tail, (-0.5, 18, 9), (0.5, 27, 10), stem, rotation=(30, 0, 0), origin=(0, 18, 9.5), name="tail_stem")
    top = kit.euler_matrix(30, 0, 0) @ [0, 8.5, 0] + [0, 18, 9.5]
    tufts(model, tail, tuple(top), SPRAY, name="tail_plume")
    return model


# animation.model.bite snaps its mouth shut at this time (GobballWarChiefEntity.BITE_TICK is 2 ticks later)
BITE_SNAP = 0.4
# animation.model.charge_windup lasts GobballWarChiefEntity.WINDUP_TICKS, animation.model.bump STUN_TICKS
WINDUP = 0.75
BUMP = 1.0
# animation.model.rally strikes the ground with its horns at this time (GobballWarChiefEntity.RALLY_IMPACT_TICK is 2
# ticks later) and lasts RALLY_TICKS
RALLY_STRIKE, RALLY = 0.55, 1.5
LOWERED = 30  # head lowered to charge, horns forward


def charge_windup():
    """Lowers its head, horns forward, and paws the ground with a front hoof like a bull, shivering with rage."""
    shivers = (0.45, 0.52, 0.59, 0.66)
    paw = [(0, [0, 0, 0], None), (0.3, [-14, 0, 0], O), (0.4, [-40, 0, 0], O), (0.5, [8, 0, 0], I),
           (0.62, [-32, 0, 0], O), (WINDUP, [-14, 0, 0], I)]
    bones = {
        "head": {"rotation": [(0, [0, 0, 0], None), (0.25, [LOWERED + 5, 0, 0], O), (0.35, [LOWERED, 0, 0], S)]
                 + fam.shiver([LOWERED, 0, 0], shivers, 2) + [(WINDUP, [LOWERED, 0, 0], S)]},
        "body": {"rotation": [(0, [0, 0, 0], None), (0.3, [4, 0, 0], O)]
                 + fam.shiver([4, 0, 0], shivers, 1) + [(WINDUP, [4, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (0.3, [0, -1, 1], O), (WINDUP, [0, -1, 1], None)]},
        "tail": {"rotation": [(0, [0, 0, 0], None)] + fam.shiver([0, 0, 0], (0.3, 0.4, 0.5, 0.6, 0.7), 12)
                 + [(WINDUP, [0, 0, 0], S)]},
        **fam.legs([(0, [0, 0, 0], None), (0.3, [-14, 0, 0], O)], [(0, [0, 0, 0], None), (0.3, [14, 0, 0], O)]),
    }
    bones["leg_front_right"] = {"rotation": paw}
    return {"length": WINDUP, "loop": "hold", "bones": bones}


def ram():
    """Gallops head down, horns forward, at about 7 blocks per second."""
    length, h, q = 0.3, 0.15, 0.075
    return {
        "length": length, "loop": "loop", "sounds": [(0.0, "run")],
        "bones": {
            "head": {"rotation": [(0, [LOWERED, 0, 0], None), (q, [LOWERED - 4, 0, 0], S), (h, [LOWERED, 0, 0], S),
                                  (3 * q, [LOWERED - 4, 0, 0], S), (length, [LOWERED, 0, 0], S)]},
            "body": {"rotation": [(0, [4, 0, 0], None), (h, [0, 0, 0], S), (length, [4, 0, 0], S)],
                     "position": [(0, [0, -1, 0], None), (h, [0, 1, 0], O), (length, [0, -1, 0], I)]},
            "tail": {"rotation": [(0, [-15, 0, 0], None), (h, [-28, 0, 0], S), (length, [-15, 0, 0], S)]},
            **fam.legs([(0, [-35, 0, 0], None), (h, [30, 0, 0], S), (length, [-35, 0, 0], S)],
                       [(0, [30, 0, 0], None), (h, [-30, 0, 0], S), (length, [30, 0, 0], S)]),
        },
    }


def bump():
    """Like the royal gobball when its charge hits a wall: squashed, its head thrown back, then dazed."""
    hit = 0.0833
    return {
        "length": BUMP, "loop": "once",
        "bones": {
            "body": {"rotation": [(0, [4, 0, 0], None), (hit, [-10, 0, 0], None), (0.25, [-3, 0, 0], O),
                                  (0.4, [2, 0, 0], S), (0.55, [1, 0, 3], S), (0.7, [1, 0, -3], S),
                                  (0.85, [0, 0, 1], S), (BUMP, [0, 0, 0], S)],
                     "position": [(0, [0, -1, 0], None), (hit, [0, 1, 3], None), (0.25, [0, 0, 1.5], O),
                                  (0.4, [0, -0.5, 0], S), (BUMP, [0, 0, 0], S)],
                     "scale": [(0, [1, 1, 1], None), (hit, [1.06, 0.92, 1.06], None), (0.2, [0.97, 1.05, 0.97], O),
                               (0.35, [1, 1, 1], S)]},
            "head": {"rotation": [(0, [LOWERED, 0, 0], None), (hit, [-25, 0, 0], None), (0.25, [-15, 0, 0], O),
                                  (0.4, [10, 0, 0], S), (0.55, [8, 12, 10], S), (0.7, [6, -12, -8], S),
                                  (0.85, [3, 4, 2], S), (BUMP, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (hit, [25, 0, 0], None), (0.4, [12, 0, 0], S),
                                 (0.85, [12, 0, 0], None), (BUMP, [0, 0, 0], S)]},
            "tail": {"rotation": [(0, [-15, 0, 0], None), (hit, [-30, 0, 0], None), (0.35, [20, 0, 0], O),
                                  (0.85, [20, 0, 0], None), (BUMP, [0, 0, 0], S)]},
            "leg_front_left": {"rotation": [(0, [0, 0, 0], None), (hit, [-25, 0, 0], None), (0.25, [-10, 0, 0], O),
                                            (0.4, [0, 0, -6], S), (0.85, [0, 0, -6], None), (BUMP, [0, 0, 0], S)]},
            "leg_front_right": {"rotation": [(0, [0, 0, 0], None), (hit, [-25, 0, 0], None), (0.25, [-10, 0, 0], O),
                                             (0.4, [0, 0, 6], S), (0.85, [0, 0, 6], None), (BUMP, [0, 0, 0], S)]},
            "leg_back_left": {"rotation": [(0, [0, 0, 0], None), (hit, [10, 0, 0], None), (0.25, [0, 0, 0], O)]},
            "leg_back_right": {"rotation": [(0, [0, 0, 0], None), (hit, [10, 0, 0], None), (0.25, [0, 0, 0], O)]},
        },
    }


def rally():
    """Rears up on its hind legs, strikes the ground with its horns at RALLY_STRIKE, then raises its head and bellows
    its war cry. Moved back and up while reared so that its hind legs stay in place."""
    reared, strike = 0.35, RALLY_STRIKE
    after = strike + 0.15
    return {
        "length": RALLY, "loop": "once",
        "bones": {
            "body": {"rotation": [(0, [0, 0, 0], None), (reared, [-22, 0, 0], O), (0.45, [-24, 0, 0], S),
                                  (strike, [12, 0, 0], I), (after, [8, 0, 0], O), (0.85, [-4, 0, 0], S),
                                  (1.2, [-4, 0, 0], None), (RALLY, [0, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (reared, [0, 2, 3], O), (0.45, [0, 2.2, 3], S),
                                  (strike, [0, -1.5, -1], I), (after, [0, -1, -0.5], O), (0.85, [0, 0, 0], S)],
                     "scale": [(0, [1, 1, 1], None), (0.5, [1, 1, 1], None), (strike, [1.07, 0.93, 1.07], None),
                               (after, [1, 1, 1], S)]},
            "head": {"rotation": [(0, [0, 0, 0], None), (reared, [-12, 0, 0], O), (0.45, [-14, 0, 0], S),
                                  (strike, [42, 0, 0], I)]
                     + fam.shiver([42, 0, 0], (strike + 0.04, strike + 0.08), 4)
                     + [(after, [40, 0, 0], S), (0.85, [-18, 0, 0], O)]
                     + fam.shiver([-18, 0, 0], (0.92, 1.0, 1.08, 1.16), 3, axis=1)
                     + [(1.2, [-18, 0, 0], S), (RALLY, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (strike, [0, 0, 0], None), (after, [10, 0, 0], S),
                                 (0.85, [38, 0, 0], O), (1.2, [36, 0, 0], None), (1.4, [0, 0, 0], S)]},
            "tail": {"rotation": [(0, [0, 0, 0], None), (reared, [25, 0, 0], O), (strike, [-30, 0, 0], I),
                                  (0.85, [10, 0, 0], S), (1.2, [-10, 0, 0], S), (RALLY, [0, 0, 0], S)]},
            **fam.legs([(0, [0, 0, 0], None), (reared, [-50, 0, 0], O), (0.45, [-45, 0, 0], S),
                        (strike, [-8, 0, 0], I), (0.85, [0, 0, 0], S)],
                       [(0, [0, 0, 0], None), (reared, [18, 0, 0], O), (0.45, [18, 0, 0], None),
                        (strike, [-6, 0, 0], I), (0.85, [0, 0, 0], S)]),
        },
    }


def main():
    # heavier than the gobball: longer steps, running at its 4.8 blocks per second
    anims = fam.locomotion(walk_length=0.5, run_length=0.34, walk_swing=26, run_swing=44, walk_bounce=0.5,
                           run_bounce=1.4, tail_wag=8)
    anims.update({
        "animation.model.bite": fam.bite(BITE_SNAP, length=1.1, lunge=2.5),
        "animation.model.charge_windup": charge_windup(),
        "animation.model.ram": ram(),
        "animation.model.bump": bump(),
        "animation.model.rally": rally(),
    })
    attack_poses = [("animation.model.bite", BITE_SNAP - 0.1), ("animation.model.charge_windup", 0.4),
                    ("animation.model.ram", 0.0), ("animation.model.bump", 0.0833),
                    ("animation.model.rally", 0.35), ("animation.model.rally", RALLY_STRIKE),
                    ("animation.model.rally", 0.9), ("animation.model.bump", 0.6)]
    fam.finish(build(), anims, "gobball_war_chief", "chef_de_guerre_bouftou", 128, 9, (2.5, 2.5, (0, 1, 0)),
               (2.5, 2.5, 1), attack_poses=attack_poses)


if __name__ == "__main__":
    main()
