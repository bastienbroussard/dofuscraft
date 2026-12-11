"""
The strubian kolerat (Kolérat Strubien of Dofus 3, bone 917), the small rat with enormous ears the raeman of the sewers
of Astrub summons, made after its Dofus 3 sprites (dofus-tools/monstres/egouts_astrub/kolerat_strubien) in the
Minecraft style of the gobball and of the piwi: few big boxes, axis aligned, its face painted flat, two or three close
tones per material.

What tells it apart: its ears, each a crescent wider than itself, its thick black upper edge in two boxes and its dull
red membrane on one plane, cut out, dark behind; and its two huge orange eyes ringed with black under heavy eyelids, on
each side of a cream forehead. Its mouth is a box hidden in its head, black and pink, that drops when it bites.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/strubian_kolerat.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/strubian_kolerat.png
- src/client/resources/assets/dofuscraft/geckolib/animations/strubian_kolerat.animation.json: idle, walk, run, bite
  (Morstrubien) and hypnosis (Hypnose Brûlante)
- <models folder>/strubian_kolerat.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/strubian_kolerat.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import numpy as np

import field_plants as fp
import model_kit as kit
import pichons as pc
import prespic as pre
import strubian_raeman as rae  # its steps, and where the sprites are
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

NAME = "strubian_kolerat"
swing, keys, both = pc.swing, fp.keys, pre.both

P = {
    "fur_light": rgb("#c4ac8c"), "fur": rgb("#baa284"), "fur_dark": rgb("#a48a6a"), "back": rgb("#8a6c4e"),
    "back_dark": rgb("#7a5e42"), "cream": rgb("#fcf6d8"), "cream_dark": rgb("#e8deb8"),
    "black": rgb("#14100e"), "lid": rgb("#363036"), "lid_light": rgb("#4a424a"),
    "eye": rgb("#fcc81c"), "eye_dark": rgb("#f0940c"), "pupil": rgb("#4a1208"), "shine": rgb("#fffdf0"),
    "ear": rgb("#a06060"), "ear_dark": rgb("#744242"), "ear_back": rgb("#1e1a1c"), "ear_back_light": rgb("#363036"),
    "red": rgb("#84484a"), "red_dark": rgb("#603636"), "red_light": rgb("#9a5a58"),
    "mouth": rgb("#1c0a0a"), "tongue": rgb("#d8506e"), "tooth": rgb("#fffdf0"),
}


# --- materials ----------------------------------------------------------------------------------------------------

fur, back = pre.patches(P["fur_light"], P["fur"], P["fur_dark"]), pre.patches(P["back"], P["back"], P["back_dark"])


def coat(ctx):
    """Light brown, darker on its back."""
    c = ctx.cube
    depth = (ctx.local[2] - c.frm[2]) / (c.to[2] - c.frm[2])
    edge = 0.6 + 0.15 * (int(ctx.local[1]) % 3 == 0)
    return back(ctx) if ctx.face == "south" or ctx.face != "north" and depth > edge else fur(ctx)


def body(ctx):
    """A line of cream down its belly."""
    if ctx.face == "north" and abs(ctx.local[0]) < 2 and ctx.local[1] < ctx.cube.to[1] - 1:
        return P["cream"] if abs(ctx.local[0]) < 1 else P["cream_dark"]
    return coat(ctx)


def head(ctx):
    """A cream patch on its forehead, widening between its eyes, and over its head."""
    x, c = abs(ctx.local[0]), ctx.cube
    if ctx.face == "up" and ctx.local[2] < c.frm[2] + 4 and x < 2 or ctx.face == "north" and x < 2 and \
            ctx.local[1] > c.frm[1] + 2:
        return P["cream"]
    if ctx.face == "down":
        return P["mouth"] if ctx.local[2] < c.to[2] - 2 else P["fur_dark"]
    return coat(ctx)


# an eye, from the outside to the nose, top row first: K its black ring, Y, O the light and the dark of its orange, W
# its shine, R its pupil
EYE = ["KKKK",
       "KYYK",
       "YWYK",
       "YYRO",
       "YORO",
       "KKKK"]
# its eyelid, lower by its nose, . nothing
LID = ["KKKK", "LLLK", "..KK"]


def extruded(rows, colors, side):
    """A box painted by the rows of its front, going on along its other faces."""
    def paint(ctx):
        c = ctx.cube
        row = min(len(rows) - 1, max(0, int(c.to[1] - ctx.local[1])))
        out = c.to[0] - ctx.local[0] if side > 0 else ctx.local[0] - c.frm[0]
        key = rows[row][min(len(rows[0]) - 1, max(0, int(out)))]
        return CLEAR if key == "." else colors[key]

    return paint


def eye(side):
    return extruded(EYE, {"K": P["black"], "Y": P["eye"], "O": P["eye_dark"], "W": P["shine"], "R": P["pupil"]}, side)


def eyelid(side):
    return extruded(LID, {"K": P["black"], "L": P["lid"]}, side)


# the membrane of an ear, from the head to its tip, top row first: E, e its light and its dark, K the end of its black
# edge, . nothing
EAR = ["..........K..",
       "..........K..",
       ".........KKE.",
       ".........KeE.",
       "........KKeEE",
       "........KeeEE",
       ".......KKeeEE",
       "......KKeeEEE",
       "....KKKeeeEEE",
       "KKKKKKeeeEEEE",
       "eeeeeeeeEEEEE",
       "eeeeeEE..EEE.",
       ".eeEEE...EEE.",
       "..EEEEE..EE..",
       "...EE....E..."]


def ear(side):
    def paint(ctx):
        if ctx.face not in ("north", "south"):
            return CLEAR
        c = ctx.cube
        column = int(ctx.local[0] - c.frm[0]) if side > 0 else int(c.to[0] - ctx.local[0])
        key = EAR[int(c.to[1] - ctx.local[1])][column]
        if key == ".":
            return CLEAR
        if ctx.face == "south":
            return P["ear_back_light"] if key in "Ke" else P["ear_back"]
        return {"K": P["black"], "E": P["ear"], "e": P["ear_dark"]}[key]

    return paint


def horn(ctx):
    return P["ear_back_light"] if ctx.normal[1] > 0.5 or ctx.face == "south" else P["black"]


def maw(ctx):
    """Its mouth, a box that drops out of its head: its lower jaw at the bottom, its tongue, its teeth at the top."""
    c = ctx.cube
    row = int(ctx.local[1] - c.frm[1])
    if ctx.face == "down" or row == 0:
        return P["fur_light"]
    if ctx.face == "north":
        x = abs(ctx.local[0])
        if row == 1 and x < 2:
            return P["tooth"] if 1 < x else P["tongue"]
        return P["tongue"] if row == 2 and x < 1 else P["mouth"]
    return P["mouth"]


def nose(ctx):
    return P["red_light"] if ctx.face == "up" else P["red_dark"] if ctx.face == "down" else P["red"]


def arm(ctx):
    """Cream below, a red hand at its end."""
    if ctx.local[2] - ctx.cube.frm[2] < 1:
        return P["red_dark"]
    return P["cream_dark"] if ctx.face == "down" or ctx.local[1] < ctx.cube.frm[1] + 1 else P["fur_dark"]


def thigh(ctx):
    """Cream fur in front, over a part of its sides."""
    c = ctx.cube
    if ctx.face == "north" and ctx.j < 3 or ctx.face in ("east", "west") and \
            ctx.local[2] - c.frm[2] < (2, 2, 1, 0)[min(3, ctx.j)]:
        return P["cream"]
    return back(ctx)


def foot(ctx):
    return P["red_light"] if ctx.face == "up" else P["red_dark"]


def tail(ctx):
    """Brown fur at its root, then red rings."""
    along = int(ctx.local[2] - ctx.cube.frm[2])
    if along < 2:
        return P["back"]
    return P["red_dark"] if along % 3 == 1 else P["red"]


# --- the model ----------------------------------------------------------------------------------------------------

def build():
    model, root = fp.frame(NAME)
    for name, x in (("leg_left", -3), ("leg_right", 3)):
        bone = model.bone(name, (x, 3, 0.5), root)
        model.cube(bone, (x - 1.5, 1, -1.5), (x + 1.5, 5, 2.5), thigh, name="thigh")
        model.cube(bone, (x - 1, 0, -4), (x + 1, 1, 1), foot, name="foot")

    trunk = model.bone("body", (0, 2, 0.5), root)
    model.cube(trunk, (-3.5, 1, -2), (3.5, 8, 4), body, name="body")
    bone = model.bone("tail", (0, 2.5, 4), trunk, rotation=(8, 0, 0))
    model.cube(bone, (-1, 1.5, 3), (1, 3.5, 12), tail, name="tail")
    for name, x in (("arm_left", -3), ("arm_right", 3)):
        bone = model.bone(name, (x, 6, -1), trunk)
        model.cube(bone, (x - 1, 5, -4), (x + 1, 7, 0), arm, name=name)

    top = model.bone("head", (0, 7.5, 1), trunk)
    model.cube(top, (-4, 7, -4), (4, 14, 3), head, name="head")
    bone = model.bone("nose", (0, 9, -4), top, rotation=(-18, 0, 0))
    model.cube(bone, (-1, 8, -8), (1, 10, -4), nose, name="nose")
    # its mouth, hidden in its head at rest
    bone = model.bone("jaw", (0, 8, 1), top)
    model.cube(bone, (-2.5, 8, -3.5), (2.5, 13, 1.5), maw, name="jaw")

    eyes = model.bone("eyes", (0, 10.5, -4), top)
    for name, side in (("left", -1), ("right", 1)):
        bone = model.bone(f"eye_{name}", (side * 3.5, 10.5, -4), eyes)
        model.cube(bone, (side * 1.5, 8, -5), (side * 5.5, 14, -2), eye(side), name="eye")
        lid = model.bone(f"lid_{name}", (side * 3.5, 14, -4), bone)
        # not quite on the eye, which would shrink it (kit.separate_touching_faces)
        model.cube(lid, (side * 1.501, 11.001, -5.001), (side * 5.501, 14.001, -2.001), eyelid(side), inflate=0.2,
                   name="lid")

    for name, side in (("ear_left", -1), ("ear_right", 1)):
        x = side * 3.5
        bone = model.bone(name, (x, 12.5, 1), top, rotation=(0, -side * 22, 0))
        model.cube(bone, (x, 7, 0.5), (x + side * 13, 22, 1.5), ear(side), inflate=-0.45, name="ear")
        model.cube(bone, (x, 11.5, 0), (x + side * 7, 13.5, 2), horn, rotation=(0, 0, side * 8), origin=(x, 12.5, 1),
                   name="ear_edge")
        model.cube(bone, (x + side * 5.5, 12.5, 0), (x + side * 7.5, 20.5, 2), horn, rotation=(0, 0, -side * 27),
                   origin=(x + side * 6.5, 13, 1), name="ear_edge")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back), -x raises it; +z raises what is on
# its right (+x) and lowers what is on its left; positions: -z forward

# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {"bite": (0.45, 1.25), "hypnosis": (0.6, 1.6)}

# its eyelids: shut, wide open (folded up over its eyes)
SHUT, WIDE = {"scale": [1, 2.2, 1]}, {"scale": [1, 0.35, 1]}


def cast(model, length, frames):
    """prespic.cast, the whole model moving too: the poses of its root."""
    anim = pre.cast(model, length, frames)
    anim["bones"][model.name] = {"position": [
        (t, pose.get(model.name, {}).get("position", [0, 0, 0]), easing if k else None)
        for k, (t, pose, easing) in enumerate(frames)]}
    return anim


def ears(raised, back=0.0, **channels):
    """A pose of its two ears, mirrored: raised (or lowered) like wings, and thrown back."""
    return both("ear", (0, back, raised), **channels)


def lids(pose):
    return {"lid_left": pose, "lid_right": pose}


def flap(length, amount, base=0.0, beats=1, back=0.0):
    """Keyframes of its ears beating `beats` times."""
    bones = {"ear_left": [], "ear_right": []}
    for k in range(2 * beats + 1):
        up = base + (amount if k % 2 else -amount)
        for name, side in (("ear_right", 1), ("ear_left", -1)):
            bones[name].append((round(length * k / (2 * beats), 4), [0, side * back, side * up], S if k else None))
    return {name: {"rotation": v} for name, v in bones.items()}


def idle(model, length=3.2):
    """It breathes, looks around, its ears flapping slowly, and blinks."""
    L = length
    blink = keys((0, [1, 1, 1]), (L * 0.3, [1, 1, 1]), (L * 0.33, [1, 2.2, 1]), (L * 0.37, [1, 1, 1]),
                 (L * 0.7, [1, 1, 1]), (L * 0.73, [1, 2.2, 1]), (L * 0.77, [1, 1, 1]), (L, [1, 1, 1]))
    return {"length": L, "loop": "loop", "bones": {
        "body": {"position": keys((0, [0, 0, 0]), (L / 2, [0, -0.3, 0]), (L, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (L * 0.2, [-3, 12, 3]), (L * 0.42, [-3, 12, 3]),
                                  (L * 0.6, [3, -12, -3]), (L * 0.82, [3, -12, -3]), (L, [0, 0, 0]))},
        **flap(L, 5, base=2, beats=2),
        "lid_left": {"scale": blink}, "lid_right": {"scale": blink},
        "tail": {"rotation": swing(L, 14, axis=1)},
        "arm_left": {"rotation": swing(L, 6)}, "arm_right": {"rotation": swing(L, 6, 0.5)},
    }}


def scamper(model, length, amount, bounce, lean, wing, sound):
    """Its walk and its run: it leaps from one foot to the other, its ears beating like wings."""
    L = length
    anim = fp.gait(model, L, 0, bounce, 22, sway=4, nod=4, lean=lean, sound=sound)
    rae.leaps(model, anim)
    anim["bones"].update(rae.steps(model, L, amount, 1.2, shift=0.25))
    anim["bones"].update(flap(L, wing, base=4, beats=2, back=8))
    anim["bones"]["tail"] = {"rotation": keys((0, [14, 8, 0]), (L / 4, [-8, 0, 0]), (L / 2, [14, -8, 0]),
                                              (L * 3 / 4, [-8, 0, 0]), (L, [14, 8, 0]))}
    return anim


def bite(model, release, length):
    """Morstrubien: leans back, its belly forward, then leaps forward, its mouth wide open, and snaps it shut at
    `release`; it falls flat on its belly, its ears spread, then gets up."""
    root = model.name
    back = {"body": {"rotation": [-24, 0, 0], "position": [0, 0, -0.5]}, "head": {"rotation": [14, 0, 0]},
            "tail": {"rotation": [32, 0, 0]}, **ears(-6, 10), **both("arm", (-30, 0, 0))}
    leap = {root: {"position": [0, 8, -5]}, "body": {"rotation": [40, 0, 0]}, "head": {"rotation": [-52, 0, 0]},
            "jaw": {"position": [0, -5.2, -1], "rotation": [14, 0, 0]}, "tail": {"rotation": [-20, 0, 0]},
            **ears(20, 34), **both("arm", (-50, 0, 0)), **both("leg", (70, 0, 0)), **lids(WIDE)}
    snap = {root: {"position": [0, 3, -10]}, "body": {"rotation": [62, 0, 0]}, "head": {"rotation": [-52, 0, 0]},
            "tail": {"rotation": [10, 0, 0]}, **ears(-4, 20), **both("arm", (-20, 0, 0)),
            **both("leg", (78, 0, 0), position=[0, 1, 0]), **lids(SHUT)}
    flat = {root: {"position": [0, 0, -9]}, "body": {"rotation": [78, 0, 0], "position": [0, 0.4, 0]},
            "head": {"rotation": [-70, 0, 0], "position": [0, -0.5, -2.2]}, "tail": {"rotation": [-28, 0, 0]},
            **ears(-9, 8), **both("arm", (-60, 0, 0)), **both("leg", (86, 0, 0), position=[0, 1.6, 0])}
    rising = {root: {"position": [0, 1, -4]}, "body": {"rotation": [24, 0, 0], "position": [0, -1, 0]},
              "head": {"rotation": [-14, 0, 0]}, **ears(8), "tail": {"rotation": [-10, 0, 0]},
              **both("leg", (12, 0, 0), position=[0, 1, 0])}
    return cast(model, length, [(0, {}, None), (release - 0.2, back, S), (release - 0.14, back, S),
                                (release - 0.05, leap, O), (release, snap, I), (release + 0.1, flat, I),
                                (release + 0.32, flat, S), (release + 0.56, rising, S), (length, {}, S)])


def hypnosis(model, release, length):
    """Hypnose Brûlante: crouches, its head down, then stands straight up, its eyes wide open, growing, and stares,
    trembling; the rings leave from its eyes at `release`. Then it goes back down, its eyelids heavy."""
    low, up, end, tired = 0.24, 0.42, release + 0.5, release + 0.72
    crouch = {"body": {"position": [0, -0.5, 0], "rotation": [20, 0, 0]}, "head": {"rotation": [14, 0, 0]},
              **ears(-10, 6), **both("arm", (20, 0, 0)), "tail": {"rotation": [-14, 0, 0]},
              **lids({"scale": [1, 1.5, 1]})}
    stare = {"body": {"position": [0, 1, 0], "rotation": [-8, 0, 0]},
             "head": {"rotation": [6, 0, 0], "position": [0, 1, 0]}, **ears(12, -8),
             **both("arm", (-30, 0, 0)), **lids(WIDE)}
    down = {"body": {"position": [0, -0.6, 0], "rotation": [14, 0, 0]}, "head": {"rotation": [10, 0, 0]}, **ears(-8),
            **lids({"scale": [1, 1.6, 1]})}
    anim = cast(model, length, [(0, {}, None), (low, crouch, S), (up, stare, O), (end, stare, None), (tired, down, S),
                                (length, {}, S)])
    shakes = [round(up + 0.05 * (k + 1), 4) for k in range(int((end - up) / 0.05) - 1)]
    anim["bones"]["head"]["rotation"] = [(0, [0, 0, 0], None), (low, [14, 0, 0], S), (up, [6, 0, 0], O)] + [
        (t, [6, 0, 3 if k % 2 else -3], None) for k, t in enumerate(shakes)] + [
        (end, [6, 0, 0], None), (tired, [10, 0, 0], S), (length, [0, 0, 0], S)]
    anim["bones"]["eyes"]["scale"] = keys((0, [1, 1, 1]), (low, [1, 1, 1]), (up, [1.2, 1.2, 1.2]),
                                          (release, [1.4, 1.4, 1.3]), (release + 0.12, [1.25, 1.25, 1.2]),
                                          (release + 0.24, [1.38, 1.38, 1.3]), (end, [1.25, 1.25, 1.2]),
                                          (tired, [1, 1, 1]))
    return anim


def animations(model):
    anims = {"animation.model.idle": idle(model),
             "animation.model.walk": scamper(model, 0.6, 38, 1.4, 4, 9, "walk"),
             "animation.model.run": scamper(model, 0.42, 52, 2.6, 14, 13, "run"),
             "animation.model.bite": bite(model, *RELEASES["bite"]),
             "animation.model.hypnosis": hypnosis(model, *RELEASES["hypnosis"])}
    return anims, [(animation, time) for animation, time, _ in SHOTS]


def report(model, anims):
    """Where the spells leave, in units from the feet: x to its right, y up, z forward."""
    poses = kit.animation_json(anims)["animations"]
    for label, spell, bone, point in (("bite: its mouth", "bite", "head", (0, 8, -5)),
                                      ("hypnosis: its right eye", "hypnosis", "eye_right", (3.5, 11, -5)),
                                      ("hypnosis: its left eye", "hypnosis", "eye_left", (-3.5, 11, -5))):
        pose = kit.pose_from_animation(poses[f"animation.model.{spell}"], RELEASES[spell][0])
        m, o = kit.bone_matrices(model, pose)[bone]
        x, y, z = m @ np.array(point, dtype=float) + o
        print(f"  {label} at the release: x {x:+.1f}, y {y:+.1f}, z {-z:+.1f}")


BITE, HYPNOSIS = RELEASES["bite"][0], RELEASES["hypnosis"][0]
SHOTS = [("animation.model.walk", 0.0, "walk"), ("animation.model.walk", 0.15, "walk: leap"),
         ("animation.model.run", 0.0, "run"), ("animation.model.run", 0.105, "run: leap"),
         ("animation.model.bite", BITE - 0.14, "bite: leans back"),
         ("animation.model.bite", BITE - 0.05, "bite: leaps"),
         ("animation.model.bite", BITE, "bite: snaps (release)"), ("animation.model.bite", BITE + 0.2, "bite: flat"),
         ("animation.model.hypnosis", 0.24, "hypnosis: crouches"),
         ("animation.model.hypnosis", HYPNOSIS, "hypnosis: stares (release)"),
         ("animation.model.hypnosis", HYPNOSIS + 0.72, "hypnosis: goes back down")]


def main():
    rae.run_script(NAME, build, animations, "kolerat_strubien", 12, SHOTS, (64, 64), report)


if __name__ == "__main__":
    main()
