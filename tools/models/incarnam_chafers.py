"""
The five chafers of Incarnam, made after their Dofus 3 sprites (dofus-tools/monstres/incarnam/<id>/sprites) in the
simple Minecraft style of the crooket and of the country guardian: few big boxes, one texel per unit, two or three close
tones per material, everything small painted.

One squat skeleton for all: a big cubic skull pushed forward, nearly half of its height, its black sockets, its nose and
its open mouth painted on it; a small hunched body with its ribs and its pelvis painted; two arms and two legs in one
piece, in big boots. They are left-handed. Over it, the gear of each one:
- chafer_novice (Chafer Débutant, monster 4046, bone 288): nothing but its black boots with a gold band, its knee caps
  and an enormous notched curved sword
- chafer_sneak (Chafer Furtif, 4047): the same one, a see-through blue-green ghost (every texel half transparent)
- chafer_scout (Chafer Éclaireur, 4048, bone 422): a dark hood with a beige hem for a head, a ragged cape, a bow made of
  bones in its left hand, an arrow in the other, a quiver of big feathered arrows on its back
- chafer_pikeman (Chafer Piquier, 4049, bone 421): an olive helmet with a gold rim and horns, a kilt, a huge shield of
  planks on its right, a long spear with a little skull under its blade
- chafer_sergeant (Sergent Chafer, 4050, bone 313): a dark red helmet with its red crest and its skull, a torn dark red
  cape, a breastplate, a golden bracer with a skull, the same sword with a golden guard

Their poses are given by the directions of their hips, chest and head, by where their hands and their feet are and where
their weapons point (see Poser), and by the frame of the Dofus animation they come from (see Spell).

Writes for each:
- src/client/resources/assets/dofuscraft/geckolib/models/<id>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<id>.png, and <id>_glowmask.png (the lights of its eyes,
  empty for those which have none)
- src/client/resources/assets/dofuscraft/geckolib/animations/<id>.animation.json: idle, walk, run, and its spells
- <models folder>/<id>.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- with --preview <folder>: <folder>/<id>/comparaison.png, the model next to the sprites, pose by pose, and front.png,
  the model alone

Run with: python tools/models/incarnam_chafers.py [--only <id>] [--models E:/Desktop/dofuscraft_models]
[--preview build/incarnam] [--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gobball_family as fam
import miliboowolf as mil
import model_kit as kit
from gobball_family import CLEAR, I, O, S, cell, noise, rgb

SPRITES = Path("E:/Desktop/dofus-tools/monstres/incarnam")

# when the spells leave in their animations, and their lengths: the entities are written with them
RELEASES = {
    "chafer_novice": {"attack": (0.4, 1.0), "cast": (0.4, 1.0)},
    "chafer_sneak": {"attack": (0.4, 1.0), "cast": (0.4, 1.0), "hide": (0.4, 1.0)},
    "chafer_scout": {"attack": (0.9, 2.0), "cast": (0.9, 2.0)},
    "chafer_pikeman": {"attack": (0.7, 1.65), "cast": (0.45, 1.65)},
    "chafer_sergeant": {"attack": (0.4, 1.0), "cast": (0.4, 1.0)},
}

# the Dofus animation of each spell, the frame it leaves at (SHOT), its number of frames
SOURCES = {
    "chafer_novice": {"attack": ("AnimAttaque0_1", 8, 24), "cast": ("AnimAttaque1_1", 8, 24)},
    "chafer_sneak": {"attack": ("AnimAttaque0_1", 8, 24), "cast": ("AnimAttaque1_1", 8, 24),
                     "hide": ("AnimAttaque1_1", 8, 24)},
    "chafer_scout": {"attack": ("AnimAttaque2_1", 23, 50), "cast": ("AnimAttaque901_1", 23, 50)},
    "chafer_pikeman": {"attack": ("AnimAttaque1_1", 17, 41), "cast": ("AnimAttaque0_1", 10, 41)},
    "chafer_sergeant": {"attack": ("AnimAttaque0_1", 8, 24), "cast": ("AnimAttaque1_1", 7, 24)},
}

# --- colours, taken on the sprites --------------------------------------------------------------------------------

BONES = {
    "bone_light": rgb("#fdf4e3"), "bone": rgb("#eadccd"), "bone_dark": rgb("#cbb3a5"), "bone_line": rgb("#9c735a"),
    "pelvis_light": rgb("#e9e3cb"), "pelvis": rgb("#d8cfb1"), "pelvis_dark": rgb("#b3a684"),
    "blade": rgb("#e8c3b0"),  # the shoulder blades
    "hollow": rgb("#17110f"), "gap": rgb("#6d4d3e"), "red_light": rgb("#d89c8e"),
    "crack": rgb("#ead9a4"), "tooth": rgb("#fff9ec"), "glint": rgb("#6fd3e2"),
    "iron_light": rgb("#d9d5d8"), "iron": rgb("#a7a1a4"), "spike": rgb("#f4f2fa"),
}
STEEL = {
    "steel_light": rgb("#f4f4f4"), "steel": rgb("#d6d6d8"), "steel_dark": rgb("#a5a5a8"), "spine": rgb("#2f2926"),
}
NOVICE = {
    **BONES, **STEEL,
    "boot_light": rgb("#4d433c"), "boot": rgb("#39322e"), "boot_dark": rgb("#28221f"),
    "shoe_light": rgb("#5c514a"), "shoe": rgb("#443b36"), "shoe_dark": rgb("#2a2421"), "band": rgb("#ffd028"),
    "guard_light": rgb("#4a403a"), "guard": rgb("#2c2623"),
}


def ghost(color, alpha=150):
    """A colour of the novice as the see-through ghost has it: pale blue-green, its light and its dark kept."""
    r, g, b, _ = color
    light = (0.3 * r + 0.59 * g + 0.11 * b) / 255
    warm = max(0.0, (r + g) / 2 - b) / 255  # its gold stays a little yellow
    dark, pale = (32, 82, 84), (172, 242, 236)
    mixed = [a + (c - a) * light ** 0.8 for a, c in zip(dark, pale)]
    gold = (150, 168, 74)
    part = max(0.0, min(1.0, (warm - 0.3) * 3))
    return tuple(int(round(m + (y - m) * part)) for m, y in zip(mixed, gold)) + (alpha,)


SNEAK = {name: ghost(color) for name, color in NOVICE.items()}
SNEAK.update(glint=rgb("#4fe8ea")[:3] + (235,), hollow=(18, 62, 66, 190))

SCOUT = {
    **BONES, "glint": rgb("#b9d82c"),
    "boot_light": rgb("#33454a"), "boot": rgb("#27363a"), "boot_dark": rgb("#1b2629"),
    "shoe_light": rgb("#3d565a"), "shoe": rgb("#2c3d41"), "shoe_dark": rgb("#1b2629"),
    "hood_light": rgb("#374850"), "hood": rgb("#2a363b"), "hood_dark": rgb("#1b2327"), "hem": rgb("#b3a98f"),
    "hem_dark": rgb("#8f866f"), "cape_light": rgb("#33352b"), "cape": rgb("#26271f"),
    "quiver_light": rgb("#553a12"), "quiver": rgb("#402a08"), "quiver_dark": rgb("#2c1b02"),
    "rim_light": rgb("#f0983c"), "rim": rgb("#d9812a"),
    "feather_light": rgb("#fbf0bc"), "feather": rgb("#efdf9c"), "wood_light": rgb("#c8761f"), "wood": rgb("#a65c14"),
    "joint": rgb("#f3b491"), "horn_light": rgb("#cdc4b0"), "horn": rgb("#aca28c"),
    "steel_light": rgb("#eceef0"), "steel": rgb("#c6cacd"), "string": rgb("#1c2126"),
}
PIKEMAN = {
    **BONES, "spike": rgb("#c9cf1e"),
    "boot_light": rgb("#67650d"), "boot": rgb("#545103"), "boot_dark": rgb("#3c3a02"),
    "shoe_light": rgb("#6f655f"), "shoe": rgb("#574e49"), "shoe_dark": rgb("#332d2a"), "band": rgb("#f2b70d"),
    "gold_light": rgb("#ffb64a"), "gold": rgb("#ea9a25"), "gold_dark": rgb("#b76f12"),
    "cloth_light": rgb("#8a8412"), "cloth": rgb("#6b690a"), "cloth_dark": rgb("#5c5a08"),
    "helm_light": rgb("#7c7a0c"), "helm": rgb("#626007"), "helm_dark": rgb("#464402"),
    "horn_light": rgb("#dbe02c"), "horn": rgb("#b9bd16"),
    "plank_light": rgb("#7f6a40"), "plank": rgb("#5f4b2b"), "plank_dark": rgb("#42321f"), "plank_line": rgb("#2b2014"),
    "fur": rgb("#8f7c5e"), "fur_dark": rgb("#6a583f"), "emblem": rgb("#ffbe5c"), "slash": rgb("#2a2a04"),
    "shaft_light": rgb("#4a3421"), "shaft": rgb("#352417"), "butt": rgb("#a39278"),
    "steel_light": rgb("#ececec"), "steel": rgb("#bdbdbe"), "steel_dark": rgb("#858585"),
    "charm_light": rgb("#f8eba6"), "charm": rgb("#e6d281"), "charm_dark": rgb("#bda04b"),
}
SERGEANT = {
    **BONES, **STEEL,
    "boot_light": rgb("#5e322f"), "boot": rgb("#432b21"), "boot_dark": rgb("#2d1b15"),
    "shoe_light": rgb("#857b75"), "shoe": rgb("#635a55"), "shoe_dark": rgb("#3a3330"), "band": rgb("#f0bd10"),
    "gold_light": rgb("#ffb62e"), "gold": rgb("#f09c0c"), "gold_dark": rgb("#b87006"),
    "guard_light": rgb("#ffb62e"), "guard": rgb("#f09c0c"),
    "pelvis_light": rgb("#b9a75c"), "pelvis": rgb("#998742"), "pelvis_dark": rgb("#6d5f2a"),
    "helm_light": rgb("#7c4340"), "helm": rgb("#5f3230"), "helm_dark": rgb("#42291f"), "helm_deep": rgb("#2d1a14"),
    "emblem": rgb("#cfc6b0"), "cloth_light": rgb("#563030"), "cloth": rgb("#4a2c28"), "cloth_dark": rgb("#2d1a14"),
    "crest_light": rgb("#f5241f"), "crest": rgb("#c01411"), "crest_dark": rgb("#8a0c0a"),
    "cape_light": rgb("#720506"), "cape": rgb("#580102"),
    "plate_light": rgb("#86504b"), "plate": rgb("#6a3a37"), "plate_dark": rgb("#47251f"),
}


# --- materials ----------------------------------------------------------------------------------------------------

def inside(ctx, axis):
    """Which unit of the box this texel is in along an axis, from its lower side."""
    c = ctx.cube
    return int(min(max(ctx.local[axis] - c.frm[axis], 0), c.to[axis] - c.frm[axis] - 0.01))


def patches(p, name, seed=7):
    """Two close tones in patches of two texels, light on top, dark below."""
    light, base, dark = p[name + "_light"], p[name], p[name + "_dark"]

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] < -0.5:
            return dark
        return light if noise(x // 2, y // 2, z // 2, seed) > (0.4 if ctx.normal[1] > 0.5 else 0.62) else base

    return paint


def plain(p, name):
    """A light top, a dark underside."""
    return lambda ctx: p[name + "_light"] if ctx.normal[1] > 0.5 else p[name + "_dark"] if ctx.normal[1] < -0.5 \
        else p[name]


def flat(color):
    return lambda ctx: color


# what the letters of the pictures below are. L, B, D, N: the tones of the bone, from the lightest to the darkest
KEYS = {"L": "bone_light", "B": "bone", "D": "bone_dark", "N": "bone_line", "K": "hollow", "G": "glint",
        "r": "red_light", "T": "tooth", "g": "gap", "b": "blade", "P": "pelvis_light", "p": "pelvis",
        "q": "pelvis_dark", "S": "gold_light", "s": "gold", "c": "cloth_light", "C": "cloth", "d": "cloth_dark",
        "H": "hood_light", "h": "hood", "x": "hood_dark", "E": "hem", "e": "hem_dark", "f": "fur", "F": "fur_dark",
        "o": "plate_light", "O": "plate", "Q": "plate_dark", "i": "iron_light", "I": "iron", "J": "spike",
        "m": "boot_light", "M": "boot", "n": "boot_dark", "y": "band", "k": "helm_deep", "X": "emblem",
        "u": "gold_dark"}


def picture(p, rest, **faces):
    """A picture on some faces of a box, its rows from the top, each from the left of the one who looks at it; the two
    sides have the same one, from the front to the back (`side`). `rest`: the material of the other faces."""
    def paint(ctx):
        side = ctx.face in ("east", "west")
        rows = faces.get("side" if side and "side" in faces else ctx.face)
        if rows is None:
            return rest(ctx)
        key = rows[ctx.j][inside(ctx, 2) if side else ctx.i]
        return CLEAR if key == "." else p[KEYS[key]]

    return paint


# the skull of the novice, 12 x 11, seen from the front, then from its side
FACE = ["LLLLLLLLLLLL",
        "LLLLLLLLLLLL",
        "LLLLLLLLLLLL",
        "LKKLLLLLLKKL",
        "LKKKKLLKKKKL",
        "BKKGKrrKGKKB",
        "BKKGKNNKGKKB",
        "BBKKBNNBKKBB",
        "DKTTKTTKTTKD",
        "DKKKKKKKKKKD",
        "NDKTTKKTTKDN"]
CHEEK = ["LLLLLLLLLLL",
         "LLLLLLLLLLL",
         "LLLLLLLLLLL",
         "LLLLLLLLLLL",
         "BLLLLLLLLLL",
         "BLLLLLLLLLB",
         "BBBLLLLLBBB",
         "BBDDLLLBBBB",
         "DDDDBBBBBDD",
         "DDDDDDDDDDN",
         "NDDDNNNNNNN"]
# the same face under a helmet, between two golden straps, and what hangs behind it
HELMED = ["SBKKLLLLKKBS",
          "SBKKKBBKKKBS",
          "SBKKKNNKKKBS",
          "SBBBBNNBBBBS",
          "SKTTKTTKTTKS",
          "sKKKKKKKKKKs",
          "NDKTTKKTTKDN"]
NAPE = ["sLLCCccccCC",
        "sLLCCccccCC",
        "sBBCCccccCC",
        "sBBCCCccCCC",
        "sDDCCCCCCCC",
        "sDDdCCCCCdd",
        "NDDdddddddd"]
# the same face again, in the hole of a hood
HOODED = ["hhhhhhhhhhhh",
          "hhEEEEEEEEhh",
          "hEKKKKKKKKEh",
          "hELLLLLLLLEh",
          "hEKKLLLLKKEh",
          "hEKKKLLKKKEh",
          "hEKGGrrGGKEx",
          "hEBKKNNKKBEx",
          "hEBBBNNBBBEx",
          "xEKTTTTTTKex",
          "xxeKKTTKKexx",
          "xxxeeeeeexxx"]

RIBS = ["LLLLBLLLL",
        "gBBgLgBBg",
        "LLLLBLLLL",
        "gBBgLgBBg",
        "BLLLBLLLB",
        "ggggLgggg",
        "ggggBgggg",
        "PPPPpPPPP",
        "PpppppppP",
        "qpppppppq"]
BACK = ["LLLLNLLLL",
        "LbbLNLbbL",
        "LbbbNbbbL",
        "BbbBNBbbB",
        "BLLLNLLLB",
        "ggggLgggg",
        "ggggBgggg",
        "PPPPpPPPP",
        "PpppppppP",
        "qpppppppq"]


def ribs(p, front=RIBS, back=BACK):
    """A body: three pairs of ribs on the dark of its inside, its spine, its pelvis; its shoulder blades behind."""
    def rest(ctx):
        if ctx.face == "up":
            return p[KEYS[back[0][0]]]
        if ctx.face == "down":
            return p[KEYS[back[-1][0]]]
        return p[KEYS[front[ctx.j][0]]]

    return picture(p, rest, north=front, south=back)


def arm(p, sleeve=()):
    """An arm in one piece: the end of its bone, two bones side by side, a fist. `sleeve`: the colours of its first
    rows, under its clothes."""
    def paint(ctx):
        if ctx.face == "up":
            return p[sleeve[0]] if sleeve else p["bone_light"]
        if ctx.face == "down":
            return p["bone_dark"]
        if ctx.j < len(sleeve):
            return p[sleeve[ctx.j]]
        if ctx.j < 2:
            return p["bone_light"]
        if ctx.j < ctx.h - 3:
            return p["bone_line" if ctx.i == 1 and 3 <= ctx.j < ctx.h - 4 else "bone" if ctx.i < 2 else "bone_dark"]
        return p["bone_dark"] if ctx.j == ctx.h - 1 and ctx.i % 2 else p["bone_light"]

    return paint


LEG = ["LLLL",  # a bone in a boot, its knee cap in front
       "BLLB",
       "IiiI",
       "IJJI",
       "mIIM",
       "mMMM",
       "yyyy",
       "nMMn",
       "nnnn"]


def leg(p):
    """A leg in one piece: its bone, an iron cap with its spike on the knee, the boot and its gold band. The boots of
    the scout have neither."""
    front = LEG if "band" in p else [row.translate(str.maketrans("iIJy", "mMMM")) for row in LEG[:2] + LEG[4:5] * 2 +
                                     LEG[4:]]
    sides = [row if row[0] not in "I" else "mMMM" for row in front]

    def rest(ctx):
        if ctx.face in ("up", "down"):
            return p["bone_light"] if ctx.face == "up" else p["shoe_dark"]
        return p["bone_light"] if ctx.j < 2 else p[KEYS[sides[ctx.j][ctx.i]]]

    return picture(p, rest, north=front)


def toe(p):
    """The front of a boot, a shine on it."""
    return lambda ctx: p["shoe_dark"] if ctx.face == "down" or ctx.j == ctx.h - 1 and ctx.normal[1] == 0 \
        else p["shoe_light"] if ctx.face == "up" and ctx.i in (1, 2) else p["shoe"]


# --- poses --------------------------------------------------------------------------------------------------------
# Places are in the space of the model: x to its right, y up, -z forward. The directions of its hips, chest and head are
# (pitch, yaw, roll) in this space too, whatever the rest of the body does: pitch leans forward, yaw turns to its right,
# roll leans to its left.

REST = {"rotation": [0, 0, 0], "position": [0, 0, 0], "scale": [1, 1, 1]}
SIGNS = np.array([-1, -1, 1])


def unit(v):
    v = np.array(v, dtype=float)
    return v / np.linalg.norm(v)


def frame_of(aim, edge):
    """The matrix of something whose front (-z) points to `aim` and whose top (+y) points to `edge`."""
    z = -unit(aim)
    edge = np.array(edge, dtype=float)
    y = unit(edge - (edge @ z) * z)
    return np.column_stack([np.cross(y, z), y, z])


def limb_of(down, across):
    """The matrix of a limb hanging to `down`, its right side turned as much as possible to `across`."""
    y = -down
    x = unit(across - (across @ y) * y)
    return np.column_stack([x, y, np.cross(x, y)])


def turned(pitch, yaw=0.0, roll=0.0):
    return kit.euler_matrix(-pitch, -yaw, roll)


def about(axis, angle):
    """The matrix of a turn around an axis."""
    x, y, z = axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * (k @ k)


def channel(offset):
    """A move in the space of the parent of a bone, as a keyframe has it."""
    x, y, z = (round(float(v), 3) for v in offset)
    return [-x, y, z]


def ease(part, easing):
    return {S: 0.5 - 0.5 * math.cos(math.pi * part), O: math.sin(math.pi * part / 2),
            I: 1 - math.cos(math.pi * part / 2)}.get(easing, part)


class Poser:
    """Poses a mob from the directions of its parts, the places of its hands and feet, and where what it holds points
    to. Its limbs are in one piece: an arm (arm_<side>) turns to the place of its hand, sliding a little along itself to
    get there; a leg (leg_<name>) turns to its foot, a little shorter or longer, and goes up in the body for the rest,
    so that it stands on the ground whatever its slope. `arm`: from a shoulder to the middle of the hand.
    The poses of an animation are made in their order: the angles stay close to the ones of the pose before."""

    SLIDE = (-1.5, 2.5)  # how far an arm slides back in the shoulder, and out of it
    STRETCH = (0.7, 1.15)  # how short and how long a leg gets

    def __init__(self, model, legs, spine=("body", "chest", "head"), arm=0.0):
        self.model, self.legs, self.spine, self.arm = model, legs, spine, arm
        self.bones = {b.name: b for b in model.bones}
        self.stance, self.last, self.stood, self.aimed = {}, {}, {}, set()
        self.hips = np.zeros(3)  # how far its hips were moved when its stance went in the model
        self.long = {}  # each leg at rest, from its hip to its foot; empty until hold()

    def start(self):
        self.last, self.aimed = {}, set()

    def nearest(self, matrix, near):
        """The rotation which gives this matrix, the nearest of `near`."""
        r = matrix
        y = math.degrees(math.asin(max(-1.0, min(1.0, -r[2, 0]))))
        x, z = math.degrees(math.atan2(r[2, 1], r[2, 2])), math.degrees(math.atan2(r[1, 0], r[0, 0]))
        ways = [np.array([x, y, z]), np.array([x + 180, 180 - y, z + 180])]
        ways = [way - 360 * np.round((way - near) / 360) for way in ways]
        return min(ways, key=lambda way: np.abs(way - near).sum())

    def angles(self, bone, matrix):
        """The rotation of the bone in an animation, from its wanted matrix in its parent."""
        rest = np.array(self.bones[bone].rotation, dtype=float)
        self.last[bone] = self.nearest(matrix, self.last.get(bone, rest))
        self.aimed.add(bone)
        return [round(float(a), 2) for a in (self.last[bone] - rest) * SIGNS]

    def above(self, pose, bone):
        """The matrix of the parent of a bone, without its scale, and its offset."""
        m, o = kit.bone_matrices(self.model, pose)[self.bones[bone].parent.name]
        return m / np.maximum(np.linalg.norm(m, axis=0), 1e-6), o

    def turn(self, pose, bone, matrix):
        """Gives a bone this matrix in the space of the model."""
        m, _ = self.above(pose, bone)
        pose.setdefault(bone, {})["rotation"] = self.angles(bone, m.T @ matrix)

    def reach(self, pose, side, target):
        """Turns an arm so that its hand is on the target, or as near as it can slide."""
        bone = f"arm_{side}"
        m, o = self.above(pose, bone)
        way = m.T @ (np.array(target, dtype=float) - o) - np.array(self.bones[bone].pivot)
        length = np.linalg.norm(way)
        channels = pose.setdefault(bone, {})
        channels["rotation"] = self.angles(bone, limb_of(way / length, np.array([1.0, 0, 0])))
        if self.long:
            channels["position"] = channel(way / length * np.clip(length - self.arm, *self.SLIDE))

    def pose(self, hips=None, feet=None, right=None, left=None, aims=None, slide=None, **extra):
        """hips: how far its hips are from where they were built. body, chest, head: their directions; without them the
        ones of its stance. feet: {name: (x, y, z, yaw)}, the place of the foot, y the height of its lowest corner.
        right, left: the places of its hands, None: as at rest on its chest. aims: {bone: (aim, edge) or (pitch, yaw,
        roll)}. slide: {bone: how far it slides in its hand, along its aim}. The others: channels of bones."""
        hips = np.array(self.stance.get("hips", (0, 0, 0)) if hips is None else hips, dtype=float) - self.hips
        pose = {self.spine[0]: {"position": channel(hips)}}
        for bone in self.spine:
            direction = extra.pop(bone, None)
            self.turn(pose, bone, turned(*(direction or self.stance.get(bone, (0, 0, 0)))))
        for bone, channels in extra.items():
            pose.setdefault(bone, {}).update(channels)
        self.stand(pose, {**self.stance.get("feet", {}), **(feet or {})})
        for side, target in (("left", left), ("right", right)):
            if target is not None:
                self.reach(pose, side, target)
        for bone, aim in (aims or {}).items():
            self.turn(pose, bone, frame_of(*aim) if len(aim) == 2 else turned(*aim))
        for bone, far in (slide or {}).items():
            pose[bone]["position"] = channel(self.above(pose, bone)[0].T @ (unit(aims[bone][0]) * far))
        return pose

    def stand(self, pose, feet):
        """Turns its legs so that its feet are there, under its hips where they are in the pose."""
        for name, place in feet.items():
            x, lift, z, yaw = (float(v) for v in place)
            bone, foot = self.bones[f"leg_{name}"], np.array([x, lift, z])
            m, o = self.above(pose, bone.name)
            hip = m @ np.array(bone.pivot) + o
            across = np.array([math.cos(math.radians(yaw)), 0, math.sin(math.radians(yaw))])

            def lowest(joint, scale):
                matrix = limb_of(unit(foot - joint), across)
                corners = np.array([corner for cube in bone.cubes for corner in
                                    np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3)])
                return matrix, joint[1] + ((corners - bone.pivot) * [1, scale, 1] @ matrix.T)[:, 1].min()

            up, scale = 0.0, 1.0
            if self.long:
                scale = float(np.clip(np.linalg.norm(foot - hip) / self.long[name], *self.STRETCH))
                matrix, low = lowest(hip, scale)
                up = max(lift - low, -1.5)
            else:  # its stance: the place of its hip is the one which puts its foot on the ground
                for _ in range(30):
                    matrix, low = lowest(hip + [0, up, 0], 1.0)
                    up += lift - low
            pose[bone.name] = {"rotation": self.angles(bone.name, m.T @ matrix),
                               "position": channel(m.T @ np.array([0, up, 0])), "scale": [1, round(scale, 3), 1]}
        self.stood[id(pose)] = (pose, feet)

    def steps(self, frames, every):
        """Keyframes of its legs alone between these poses, so that its feet stay where they are on the ground while its
        hips move: {bone: {channel: [(time, value)]}}."""
        carrier = self.spine[0]  # what its legs hang from

        def placed(pose):
            channels = pose.get(carrier, {})
            return np.array([channels.get(key, [0, 0, 0]) for key in ("rotation", "position")], dtype=float)

        self.last = {}
        keys = {f"leg_{name}": {key: [] for key in REST} for name in self.legs}
        for k, (t, pose, easing) in enumerate(frames):
            before = frames[k - 1] if k else (t, pose, None)
            count = max(1, math.ceil((t - before[0]) / every - 1e-6)) if k else 1
            feet, ends = self.stood[id(before[1])][1], self.stood[id(pose)][1]
            for n in range(1, count + 1):
                part = ease(n / count, easing)
                start, end = placed(before[1]), placed(pose)
                rotation, position = start + (end - start) * part
                moved = {carrier: {"rotation": list(rotation), "position": list(position)}}
                self.stand(moved, {name: np.array(feet[name]) + (np.array(ends[name]) - np.array(feet[name])) * part
                                   for name in self.legs})
                for bone, channels in keys.items():
                    for key, values in channels.items():
                        values.append((round(before[0] + (t - before[0]) * n / count, 4), moved[bone][key], None))
        return keys

    def smooth(self, bone, keys, every=0.06):
        """The rotations of a bone posed by its direction, the shortest way from each to the next: the big turns are
        cut in small ones."""
        rest = np.array(self.bones[bone].rotation, dtype=float)
        ends = [rest + np.array(v, dtype=float) * SIGNS for _, v, _ in keys]
        result = [(keys[0][0], ends[0], None)]
        for k in range(1, len(keys)):
            (t0, _, _), (t1, _, easing) = keys[k - 1], keys[k]
            a, b = kit.euler_matrix(*ends[k - 1]), kit.euler_matrix(*ends[k])
            turn = a.T @ b
            angle = math.acos(max(-1.0, min(1.0, (np.trace(turn) - 1) / 2)))
            near = result[-1][1]
            straight = self.nearest(b, near)
            if math.degrees(angle) < 35 and np.abs(straight - near).max() < 50:
                result.append((t1, straight, easing))
                continue
            count = max(2, math.ceil((t1 - t0) / every - 1e-6))
            axis = np.array([turn[2, 1] - turn[1, 2], turn[0, 2] - turn[2, 0], turn[1, 0] - turn[0, 1]])
            axis = axis / max(1e-9, np.linalg.norm(axis))
            for n in range(1, count + 1):
                matrix = a @ about(axis, angle * ease(n / count, easing))
                result.append((t0 + (t1 - t0) * n / count, self.nearest(matrix, result[-1][1]), None))
        # a whole turn away from where it must end: back in one step, at the very end
        if np.abs(result[-1][1] - ends[-1]).max() > 90:
            result.append((keys[-1][0], ends[-1], None))
        return [(round(t, 4), [round(float(a), 2) for a in (way - rest) * SIGNS], easing) for t, way, easing in result]

    def hold(self, **stance):
        """Makes a pose the rest of the model: its rotations go in the bones, the place of its hips in all it is made
        of, the height of each leg in this leg."""
        self.start()
        pose = self.pose(**stance)
        moved = np.array(stance.get("hips", (0, 0, 0)), dtype=float)
        for bone in self.model.bones:
            channels = pose.get(bone.name, {})
            turn = np.array(channels.get("rotation", [0, 0, 0]), dtype=float) * SIGNS
            bone.rotation = tuple(round(float(a), 2) for a in np.array(bone.rotation) + turn)
            by = moved * bool(bone.parent)
            if bone.name.startswith("leg_"):
                by = by + np.array(channels["position"]) * [-1, 1, 1]
            bone.pivot = tuple(np.array(bone.pivot) + by)
            for cube in bone.cubes:
                cube.frm, cube.to, cube.origin = (tuple(np.array(v) + by) for v in (cube.frm, cube.to, cube.origin))
        self.hips = moved
        self.stance = {key: stance[key] for key in ("hips", "feet", *self.spine) if key in stance}
        for name, (x, lift, z, _) in stance["feet"].items():
            m, o = kit.bone_matrices(self.model)[f"leg_{name}"]
            self.long[name] = np.linalg.norm(np.array([x, lift, z]) - m @ np.array(self.bones[f"leg_{name}"].pivot) - o)
        self.stood = {}
        self.start()
        return self


def animation(p, length, frames, loop="once", sounds=None, every=0.04):
    """Keyframes from poses (time, pose, easing), a pose giving the channels of some bones, the others at rest. A spell
    keys every bone, so that it holds the whole body over the walk and the run."""
    model, bones, aimed = p.model, {}, set(p.aimed)
    legs = {} if every is None else p.steps(frames, every)

    def channels_of(keyed):
        """The channels which move, or which a spell holds."""
        channels = {}
        for channel, keys in keyed.items():
            if all(np.allclose(v, REST[channel], atol=0.02) for _, v, _ in keys):
                if loop == "once":
                    channels[channel] = [(0, REST[channel], None)]
            else:
                still = all(v == keys[0][1] for _, v, _ in keys)
                channels[channel] = [(0, keys[0][1], None)] if still else keys
        return channels

    for bone in (b.name for b in model.bones if b.parent):
        channels = channels_of(legs.get(bone) or {
            channel: [(round(t, 4), [round(float(c), 3) for c in pose.get(bone, {}).get(channel, rest)],
                       easing if k else None) for k, (t, pose, easing) in enumerate(frames)]
            for channel, rest in REST.items()})
        if bone in aimed and bone not in legs and len(channels.get("rotation", [])) > 1:
            channels["rotation"] = p.smooth(bone, channels["rotation"])
        if channels:
            bones[bone] = channels
    result = {"length": length, "loop": loop, "bones": bones}
    if sounds:
        result["sounds"] = sounds
    return result


class Spell:
    """A spell made from the frames of a Dofus animation: they are stretched so that the one it leaves at (SHOT) falls
    on `release`, and the last one on `length`."""

    def __init__(self, p, release, length, shot, count):
        self.p, self.release, self.length, self.shot, self.count = p, release, length, shot, count
        self.frames, self.gear = [(0, p.pose(), None)], None

    def time(self, frame):
        if frame <= self.shot:
            return round(self.release * frame / self.shot, 3)
        return round(self.release + (self.length - self.release) * (frame - self.shot) / (self.count - self.shot), 3)

    def at(self, frame, easing=S, **spec):
        """A pose at a frame of the Dofus animation; `gear(frame, spec)` adds what its cape does then."""
        spec = self.gear(frame, spec) if self.gear else spec
        self.frames.append((self.time(frame), self.p.pose(**spec), easing))
        return self

    def end(self):
        return animation(self.p, self.length, self.frames + [(self.length, self.p.pose(), S)])


def spell(p, name, key):
    _, shot, count = SOURCES[name][key]
    p.start()
    return Spell(p, *RELEASES[name][key], shot, count)


# --- walks and runs -------------------------------------------------------------------------------------------------

def step(phase, stride, planted, lift):
    """Where a foot is in its step: on the ground for `planted` of it, from ahead to behind, then back through the air.
    Returns (height, z)."""
    phase %= 1
    if phase <= planted:
        return 0.0, stride * (2 * phase / planted - 1)
    part = (phase - planted) / (1 - planted)
    return lift * math.sin(math.pi * part), stride * math.cos(math.pi * part)


def gait(p, style, length, sound, stride, lift, planted=0.55, low=0.5, bounce=0.5, lean=3.0, sway=4.0, twist=7.0,
         width=2.4, beats=8):
    """A walk, or a run when its feet are planted less than half of the time. style(turn, beat, spec) gives its arms and
    its gear: turn goes from 1, its left foot ahead, to -1, its right foot ahead; beat from 1, its hips at their lowest,
    to -1."""
    p.start()
    frames, stance = [], p.stance
    lowest_at = 0.0 if planted > 0.5 else planted / 2
    for k in range(beats + 1):
        phase = k / beats
        turn, side = math.cos(2 * math.pi * phase), math.sin(2 * math.pi * phase)
        beat = math.cos(4 * math.pi * (phase - lowest_at))
        chest, head = stance["chest"], stance["head"]
        feet = {}
        for name, x, ahead in (("left", -width, phase), ("right", width, phase + 0.5)):
            y, z = step(ahead, stride, planted, lift)
            feet[name] = (x, y, z, -4 if name == "left" else 8)
        spec = dict(hips=(0.4 * side, -low - bounce * beat, 0), feet=feet,
                    body=(lean * 0.6, twist * turn * 0.6, -sway * side),
                    chest=(chest[0] + lean + 2.5 * beat, -twist * turn, sway * side * 0.6),
                    head=(head[0] + 3.5 * math.cos(4 * math.pi * phase - 0.9), head[1] - 2 * turn, -sway * side * 0.5))
        style(turn, beat, spec)
        frames.append((round(length * phase, 4), p.pose(**spec), None))
    return animation(p, length, frames, "loop", [(0.0, sound), (length / 2, sound)], every=None)


# --- the skeleton ---------------------------------------------------------------------------------------------------

HIP, NECK = 8.0, 17.0
SHOULDER, HAND, ARM = (6.0, 15.5), 8.5, 7.0  # ARM: from its shoulder to the middle of its hand


def skeleton(name, p, body=None, sleeve=()):
    """The skeleton the five chafers share, standing straight, without its head: hold() bends it. Returns the model and
    its bones. `body`: what is painted on its body, `sleeve` on the top of its arms."""
    model = kit.Model(name)
    root = model.bone(name, (0, 0, 0))
    hips = model.bone("body", (0, HIP + 0.5, 0), root)
    for side, x in (("left", -2.25), ("right", 2.25)):
        bone = model.bone(f"leg_{side}", (x, HIP, 0), hips)
        model.cube(bone, (x - 2, 0, -2), (x + 2, 9, 2), leg(p), name="leg")
        model.cube(bone, (x - 2, 0, -4), (x + 2, 3, -2), toe(p), name="toe")
    chest = model.bone("chest", (0, HIP + 0.5, 0), hips)
    model.cube(chest, (-4.5, 7, -3), (4.5, 17, 3), body or ribs(p), name="body")
    for side, s in (("left", -1), ("right", 1)):
        x = SHOULDER[0] * s
        bone = model.bone(f"arm_{side}", (x, SHOULDER[1], 0), chest)
        model.cube(bone, (x - 1.5, HAND - 1.5, -1.5), (x + 1.5, 17, 1.5), arm(p, sleeve), name="arm")
    model.bone("head", (0, NECK, -1), chest)
    return model, {b.name: b for b in model.bones}


def bare_head(model, head, p):
    """The skull of the novice, a crack on its top."""
    def top(ctx):
        return p["crack"] if ctx.face == "up" and (ctx.i, ctx.j) in ((6, 2), (6, 3), (7, 3), (7, 4), (6, 5), (6, 6)) \
            else p["bone_light"]

    def bone(ctx):
        return p["bone_dark" if ctx.face == "down" or ctx.j > 7 else "bone_light"]

    model.cube(head, (-6, 17, -8.5), (6, 28, 2.5), picture(p, bone, north=FACE, side=CHEEK), name="skull")
    model.cube(head, (-5, 28, -7.5), (5, 29, 1.5), top, name="dome")


def standing(hips=(0, -0.3, 0), body=(4, 0, 0), chest=(16, 0, 0), head=(5, 0, 0), width=2.8, right_yaw=16,
             left_yaw=-6, **others):
    """The stance they share: hunched, the head pushed forward, the feet apart."""
    return dict(hips=hips, body=body, chest=chest, head=head,
                feet={"left": (-width, 0, -1, left_yaw), "right": (width, 0, 1, right_yaw)}, **others)


def poser_of(model):
    return Poser(model, ("left", "right"), arm=ARM)


# --- the sword ----------------------------------------------------------------------------------------------------

# the wide end of its blade, seen from its side: how many units it goes down, from its neck to its point, a notch in its
# edge
EDGE = (6, 7, 8, 8, 8, 6, 7, 6, 5, 3, 2)


def blade(p):
    """The end of the blade, cut out to its point, lighter and lighter, the last of its black spine."""
    def paint(ctx):
        k, down = 10 - inside(ctx, 2), int(ctx.cube.to[1] - ctx.local[1])
        if ctx.face == "up":
            return p["spine"] if k < 2 else p["steel_light"]
        if ctx.face == "south" or ctx.face == "down" and EDGE[k] < 8 or ctx.face != "down" and down >= EDGE[k]:
            return CLEAR
        if ctx.face == "down":
            return p["steel_dark"]
        if k < 3 - down:
            return p["spine"]
        return p["steel_dark"] if k < 3 else p["steel"] if k < 7 else p["steel_light"]

    return paint


def neck_of_blade(p):
    """The beginning of the blade: its black spine on the steel."""
    return lambda ctx: p["spine" if ctx.face in ("up", "south") or ctx.normal[1] == 0 and ctx.j < 2 else "steel_dark"]


def sword(model, arm_left, p):
    """The enormous sword of the novice and of the sergeant, in the left hand, pointing forward."""
    x, y = -SHOULDER[0], HAND
    bone = model.bone("sword", (x, y, 0), arm_left)
    model.cube(bone, (x - 1, y - 4, -3), (x + 1, y + 3, -2),
               lambda ctx: p["guard_light" if ctx.face == "up" or ctx.j == 0 else "guard"], name="guard")
    model.cube(bone, (x - 0.5, y - 2, -11), (x + 0.5, y + 3, -3), neck_of_blade(p), name="blade")
    model.cube(bone, (x - 0.5, y - 5, -22), (x + 0.5, y + 3, -11), blade(p), rotation=(9, 0, 0), origin=(x, y + 3, -11),
               name="blade_end")


SWORD_REST = ((-0.3, 0.3, -0.88), (0, 1, 0))


def swordsman(model, **others):
    """A chafer with its sword: its empty right arm hanging away from it, its left hand ahead."""
    p = poser_of(model)
    spec = dict(right=(6.8, 8, 0), left=(-6.6, 9.6, -5.6), aims={"sword": SWORD_REST, **others.pop("aims", {})})
    return p.hold(**standing(**{**spec, **others}))


# --- chafer_novice and chafer_sneak -------------------------------------------------------------------------------

def build_novice(name="chafer_novice", p=NOVICE):
    model, bones = skeleton(name, p)
    bare_head(model, bones["head"], p)
    sword(model, bones["arm_left"], p)
    return model, swordsman(model)


def build_sneak():
    return build_novice("chafer_sneak", SNEAK)


def breathing(p, length, extra=None, moments=(), last=None):
    """The beginning of an idle: it breathes slowly, its head bobbing; `moments`: (time, spec, easing) of what it does
    then. extra(part) gives what moves with its breath, part going 0, 1, 0; `last`: its last pose, at rest."""
    p.start()
    frames = []
    chest, head, hips = p.stance["chest"], p.stance["head"], p.stance["hips"]
    for t, part in ((0, 0), (0.9, 1), (1.8, 0)):
        spec = dict(chest=(chest[0] - 3 * part, chest[1], chest[2]), head=(head[0] + 3 * part, head[1], head[2]),
                    hips=(hips[0], hips[1] + 0.25 * part, hips[2]))
        spec.update(extra(part) if extra else {})
        frames.append((t, p.pose(**spec), S))
    for t, spec, easing in moments:
        frames.append((t, p.pose(**spec), easing))
    frames.append((length, p.pose(**(last or {})), S))
    return animation(p, length, frames, "loop", every=0.15)


def novice_idle(p):
    """It breathes, then (AnimAttaque2) bends down and cackles at the sky, its head shaking; then (AnimAttaque3) it
    looks over its right shoulder."""
    laugh = dict(chest=(4, 0, 0), hips=(0, -0.2, 0))
    frames = [(2.1, dict(chest=(28, 0, 0), head=(16, 0, 0), hips=(0, -1.4, 0)), S)]
    frames += [(round(2.42 + 0.1 * k, 2), dict(laugh, head=(-14 if k % 2 else -24, 0, 3 if k % 2 else -3)), S)
               for k in range(5)]
    return breathing(p, 5.2, moments=[*frames, (3.2, dict(), S),
        (3.45, dict(chest=(22, 4, 0), head=(12, 16, 0), hips=(0, -1, 0)), S),
        (3.7, dict(chest=(17, 10, 0), head=(5, 46, 0)), S), (4.6, dict(chest=(18, 10, 0), head=(7, 44, 0)), None)])


def wear(spec, gear):
    """Adds to a pose what a cape does: its aims."""
    spec["aims"].update(gear)


def sword_walk(p, gear=None):
    """AnimMarche: big steps, its sword low along its side, swinging against its empty hand."""
    def style(turn, beat, spec):
        up = -0.4 * beat
        spec.update(left=(-7, 9.4 + up, -3.6 + 3 * turn), right=(7.2, 8.6 + up, -1.6 - 3.4 * turn),
                    aims={"sword": ((-0.18, -0.16 + 0.05 * beat, -0.97), (0, 1, 0))})
        wear(spec, gear(turn, beat) if gear else {})

    return gait(p, style, 0.76, "walk", stride=4.2, lift=2.6)


def sword_run(p, aim=(-0.1, 0.62, 0.78), gear=None):
    """AnimCourse: leaning forward, leaping from a foot to the other, its sword brandished over its head, its other arm
    thrown back."""
    def style(turn, beat, spec):
        up = -0.8 * beat
        spec.update(left=(-9.2, 20.6 + up, -5.4 + 0.5 * turn), right=(9.6, 12.4 + up, 2.6 - 0.8 * turn),
                    aims={"sword": (aim, (0.1, 0.5, -0.8))})
        wear(spec, gear(turn, beat) if gear else {})

    return gait(p, style, 0.6, "run", stride=5.4, lift=3.4, planted=0.34, low=0.4, bounce=0.9, lean=12, sway=2, twist=8,
                beats=12)


# what they do with their legs before and after their strikes, in both attacks of the swordsmen
REAR = {"left": (-2.6, 5.4, -8, 0), "right": (1.8, 0, 0.4, 10)}
LUNGE = {"left": (-2.6, 0, -6, -4), "right": (3, 0, 5, 22)}


def sword_attack(p, name, gear=None):
    """Petit coup du Chafer (AnimAttaque0): crouches, its sword going up over its head, rears on its right leg with the
    other kicked out ahead, the sword lying behind its head, and cuts down with a long lunge, the point in the ground
    and its other arm thrown back at `release`; it holds, rears back on one leg, and comes back."""
    s = spell(p, name, "attack")
    s.gear = gear
    s.at(2, hips=(0, -2, 1), chest=(42, 0, 0), head=(14, 0, 0), left=(-7.4, 13.4, -10), right=(8, 6, 0.6),
         aims={"sword": ((-0.2, 0.55, -0.8), (0, 1, 0.3))})
    s.at(4, None, hips=(0.4, -1, 0.4), chest=(20, 0, 0), head=(6, 0, 0), left=(-9, 20.6, -4), right=(8.2, 8.6, 0.6),
         aims={"sword": ((0.02, 0.96, 0.25), (0, -0.2, 0.9))},
         feet={"left": (-2.6, 2.4, -4.4, 0), "right": (2, 0, 0.4, 12)})
    s.at(6, O, hips=(0.7, 0, 0.4), body=(-8, 0, 0), chest=(-6, 0, 0), head=(-4, 0, 0), left=(-9, 22, 0.8),
         right=(7.4, 11, -4.6), aims={"sword": ((0.2, 0.36, 0.95), (0, -1, 0.3))}, feet=REAR)
    s.at(7, None, hips=(0.4, -1, -1), body=(8, 0, 0), chest=(20, 0, 0), head=(4, 0, 0), left=(-9, 20.6, -6),
         right=(8.8, 10.6, 3.6), aims={"sword": ((0, 0.8, -0.6), (0, 0.6, 0.8))},
         feet={"left": (-2.6, 3, -6.4, 0), "right": (2.4, 0, 2.6, 14)})
    struck = dict(hips=(0, -2.4, -1.4), body=(16, 0, 0), chest=(46, 10, 0), head=(12, 4, 0), left=(-5.4, 6.4, -12.8),
                  right=(9.6, 14.6, 0.4), aims={"sword": ((-0.08, -0.2, -0.98), (0, 1, -0.2))}, feet=LUNGE)
    s.at(8, None, **struck)
    s.at(9, O, **{**struck, "hips": (0, -2.7, -1.6), "chest": (50, 10, 0), "left": (-5.4, 7, -13),
                    "aims": {"sword": ((-0.08, -0.13, -0.98), (0, 1, -0.2))}})
    s.at(15, None, **{**struck, "left": (-5.4, 7, -12.8), "aims": {"sword": ((-0.08, -0.13, -0.98), (0, 1, -0.2))}})
    s.at(17.5, S, hips=(0.6, -0.2, 0.5), body=(-6, 0, 0), chest=(0, 0, 0), head=(-4, 0, 0), left=(-7.6, 13.4, -6.4),
         right=(7.8, 9, 0), aims={"sword": ((-0.3, 0.6, -0.75), (0, 1, 0))},
         feet={"left": (-2.6, 3.8, -5.6, 0), "right": (2, 0, 0.4, 14)})
    s.at(20.5, S, hips=(0, -1.8, 0.6), chest=(32, 0, 0), head=(10, 0, 0), left=(-7.2, 11.4, -8.4),
         right=(7.8, 6.4, 0.2), aims={"sword": ((-0.3, 0.35, -0.88), (0, 1, 0))})
    return s.end()


BLOWN = dict(hips=(0, -2.2, -1), body=(16, 0, 0), chest=(42, -6, 0), head=(-4, 0, 0), right=(9.8, 14.6, 0.4),
             left=(-11.2, 16.8, -6), aims={"sword": ((-0.72, 0.68, -0.12), (0.3, 0.8, 0.2))}, feet=LUNGE)


def spectral_wind_up(s):
    """The anticipation of Souffle Spectral (AnimAttaque1): crouches, then rears on its right leg, its chest leaning
    back, its sword held level at the height of its head."""
    s.at(2, hips=(0, -2.2, 1), chest=(46, 0, 0), head=(18, 0, 0), left=(-8, 14, -9), right=(8, 5.6, 0.6),
         aims={"sword": ((-0.4, 0.45, -0.8), (0, 1, 0.2))})
    s.at(4, None, hips=(0.4, -0.6, 0.6), body=(-4, 0, 0), chest=(8, 8, 0), head=(0, 0, 0), left=(-10, 18.4, -5.4),
         right=(9.6, 10.6, 1.6), aims={"sword": ((-0.5, 0.2, -0.84), (0, 1, 0.1))},
         feet={"left": (-2.6, 3.4, -5, 0), "right": (2, 0, 0.4, 12)})
    s.at(6, O, hips=(0.7, 0, 0.6), body=(-10, 0, 0), chest=(-12, 8, 0), head=(-12, 0, 0), left=(-10.4, 19.6, -2.6),
         right=(9.8, 11, 3), aims={"sword": ((-0.5, 0.06, -0.86), (0, 1, 0.1))}, feet=REAR)
    s.at(7, None, hips=(0.4, -1.2, -0.4), body=(6, 0, 0), chest=(16, 0, 0), head=(4, 0, 0), left=(-11, 18.6, -5),
         right=(9.6, 12.6, 2.4), aims={"sword": ((-0.7, 0.3, -0.65), (0, 1, 0.1))},
         feet={"left": (-2.6, 3, -6.2, 0), "right": (2.4, 0, 2.6, 14)})
    return s


def spectral_breath(p, name):
    """Souffle Spectral (AnimAttaque1): after its wind up, leans far forward at `release`, its head thrown ahead, its
    two arms up behind it, and blows; then comes back as after its cut."""
    s = spectral_wind_up(spell(p, name, "cast"))
    s.at(8, None, **BLOWN)
    s.at(9.5, O, **{**BLOWN, "hips": (0, -2.5, -1.4), "head": (-12, 0, 0)})
    s.at(15, None, **{**BLOWN, "head": (-9, 0, 0), "chest": (39, -6, 0)})
    s.at(17.5, S, hips=(0.6, -0.2, 0.5), body=(-6, 0, 0), chest=(0, 0, 0), head=(-4, 0, 0), left=(-8, 14, -6),
         right=(7.8, 9, 0), aims={"sword": ((-0.3, 0.6, -0.75), (0, 1, 0))},
         feet={"left": (-2.6, 3.8, -5.6, 0), "right": (2, 0, 0.4, 14)})
    s.at(20.5, S, hips=(0, -1.8, 0.6), chest=(32, 0, 0), head=(10, 0, 0), left=(-7.2, 11.4, -8.4),
         right=(7.8, 6.4, 0.2), aims={"sword": ((-0.3, 0.35, -0.88), (0, 1, 0))})
    return s.end()


def sneak_hide(p, name):
    """Its invisibility: the same wind up and blow, then it bends down and wraps itself in its arms, its sword held
    against it, and stands up again."""
    s = spectral_wind_up(spell(p, name, "hide"))
    s.at(8, None, **BLOWN)
    s.at(11, S, **{**BLOWN, "hips": (0, -2.2, -0.6)})
    wrapped = dict(hips=(0, -2.4, 0.8), body=(12, 0, 0), chest=(46, 0, 0), head=(34, 0, 0), right=(-0.6, 6.6, -9.4),
                   left=(0.6, 5.4, -11), aims={"sword": ((0.9, 0.4, 0.1), (0, 0.4, -0.9))})
    s.at(14.5, S, **wrapped)
    s.at(19, None, **{**wrapped, "hips": (0, -2.6, 0.8), "chest": (49, 0, 0)})
    return s.end()


def novice_animations(p, name="chafer_novice"):
    return {"idle": novice_idle(p), "walk": sword_walk(p), "run": sword_run(p), "attack": sword_attack(p, name),
            "cast": spectral_breath(p, name)}


def sneak_animations(p):
    return {**novice_animations(p, "chafer_sneak"), "hide": sneak_hide(p, "chafer_sneak")}


# --- clothes ------------------------------------------------------------------------------------------------------

def ragged(p, torn):
    """A cape, one flat plane hanging in strips two texels wide: `torn` gives how many texels of each one are gone."""
    def paint(ctx):
        strip = ctx.i // 2
        if ctx.h - ctx.j <= torn[strip]:
            return CLEAR
        return p["cape_light"] if strip % 2 else p["cape"]

    return paint


def cape(model, chest, p, torn, length):
    bone = model.bone("cape", (0, 16.5, 3.5), chest)
    model.cube(bone, (-len(torn), 16.5 - length, 3.5), (len(torn), 16.5, 3.5), ragged(p, torn), name="cape")


def hang(lift, yaw=0.0):
    """A cape `lift` degrees away from hanging straight down behind it."""
    return {"cape": (lift, yaw, 0)}


def flying(*moments):
    """What its cape does in a spell: (frame, lift), in between along a line."""
    def gear(frame, spec):
        lift = float(np.interp(frame, *zip(*moments)))
        return {**spec, "aims": {**(spec.get("aims") or {}), **hang(lift, spec.get("chest", (0, 0, 0))[1] * 0.5)}}

    return gear


def cloaked(lift, **spec):
    return {**spec, "aims": {**spec.get("aims", {}), **hang(lift)}}


def helmet(model, head, p, height, front=None):
    """A round helmet low on its eyes: its face between two golden straps, the cloth behind its neck, the golden rim,
    the dome in two boxes. `front`: the picture on its front."""
    dome = patches(p, "helm")

    def under(ctx):
        return p["cloth_dark" if ctx.face == "down" or ctx.j > 4 else "cloth_light" if ctx.i % 5 == 2 else "cloth"]

    model.cube(head, (-6, 17, -8.5), (6, 24, 2.5), picture(p, under, north=HELMED, side=NAPE), name="skull")
    model.cube(head, (-7, 24, -10), (7, 25, 4), plain(p, "gold"), name="rim")
    model.cube(head, (-6, 25, -9), (6, 25 + height, 3), picture(p, dome, north=front) if front else dome, name="helmet")
    model.cube(head, (-4, 25 + height, -7), (4, 26 + height, 1), dome, name="helmet_top")


# --- chafer_sergeant ----------------------------------------------------------------------------------------------

ARMOURED = ["SSoooooSS",  # its ribs under a breastplate, two golden clasps holding its cape
            "SuoOQOouS",
            "oOOOQOOOo",
            "QOOOQOOOQ",
            "gQOQQQOQg",
            "BLLLBLLLB",
            "ggggLgggg",
            "PPPPpPPPP",
            "PpppppppP",
            "qpppppppq"]
PLATED = ["ooooooooo", "OOOOQOOOO", "OOOOQOOOO", "QQQQQQQQQ"]
BRACER = ["kkk", "SSS", "kSk", "SSS"]  # two eyes on gold


def build_sergeant():
    p = SERGEANT
    model, bones = skeleton("chafer_sergeant", p, ribs(p, ARMOURED, PLATED + BACK[4:]))
    head, chest = bones["head"], bones["chest"]
    helmet(model, head, p, 5, ["OOOOOOOOOOOO", "OOOXXXXXXOOO", "OOOXkXXkXOOO", "OOOXXXXXXOOO", "OOOOXkkXOOOO"])

    def stripes(ctx):  # red feathers on a golden foot
        if ctx.face == "down" or ctx.normal[1] == 0 and ctx.j == ctx.h - 1:
            return p["gold"]
        if ctx.face in ("north", "south"):
            return p["crest_light"]
        return p["crest_dark"] if inside(ctx, 2) % 3 == 2 else p["crest_light"] if ctx.face == "up" else p["crest"]

    model.cube(head, (-1, 31, -8), (1, 37, 3), stripes, name="crest")
    cape(model, chest, p, (6, 1, 3, 0, 5, 1, 7), 15)
    right = bones["arm_right"].cubes[0]
    bare = right.material

    def bracer(ctx):
        if ctx.normal[1] or not 0 <= ctx.j - 3 < 4:
            return bare(ctx)
        return p[KEYS[BRACER[ctx.j - 3][ctx.i if ctx.face == "east" else 1]]]

    right.material = bracer
    sword(model, bones["arm_left"], p)
    return model, swordsman(model, aims=hang(16))


def sergeant_idle(p):
    """It breathes, then (AnimAttaque2) stands up straight, its sword down along its leg, a hand over its eyes to look
    far away on both sides, and crouches back."""
    down = {"sword": ((-0.2, -0.16, -0.96), (0, 1, 0))}
    watch = dict(hips=(0, 0, 0), body=(0, 0, 0), chest=(2, 0, 0), right=(8, 20.4, -7.6), left=(-6.8, 9, -2.4),
                 aims=down)
    return breathing(p, 5.6, lambda part: cloaked(16 - 3 * part), [
        (2.05, cloaked(34, hips=(0, -1.8, 0.4), chest=(28, 0, 0), head=(12, 0, 0)), S),
        (2.35, cloaked(4, hips=(0, 0.1, 0), body=(0, 0, 0), chest=(0, 0, 0), head=(-4, 0, 0), right=(8, 10.5, -3.6),
                       left=(-6.8, 9, -2.6), aims=down), O),
        (2.65, cloaked(12, **{**watch, "head": (2, -18, 0)}), S),
        (3.25, cloaked(15, **{**watch, "head": (2, -22, 0)}), S),
        (3.6, cloaked(13, **{**watch, "head": (0, 14, 0)}), S),
        (4.3, cloaked(16, **{**watch, "head": (0, 18, 0)}), S),
        (4.65, cloaked(38, hips=(0, -1.8, 0.4), chest=(28, 0, 0), head=(12, 0, 0)), S)], cloaked(16))


def sergeant_walk(p):
    return sword_walk(p, lambda turn, beat: hang(26 - 8 * beat))


def sergeant_run(p):
    return sword_run(p, (-0.12, 0.92, 0.2), lambda turn, beat: hang(50 + 9 * beat))


def sergeant_attack(p):
    """The same cut as the novice (AnimAttaque0), its cape flying over it."""
    return sword_attack(p, "chafer_sergeant", flying((0, 16), (2, 48), (4, 30), (6, 10), (7, 60), (8, 100), (9, 124),
                                                     (15, 130), (17.5, 16), (20.5, 60), (24, 16)))


def frenzy(p):
    """Frénésie (AnimAttaque1): stands up, its sword down ahead, gathers itself in a crouch, its sword drawn back at its
    cheek, then lunges at `release`, its body low, and stabs ahead again and again, its cape flying; it rolls back in
    its crouch, then stands up."""
    s = spell(p, "chafer_sergeant", "cast")
    s.gear = flying((0, 16), (3, 4), (6, 36), (7, 84), (9, 120), (14, 112), (15.5, 96), (17, 44), (19.5, 4), (24, 16))
    s.at(3, hips=(0, 0, 0), body=(0, 0, 0), chest=(2, 0, 0), head=(0, 0, 0), left=(-6.6, 9.2, -3.4),
         aims={"sword": ((-0.2, -0.16, -0.96), (0, 1, 0))})
    ready = dict(hips=(0, -2.4, 1.6), body=(8, 0, 0), chest=(34, -14, 0), head=(6, 0, 0), left=(-8.6, 13.2, -2.4),
                 right=(4.4, 6.4, -6.6), aims={"sword": ((-0.22, 0.12, -0.96), (0, 1, 0))})
    s.at(6, O, **ready)

    def stab(out, high=0.0, side=0.0):
        return dict(hips=(0, -2.8, -2 - 0.8 * out), body=(18, 0, 0), chest=(46, 30 * out, 0), head=(2, 0, 0),
                    left=(-5.4 + side, 8 + high + (1 - out) * 2, -11.4 - 7 * out), right=(9.6, 14, 0.2),
                    aims={"sword": ((-0.04 + side * 0.04, -0.14 + high * 0.04, -1), (0, 1, 0))},
                    feet={"left": (-2.6, 0, -6.6, -4), "right": (3, 0, 5, 20)})

    s.at(7, None, **stab(1))
    for frame, out, high, side in ((8.4, 0.2, 2, -1.6), (9.4, 1, 2.4, -2), (10.6, 0.2, 0, 1), (11.6, 1, -1, 1.2),
                                   (12.8, 0.2, 1, 0), (13.8, 1, 1, 0)):
        s.at(frame, None, **stab(out, high, side))
    s.at(15, S, **{**stab(0.6), "hips": (0, -2.8, -0.6), "chest": (50, 0, 0), "head": (2, 0, 0), "left": (-7, 9.6, -11),
                   "aims": {"sword": ((-0.3, 0.1, -0.95), (0, 1, 0))}})
    s.at(17, S, **{**ready, "hips": (0, -2.2, 0.8), "chest": (38, 0, 0), "head": (12, 0, 0), "left": (-8.6, 14, -8),
                   "aims": {"sword": ((-0.45, 0.35, -0.82), (0, 1, 0))}})
    s.at(20, S, hips=(0, 0, 0), body=(0, 0, 0), chest=(0, 0, 0), head=(-2, 0, 0), left=(-6.8, 9.8, -3.6),
         right=(7.6, 8.8, 0), aims={"sword": ((-0.3, -0.1, -0.95), (0, 1, 0))})
    return s.end()


def sergeant_animations(p):
    return {"idle": sergeant_idle(p), "walk": sergeant_walk(p), "run": sergeant_run(p), "attack": sergeant_attack(p),
            "cast": frenzy(p)}


# --- chafer_scout -------------------------------------------------------------------------------------------------

FEATHERS = ["..T...T..",  # three arrows standing in the quiver
            ".TTT.TTT.",
            ".tWt.tWt.",
            ".TWTTTWT.",
            "..WtTtW..",
            "..WTWTW..",
            "...WWW..."]


def feathers(p):
    colors = {"T": p["feather_light"], "t": p["feather"], "W": p["wood"], ".": CLEAR}
    return lambda ctx: colors[FEATHERS[ctx.j][ctx.i]]


LIMB, BEND = 11.0, 15.0  # how long each half of its bow is, and how many degrees it leans back
TIP = (LIMB * math.cos(math.radians(BEND)), LIMB * math.sin(math.radians(BEND)))  # its end: above its hand, behind it


def bow(model, arm_left, p):
    """A bow made of bones, built upright, shooting forward: its two halves, each of them a wooden grip, a bone between
    two joints and a horn; its string in two halves, each on its own bone at the end of the bow."""
    x, y = -SHOULDER[0], HAND
    bone = model.bone("bow", (x, y, 0), arm_left)
    colors = ("wood", "wood_light", "joint", "bone_light", "bone_light", "bone_light", "bone", "joint", "horn",
              "horn_light", "horn_light")
    for s in (1, -1):
        low, high = sorted((y, y + LIMB * s))
        model.cube(bone, (x - 0.5, low, -1), (x + 0.5, high, 1),
                   lambda ctx: p[colors[int(min(abs(ctx.local[1] - y), 10))]], rotation=(BEND * s, 0, 0),
                   origin=(x, y, 0), name="bow")
        string = model.bone("string_high" if s > 0 else "string_low", (x, y + TIP[0] * s, TIP[1]), bone)
        low, high = sorted((y, y + LIMB * s))
        model.cube(string, (x - 0.5, low, TIP[1] - 0.5), (x + 0.5, high, TIP[1] + 0.5), flat(p["string"]),
                   inflate=-0.38, name="string")


def drawn(amount):
    """The channels of the string of its bow, its middle pulled `amount` units back from the hand holding it."""
    back = max(0.0, amount - TIP[1])
    angle, long = math.degrees(math.atan2(back, TIP[0])), math.hypot(back, TIP[0]) / LIMB
    return {"string_high": {"rotation": [round(angle, 2), 0, 0], "scale": [1, round(long, 3), 1]},
            "string_low": {"rotation": [round(-angle, 2), 0, 0], "scale": [1, round(long, 3), 1]}}


HOOD_SIDE = ["hhHHHhhhhhh", "hHHHHHhhhhh", "hHHHHhhhhhh", "hhHHhhhhhxx", "hhhhhhhhxxx", "hhhhhhhxxxx", "hhhhhhhhxxx",
             "xhhhhhhhhxx", "xhhhhhhhhhx", "xxhhhhhhhhx", "xxxhhhhhhxx", "xxxxxxxxxxx"]


def build_scout():
    p = SCOUT
    collar = ["hHHxxxHHh", "hhxxxxxhh", "xxLxxxLxx"]  # the knot of its cape on its ribs
    model, bones = skeleton("chafer_scout", p, ribs(p, collar + RIBS[3:], ["hhhhhhhhh"] * 2 + BACK[2:]),
                            ("hood_light", "hood", "hood_dark"))
    head, chest = bones["head"], bones["chest"]

    def cloth(ctx):
        return p["hood_dark"] if ctx.face == "down" or ctx.normal[1] == 0 and ctx.j > 8 else p["hood_light"] \
            if ctx.face == "up" and 2 < ctx.i < 9 and ctx.j < 7 else p["hood"]

    model.cube(head, (-6, 17, -8.5), (6, 29, 2.5), picture(p, cloth, north=HOODED, side=HOOD_SIDE), name="hood")
    model.cube(head, (-4, 24, 1), (4, 29, 5), lambda ctx: p["hood_light" if ctx.face == "up" else "hood_dark" if
               ctx.face == "down" or ctx.j > 2 else "hood"], rotation=(24, 0, 0), origin=(0, 29, 2), name="hood_point")
    cape(model, chest, p, (6, 1, 3, 0, 2, 5), 14)

    quiver = model.bone("quiver", (1, 15, 6), chest, rotation=(0, 0, -34))

    def tube(ctx):  # its light rim
        if ctx.face == "up":
            return p["quiver_dark"] if 0 < ctx.i < 3 and 0 < ctx.j < 3 else p["rim_light"]
        return p["quiver_dark"] if ctx.face == "down" or ctx.i == 3 else p["rim"] if ctx.j < 2 else \
            p["quiver_light"] if ctx.i == 0 else p["quiver"]

    model.cube(quiver, (-1, 9, 4), (3, 20, 8), tube, name="quiver")
    for turn in (45, -45):
        model.cube(quiver, (-3.5, 19, 6), (5.5, 26, 6), feathers(p), rotation=(0, turn, 0), origin=(1, 19, 6),
                   name="feathers")

    bow(model, bones["arm_left"], p)
    x, y = SHOULDER[0], HAND
    arrow = model.bone("arrow", (x, y, 0), bones["arm_right"])
    model.cube(arrow, (x - 0.5, y - 0.5, -11), (x + 0.5, y + 0.5, 3), lambda ctx: p["wood_light"] if ctx.face == "up"
               else p["wood"], inflate=-0.1, name="shaft")

    def point(ctx):  # its point one unit wide, its barbs three
        if ctx.face != "south" and inside(ctx, 2) < 2 and inside(ctx, 0) != 1:
            return CLEAR
        return p["steel_light" if inside(ctx, 2) < 2 or ctx.face == "up" else "steel"]

    model.cube(arrow, (x - 1.5, y - 0.5, -15), (x + 1.5, y + 0.5, -11), point, inflate=-0.05, name="point")

    poser = poser_of(model)
    poser.hold(**standing(chest=(8, 6, 0), head=(5, -4, 0), right_yaw=14, right=(2.6, 10, -6.4), left=(-6.4, 9.8, -6.4),
                          aims={"bow": ((-0.15, -0.42, -0.9), (-0.86, 0.5, -0.05)),
                                "arrow": ((-0.2, -0.4, -0.9), (0, 1, 0)), **hang(6)}))
    return model, poser


def scout_idle(p):
    """It breathes, then (AnimAttaque6) lifts its arrow over its shoulder and scratches its back with its point, its
    head lowered, and takes it back in front of it."""
    up = {"arrow": ((0.3, -0.8, 0.5), (0, 0.5, 0.8))}
    raised = dict(right=(9.4, 14.4, -4.4), aims={"arrow": ((-0.5, -0.35, -0.8), (0, 1, 0))})
    scratch = dict(hips=(0, -0.6, 0), chest=(10, -4, -3), head=(14, -10, 4), aims=up)
    frames = [(2.1, cloaked(14, hips=(0, -1.4, 0), chest=(16, 0, 0), head=(10, 0, 0), right=(3, 8.4, -7.4)), S),
              (2.45, cloaked(8, head=(4, 8, 0), **raised), S),
              (2.75, cloaked(6, right=(10, 18.6, 3.4), **scratch), S)]
    for k in range(5):
        high = k % 2 == 0
        frames.append((round(2.95 + 0.16 * k, 2), cloaked(8, right=(9.6, 20 if high else 18, 3.6), **scratch), S))
    frames += [(3.9, cloaked(8, head=(4, 6, 0), **raised), S),
               (4.2, cloaked(12, hips=(0, -1.2, 0), chest=(12, 0, 0), head=(8, 0, 0), right=(2.8, 8.8, -7)), S)]
    return breathing(p, 5.0, lambda part: cloaked(6 + 2 * part), frames, cloaked(6))


def scout_walk(p):
    """AnimMarche: its bow and its arrow held ahead of it, steady, its cape swaying."""
    def style(turn, beat, spec):
        up = -0.4 * beat
        spec.update(cloaked(18 - 5 * beat, right=(2.6, 10 + up, -6.6), left=(-6.4 + 0.4 * turn, 9.8 + up, -6.6),
                            aims={"bow": ((-0.15, -0.42 + 0.04 * beat, -0.9), (-0.86, 0.5, -0.05)),
                                  "arrow": ((-0.2, -0.4, -0.9), (0, 1, 0))}))

    return gait(p, style, 0.72, "walk", stride=4, lift=2.2, bounce=0.4, twist=5)


def scout_run(p):
    """AnimCourse: its body thrown forward, its bow stretched out ahead, its cape flying behind it."""
    def style(turn, beat, spec):
        up = -0.8 * beat
        spec.update(cloaked(58 + 6 * beat, right=(3.4, 9.4 + up, -9.4), left=(-5.8, 10 + up, -12),
                            aims={"bow": ((-0.1, -0.4, -0.92), (-0.86, 0.5, -0.05)),
                                  "arrow": ((-0.16, -0.3, -0.95), (0, 1, 0))}))
        spec["head"] = (-2 - 2 * beat, 0, 0)

    return gait(p, style, 0.48, "run", stride=5.6, lift=3.4, planted=0.34, low=0.6, bounce=0.8, lean=24, sway=2,
                twist=5, beats=12)


def archery(p, key, low, across, held_at, high):
    """Its two bow shots. It brings its arrow on the string, crouches, springs up raising its bow, then turns its side
    to its target and draws slowly until the arrow leaves at `release`; its hand stays a moment open by its chin, goes
    over its shoulder for another arrow, and brings it down ahead of it. low: how deep it stands while it draws; across:
    where the upper end of its bow points then; held_at: how high it holds it; high: how much its arrow points up."""
    s = spell(p, "chafer_scout", key)
    s.gear = flying((0, 6), (6, 14), (8, 40), (10, 26), (13, 14), (22, 10), (24, 26), (30, 8),
                    (40, 12), (44, 24), (50, 6))
    feet = {"left": (-3.6, 0, -3.8, 0), "right": (1.8, 0, 3.4, 44)}
    aim = unit((-0.04, high, -1))
    gone = {"arrow": {"scale": [0, 0, 0]}}

    def aiming(draw, **others):
        """Its left arm stretched ahead, its right hand `draw` units behind the bow."""
        held = np.array([0.6, held_at, -11.4])
        return {**dict(hips=(-1.6, -0.3 - low, 0.2), body=(2, 24, 0), chest=(0, 52, 0), head=(0, 4, 0), feet=feet,
                       left=tuple(held), right=tuple(held - aim * draw),
                       aims={"bow": (aim, across), "arrow": (aim, (0, 1, 0))}, **drawn(draw)), **others}

    s.at(3, hips=(0, -0.2, 0), chest=(4, 4, 0), head=(4, 0, 0), right=(2.6, 11, -6.4), left=(-6.2, 10.4, -6.8),
         aims={"bow": ((-0.15, -0.2, -0.95), (-0.86, 0.5, -0.05)), "arrow": ((-0.2, -0.04, -0.95), (0, 1, 0))})
    s.at(6, hips=(0, -2, 0.4), chest=(28, 6, 0), head=(6, 0, 0), right=(2.8, 10, -8.6), left=(-5, 10.6, -9.4),
         aims={"bow": ((-0.1, 0.25, -0.95), across), "arrow": ((-0.15, 0.24, -0.95), (0, 1, 0))})
    s.at(8.5, O, **aiming(4.2, hips=(-0.8, 0.4 - low * 0.5, 0.4), chest=(-8, 30, 0), head=(-2, 4, 0),
                          left=(-2.6, held_at, -9), right=(1, held_at - 1, -5.6),
                          feet={"left": (-3, 1.6, -4, 0), "right": (2.4, 0, 2.4, 34)}))
    s.at(11, S, **aiming(4.8, chest=(6, 44, 0), hips=(-1.4, -0.8 - low, 0)))
    s.at(14, S, **aiming(6.4))
    s.at(21, S, **aiming(8.2, chest=(-1, 56, 0)))
    s.at(23, None, **aiming(8.6, chest=(-2, 56, 0), hips=(-1.6, -0.3 - low, 0.4)))
    empty = {**gone, **drawn(0)}
    s.at(23.5, None, **aiming(8.6, chest=(-3, 52, 0), head=(-3, 4, 0), right=(3.4, held_at - 1, -1), **empty))
    free = dict(right=(5.4, held_at - 0.4, 0), **empty)
    s.at(25, O, **aiming(8.6, chest=(-5, 50, 0), head=(-4, 4, 0), left=(0, held_at - 1, -11.2), **free))
    s.at(31, None, **aiming(8.6, chest=(-3, 46, 0), head=(0, 4, 0), left=(-0.8, held_at - 1.6, -11), **free))
    s.at(35, S, **aiming(8.6, chest=(2, 34, 0), head=(4, 8, 0), left=(-3, held_at - 2.4, -10),
                         right=(10, 18.4 - low, 4), **empty))
    s.at(36.5, S, **aiming(8.6, chest=(4, 30, 0), head=(6, 10, 0), left=(-3.6, held_at - 2.8, -9.6),
                           right=(10, 17.6 - low, 4.6),
                           aims={"bow": (aim, across), "arrow": ((-0.3, -0.9, 0.1), (0, 0.1, -1))}, **drawn(0)))
    s.at(38, S, **aiming(8.6, chest=(2, 28, 0), head=(4, 9, 0), left=(-4, held_at - 3, -9.2),
                         right=(10.6, 20.4 - low, 1.6),
                         aims={"bow": (aim, across), "arrow": ((-0.4, -0.5, -0.7), (0, 0.8, -0.6))}, **drawn(0)))
    s.at(40, O, **aiming(8.6, chest=(0, 26, 0), head=(2, 8, 0), left=(-4.4, held_at - 3.2, -8.8),
                         right=(10.6, 21 - low, 0),
                         aims={"bow": (aim, across), "arrow": ((-0.3, 0.16, -0.9), (0, 1, 0.2))}, **drawn(0)))
    s.at(44, S, hips=(0, -1.2, 0), chest=(14, 6, 0), head=(8, 0, 0), right=(4.6, 11.4, -7), left=(-6.4, 9, -7),
         aims={"bow": ((-0.12, -0.2, -0.95), (-0.86, 0.5, -0.05)), "arrow": ((-0.3, 0.1, -0.95), (0, 1, 0))})
    return s.end()


def scout_animations(p):
    return {"idle": scout_idle(p), "walk": scout_walk(p), "run": scout_run(p),
            "attack": archery(p, "attack", 1.4, (-0.94, 0.3, 0), 13.4, 0.2),
            "cast": archery(p, "cast", -0.3, (-0.14, 0.98, 0), 15, 0.22)}


# --- chafer_pikeman -----------------------------------------------------------------------------------------------

def spear(model, arm_left, p):
    """The spear, built lying forward: its shaft and its butt, a little skull under its blade, looking up."""
    x, y = -SHOULDER[0], HAND
    bone = model.bone("spear", (x, y, 0), arm_left)
    model.cube(bone, (x - 0.5, y - 0.5, -18), (x + 0.5, y + 0.5, 11), lambda ctx: p["butt"] if ctx.local[2] > 7
               else p["shaft_light"] if inside(ctx, 2) % 6 == 0 else p["shaft"], name="shaft")

    def charm(ctx):
        if ctx.face == "up":
            row = ("TTTT", "KTTK", "KTTK", "TttT")[ctx.j]
            return p[{"T": "charm_light", "K": "hollow", "t": "charm_dark"}[row[ctx.i]]]
        return p["charm_dark" if ctx.face in ("down", "south") else "charm"]

    model.cube(bone, (x - 2, y - 1, -20), (x + 2, y + 2, -16), charm, name="charm")
    rows = (".x.", ".x.", ".xx", ".xx") + ("xxx",) * 7  # its blade, flat, its point cut out

    def steel(ctx):
        row = inside(ctx, 2)
        if ctx.face not in ("up", "down") or rows[row][inside(ctx, 0)] == ".":
            return CLEAR
        return p["steel_dark"] if row > 7 else p["steel"] if inside(ctx, 0) == 2 else p["steel_light"]

    model.cube(bone, (x - 1.5, y, -31), (x + 1.5, y + 1, -20), steel, inflate=-0.25, name="spearhead")


# the shield of the pikeman from its back edge to its front one: an olive cloth with a torn golden sign on the planks
SHIELD = ["plllpllllplll",
          "plllpllllplll",
          "dcccccccccdll",
          "doocccccccdll",
          "dooooocccodll",
          "dooooooooodll",
          "dooooooooodll",
          "dccokoookodll",
          "dcccokokoodll",
          "dcccookooodll",
          "dccookokoodll",
          "dcookoookodll",
          "dcoooooooodll",
          "dccoooooocdll",
          "dccoooooocdll",
          "dcccooooccdll",
          "dccccoocccdll",
          "ddddddddddddl",
          "plllpllllplll",
          "plllpllllplll"]


def shield(model, arm_right, p):
    """The huge shield of planks, one box, on its right."""
    x, y = SHOULDER[0], HAND
    bone = model.bone("shield", (x, y, 0), arm_right)

    def paint(ctx):
        along = inside(ctx, 2)
        if ctx.face == "up":
            return p["plank_light"]
        if ctx.face != "east":
            return p["plank_dark" if ctx.face == "down" else "plank_line" if ctx.normal[0] and along % 4 == 3 else
                     "plank_light" if ctx.face == "north" else "plank"]
        key = SHIELD[ctx.j][12 - along]
        return p[{"p": "plank_line", "l": "plank_light" if along < 1 else "plank", "o": "emblem", "k": "slash",
                  "d": "helm_dark", "c": "helm"}[key]]

    model.cube(bone, (x + 1.5, y - 7, -7), (x + 3.5, y + 13, 6), paint, name="shield")


SHIELD_REST = ((-0.12, 0, -1), (0.04, 1, 0.04))
UPRIGHT = ((-0.02, 1, 0), (0.25, 0, -1))


def build_pikeman():
    p = PIKEMAN
    kilted = ["fffffffff", "FFfFFFfFF", "CCCLbLCCC", "CcCPPPCcC", "dcdPpPdcd", "dcd.p.dcd"]
    model, bones = skeleton("chafer_pikeman", p, ribs(p, RIBS[:4] + [row.replace(".", "q") for row in kilted],
                                                      BACK[:4] + ["fffffffff", "FFfFFFfFF", "CCCCcCCCC", "CcCCcCCcC",
                                                                  "dcCdcdCcd", "dcddcddcd"]),
                            ("gold_light", "helm_light", "helm", "helm_dark"))
    helmet(model, bones["head"], p, 4)
    for y, z, lean in ((28.5, -8, -38), (29.5, -3, -4), (28.5, 2, 34)):
        model.cube(bones["head"], (-1, y, z - 1), (1, y + 3, z + 1), lambda ctx: p["horn_light"] if ctx.face == "up" or
                   ctx.j == 0 else p["horn"] if ctx.j == 1 else p["gold"], rotation=(lean, 0, 0), origin=(0, y, z),
                   name="horn")
    shield(model, bones["arm_right"], p)
    spear(model, bones["arm_left"], p)
    poser = poser_of(model)
    poser.hold(**standing(hips=(0, -0.6, 0), chest=(18, 0, 0), head=(4, 0, 0), right=(6.8, 9, -1.4),
                          left=(-7.8, 11.6, -7.6), aims={"shield": SHIELD_REST, "spear": UPRIGHT}))
    return model, poser


def pikeman_idle(p):
    """It breathes, then (AnimAttaque2) raises its head and grumbles, its head shaking, its spear tapping the ground."""
    rest = {"shield": SHIELD_REST, "spear": UPRIGHT}
    up, low = dict(chest=(8, 0, 0), hips=(0, 0, 0), aims=rest), (-7.8, 11.6, -7.6)
    frames = [(2.2, dict(up, head=(-10, 0, 0), left=(-7.8, 12.6, -7.6)), S),
              (2.34, dict(up, head=(-6, 0, 0), left=low), I)]
    frames += [(round(2.5 + 0.13 * k, 2), dict(up, head=(-13 if k % 2 == 0 else -6, 8 + k, 0), left=low), S)
               for k in range(4)]
    frames.append((3.5, dict(up, chest=(14, 0, 0), head=(2, 14, 0), hips=(0, -0.4, 0), left=low), S))
    return breathing(p, 4.4, lambda part: dict(left=low, aims=rest), frames)


def pikeman_walk(p):
    """AnimMarche: behind its shield, which hardly moves, its spear upright going back and forth."""
    def style(turn, beat, spec):
        up = -0.4 * beat
        spec.update(right=(7, 9.2 + up, -1.2), left=(-8.4, 12.8 + up, -5.4 + 2.6 * turn),
                    aims={"shield": ((-0.12, 0.04, -1), (0.04, 1, 0.04)),
                          "spear": ((-0.06, 1, -0.1 - 0.12 * turn), (0.25, 0, -1))})

    return gait(p, style, 0.72, "walk", stride=3.8, lift=2, low=0.8, bounce=0.4, twist=5, lean=1)


def pikeman_run(p):
    """AnimCourse: charging, its spear levelled at its enemy, its shield leaning back at its side."""
    def style(turn, beat, spec):
        up = -0.7 * beat
        spec.update(right=(8, 10.4 + up, 1), left=(-6.6, 9.2 + up, -9 + 0.6 * turn),
                    aims={"shield": ((-0.1, -0.3, -1), (0.04, 1, -0.3)),
                          "spear": ((0.03, 0.16 + 0.03 * beat, -1), (0.7, 0.7, 0.1))})

    return gait(p, style, 0.56, "run", stride=5, lift=3, planted=0.36, low=0.6, bounce=0.8, lean=14, sway=2, twist=5,
                beats=12)


def impalement(p):
    """Empalement (AnimAttaque1): lowers its spear in a crouch, stands up on its right leg with its shield ahead of it
    and its spear drawn far back behind it, waits, then thrusts it far ahead and low at `release`, with a long lunge,
    its shield thrown aside; it stays there, then raises its spear."""
    s = spell(p, "chafer_pikeman", "attack")
    s.at(2, hips=(0, -0.4, 0), chest=(10, 0, 0), head=(0, 0, 0))
    s.at(6, S, hips=(0, -2.4, 0.4), body=(8, 0, 0), chest=(36, 0, 0), head=(10, 0, 0), left=(-7, 8.6, -10),
         right=(7.4, 11.4, -3),
         aims={"shield": ((-0.1, 0.1, -1), (0, 1, 0.1)), "spear": ((-0.08, 0.3, -0.95), (0, 1, 0.3))})
    back = dict(hips=(0.4, -0.5, 1), body=(-6, -18, 0), chest=(-6, -34, 0), head=(6, 0, 0), left=(-8.4, 13.4, 7.6),
                right=(3.4, 10.4, -8.6),
                aims={"shield": ((-0.62, 0.02, -0.78), (0, 1, 0)), "spear": ((0.1, -0.16, -0.97), (0, 1, 0))},
                slide={"spear": -5}, feet={"left": (-2.6, 2, -4, 0), "right": (2.2, 0, 1, 16)})
    s.at(9, O, **back)
    s.at(15.5, S, **{**back, "hips": (0.4, -0.6, 1.6), "chest": (-10, -42, 0), "left": (-8, 13.8, 9),
                     "slide": {"spear": -6}})
    thrust = dict(hips=(0, -2.2, -2.2), body=(12, 14, 0), chest=(28, 30, 0), head=(10, 4, 0), left=(-4.6, 11.6, -15.6),
                  right=(9.6, 10.6, 1.4),
                  aims={"shield": ((0.1, 0.16, -1), (0.14, 1, 0.16)), "spear": ((0.08, -0.1, -0.99), (0.7, 0.7, -0.1))},
                  feet={"left": (-2.6, 0, -6.6, 0), "right": (3, 0, 4.4, 24)})
    s.at(17, None, **thrust)
    s.at(19, O, **{**thrust, "hips": (0, -2.4, -2.6), "left": (-4.6, 11.2, -16)})
    s.at(30, None, **thrust)
    s.at(33.5, S, hips=(0, -2, -0.6), body=(8, 0, 0), chest=(30, 6, 0), head=(6, 0, 0), left=(-6.6, 10, -10.6),
         right=(8.2, 9.6, -0.6),
         aims={"shield": ((-0.05, 0.14, -1), (0.06, 1, 0.14)), "spear": ((-0.05, 0.34, -0.94), (0, 1, 0.3))},
         feet={"left": (-2.8, 0.6, -2.4, 0), "right": (2.8, 0, 1.6, 24)})
    s.at(37, S, hips=(0, -0.4, 0), chest=(8, 0, 0), head=(0, 0, 0), left=(-8.4, 12, -7.2), right=(6.8, 9.4, -1),
         aims={"shield": SHIELD_REST, "spear": ((-0.02, 1, 0.1), (0.25, 0, -1))})
    return s.end()


def unhealthy_euphoria(p):
    """Euphorie malsaine (AnimAttaque0): bends down, its shield lifted and tipped back, then at `release` stands up at
    once, banging it down on the ground, and stays there proud, its spear held high, roaring; then lowers it."""
    s = spell(p, "chafer_pikeman", "cast")
    s.at(2, hips=(0, -0.4, 0), chest=(10, 0, 0), head=(0, 0, 0), right=(7.2, 10, -2))
    bent = dict(hips=(0, -2.6, 1), body=(10, 0, 0), chest=(44, 0, 0), head=(16, 0, 0), right=(8.4, 13, -3.6),
                left=(-8, 10.8, -9.6),
                aims={"shield": ((-0.1, -0.34, -1), (0.1, 1, -0.34)), "spear": ((-0.04, 1, -0.06), (0.25, 0, -1))})
    s.at(4.5, S, **bent)
    s.at(8.5, S, **{**bent, "hips": (0, -2.9, 1.2), "chest": (48, 0, 0), "right": (8.6, 13.4, -3.2)})
    proud = dict(hips=(0, 0, -0.2), body=(-6, 0, 0), chest=(-8, -6, 0), head=(-12, 0, 0), left=(-10.4, 20.4, -3),
                 right=(7, 8.8, -2.4),
                 aims={"shield": ((-0.16, 0, -1), (0, 1, 0)), "spear": ((0.2, 1, 0.06), (0.25, 0, -1))},
                 slide={"spear": 4}, feet={"left": (-2.8, 0, -3.4, -4), "right": (2.8, 0, 0.6, 24)})
    s.at(10, None, **proud)
    s.at(12, O, **{**proud, "hips": (0, -0.3, -0.2), "left": (-10.4, 19.8, -3)})
    for k, frame in enumerate((17, 22, 27, 33)):
        s.at(frame, S, **{**proud, "head": (-16 if k % 2 else -8, 0, 0), "hips": (0, 0 if k % 2 else -0.3, -0.2)})
    s.at(37, S, hips=(0, -0.4, 0), chest=(8, 0, 0), head=(-2, 0, 0), left=(-8.6, 13, -7),
         aims={"spear": ((0.02, 1, 0.04), (0.25, 0, -1))})
    return s.end()


def pikeman_animations(p):
    return {"idle": pikeman_idle(p), "walk": pikeman_walk(p), "run": pikeman_run(p), "attack": impalement(p),
            "cast": unhealthy_euphoria(p)}


# --- painting, measures, comparison with the sprites -----------------------------------------------------------------

def corners(model, pose):
    """All the corners of its boxes in a pose, and the name of the box of each; without the ones scaled to nothing."""
    matrices, points, names = kit.bone_matrices(model, pose), [], []
    for cube in model.cubes():
        m, o = matrices[cube.bone.name]
        if abs(np.linalg.det(m)) < 1e-9:
            continue
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        frm, to = np.array(cube.frm) - cube.inflate, np.array(cube.to) + cube.inflate
        for corner in np.array(np.meshgrid(*zip(frm, to))).T.reshape(-1, 3):
            points.append(m @ (rot @ (corner - origin) + origin) + o)
            names.append(cube.name)
    return np.array(points), names


def hide_buried(model):
    """In a see-through mob: no texel where a box stands against another one of the same bone, or inside it."""
    solid = {}
    for cube in model.cubes():
        if not any(cube.rotation):
            solid.setdefault(cube.bone.name, []).append(cube)

    for cube in model.cubes():
        if any(cube.rotation):
            continue
        others = [c for c in solid[cube.bone.name] if c is not cube]

        def paint(ctx, material=cube.material, others=others):
            point = ctx.local + np.array(kit.NORMALS[ctx.face]) * 0.1
            for c in others:
                if all(f - 0.02 < v < t + 0.02 for f, v, t in zip(c.frm, point, c.to)):
                    return CLEAR
            return (material[ctx.face] if isinstance(material, dict) else material)(ctx)

        cube.material = paint


def paint(model, glow):
    """The smallest texture its cubes fit in, and the mask of what glows: the texels of the colour `glow`, if any."""
    inflated = [(c, c.inflate) for c in model.cubes() if c.inflate]
    shrunk = kit.separate_touching_faces(model)
    for cube, inflate in inflated:
        cube.inflate = inflate
    for size in ((64, 64), (128, 64), (128, 128)):
        try:
            mil.pack(model, *size)
            break
        except StopIteration:
            continue
    image = np.array(model.texture)
    lit = (image == np.array(glow)).all(-1) if glow else np.zeros(image.shape[:2], dtype=bool)
    return Image.fromarray(np.where(lit[..., None], image, 0).astype(np.uint8), "RGBA"), len(shrunk)


def measure(model, anims, name, releases, tips):
    """The lowest point of each animation, and where the ends of its weapons are when its spells leave. tips: {label:
    (bone, point of the model at rest)}."""
    poses = kit.animation_json(anims)["animations"]
    for key, anim in poses.items():
        lows = []
        for t in np.linspace(0, anim["animation_length"], 49):
            points, names = corners(model, kit.pose_from_animation(anim, t))
            k = points[:, 1].argmin()
            lows.append((points[k, 1], round(float(t), 2), names[k]))
        low, when, where = min(lows)
        print(f"  {key[16:]}: {anim['animation_length']} s, lowest {low:+.2f} at {when} ({where}), "
              f"highest low {max(lows)[0]:+.2f}")
    for key, (release, _) in releases.items():
        mats = kit.bone_matrices(model, kit.pose_from_animation(poses[f"animation.model.{key}"], release))
        for label, (bone, point) in tips.items():
            x, y, z = mats[bone][0] @ np.array(point, dtype=float) + mats[bone][1]
            print(f"  {key} at {release}: {label} x {x:+.1f}, y {y:+.1f}, forward {-z:+.1f} units")


PIXELS = 11.25  # of the sprites, for a unit of the model
BACKGROUND = (62, 70, 86)


def shot(model, pose, azimuth, elevation, scale, box, alpha=255):
    """The model drawn in a fixed frame: box = (left, right, bottom, top) around its feet, in units."""
    az, el = math.radians(azimuth), math.radians(elevation)
    ahead = -np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    across = unit(np.cross(ahead, [0, 1, 0]))
    points, _ = corners(model, pose)
    low, high = points.min(0), points.max(0)
    points = np.vstack([points, [[x, 0, z] for x in (low[0], high[0]) for z in (low[2], high[2])]])
    left, top = (points @ across).min() - 2, (points @ np.cross(across, ahead)).max() + 2  # like kit.render()
    pixels = np.array(kit.render(model, azimuth, elevation, scale, pose, background=(0, 0, 0, 0)))
    pixels[..., 3] = np.where(pixels[..., 3] > 0, alpha, 0)
    out = Image.new("RGBA", (int((box[1] - box[0]) * scale), int((box[3] - box[2]) * scale)), (0, 0, 0, 0))
    out.paste(Image.fromarray(pixels, "RGBA"), (int((left - box[0]) * scale), int((box[3] - top) * scale)))
    return out


def sprite(name, anim, frame):
    files = sorted((SPRITES / name / "sprites/poses" / anim).glob("*.png"))
    return Image.open(files[min(frame, len(files) - 1)]).convert("RGBA")


def compare(model, anims, name, rows, folder, alpha=255, scale=6.0):
    """The sheet which judges the model: the sprites of Dofus 3 and, under them, the model at the same moments. rows:
    [(animation, Dofus animation or None, [(frame, time)])]."""
    poses = kit.animation_json(anims)["animations"]
    font = ImageFont.truetype("arial.ttf", 13)
    strips = []

    def strip(cells, labels):
        width, height = sum(c.width + 6 for c in cells), max(c.height for c in cells) + 18
        image = Image.new("RGB", (width, height), BACKGROUND)
        draw, x = ImageDraw.Draw(image), 0
        for cell_image, label in zip(cells, labels):
            image.paste(cell_image, (x, height - cell_image.height), cell_image)
            draw.text((x + 4, 2), label, font=font, fill=(255, 230, 120))
            x += cell_image.width + 6
        strips.append(image)

    def together(images):
        """The box in which all these images hold."""
        boxes = [image.getbbox() for image in images if image.getbbox()]
        return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)

    def resized(image, factor):
        return image.resize((max(1, int(image.width * factor)), max(1, int(image.height * factor))), Image.LANCZOS)

    big, rest, cells = scale * 2, kit.pose_from_animation(poses["animation.model.idle"], 0), []
    for view, azimuth in (("1", 135), ("5", 315)):
        image = sprite(name, f"AnimStatique_{view}", 0)
        cells.append(resized(image.crop(image.getbbox()), big / PIXELS))
        points, _ = corners(model, rest)
        reach = np.abs(points).max() + 3
        drawn = shot(model, rest, azimuth, 20, big, (-reach, reach, -8, points[:, 1].max() + 6), alpha)
        cells.append(drawn.crop(drawn.getbbox()))
    strip(cells, ["Dofus 3", f"{name}", "Dofus 3", f"{name}"])
    for key, source, moments in rows:
        if source:
            first = sprite(name, source, 0).getbbox()
            margin = 170
            frames = [sprite(name, source, frame) for frame, _ in moments]
            box = (max(0, first[0] - margin), max(0, first[1] - margin), min(frames[0].width, first[2] + margin),
                   min(frames[0].height, first[3] + margin // 2))
            tight = together([f.crop(box) for f in frames])
            strip([resized(f.crop(box).crop(tight), scale / PIXELS) for f in frames],
                  [f"{source[:-2]} {frame}" for frame, _ in moments])
        anim = poses[f"animation.model.{key}"]
        drawn = [shot(model, kit.pose_from_animation(anim, t), 135, 20, scale, (-34, 34, -14, 56), alpha)
                 for _, t in moments]
        tight = together(drawn)
        strip([d.crop(tight) for d in drawn], [f"{key} {t:.2f}" for _, t in moments])
    sheet = Image.new("RGB", (max(s.width for s in strips), sum(s.height + 6 for s in strips)), BACKGROUND)
    y = 0
    for image in strips:
        sheet.paste(image, (0, y))
        y += image.height + 6
    out = Path(folder) / name
    out.mkdir(parents=True, exist_ok=True)
    sheet.save(out / "comparaison.png")
    alone, outline = (kit.render(model, azimuth=150, elevation=25, scale=8, pose=rest, background=background)
                      for background in ((*BACKGROUND, 255), (0, 0, 0, 0)))
    left, top, right, bottom = outline.getbbox()
    alone.crop((left - 12, top - 12, right + 12, bottom + 12)).save(out / "front.png")
    model.texture.resize((model.texture.width * 6, model.texture.height * 6), 0).save(out / f"{name}_texture.png")


def moments(name, anims):
    """What to compare: the walk and the run at 6 moments, the spells at 6 frames each."""
    rows = []
    for key, source in (("walk", "AnimMarche_1"), ("run", "AnimCourse_1")):
        count = len(list((SPRITES / name / "sprites/poses" / source).glob("*.png")))
        length = anims[f"animation.model.{key}"]["length"]
        rows.append((key, source, [(round(count * k / 6), length * k / 6) for k in range(6)]))
    for key, frames in SHOTS[name].items():
        source, shot_frame, count = SOURCES[name][key]
        timer = Spell.__new__(Spell)
        timer.release, timer.length = RELEASES[name][key]
        timer.shot, timer.count = shot_frame, count
        rows.append((key, source, [(frame, timer.time(frame)) for frame in frames]))
    return rows


def run(name, build, animate, arguments, glow, rows, releases, tips, alpha=255, see_through=False):
    """Builds a mob, prints its measures, compares it with its sprites, and writes it."""
    model, poser = build()
    anims = {f"animation.model.{key}": anim for key, anim in animate(poser).items()}
    if see_through:
        hide_buried(model)
    mask, shrunk = paint(model, glow)
    points, _ = corners(model, {})
    size = points.max(0) - points.min(0)
    print(f"{name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {model.texture_size}, {shrunk} faces "
          f"shrunk, {points.max(0)[1]:.1f} units high, {size[0]:.1f} wide, {size[2]:.1f} deep")
    measure(model, anims, name, releases, tips)
    if arguments.preview:
        compare(model, anims, name, rows(anims), arguments.preview, alpha)
    if arguments.no_export:
        return model
    if (Path(arguments.models) / f"{name}.bbmodel").exists() and not arguments.force:
        print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: not written (--force to overwrite)")
        return model
    height, width = points.max(0)[1] / 16 + 0.5, max(2.0, max(size[0], size[2]) / 16 + 1)
    fam.export(model, anims, name, arguments.models, (width, height, (0, height / 2, 0)), (width, height, height / 2))
    mask.save(fam.ASSETS / f"textures/entity/mob/{name}_glowmask.png")
    return model


# the frames compared for each spell
SHOTS = {
    "chafer_novice": {"attack": (2, 4, 6, 10, 15, 18), "cast": (2, 4, 6, 9, 14, 18)},
    "chafer_sneak": {"attack": (2, 4, 6, 10, 15, 18), "cast": (2, 4, 6, 9, 14, 18), "hide": (2, 6, 9, 14, 18, 21)},
    "chafer_scout": {"attack": (4, 8, 13, 22, 28, 40), "cast": (4, 8, 13, 22, 28, 40)},
    "chafer_pikeman": {"attack": (4, 6, 8, 15, 20, 34), "cast": (4, 8, 11, 20, 32, 37)},
    "chafer_sergeant": {"attack": (2, 4, 6, 10, 15, 18), "cast": (3, 6, 9, 13, 15, 17)},
}
SWORD_TIP = ("sword", (-SHOULDER[0], HAND + 3.5, -22))
MOUTH = ("head", (0, 17.5, -8.5))

# what each needs: how it is built, its animations, the colour of the lights of its eyes, what to measure
MOBS = {
    "chafer_novice": (build_novice, novice_animations, NOVICE["glint"], {"sword tip": SWORD_TIP, "mouth": MOUTH}),
    "chafer_sneak": (build_sneak, sneak_animations, SNEAK["glint"], {"sword tip": SWORD_TIP, "mouth": MOUTH}),
    "chafer_scout": (build_scout, scout_animations, SCOUT["glint"], {"arrow tip": ("arrow", (SHOULDER[0], HAND, -15))}),
    "chafer_pikeman": (build_pikeman, pikeman_animations, None, {"spear tip": ("spear", (-SHOULDER[0], HAND, -31)),
                                                                 "spear butt": ("spear", (-SHOULDER[0], HAND, 11))}),
    "chafer_sergeant": (build_sergeant, sergeant_animations, None, {"sword tip": SWORD_TIP}),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=list(MOBS))
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    arguments = parser.parse_args()
    for name, (build, animate, glow, tips) in MOBS.items():
        if arguments.only in (None, name):
            run(name, build, animate, arguments, glow, lambda anims, name=name: moments(name, anims), RELEASES[name],
                tips, alpha=150 if name == "chafer_sneak" else 255, see_through=name == "chafer_sneak")


if __name__ == "__main__":
    main()
