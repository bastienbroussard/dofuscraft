"""
The white and the black gobbly of the mod (Boufton Blanc and Boufton Noir of Dofus 3, bones 567 and 568), made after
the Dofus 3 sprites: lambs, a ball of wool hiding their head but for two big eyes, small curled horns, long legs. The
two have the same shape in Dofus, only their colors change: one model, painted with each palette.

Writes, for white_gobbly and black_gobbly:
- src/client/resources/assets/dofuscraft/geckolib/models/<name>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>.png
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>.animation.json (idle, walk, run, bite, spit)
- <models folder>/<name>.bbmodel and .png, to edit it in Blockbench
- previews in --preview <folder>

Run with: python tools/models/gobbly.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
"""
import math

import gobball_family as fam
import model_kit as kit
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

WHITE = {
    "wool_light": rgb("#fffff4"), "wool": rgb("#f7f4df"), "wool_shadow": rgb("#dbd6b5"), "wool_dark": rgb("#cbc07e"),
    "leg": rgb("#60675a"), "leg_dark": rgb("#444c43"), "hoof": rgb("#263237"), "hoof_light": rgb("#3b4a50"),
    "horn_light": rgb("#6a93a8"), "horn": rgb("#4a7389"), "horn_dark": rgb("#29414a"), "horn_shine": rgb("#93b8c9"),
    "eye_white": rgb("#fffff8"), "eye_ring": rgb("#cbc07e"), "pupil": rgb("#1d1a16"), "pupil_shine": rgb("#8c9eb6"),
    "mouth": rgb("#7a2a10"), "tongue": rgb("#b04020"), "tooth": rgb("#f6f2d6"), "tooth_shadow": rgb("#c9c48e"),
}
BLACK = {
    "wool_light": rgb("#73563a"), "wool": rgb("#604731"), "wool_shadow": rgb("#3e3024"), "wool_dark": rgb("#21160d"),
    "leg": rgb("#706b4b"), "leg_dark": rgb("#5a5138"), "hoof": rgb("#283f49"), "hoof_light": rgb("#2f4a55"),
    "horn_light": rgb("#fdfce8"), "horn": rgb("#cdcc99"), "horn_dark": rgb("#a9a77f"), "horn_shine": rgb("#ffffff"),
    "eye_white": rgb("#fdfce8"), "eye_ring": rgb("#cdcb94"), "pupil": rgb("#1b110a"), "pupil_shine": rgb("#8c9eb6"),
    "mouth": rgb("#7a2a10"), "tongue": rgb("#b04020"), "tooth": rgb("#f6f2d6"), "tooth_shadow": rgb("#c9c48e"),
}

# one big eye from its outer side to the nose, top row first: R its ring, W white, P pupil, S shine on the pupil. Like
# the ones of Dofus, a big round pupil looking ahead, towards the nose, a crescent of white on the outer side; the
# shine, darker than the white, keeps the pupil round
EYE = ["RWWR",
       "WSPP",
       "WPPP",
       "RPPR"]
EYE_Y = 6  # bottom row
EYE_X = -5  # outer column of the left eye, the right one mirrored
HEAD_FRONT = -8


def head(p):
    """The head: wool all over, but for the eyes in front and the roof of the mouth with its teeth below."""
    wool = fam.wool(p)

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down":
            return p["tooth"] if z == HEAD_FRONT and x % 2 == 0 else p["mouth"]
        if ctx.face == "north":
            for x0, step in ((EYE_X, 1), (-EYE_X - 1, -1)):
                column, row = (x - x0) * step, y - EYE_Y
                if 0 <= column < 4 and 0 <= row < 4:
                    return {"R": p["eye_ring"], "W": p["eye_white"], "P": p["pupil"], "S": p["pupil_shine"]}[
                        EYE[3 - row][column]]
        return wool(ctx)

    return paint


def jaw(p):
    """The lower jaw, wool outside, the mouth and the tongue on top, seen when it opens."""
    wool = fam.wool(p)

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "up":
            return p["tongue"] if -2 <= x < 2 and z > ctx.cube.frm[2] + 1 else p["mouth"]
        return wool(ctx)

    return paint


def teeth(p):
    """Big square teeth, one texel wide, cut out of one cube."""

    def paint(ctx):
        u = int(math.floor(ctx.model[0] - ctx.cube.frm[0]))
        if u % 2 == 1:
            return CLEAR
        if ctx.face == "down" or (ctx.face not in ("up", "down") and ctx.j == ctx.h - 1):
            return p["tooth_shadow"]
        return p["tooth"]

    return paint


def horn(p):
    return fam.banded((p["horn_light"], p["horn"], p["horn_dark"], p["horn_shine"]))


