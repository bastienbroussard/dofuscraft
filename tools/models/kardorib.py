"""
The kardorib, the beast of the crypt of Kardorim (monster 4052, bone 296), made after its Dofus 3 sprites
(dofus-tools/monstres/incarnam/kardorib/sprites) in the simple Minecraft style of the boar: few big boxes, one texel per
unit, two or three close tones per material, everything small painted.

A skeleton on four legs: one long body going down from its high hips to its low head, its vertebrae, its ribs, its pink
shoulder blades and its pelvis painted on it; three big curved thorns on its back, on one plane; four stumps of legs; a
tail of bones in two boxes; the big skull of a beast, black eyes under pale brows, its nose and its fangs on a snout,
and two big brown horns, thick out of its cheeks, then up. Its eyes are black holes: nothing of it glows.

It is posed, compared with its sprites and written like the chafers: see incarnam_chafers.py, whose tools it uses.

Writes src/client/resources/assets/dofuscraft/geckolib/models/kardorib.geo.json, its animations (idle, walk, run,
attack, spawn), textures/entity/mob/kardorib.png and its empty kardorib_glowmask.png, and kardorib.bbmodel and .png in
the folder of the models, to edit it in Blockbench (not overwritten without --force).

Run with: python tools/models/kardorib.py [--models E:/Desktop/dofuscraft_models] [--preview build/incarnam]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math

import incarnam_chafers as chafers
import model_kit as kit
from gobball_family import CLEAR, I, O, S, rgb
from incarnam_chafers import Poser, Spell, animation, inside, step

NAME = "kardorib"
RELEASES = {"attack": (0.85, 1.3)}  # when it strikes, and the length of its animation: its entity is written with them
SPAWN = 1.1

# taken on the sprites, the ones of the sides a little lighter: the game shades them
P = {
    "light": rgb("#fff5e4"), "bone": rgb("#fcdfce"), "pink": rgb("#e7caba"), "shade": rgb("#d3a794"),
    "deep": rgb("#9c7163"), "hollow": rgb("#61473c"), "rib": rgb("#f6f0ef"),
    "blade": rgb("#f0cebc"), "blade_dark": rgb("#d59d85"), "ring": rgb("#dcb29c"),
    "limb": rgb("#d9c0b6"), "limb_light": rgb("#e9d9d4"), "joint": rgb("#8f6f68"),
    "horn_light": rgb("#c7a394"), "horn": rgb("#ad7e6a"), "horn_dark": rgb("#80604f"),
    "cheek": rgb("#e0a78f"), "cheek_dark": rgb("#c08870"), "black": rgb("#0e0a0a"), "tooth": rgb("#fff3cf"),
}


# --- materials ----------------------------------------------------------------------------------------------------
# the letters of the pictures below; their rows from the top, a side from its front to its back

KEYS = {"L": "light", "B": "bone", "p": "pink", "s": "shade", "D": "deep", "h": "hollow", "R": "rib", "b": "blade",
        "e": "blade_dark", "r": "ring", "o": "cheek", "d": "cheek_dark", "K": "black", "T": "tooth", "m": "limb",
        "M": "limb_light", "j": "joint", "x": "pink"}
FLANK = ["LLLpLLLpLLLpLLLpLLLp",  # its vertebrae, its shoulder blade, its ribs, its pelvis
         "BBBpBBBpBBBpBBBpBBBp",
         "bbbbbbRRhRRhRRhrrrrr",
         "bbbbbbRRhRRhRRhrrrrr",
         "bbbbbeRRhRRhRRhrhhrr",
         "ebbbbeRRhRRhRRhrhhrr",
         "eebbeeRRhRRhRRhrrrrs",
         "heeeehRRhRRhRRhsssss",
         "hhhhhhhhhhhhhhhhhhhh"]
SKULL = ["LLLLLLLLLLLL",
         "LLLLLLLLLLLL",
         "LKKLLooLLKKL",
         "LKKKKooKKKKL",
         "BKKKKooKKKKB",
         "oBKKKooKKKBo",
         "ooBBooooBBoo",
         "oooooooooooo",
         "dddddddddddd",
         "dddddddddddd"]
CHEEK = ["LLLLLLLLB", "LLLLLLLLB", "LLLLLLLBB", "LLLLLLBBB", "BLLLLBBBB", "oBBBBBBBs", "ooBBBBsss", "oooosssss",
         "ddddsssss", "ddddddddd"]
SNOUT = ["LLLLLLLL", "LKKLLKKL", "oooooooo", "TTKTTKTT", "KKKKKKKK"]
JOWL = ["LLLL", "LLLo", "oooo", "TTKT", "KKKK"]
LEG = ["MMmm", "MMmm", "MMmm", "Mmmm", "jjjj", "jjjj", "Mmmm", "Mmmm", "Mmmm", "LLLL", "LLLL", "LLLL", "LjLj"]
THORNS = ["..............xx....",  # three big thorns leaning back, seen from their side
          ".............Lx.....",
          "....xx......LLx.....",
          "...Lx.......LLx...xx",
          "..LLx......LLLx..Lx.",
          "..LLx......LLLx.LLx.",
          ".LLLLx....LLLLx.LLLx",
          ".LLLLx....LLLLLxLLLx"]


def picture(rest, **faces):
    """A picture on some faces of a box, `side` on its two sides; `rest`: the colour of the others, or a material."""
    def paint(ctx):
        side = ctx.face in ("east", "west")
        rows = faces.get("side" if side else ctx.face)
        if rows is None:
            return rest(ctx) if callable(rest) else P[rest]
        letter = rows[ctx.j][inside(ctx, 2) if side else ctx.i]
        return CLEAR if letter == "." else P[KEYS[letter]]

    return paint


def back(ctx):
    """The top of its body: its vertebrae, pale in the middle, a darker line between them; its ends in the shade."""
    if ctx.face != "up":
        return P["deep"] if ctx.face == "down" else P["shade"] if 2 < ctx.i < ctx.w - 3 and ctx.j < 6 else P["pink"]
    edge = min(ctx.i, ctx.w - 1 - ctx.i)
    return P["pink"] if inside(ctx, 2) % 4 == 3 else P["light"] if edge > 2 else P["bone"] if edge else P["pink"]


def tail(ctx):
    """Vertebrae three texels long."""
    if ctx.face == "down":
        return P["deep"]
    if ctx.face in ("north", "south"):
        return P["bone"]
    return P["shade"] if inside(ctx, 2) % 3 == 2 or ctx.face != "up" and ctx.j == ctx.h - 1 else P["light"] \
        if ctx.face == "up" or ctx.j == 0 else P["bone"]


def horn(ctx):
    """Brown, ringed every three texels along it, paler at the end of its tip."""
    if ctx.cube.name == "horn_tip":
        return P["horn_light"] if ctx.face == "up" or ctx.j < 4 else P["horn_dark" if ctx.j % 3 == 2 else "horn"]
    if ctx.face in ("east", "west", "down"):
        return P["horn_dark"]
    return P["horn_dark" if inside(ctx, 0) % 3 == 2 else "horn_light" if ctx.face == "up" else "horn"]


# --- the model ----------------------------------------------------------------------------------------------------

TAIL = ("tail_1", "tail_2")
TAIL_REST = (-14, 16)  # how high each part of its tail points, behind it
BODY, HEAD = 15, 6  # how much they lean forward at rest
FEET = {"front_left": (-6, 0, -6.6, -8), "front_right": (6, 0, -6.6, 8),
        "rear_left": (-5.4, 0, 8.6, -10), "rear_right": (5.4, 0, 8.6, 10)}


def build():
    model = kit.Model(NAME)
    root = model.bone(NAME, (0, 0, 0))
    body = model.bone("body", (0, 14, 6), root)
    model.cube(body, (-5, 10, -8), (5, 19, 12), picture(back, side=FLANK), name="body")
    model.cube(body, (0, 19, -8), (0, 27, 12), picture("light", side=THORNS), name="thorns")
    for end, z in (("front", -5), ("rear", 8)):
        for side, x in (("left", -5), ("right", 5)):
            leg = model.bone(f"leg_{end}_{side}", (x, 11, z), body)
            model.cube(leg, (x - 2, 0, z - 2), (x + 2, 13, z + 2),
                       picture("limb_light", north=LEG, south=LEG, side=LEG), name="leg")

    head = model.bone("head", (0, 15, -8), body)
    model.cube(head, (-6, 9, -17), (6, 19, -8), picture("light", north=SKULL, side=CHEEK, down=["dddddddddddd"] * 9,
                                                         south=["ssssssssssss"] * 10), name="skull")
    model.cube(head, (-4, 8, -21), (4, 13, -17), picture("light", north=SNOUT, side=JOWL, down=["KKKKKKKK"] * 4),
               name="snout")
    for s in (-1, 1):  # thick out of its cheek, then up and ahead, thinner
        low, high = sorted((5 * s, 12 * s))
        model.cube(head, (low, 9, -15), (high, 15, -9), horn, rotation=(0, 0, -6 * s), origin=(6 * s, 12, -12),
                   name="horn")
        low, high = sorted((9.5 * s, 12.5 * s))
        model.cube(head, (low, 12, -15), (high, 22, -12), horn, rotation=(22, 0, 8 * s), origin=(11 * s, 12, -13),
                   name="horn_tip")

    first = model.bone("tail_1", (0, 16, 11), body)
    model.cube(first, (-2, 14, 11), (2, 18, 20), tail, name="tail")
    second = model.bone("tail_2", (0, 16, 20), first)
    model.cube(second, (-1.5, 14.5, 19), (1.5, 17.5, 29), tail, name="tail")

    poser = Poser(model, tuple(FEET), spine=("body", "head"))
    return model, poser.hold(hips=(0, 0, 0), body=(BODY, 0, 0), head=(HEAD, 0, 0), feet=FEET, aims=tail_up(TAIL_REST))


def tail_up(heights, side=0.0):
    """Where each part of its tail points: how high, and how far to its left, more at its end."""
    return {bone: (high, side * (0.6 + 0.6 * k), 0) for k, (bone, high) in enumerate(zip(TAIL, heights))}


# --- animations ---------------------------------------------------------------------------------------------------

def idle(p):
    """It breathes, its tail waving; then (AnimAttaque3) lowers its head, stands up and roars, its head high; then it
    bends down on its forelegs, its tail straight up, and wags it."""
    p.start()
    frames = []
    for t, part, side in ((0, 0, 0), (0.6, 0.7, 14), (1.2, 1, 0), (1.8, 0.4, -14), (2.3, 0, 0)):
        frames.append((t, p.pose(body=(BODY - 2 * part, 0, 0), head=(HEAD + 4 * part, 0, 0), hips=(0, 0.3 * part, 0),
                                 aims=tail_up(TAIL_REST, side)), S))
    up = dict(body=(-2, 0, 0), hips=(0, -0.4, 0.6), aims=tail_up((-24, 4)))
    play = dict(body=(25, 0, 0), head=(12, 0, 0), hips=(0, 1, 1))
    moments = [(2.6, dict(body=(20, 0, 0), head=(16, 0, 0), aims=tail_up((-12, 0))))]
    for k in range(6):
        moments.append((round(3.0 + 0.14 * k, 2), {**up, "head": (-18 if k % 2 else -9, 5 if k % 2 else -5, 0)}))
    moments.append((4.05, {**play, "aims": tail_up((60, 84))}))
    for k, side in enumerate((26, -26, 22, -18)):
        moments.append((round(4.25 + 0.17 * k, 2), {**play, "aims": tail_up((56, 76), side)}))
    frames += [(t, p.pose(**spec), S) for t, spec in moments] + [(5.5, p.pose(aims=tail_up(TAIL_REST)), S)]
    return animation(p, 5.5, frames, "loop", every=0.12)


def gait(p, length, offsets, stride, lift, planted, beats, style, sounds):
    """Its four legs, each one with its own place in the step: offsets gives when each foot lands. style(wave) gives the
    rest of its body, wave(shift) going from 1 to -1 and back, at its highest when the phase is `shift`."""
    p.start()
    frames = []
    for k in range(beats + 1):
        phase, feet = k / beats, {}
        for name, (x, _, z, yaw) in FEET.items():
            y, ahead = step(phase - offsets[name], stride, planted, lift)
            feet[name] = (x * 0.94, y, z + ahead, yaw * 0.6)
        spec = style(lambda shift=0.0, times=1: math.cos(2 * math.pi * times * (phase - shift)))
        frames.append((round(length * phase, 4), p.pose(feet=feet, **spec), None))
    return animation(p, length, frames, "loop", [(round(length * at, 3), name) for at, name in sounds], every=None)


def walk(p):
    """AnimMarche: one leg after the other, a hind one then the front one of the same side; its low head swings, its
    tail follows."""
    def style(wave):
        return dict(hips=(0.4 * wave(0.3), 0.2 + 0.3 * wave(0.1, 2), 0), body=(BODY + wave(0.2, 2), 3 * wave(0.05),
                                                                              3 * wave(0.3)),
                    head=(HEAD + 4 * wave(0.35, 2), -6 * wave(0.1), 0),
                    aims=tail_up([a + 5 * wave(0.14 * n, 2) for n, a in enumerate(TAIL_REST)], 12 * wave(0.25)))

    return gait(p, 0.84, {"rear_left": 0, "front_left": 0.25, "rear_right": 0.5, "front_right": 0.75}, 3.6, 2.4, 0.66,
                12, style, [(0.0, "walk"), (0.5, "walk")])


def run(p):
    """AnimCourse: a gallop. It lands on its forelegs, its hips thrown up and its tail curling down behind them, gathers
    its four legs under it, then its hind legs throw it ahead, stretched out."""
    def style(wave):
        land = wave(0.1)  # 1 on its forelegs, -1 stretched out
        return dict(hips=(0, 1.8 + 1.2 * land, 0.8 * wave(0.35)), body=(BODY - 1 + 15 * land, 0, 0),
                    head=(4 + 8 * wave(0.16), 0, 0), aims=tail_up((-8 - 18 * wave(0.14), 2 - 40 * wave(0.22))))

    return gait(p, 0.52, {"front_left": 0.0, "front_right": 0.07, "rear_left": 0.46, "rear_right": 0.53}, 5.6, 3.6, 0.3,
                14, style, [(0.02, "run"), (0.48, "run")])


ATTACK = ("AnimAttaque0_1", 21, 33)  # its Dofus animation, the frame it strikes at, its number of frames


def attack(p):
    """Charge (AnimAttaque0): throws its head up and aside, slams it down between its forelegs, its tail straight up,
    and digs in, scraping the ground, its tail slowly coming down; at `release` it thrusts its horns far ahead and up,
    its head turning over, then comes back on its feet."""
    p.start()
    s = Spell(p, *RELEASES["attack"], *ATTACK[1:])
    s.at(2.5, body=(10, 0, 0), head=(2, 4, 4), aims=tail_up((-18, 10)))
    s.at(5, hips=(0, -0.4, 1), body=(-12, 5, 3), head=(-26, 20, 26), aims=tail_up((-10, 56)))
    s.at(7, None, hips=(0, 0.4, 1.2), body=(22, 6, 0), head=(8, 26, 14), aims=tail_up((42, 84)))
    low = dict(hips=(0, 1.6, 1.6), body=(26, 8, 0), head=(12, 24, 6))
    s.at(8.5, O, **low, aims=tail_up((66, 100)))
    # one foreleg after the other scrapes the ground
    for frame, foot, place, tail_at in (
            (10.5, "front_left", (2, -9), (58, 84)), (12, "front_left", (0, -4.6), (53, 70)),
            (13.5, "front_right", (2, -9), (46, 48)), (15, "front_right", (0, -4.6), (40, 30)),
            (16.5, "front_left", (2, -8.6), (34, 12)), (18, "front_left", (0, -4.6), (28, 0))):
        x, _, _, yaw = FEET[foot]
        down = place[0] == 0
        s.at(frame, S, **{**low, "hips": (0.5 if x < 0 else -0.5, 1.4 if down else 1.8, 2 if down else 1.6),
                          "head": (14 if down else 10, 24, 6 if down else 3)},
             feet={foot: (x, place[0], place[1], yaw)}, aims=tail_up(tail_at))
    s.at(20, S, **{**low, "hips": (0, 1.4, 2.6), "head": (10, 18, 3)}, aims=tail_up((22, -14)))
    ahead = {"front_left": (-6, 0, -10, -8), "front_right": (6, 0, -8.6, 8),
             "rear_left": (-5.4, 0, 6.4, -8), "rear_right": (5.4, 0, 5, 8)}
    s.at(20.5, I, hips=(0, -0.2, -0.6), body=(20, 3, 0), head=(8, 10, 2),
         feet={"rear_left": (-5.4, 1.6, 7.6, -9), "rear_right": (5.4, 1.4, 7, 9), "front_left": (-6, 1.6, -8, -8)},
         aims=tail_up((26, 24)))
    s.at(21, None, hips=(0, -1, -5), body=(11, 0, 0), head=(6, 0, 0), feet=ahead, aims=tail_up((34, 78)))
    s.at(22.5, O, hips=(0, -0.4, -5.6), body=(-4, -5, -8), head=(-24, -14, -44), feet=ahead, aims=tail_up((24, 84)))
    s.at(24.5, S, hips=(0, -0.8, -4), body=(10, -4, -5), head=(-6, -10, -30), feet=ahead, aims=tail_up((10, 50)))
    s.at(28, S, hips=(0, 0.2, 0), body=(19, 0, 0), head=(10, 6, 0),
         feet={"front_left": (-6, 1.2, -7, -8), "rear_right": (5.4, 1, 7.6, 10)}, aims=tail_up((-12, 8)))
    s.frames.append((s.length, p.pose(aims=tail_up(TAIL_REST)), S))
    return animation(p, s.length, s.frames)


def spawn(p):
    """Its bones come out of the ground one after the other, each flying to its place and locking in: its body, its
    legs, its skull, its tail; then it shakes itself from its head to its tail, and stands."""
    p.start()
    rest = p.pose(aims=tail_up(TAIL_REST))
    # when each one leaves the ground, when it is in its place, where it starts in the space of its parent, how it is
    # turned
    parts = {"body": (0, 0.34, (0, -30, 0), (24, 0, 30)),
             "leg_rear_left": (0.12, 0.42, (9, -10, 5), (40, 0, 60)),
             "leg_rear_right": (0.16, 0.46, (-9, -10, 5), (-30, 0, -70)),
             "leg_front_left": (0.22, 0.52, (9, -14, -5), (-50, 0, 50)),
             "leg_front_right": (0.26, 0.56, (-9, -14, -5), (30, 0, -60)),
             "head": (0.28, 0.62, (0, -20, -9), (50, 30, -40)),
             "tail_1": (0.3, 0.58, (0, -16, 5), (-40, 0, 30)), "tail_2": (0.4, 0.68, (0, -12, 4), (40, 0, -40))}
    frames = []
    for t in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.66, 0.72):
        pose = {bone: dict(channels) for bone, channels in rest.items()}
        for bone, (start, end, offset, turn) in parts.items():
            part = min(1, max(0, (t - start) / (end - start)))
            left = (1 - part) ** 2 * (1 - 1.9 * part)  # goes a little too far, then back
            channels = pose.setdefault(bone, {})
            base, turned = channels.get("position", [0, 0, 0]), channels.get("rotation", [0, 0, 0])
            channels["position"] = [a + b * left for a, b in zip(base, offset)]
            channels["rotation"] = [a + b * left for a, b in zip(turned, turn)]
        frames.append((t, pose, None))
    for k, t in enumerate((0.78, 0.84, 0.9, 0.96, 1.02)):
        s, fade = 1 if k % 2 else -1, (1, 1, 0.8, 0.6, 0.3)[k]
        frames.append((t, p.pose(hips=(0, -0.6 * fade, 0), body=(BODY - 2, 0, 7 * s * fade),
                                 head=(2, 14 * s * fade, -20 * s * fade),
                                 aims=tail_up([a + 22 * fade for a in TAIL_REST], -30 * s * fade)), None))
    frames.append((SPAWN, p.pose(aims=tail_up(TAIL_REST)), S))
    p.aimed.clear()
    return animation(p, SPAWN, frames, every=None)


def animations(p):
    return {"idle": idle(p), "walk": walk(p), "run": run(p), "attack": attack(p), "spawn": spawn(p)}


MOBS = {NAME: (build, animations, None, {"horns": ("head", (0, 15, -20))})}


def moments(anims):
    """What to compare with the sprites, and its coming out of the ground, which has none."""
    rows = []
    for key, source, count in (("walk", "AnimMarche_1", 18), ("run", "AnimCourse_1", 10)):
        length = anims[f"animation.model.{key}"]["length"]
        rows.append((key, source, [(round(count * k / 6), length * k / 6) for k in range(6)]))
    timer = Spell.__new__(Spell)
    (timer.release, timer.length), (_, timer.shot, timer.count) = RELEASES["attack"], ATTACK
    for frames in ((5, 7, 9, 14, 18, 20), (22, 23, 24, 26, 29, 32)):
        rows.append(("attack", ATTACK[0], [(frame, timer.time(frame)) for frame in frames]))
    return rows + [("spawn", None, [(0, t) for t in (0.1, 0.25, 0.4, 0.55, 0.72, 0.84)])]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    chafers.run(NAME, build, animations, parser.parse_args(), None, moments, RELEASES, MOBS[NAME][3])


if __name__ == "__main__":
    main()
