"""
The black gobball of the mod (Bouftou Noir of Dofus 3, monster 4822, bone 3663), made after the Dofus 3 sprites: the
size of a gobball, dark slate wool in tufts, a dark red face with big sleepy yellow eyes, two big smooth blue horns
standing up, dark locks hanging under its chin.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/black_gobball.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/black_gobball.png
- src/client/resources/assets/dofuscraft/geckolib/animations/black_gobball.animation.json (idle, walk, run, bite,
  rock_throw)
- <models folder>/black_gobball.bbmodel and .png, to edit it in Blockbench
- previews in --preview <folder>

Run with: python tools/models/black_gobball.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
"""
import math

import gobball_family as fam
import model_kit as kit
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

P = {
    "wool_light": rgb("#4b5b62"), "wool": rgb("#3c494f"), "wool_shadow": rgb("#2e3a3f"), "wool_dark": rgb("#2a1518"),
    "face": rgb("#35181b"), "face_dark": rgb("#241013"), "face_glow": rgb("#4c1d21"),
    "eye": rgb("#d8ca7b"), "eye_dark": rgb("#b3a55c"), "lid": rgb("#6a6241"), "lid_line": rgb("#2a2418"),
    "pupil": rgb("#1b1a16"),
    "leg": rgb("#6a6241"), "leg_dark": rgb("#5a502e"), "hoof": rgb("#283f49"), "hoof_light": rgb("#2f4a55"),
    "horn_light": rgb("#8fb5c2"), "horn": rgb("#5d889a"), "horn_dark": rgb("#415e6d"), "horn_shine": rgb("#d2e8ee"),
    "mouth": rgb("#6c1a10"), "tongue": rgb("#a0301c"), "tooth": rgb("#f2eed0"), "tooth_shadow": rgb("#c8c290"),
}

HEAD_FRONT = -11
# one eye from its outer side to the nose, top row first: L lid, B its edge, Y yellow, D its shadow, P pupil. Half
# closed, sleepy like the one of Dofus
EYE = ["LLLL",
       "BBBB",
       "YPPY",
       "DYYD"]
EYE_Y = 7  # bottom row
EYE_X = -5  # outer column of the left eye, the right one mirrored


def head(ctx):
    x, y, z = cell(ctx)
    if ctx.face == "down":
        # roof of the mouth with the upper teeth at the front
        return P["tooth"] if z == HEAD_FRONT and x % 2 == 0 else P["mouth"]
    if ctx.face == "north":
        for x0, step in ((EYE_X, 1), (-EYE_X - 1, -1)):
            column, row = (x - x0) * step, y - EYE_Y
            if 0 <= column < 4 and 0 <= row < 4:
                return {"L": P["lid"], "B": P["lid_line"], "Y": P["eye"], "D": P["eye_dark"], "P": P["pupil"]}[
                    EYE[3 - row][column]]
        # a red glow on the muzzle, between and under the eyes
        if abs(x + 0.5) < 2 and y < EYE_Y + 2:
            return P["face_glow"] if noise(x, y, z, 4) > 0.3 else P["face"]
    return P["face"] if noise(x, y, z, 3) > 0.3 else P["face_dark"]


def jaw(ctx):
    x, y, z = cell(ctx)
    c = ctx.cube
    if ctx.face == "up":
        if z == int(math.floor(c.frm[2])):
            return P["face_dark"]
        return P["tongue"] if -2 <= x < 2 and z > c.frm[2] + 1 else P["mouth"]
    if ctx.face == "down" or y == int(math.floor(c.frm[1])):
        return P["face_dark"]
    return P["face"]


def teeth(ctx):
    u = int(math.floor(ctx.model[0] - ctx.cube.frm[0]))
    if u % 2 == 1:
        return CLEAR
    if ctx.face == "down" or (ctx.face not in ("up", "down") and ctx.j == ctx.h - 1):
        return P["tooth_shadow"]
    return P["tooth"]


HORN = fam.banded((P["horn_light"], P["horn"], P["horn_dark"], P["horn_shine"]))

# drawn at its size, like the gobball: about 0.9 block wide and 1 tall, its horns going up to 1.6. Put 2 pixels back
# so that the model is centered on the hitbox
OFFSET = (0, 0, 2)