# drawn at its size: a lamb about 0.75 block wide and 0.8 tall, on long legs, its head in the ball of wool
def build(name, p):
    model = kit.Model(name, (0, 0, 1))
    root = model.bone(name, (0, 0, 0))
    body = model.bone("body", (0, 8, 0), root)
    head_bone = model.bone("head", (0, 9, -4), body)
    jaw_bone = model.bone("jaw", (0, 6, -5), head_bone)
    tail = model.bone("tail", (0, 10, 5), body)

    leg = fam.leg(p, dark_from=4)
    for bone_name, x, z in (("leg_front_left", -2.5, -2.5), ("leg_front_right", 2.5, -2.5),
                            ("leg_back_left", -2.5, 3), ("leg_back_right", 2.5, 3)):
        bone = model.bone(bone_name, (x, 5, z), body)
        model.cube(bone, (x - 1, 0, z - 1), (x + 1, 5, z + 1), leg, name=bone_name)

    wool = fam.wool(p)
    fam.fleece(model, body, (-6, 5, -4), (6, 13, 6), wool, ground=7)

    # the face in the wool: two big eyes under a cap of wool, which sticks out in front and on the sides
    model.cube(head_bone, (-5, 6, HEAD_FRONT), (5, 11, -4), head(p), name="head")
    model.cube(head_bone, (-6, 10, HEAD_FRONT - 1), (6, 13, -4), wool, name="cap")
    # a small horn curled on each side of the cap, its tip forward and down by the eye
    for side in (1, -1):
        x0, x1 = (5, 7) if side == 1 else (-7, -5)
        model.cube(head_bone, (x0, 10, -7), (x1, 12, -4), horn(p), name="horn")
        model.cube(head_bone, (x0, 8, HEAD_FRONT), (x1, 10, -6), horn(p), name="horn_tip")

    # the lower jaw, under the eyes; its teeth inside the head until the mouth opens
    model.cube(jaw_bone, (-3, 5, HEAD_FRONT), (3, 6, -5), jaw(p), name="jaw")
    model.cube(jaw_bone, (-2.5, 6, HEAD_FRONT + 0.25), (2.5, 8, HEAD_FRONT + 1.25), teeth(p), name="teeth")

    # a big puff of wool high on its back
    model.cube(tail, (-2, 9, 5.5), (2, 12, 8.5), wool, name="tail")
    return model


# animation.model.bite snaps its mouth shut, and animation.model.spit spits, at these times: GobblyEntity.BITE_TICK and
# SPIT_RELEASE_TICK are 2 ticks later
BITE_SNAP = 0.35
SPIT_RELEASE = 0.35


def spit():
    """Puffs up its cheeks rearing its head, then thrusts it forward and spits, its mouth wide open, at SPIT_RELEASE.
    Only the head, the jaw and the leaning of the body, like the bite: it may spit while backing away."""
    release, length = SPIT_RELEASE, 0.9
    return {
        "length": length, "loop": "once",
        "bones": {
            "head": {"rotation": [(0, [0, 0, 0], None), (0.25, [-22, 0, 0], O), (release, [10, 0, 0], I),
                                  (release + 0.15, [6, 0, 0], S), (length, [0, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (0.25, [0, 0.5, 0.8], O), (release, [0, -0.3, -0.6], I),
                                  (release + 0.15, [0, -0.3, -0.5], S), (length, [0, 0, 0], S)],
                     # cheeks full of slobber, emptied by the spit
                     "scale": [(0, [1, 1, 1], None), (0.25, [1.12, 1.08, 1.08], O), (release, [0.95, 1, 1.05], I),
                               (release + 0.1, [1, 1, 1], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (release - 0.05, [0, 0, 0], None), (release, [40, 0, 0], O),
                                 (release + 0.2, [35, 0, 0], S), (release + 0.35, [0, 0, 0], S)]},
            "body": {"rotation": [(0, [0, 0, 0], None), (0.25, [-6, 0, 0], O), (release, [4, 0, 0], I),
                                  (length, [0, 0, 0], S)]},
        },
    }


def main():
    # quick little steps: it walks at 40 % of its 4.8 blocks per second and runs at 4.8
    anims = fam.locomotion(walk_length=0.225, run_length=0.18, walk_swing=32, run_swing=50, walk_bounce=0.3,
                           run_bounce=0.9, tail_wag=15)
    # its head sits in the ball of wool: hardly forward, or it comes apart from it
    anims["animation.model.bite"] = fam.bite(BITE_SNAP, length=1.0, lunge=0.6, gape=50)
    anims["animation.model.spit"] = spit()
    attack_poses = [("animation.model.bite", BITE_SNAP - 0.1), ("animation.model.bite", BITE_SNAP),
                    ("animation.model.spit", 0.25), ("animation.model.spit", SPIT_RELEASE + 0.05)]
    for name, palette in (("white_gobbly", WHITE), ("black_gobbly", BLACK)):
        fam.finish(build(name, palette), anims, name, name.replace("white_gobbly", "boufton_blanc")
                   .replace("black_gobbly", "boufton_noir"), 64, 16, (1, 1, (0, 0.4, 0)), (1, 1, 0.4),
                   attack_poses=attack_poses)


if __name__ == "__main__":
    main()