def build():
    model = kit.Model("black_gobball", OFFSET)
    root = model.bone("black_gobball", (0, 0, 0))
    body = model.bone("body", (0, 9, 0), root)
    head_bone = model.bone("head", (0, 10, -7), body)
    jaw_bone = model.bone("jaw", (0, 7, -8), head_bone)
    tail = model.bone("tail", (0, 12, 8), body)

    leg = fam.leg(P, dark_from=4)
    for name, x, z in (("leg_front_left", -4, -4), ("leg_front_right", 4, -4),
                       ("leg_back_left", -4, 5), ("leg_back_right", 4, 5)):
        bone = model.bone(name, (x, 5, z), body)
        model.cube(bone, (x - 1.5, 0, z - 1.5), (x + 1.5, 5, z + 1.5), leg, name=name)

    wool = fam.wool(P, patch_size=3)
    fam.fleece(model, body, (-8, 4, -7), (8, 16, 9), wool, ground=7)

    # the face under a fringe of wool
    model.cube(head_bone, (-5, 6, HEAD_FRONT), (5, 12, -7), head, name="head")
    model.cube(head_bone, (-6, 11, HEAD_FRONT - 1), (6, 15, -7), wool, name="fringe")
    # a big smooth horn on each side of the face, out of the cheek and up, leaning out then back in at its tip
    for side in (1, -1):
        fam.chain(model, head_bone, (7 * side, 8, -9.5), [
            (5, 5, 5, (0, 0, -22 * side), 1),
            (4, 6, 4, (4, 0, -6 * side), 1),
            (3, 5, 3, (10, 0, 8 * side), 1),
            (2, 4, 2, (14, 0, 22 * side), 0),
        ], HORN, name="horn")

    # the lower jaw, its teeth inside the head until the mouth opens, and dark locks hanging under the chin
    model.cube(jaw_bone, (-4, 5, HEAD_FRONT - 0.5), (4, 6, -7.5), jaw, name="jaw")
    model.cube(jaw_bone, (-3.5, 7, HEAD_FRONT + 0.25), (3.5, 9, HEAD_FRONT + 1.25), teeth, name="teeth")
    model.cube(jaw_bone, (-4, 1, HEAD_FRONT - 0.75), (4, 6, HEAD_FRONT - 0.75),
               fam.locks({**P, "wool_dark": rgb("#1e2529")}, [(-2.5, 2, 1.4), (0, 1, 1.6), (2.5, 2, 1.4)], 6, 5),
               name="chin_locks")

    model.cube(tail, (-2, 11, 7.5), (2, 14, 10.5), wool, name="tail")
    return model


# animation.model.bite snaps its mouth shut at this time (BlackGobballEntity.BITE_TICK is 2 ticks later)
BITE_SNAP = 0.35
# animation.model.rock_throw: its horns dig into the ground from DIG to FLING, then fling up the rock dug out
# (BlackGobballEntity.ROCK_DIG_FROM_TICK, ROCK_DIG_TO_TICK and ROCK_RELEASE_TICK are 2 ticks later)
DIG, FLING = 0.45, 0.65


def rock_throw():
    """Like the one of the royal gobball, quicker: rears, plants its big horns in the ground and digs, then flings up
    the rock it dug out."""
    dug_in, thrown = 105, -35
    dug = FLING - 0.025
    return {
        "length": 1.6, "loop": "once",
        "bones": {
            "head": {"rotation": [(0, [0, 0, 0], None), (0.2, [-12, 0, 0], O), (DIG, [dug_in, 0, 0], I),
                                  (DIG + 0.05, [dug_in + 5, 8, 6], S), (DIG + 0.1, [dug_in - 1, -8, -6], S),
                                  (DIG + 0.15, [dug_in + 5, 6, 4], S), (dug, [dug_in, 0, 0], S),
                                  (FLING, [thrown, -5, -8], None), (0.95, [thrown + 10, -5, -8], S),
                                  (1.5, [0, 0, 0], S)]},
            "jaw": {"rotation": [(0, [0, 0, 0], None), (dug, [0, 0, 0], None), (FLING, [40, 0, 0], None),
                                 (1.1, [0, 0, 0], S)]},
            "body": {"rotation": [(0, [0, 0, 0], None), (0.2, [-4, 0, 0], O), (DIG, [14, 0, 0], I),
                                  (dug, [14, 0, 0], None), (FLING, [-10, 0, 0], None), (1.25, [0, 0, 0], S)],
                     "position": [(0, [0, 0, 0], None), (0.2, [0, 0, 1], O), (DIG, [0, -1.5, -1], I),
                                  (dug, [0, -1.5, -1], None), (FLING, [0, 1, 0], None), (1.25, [0, 0, 0], S)],
                     "scale": [(0, [1, 1, 1], None), (dug, [1, 1, 1], None), (FLING, [1.06, 1.06, 1.06], None),
                               (FLING + 0.1, [1, 1, 1], S)]},
            "tail": {"rotation": [(0, [0, 0, 0], None), (dug, [0, 0, 0], None), (FLING, [-30, 0, 0], None),
                                  (1.5, [0, 0, 0], S)]},
            **fam.legs([(0, [0, 0, 0], None), (DIG, [-18, 0, 0], I), (dug, [-18, 0, 0], None),
                        (FLING, [-40, 0, 0], None), (1.1, [0, 0, 0], S)],
                       [(0, [0, 0, 0], None), (DIG, [15, 0, 0], I), (dug, [15, 0, 0], None),
                        (FLING, [-10, 0, 0], None), (1.1, [0, 0, 0], S)]),
        },
    }


def main():
    # like the gobball: a trot for its stroll, a gallop at its 3.6 blocks per second
    anims = fam.locomotion(walk_length=0.4, run_length=0.3, walk_swing=30, run_swing=48, walk_bounce=0.4,
                           run_bounce=1.2, tail_wag=10)
    anims["animation.model.bite"] = fam.bite(BITE_SNAP)
    anims["animation.model.rock_throw"] = rock_throw()
    attack_poses = [("animation.model.bite", BITE_SNAP - 0.1), ("animation.model.rock_throw", 0.2),
                    ("animation.model.rock_throw", DIG + 0.1), ("animation.model.rock_throw", FLING + 0.05)]
    fam.finish(build(), anims, "black_gobball", "bouftou_noir", 64, 12, (1.5, 2, (0, 0.75, 0)), (1.5, 2, 0.75),
               attack_poses=attack_poses)


if __name__ == "__main__":
    main()
