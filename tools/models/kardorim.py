"""
Kardorim (monster 4051, bone 3183), the lord of the crypt of Incarnam, and his head alone (kardorim_skull), which hops
away while his armour lies in a heap. Made after his Dofus 3 sprites (dofus-tools/monstres/incarnam/kardorim) in the
simple Minecraft style of the gobballs: few big boxes, two or three close tones per material, one texel per unit.

What makes him: a hulking suit of taupe armour, its back arched higher than his head, and its huge pauldrons with a
yellow spike each; a big head pushed forward between them, a helmet with two curved horns and a dark crest over a pale
skull with black sockets and gold teeth; a torn green belt, brown trousers with a red patch; a round shield with a brown
rim and two crossed weapons; an enormous broad sword, dark in its middle, edged with yellow light. As in the sprites,
the shield is on his right arm, the sword in his left hand.

The poses are made with a small rig, not by hand: the feet, the shield and the sword are given where they are; his arms
and his legs, of one box each, turn and stretch to them (Rig). Each animation is played at 40 images a second, then only
the keyframes it needs are kept (bake). In the heaps, every piece is placed on the ground on its own (HEAP) and flies
from there to its place, or falls from it.

Writes, for kardorim and kardorim_skull:
- src/client/resources/assets/dofuscraft/geckolib/models/<id>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<id>.png and <id>_glowmask.png (the eyes, the light on the
  edge of the sword)
- src/client/resources/assets/dofuscraft/geckolib/animations/<id>.animation.json
- <models folder>/<id>.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>/<id>, with comparaison.png, the model beside the sprites, and front.png

Run with: python tools/models/kardorim.py [--models E:/Desktop/dofuscraft_models] [--preview build/incarnam]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageOps

import gobball_family as fam
import model_kit as kit
from gobball_family import CLEAR, I, O, S, noise, rgb
from roarcher import euler_anim, rotation_frame

BODY, SKULL = "kardorim", "kardorim_skull"
SPRITES = Path("E:/Desktop/dofus-tools/monstres/incarnam/kardorim/sprites/poses")

# taken from the sprites
P = {
    # the armour: its light, its tone, its shades, its glints; the dark suit under it
    "light": rgb("#c2baaa"), "plate": rgb("#baae9a"), "mid": rgb("#9e9276"), "shade": rgb("#8e7e66"),
    "dark": rgb("#726246"), "glint": rgb("#f6f2ee"), "crack": rgb("#1b150f"), "suit": rgb("#1b1b22"),
    "suit_light": rgb("#2a2731"), "hole": rgb("#0b0b0e"),
    "bone": rgb("#f2faf2"), "bone_mid": rgb("#deeade"), "bone_dark": rgb("#b9ccbc"), "moss": rgb("#6a8a66"),
    "eye": rgb("#f9fff4"), "socket": rgb("#08080a"), "teal": rgb("#0c5a56"), "gold": rgb("#f9db69"),
    "mouth": rgb("#1b0f0f"), "horn_light": rgb("#fae69a"), "horn": rgb("#daca7a"), "horn_dark": rgb("#b69e3a"),
    "crest": rgb("#2d2109"), "crest_light": rgb("#45360f"),
    "belt": rgb("#526652"), "belt_light": rgb("#6a8a6a"), "belt_dark": rgb("#3f513f"),
    "cloth": rgb("#4b3d14"), "cloth_dark": rgb("#3f330f"), "cloth_shade": rgb("#2d2109"), "patch": rgb("#7a1414"),
    "boot": rgb("#1b150f"), "boot_light": rgb("#2a2118"),
    "wrap": rgb("#4e5e46"), "wrap_light": rgb("#727a66"), "strap": rgb("#3a322e"), "strap_light": rgb("#524a42"),
    "rim": rgb("#6e4a22"), "rim_light": rgb("#845c2e"), "rim_dark": rgb("#2e2212"), "emblem": rgb("#7a6e5a"),
    "steel": rgb("#f0f0f0"), "steel_mid": rgb("#c4c4c6"), "iron": rgb("#3a322e"), "guard": rgb("#82725e"),
    "guard_light": rgb("#a08e76"), "edge": rgb("#b6b834"), "edge_light": rgb("#e6e66a"),
}
GLOWING = ("eye", "edge", "edge_light")


# --- materials ----------------------------------------------------------------------------------------------------

def texel(ctx):
    """The texel in its cube, counted from its lowest corner."""
    return tuple(int(math.floor(a - b)) for a, b in zip(ctx.local, ctx.cube.frm))


def tones(light, base, under, seed=7, patch=3):
    """Two close tones in patches, another one below."""
    def paint(ctx):
        x, y, z = texel(ctx)
        return P[under] if ctx.face == "down" else \
            P[light] if noise(x // patch, y // patch, z // patch, seed) > 0.5 else P[base]

    return paint


def drawn(faces, colors, around):
    """Faces drawn row by row, as they are seen; the others, and the spaces, painted by `around`."""
    def paint(ctx):
        rows = faces.get(ctx.face)
        key = rows[ctx.j][ctx.i] if rows else " "
        return around(ctx) if key == " " else P[colors[key]]

    return paint


plate = tones("light", "plate", "dark")
suit = tones("suit_light", "suit", "suit", 3)
trousers = tones("cloth", "cloth_dark", "cloth_shade", 11)
bones = tones("bone", "bone_mid", "bone_dark", 5)
ARMOR = {"B": "plate", "m": "shade", "D": "dark", "H": "glint", "K": "crack", "X": "hole", "S": "suit", "G": "moss",
         "W": "bone"}

# his breast plates, then the ones of his belly on the dark suit
CHEST = {"north": ["       HH       ",
                   "       HH       ",
                   "       HH       ",
                   "       HH       ",
                   "       HH       ",
                   "       HH       ",
                   "m      HH      m",
                   "DmmmmmmmmmmmmmmD",
                   "SSDDDDDDDDDDDDSS",
                   "SSSBBBBmmBBBBSSS",
                   "SSSBBBBmmBBBBSSS",
                   "SSSmmmmmmmmmmSSS",
                   "SSSBBBBmmBBBBSSS",
                   "SSSBBBBmmBBBBSSS",
                   "SSSSSSSSSSSSSSSS"]}
# the arch of his back: in front, behind his head, the hole of his neck; a white ridge behind
HUMP = {"north": ["                  ",
                  "                  ",
                  "mmmmmmmmmmmmmmmmmm",
                  "  XXXXXXXXXXXXXX  ",
                  "  XXXXXXXXXXXXXX  ",
                  "  XXXXXXXXXXXXXX  ",
                  "  XXXXXXXXXXXXXX  ",
                  "  XXGGXXXXXXGGXX  ",
                  "  XXGGWWXXWWGGXX  ",
                  "  XXXXWWXXWWXXXX  ",
                  "  XXXXXXXXXXXXXX  ",
                  "  XXXXXXXXXXXXXX  "],
        "south": ["        HH        ",
                  "        HH        ",
                  "        HH        ",
                  "        HH        ",
                  "mmmmmmmmHHmmmmmmmm",
                  "        HH        ",
                  "        HH  KK    ",
                  "        HH   KK   ",
                  "        HH   KK   ",
                  "        HH        ",
                  "        HH        ",
                  "mmmmmmmmmmmmmmmmmm"]}


def chest_side(ctx):
    """The suit under the armour, on the sides and behind."""
    return suit(ctx) if texel(ctx)[1] < 7 else plate(ctx)


def ridged(ctx):
    """The armour of his back, a white ridge along the middle of its top."""
    return P["glint"] if ctx.face == "up" and abs(ctx.local[0]) < 1 else P["shade"] if ctx.face != "up" \
        and texel(ctx)[1] < 1 else plate(ctx)


def shoulder(ctx):
    """A pauldron: light above a white glint, dark brown under it."""
    x, y, z = texel(ctx)
    if ctx.face in ("up", "down"):
        return plate(ctx)
    return P["dark"] if y < 4 else P["glint"] if y == 4 else plate(ctx)


def horn(ctx):
    """A yellow horn or spike, light on one side, dark under it."""
    return P["horn_dark"] if ctx.face == "down" else P["horn"] if ctx.face in ("south", "east") else P["horn_light"]


def arm(base, light):
    """A pale arm, a rag or a strap round it over its fist."""
    def paint(ctx):
        x, y, z = texel(ctx)
        if 5 <= y < 10:
            return P[light] if y % 3 == 0 else P[base]
        return bones(ctx)

    return paint


def leg(patched):
    """A leg of his trousers, over a greave and a dark boot; on one of them a red patch, sewn with yellow."""
    def paint(ctx):
        x, y, z = texel(ctx)
        if y < 3 or ctx.face == "down":
            return P["boot_light"] if y == 2 else P["boot"]
        if y < 5:
            return P["shade"] if y == 3 else P["plate"]
        if patched and ctx.face == "north" and 6 <= y < 10 and 2 <= x < 6:
            return P["horn_light"] if (x, y) in ((2, 9), (5, 6)) else P["patch"]
        return P["cloth_shade"] if y == 5 else trousers(ctx)

    return paint


def belt(ctx):
    """A torn green cloth, its lower edge ragged."""
    x, y, z = texel(ctx)
    k = (x + z + (7 if ctx.face in ("east", "south") else 0)) // 2
    if ctx.face != "up" and y < 2 and k % 4 == 1 or ctx.face == "down":
        return CLEAR
    return P["belt_light"] if y == 4 else P["belt_dark"] if y < 2 and k % 4 == 3 else P["belt"]


def shield(ctx):
    """His round shield, read from its middle whatever the box: a brown rim, light at the top, two crossed weapons; a
    dark hollow behind."""
    x, y = ctx.local[0] - SHIELD_AT[0], ctx.local[1] - SHIELD_AT[1]
    far = math.hypot(x, y)
    if ctx.face not in ("north", "south"):
        return P["rim_light"] if ctx.face == "up" else P["rim_dark"] if ctx.face == "down" else P["rim"]
    if far > 7.2:
        return P["rim"]
    if ctx.face == "south":
        return P["rim_dark"] if far > 5.2 else P["hole"]
    if abs(abs(x) - abs(y)) < 1.2 and far < 6.6:
        return P["emblem"]
    return P["plate"] if y > 1 else P["mid"]


def blade(ctx):
    """The blade: steel, whiter toward its point, its middle dark, its edges of yellow light."""
    x, y, z = texel(ctx)
    if ctx.face not in ("north", "south"):
        return P["edge"]
    if x in (0, 7):
        return P["edge_light"] if y % 5 == 2 else P["edge"]
    return P["iron"] if 2 < x < 5 and y < 15 else P["steel"] if y > 10 else P["steel_mid"]


def point(ctx):
    """The tip, a square on its corner: its two upper sides lit."""
    x, y, z = texel(ctx)
    return P["edge"] if ctx.face not in ("north", "south") or x > 4 or y > 4 else P["steel"]


def guard(ctx):
    return P["guard_light"] if ctx.face == "up" or texel(ctx)[1] == 2 else P["guard"]


# --- his head -----------------------------------------------------------------------------------------------------

HEAD_COLORS = {"P": "bone_mid", "W": "bone", "E": "eye", "K": "socket", "T": "teal", "G": "moss", "Y": "gold",
               "M": "mouth", "d": "bone_dark"}
FACE = {"north": ["KKKKKKKKKKKK",
                  "KKKKKKKKKKKK",
                  "KEEEKKKKEEEK",
                  "KKEEKPPKEEKK",
                  "KKKKPTTPKKKK",
                  "GPPPPTTPPPPG",
                  "GYYMYYYYMYYG"]}
JAW = {"north": ["YYMYYYYMYY", "GGGGGGGGGG", "dPPWWWWPPd"]}


def skirt(ctx):
    """The sides of the helmet over his cheeks, hemmed with dark brown."""
    x, y, z = texel(ctx)
    if ctx.face == "down":
        return P["mouth"]
    if ctx.face != "south" and z < 3:
        return P["socket"] if y > 2 else P["bone_mid"]
    return P["crest"] if y == 0 or ctx.face != "south" and z == 3 else P["mid"]


def jaw(ctx):
    return P["mouth"] if ctx.face == "up" else P["bone_dark"] if ctx.face == "down" else P["bone_mid"]


def helmet(ctx):
    """The helmet: a dark brim, a dark crest over it from front to back; a dark patch round the foot of its horns."""
    x, y, z = texel(ctx)
    middle = ctx.cube.to[0] - ctx.cube.frm[0] > 12 and abs(x - 6.5) < 1
    if ctx.face in ("east", "west"):
        return P["crest"] if y == 0 or 3 <= z < 8 and 1 <= y < 6 else plate(ctx)
    if middle and ctx.face != "down":
        return P["crest_light"] if x == 6 else P["crest"]
    return P["crest"] if y == 0 and ctx.face != "up" else plate(ctx)


HINGE = (0, 3, 4)  # where the jaw turns, from the middle of his chin


def head(model, parent, at, pivot):
    """His head, the middle of his chin at `at`: the same on his shoulders and alone."""
    at = np.array(at, dtype=float)
    top = model.bone("head", pivot, parent)

    def box(b, frm, to, material, name, **options):
        model.cube(b, tuple(at + frm), tuple(at + to), material, name=name, skin=name, **options)

    box(top, (-6, 3, -6), (6, 10, 5), drawn(FACE, HEAD_COLORS, skirt), "face")
    box(top, (-7, 9, -7), (7, 16, 6), helmet, "helmet")
    for s in (1, -1):  # out, then up
        box(top, (6 * s, 10, -4), (12 * s, 14, 0), horn, "horn", rotation=(0, 12 * s, 16 * s),
            origin=tuple(at + (6 * s, 12, -2)))
        box(top, (10 * s, 12, -4.5), (13 * s, 19, -1.5), horn, "horn_tip", rotation=(0, 0, 8 * s))
    chin = model.bone("jaw", tuple(at + HINGE), top)
    box(chin, (-5, 0, -6), (5, 3, 3), drawn(JAW, HEAD_COLORS, jaw), "jaw")


# --- the model ----------------------------------------------------------------------------------------------------

SIDES = (("right", 1), ("left", -1))  # s = 1 on his right, -1 on his left


def side(point, s):
    return s * point[0], point[1], point[2]


def unit(v):
    v = np.array(v, dtype=float)
    return v / np.linalg.norm(v)


HIP, LEG = (5, 12, 0), 12  # and how long his legs are
SHOULDER, ARM = (12, 28, 0), 14  # and how far his palm is from there
CHIN = (0, 21, -10)
SKULL_MIDDLE = (0, 29, -10)
NECK = (0, 28, -5)
TIP = 29.7  # from his palm to the tip of the sword
# where he holds his shield and his sword at rest
SHIELD_AT = tuple(np.round(np.array(SHOULDER) + ARM * unit((0.2, -1, 0)), 2))
GRIP = tuple(np.round(np.array(side(SHOULDER, -1)) + ARM * unit((-0.22, -0.9, -0.5)), 2))


def straight():
    """The body with its arms and legs straight, its shield and its sword upright: the rig turns them (see build)."""
    model = kit.Model(BODY)
    root = model.bone(BODY, (0, 0, 0))
    whole = model.bone("whole", (0, 0, 0), root)  # only to shrink him as he dies
    body = model.bone("body", (0, 12, 0), whole)
    model.cube(body, (-10, 9, -6), (10, 14, 7), belt, name="belt")
    for name, s in SIDES:
        bone = model.bone(f"leg_{name}", side(HIP, s), body)
        model.cube(bone, (1 * s, 0, -4), (9 * s, 12, 4), leg(s > 0), name="leg")

    chest = model.bone("chest", (0, 14, 0), body)
    model.cube(chest, (-8, 13, -5), (8, 28, 6), drawn(CHEST, ARMOR, chest_side), name="chest")
    model.cube(chest, (-9, 27, -5), (9, 39, 9), drawn(HUMP, ARMOR, ridged), name="hump")
    model.cube(chest, (-6, 39, -2), (6, 42, 7), ridged, name="hump_top")
    for name, s in SIDES:
        cover = model.bone(f"pauldron_{name}", side(SHOULDER, s), chest)
        tilt, top = (0, 0, -14 * s), (8 * s, 36, 0)
        model.cube(cover, (8 * s, 23, -6), (17 * s, 36, 6), shoulder, rotation=tilt, origin=top, name="pauldron",
                   skin="pauldron")
        model.cube(cover, (13 * s, 30.5, -2), (17 * s, 37.5, 2), horn, rotation=(0, 0, -48 * s), name="spike",
                   skin="spike")
    for name, s in SIDES:
        x, y, z = side(SHOULDER, s)
        bone = model.bone(f"arm_{name}", (x, y, z), chest)
        model.cube(bone, (x - 2.5, y - ARM - 3, -2.5), (x + 2.5, y + 1, 2.5),
                   arm(*(("strap", "strap_light") if s > 0 else ("wrap", "wrap_light"))), name="arm")

    x, y, z = SHIELD_AT
    bone = model.bone("shield", SHIELD_AT, chest)
    for w, h in ((17, 11), (11, 17)):
        model.cube(bone, (x - w / 2, y - h / 2, z - 5), (x + w / 2, y + h / 2, z - 3), shield, name="shield")

    x, y, z = GRIP
    bone = model.bone("sword", GRIP, chest)
    model.cube(bone, (x - 1, y - 6, z - 1), (x + 1, y + 3, z + 1), tones("belt_light", "belt", "belt_dark", 5),
               name="grip")
    model.cube(bone, (x - 5.5, y + 2, z - 1.5), (x + 5.5, y + 5, z + 1.5), guard, name="guard")
    model.cube(bone, (x - 4, y + 5, z - 0.5), (x + 4, y + 25, z + 0.5), blade, name="blade")
    model.cube(bone, (x - 3, y + 22.5, z - 0.5), (x + 3, y + 28.5, z + 0.5), point, rotation=(0, 0, 45),
               inflate=-0.01, name="point")

    head(model, chest, CHIN, NECK)
    return model


# --- the rig ------------------------------------------------------------------------------------------------------
# Angles are the ones of the animations of Blockbench: +x lowers the front of a bone, +y turns it to its right, +z
# raises its right side. Points are in units from the feet: x to its right, y up, z backward.

STANCE = {
    "whole_size": (1, 1, 1), "body": (0, 0, 0), "body_turn": (0, 0, 0), "chest": (0, 0, 0), "chest_size": (1, 1, 1),
    "head": (0, 0, 0), "head_at": (0, 0, 0), "head_size": (1, 1, 1), "jaw": (0,), "shrug": (0,),
    # the middle of its soles; their height is the one of their lowest corner
    "foot_right": (5, 0, 0), "foot_left": (-5, 0, 0),
    # its right palm behind the shield, where the shield looks; its left palm on the sword, where the sword goes from
    # there and how its blade is turned. They follow the chest, or stay where they are given (fixed = 1)
    "shield_at": SHIELD_AT, "shield_face": (0.7, 0.05, -0.7), "grip": GRIP, "sword": (-0.38, 0.88, -0.28),
    "sword_side": (1, 0, 0.35), "fixed_right": (0,), "fixed_left": (0,),
    "holds": (1,),  # whether its left hand holds the sword, or is free (0)
}
STRETCH = (0.6, 1.35)  # how short and how long its limbs may be; beyond that, they come out of its body


def turn(angles):
    """The matrix of an animation rotation."""
    return kit.euler_matrix(-angles[0], -angles[1], angles[2])


def kit_euler(matrix):
    """The rotation to give to a cube for this matrix."""
    return tuple(np.round(np.array(euler_anim(matrix)) * (-1, -1, 1), 2))


def slerp(a, b, t):
    """From the rotation matrix a to b."""
    r = a.T @ b
    angle = math.acos(max(-1.0, min(1.0, (np.trace(r) - 1) / 2)))
    if angle < 1e-6:
        return a
    if angle > math.pi - 1e-4:  # half a turn: its axis is the largest column of r + 1
        m = r + np.eye(3)
        axis = unit(m[:, int(np.argmax(np.linalg.norm(m, axis=0)))])
    else:
        axis = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]) / (2 * math.sin(angle))
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return a @ (np.eye(3) + math.sin(angle * t) * k + (1 - math.cos(angle * t)) * k @ k)


def swung(a, b):
    """The shortest rotation from the direction a to b."""
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), float(a @ b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + max(c, -0.999))


def corners(cubes):
    """The corners of cubes, where they are at rest in their bone."""
    points = []
    for cube in cubes:
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            points.append(rot @ (corner - origin) + origin)
    return np.array(points).reshape(-1, 3)


class Rig:
    """Turns the parameters of a pose (see STANCE) into the place of each bone."""

    stance = STANCE

    def __init__(self, model):
        self.model = model
        self.bones = {b.name: b for b in model.bones}
        self.pivot = {b.name: np.array(b.pivot, dtype=float) for b in model.bones}
        self.slid = 0.0  # how far a limb had to come out of its body
        self.still = None
        self.still = self.ideal(self.stance)

    def parent(self, name):
        parent = self.bones[name].parent
        return parent.name if parent else None

    def attach(self, world, name, local=None, at=(0, 0, 0), size=(1, 1, 1)):
        """Puts a bone in its place on its parent: its whole rotation there (the one at rest if None), moved by `at`."""
        local = kit.euler_matrix(*self.bones[name].rotation) if local is None else local
        m = local @ np.diag(size)
        offset = self.pivot[name] - m @ self.pivot[name] + np.array(at, dtype=float)
        if self.parent(name):
            r, pm, po = world[self.parent(name)][:3]
            world[name] = (r @ local, pm @ m, pm @ offset + po, local, at, size)
        else:
            world[name] = (local, m, offset, local, at, size)

    def place(self, world, name, rotation, at, size=(1, 1, 1)):
        """Puts a bone anywhere: turned by `rotation`, its pivot at `at`."""
        r, pm, po = world[self.parent(name)][:3]
        self.attach(world, name, r.T @ rotation, np.linalg.inv(pm) @ (at - po) - self.pivot[name], size)

    def reach(self, world, name, palm):
        """Turns and stretches an arm until its palm."""
        _, pm, po = world["chest"][:3]
        way = np.linalg.inv(pm) @ (palm - po) - self.pivot[name]
        far = float(np.linalg.norm(way))
        stretch = min(max(far / ARM, STRETCH[0]), STRETCH[1])
        self.slid = max(self.slid, abs(far - stretch * ARM))
        self.attach(world, name, rotation_frame((0, -1, 0), (1, 0, 0), way, (1, 0, 0)),
                    way * (1 - stretch * ARM / far), (1, stretch, 1))

    def stand(self, world, name, sole):
        """Turns and stretches a leg until the ground, the lowest corner of its sole at the height given."""
        r, pm, po = world["body"][:3]
        hip = pm @ self.pivot[name] + po
        way = unit(np.minimum(sole - hip, (99, -1, 99)))
        leg_turn = rotation_frame((0, -1, 0), (0, 0, -1), way, r @ (0, 0, -1))
        flat = corners(self.bones[name].cubes) * (1, 0, 1) - self.pivot[name] * (1, 0, 1)
        height = sole[1] - (leg_turn @ flat.T)[1].min()
        stretch = min(max((height - hip[1]) / (way[1] * LEG), STRETCH[0]), STRETCH[1])
        slide = np.array([0, height - hip[1] - way[1] * LEG * stretch, 0])
        self.slid = max(self.slid, abs(slide[1]))
        self.attach(world, name, r.T @ leg_turn, np.linalg.inv(pm) @ slide, (1, stretch, 1))

    def ideal(self, p):
        """Where the bones are when they hold together: {bone: (rotation, matrix, offset, ...)}."""
        world = {}
        self.attach(world, BODY)
        self.attach(world, "whole")
        self.attach(world, "body", turn(p["body_turn"]), p["body"])
        for name, _ in SIDES:
            self.stand(world, f"leg_{name}", np.array(p[f"foot_{name}"], dtype=float))
        self.attach(world, "chest", turn(p["chest"]), size=p["chest_size"])
        self.attach(world, "head", turn(p["head"]), p["head_at"], p["head_size"])
        self.attach(world, "jaw", turn((p["jaw"][0], 0, 0)))

        def carried(point, fixed):
            """A point given in the stance, which follows the chest as far as it isn't fixed."""
            point = np.array(point, dtype=float)
            if self.still is None:
                return point
            _, m, o = self.still["chest"][:3]
            _, pm, po = world["chest"][:3]
            return point * fixed + (pm @ np.linalg.inv(m) @ (point - o) + po) * (1 - fixed)

        palm = carried(p["shield_at"], p["fixed_right"][0])
        self.reach(world, "arm_right", palm)
        self.place(world, "shield", rotation_frame((0, 0, -1), (0, 1, 0), p["shield_face"], (0, 1, 0)), palm)

        palm = carried(p["grip"], p["fixed_left"][0])
        held = rotation_frame((0, 1, 0), (1, 0, 0), p["sword"], p["sword_side"])
        # the sword rests on the ground rather than going under it
        low = palm[1] + (held @ (corners(self.bones["sword"].cubes) - GRIP).T)[1].min()
        palm = palm + (0, max(0.0, -low) * p["holds"][0], 0)
        self.reach(world, "arm_left", palm)
        self.place(world, "sword", held, palm)

        for name, s in SIDES:  # its pauldrons follow its arms, less than them
            follow = np.eye(3)
            if self.still is not None:
                follow = slerp(follow, swung(*(w["chest"][0].T @ w[f"arm_{name}"][0] @ (0, -1, 0)
                                               for w in (self.still, world))), 0.3)
            self.attach(world, f"pauldron_{name}", follow, (0, p["shrug"][0], 0))
        return world


def build():
    """The body in its stance, which is its rest pose: the rotations of its bones hold its arms, shield and sword."""
    model = straight()
    rig = Rig(model)
    for b in model.bones:
        if b.name.startswith("arm_") or b.name in ("shield", "sword"):
            b.rotation = kit_euler(rig.still[b.name][3])
    return model


def build_skull():
    """The head alone, standing on its jaw."""
    model = kit.Model(SKULL)
    root = model.bone(SKULL, (0, 0, 0))
    whole = model.bone("skull", (0, 0, 0), root)
    head(model, whole, (0, 0, 0), HINGE)
    return model


# --- the texture --------------------------------------------------------------------------------------------------

def paint_texture(model, width):
    """Box UV, one texel per unit, like model_kit.pack_box_uv_and_paint, but the cubes of the same `skin` share their
    texels. Returns the mask of what glows."""
    areas, skins = [], {}
    for cube in model.cubes():
        w, h, d = size = tuple(int(round(t - f)) for f, t in zip(cube.frm, cube.to))
        skin = cube.params.get("skin")
        if skin in skins:
            assert skins[skin][0][1] == size, f"{cube.name}: another size of {skin}"
            skins[skin].append((cube, size))
            continue
        group = [(cube, size)]
        if skin:
            skins[skin] = group
        areas.append((2 * d + 2 * w, d + h, group))
    height, taken = 16, np.zeros((1024, width), dtype=bool)
    for aw, ah, group in sorted(areas, key=lambda a: (-a[1], -a[0])):  # each at the first place where it fits
        x, y = next((x, y) for y in range(1024) for x in range(width - aw + 1) if not taken[y:y + ah, x:x + aw].any())
        taken[y:y + ah, x:x + aw] = True
        for cube, size in group:
            cube.box_uv, cube.uvs = (x, y), kit.box_uv_layout(x, y, size)
        while height < y + ah:
            height *= 2
    image = np.zeros((height, width, 4), dtype=np.uint8)
    for _, _, group in areas:
        for face in kit.FACES:
            kit._paint_face(image, group[0][0], face)
    model.texture, model.texture_size = Image.fromarray(image, "RGBA"), (width, height)
    glow = np.any([(image == np.array(P[name])).all(-1) for name in GLOWING], axis=0)
    print(f"{model.name}: {len(model.cubes())} cubes, {len(model.bones)} bones, texture {width}x{height}, "
          f"{int(taken.any(1).sum())} rows used")
    return Image.fromarray(np.where(glow[..., None], image, 0).astype(np.uint8))


# --- playing a scene, and keeping its keyframes ---------------------------------------------------------------------

OVER = "over"  # goes a little too far, then settles
EASES = {None: lambda u: u, S: lambda u: (1 - math.cos(math.pi * u)) / 2, O: lambda u: math.sin(math.pi * u / 2),
         I: lambda u: 1 - math.cos(math.pi * u / 2), OVER: lambda u: 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2}
STEP = 1 / 40
LIMBS = ("arm_", "leg_")
# how close the keyframes stay to the motion, twice closer for the scenes with a heap, whose pieces lie on the ground
CLOSE = {"rotation": 1.2, "position": 0.12, "scale": 0.01}


def between(keys, t):
    """The value at t of keyframes (time, value, easing from the one before)."""
    if t <= keys[0][0]:
        return np.array(keys[0][1], dtype=float)
    for (t0, a, _), (t1, b, easing) in zip(keys, keys[1:]):
        if t <= t1:
            u = EASES[easing]((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return np.array(a, dtype=float) * (1 - u) + np.array(b, dtype=float) * u
    return np.array(keys[-1][1], dtype=float)


class Scene:
    """An animation, before its keyframes.

    frames: (time, what differs from the stance, easing). layers: {parameter: its own keyframes (time, value, easing)},
    in place of the ones of the frames. motion: a function of the time giving what to add to some parameters. loose: the
    bones which don't hold to their parent, {bone: [(time, place, easing, height of the hop on the way)]}, a place
    being one of home, near(...), resting(...)."""

    def __init__(self, length, frames=((0, {}, None),), loop="once", layers=None, sounds=(), motion=None, loose=None):
        self.length, self.frames, self.loop, self.sounds = length, frames, loop, list(sounds)
        self.layers, self.motion, self.loose = layers or {}, motion, loose or {}

    def params(self, stance, t):
        p = dict(stance)
        for name in {n for _, pose, _ in self.frames for n in pose}:
            p[name] = between([(at, pose.get(name, stance[name]), easing) for at, pose, easing in self.frames], t)
        for name, keys in self.layers.items():
            p[name] = between(keys, t)
        for name, more in (self.motion(t) if self.motion else {}).items():
            p[name] = np.array(p[name], dtype=float) + more
        return p

    def world(self, rig, t):
        """Where every bone is at t."""
        p = self.params(rig.stance, t)
        world = rig.ideal(p)
        if self.loose:
            world = self.scatter(rig, t, world)
        if "whole" in world:  # he shrinks toward his feet
            world["whole"] = (*world["whole"][:5], tuple(p["whole_size"]))
        return world

    def scatter(self, rig, t, ideal):
        """The bones which are loose where they are, the others on them."""
        world = {}
        for b in rig.model.bones:
            name = b.name
            if name not in self.loose:
                rig.attach(world, name, *ideal[name][3:])
                continue
            path = self.loose[name]
            k = max([i for i, step in enumerate(path) if step[0] <= t + 1e-9] or [0])
            here = path[k][1](self, rig, name, t, ideal)
            if k + 1 < len(path) and t > path[k][0]:
                t1, place, easing, hop = path[k + 1]
                u = (t - path[k][0]) / (t1 - path[k][0])
                there = place(self, rig, name, t, ideal)
                across = u if easing == "fall" else EASES[easing](u)
                at = here[1] * (1 - across) + there[1] * across
                if easing == "fall":
                    at[1] = here[1][1] + (there[1][1] - here[1][1]) * u * u
                at[1] += hop * 4 * u * (1 - u)
                across = min(1.0, max(0.0, across))
                here = slerp(here[0], there[0], across), at, here[2] * (1 - across) + there[2] * across
            rotation, at, held = here
            size = ideal[name][5]
            if name.startswith(LIMBS):  # stretched only as far as it is in its place
                size = tuple(1 + held * (np.array(size) - 1))
            if held < 1 and max(size) > 0:  # never under the ground
                low = (rotation @ self.shape(rig, ideal, name, size).T)[1].min() + at[1]
                at = at + (0, max(0.0, 0.1 - low), 0)
            rig.place(world, name, rotation, at, size)
        return world

    def shape(self, rig, ideal, name, size=(1, 1, 1)):
        """The corners of a loose bone and of what holds to it, from its pivot, before its rotation."""
        points, names = [(corners(rig.bones[name].cubes) - rig.pivot[name]) * size], [name]
        r, m, o = ideal[name][:3]
        for b in rig.model.bones:
            if b.parent and b.parent.name in names and b.name not in self.loose:
                names.append(b.name)
                _, pm, po = ideal[b.name][:3]
                points.append((corners(b.cubes) @ pm.T + po - (m @ rig.pivot[name] + o)) @ r)
        return np.vstack(points)


# --- where the loose bones are: functions giving (rotation, where its pivot is, 1 if it is in its place, else 0)

def home(scene, rig, name, t, ideal):
    """In its place on the body."""
    r, m, o = ideal[name][:3]
    return r, m @ rig.pivot[name] + o, 1


def near(move=(0, 0, 0), angles=(0, 0, 0), around=None):
    """In its place, but moved, and turned around a point of it given at rest (its pivot by default)."""

    def place(scene, rig, name, t, ideal):
        r, m, o = ideal[name][:3]
        tilt = turn(angles(t) if callable(angles) else angles)
        center = m @ (rig.pivot[name] if around is None else np.array(around, dtype=float)) + o
        return tilt @ r, tilt @ (m @ rig.pivot[name] + o - center) + center + np.array(move, dtype=float), 0

    return place


def resting(*where, shake=None):
    """On the ground: (x, z, lift, rotation), or a function of the time giving them. The middle of its own cubes is over
    (x, z), its lowest corner at `lift`, turned by `rotation` (from the model upright). shake: how much it shivers with
    time."""

    def place(scene, rig, name, t, ideal):
        x, z, lift, rotation = where[0](t) if callable(where[0]) else where
        r = kit.euler_matrix(*rotation)
        own = (corners(rig.bones[name].cubes) - rig.pivot[name]) @ r.T
        middle = (own.min(0) + own.max(0)) / 2
        low = (r @ scene.shape(rig, ideal, name).T)[1].min()
        at = np.array([x - middle[0], lift + 0.1 - low, z - middle[2]])
        amount = shake(name, t) if shake else 0
        if amount:
            k = sum(map(ord, name)) % 7
            wave = math.sin(2 * math.pi * 7 * t + k)
            r = turn((3 * amount * wave, 2 * amount * math.sin(2 * math.pi * 6 * t + 2 * k), -3 * amount * wave)) @ r
            at = at + (0, 0.8 * amount * abs(wave), 0)
        return r, at, 0

    return place


# the heap: where the middle of each piece is on the ground (x, z), how high its lowest corner is, and its rotation. His
# armour lies on its back, the black hole of its neck up; his head beside it
HEAP = {
    "chest": (3, 13, 0, (84, 118, 0)), "body": (2, -6, 0, (4, 24, 0)),
    "pauldron_right": (20, 4, 0, (0, 30, -76)), "pauldron_left": (-18, 12, 0, (0, -30, 76)),
    "leg_right": (13, -17, 0, (90, 64, 0)), "leg_left": (-6, -16, 0, (90, -28, 0)),
    "arm_right": (24, -9, 0, (90, 20, 0)), "arm_left": (2, -24, 0, (90, 78, 0)),
    "shield": (12, -8, 6, (70, 16, -4)), "sword": (-25, -4, 0, (-90, 12, 0)), "head": (-15, -14, 0, (-6, 24, 24)),
}
FREE = {"holds": (0,)}


def bake(rig, scene):
    """The animation of a scene: its motion at each step, then only the keyframes it needs. Every channel of every bone
    is keyed, so that it holds the whole body."""
    names = [b.name for b in rig.model.bones if b.parent]
    moments = {round(k * STEP, 4) for k in range(int(round(scene.length / STEP)))} | {0.0, scene.length}
    for keys in [scene.frames, *scene.layers.values(), *scene.loose.values()]:
        moments |= {round(key[0], 4) for key in keys if 0 <= key[0] <= scene.length}
    worlds = {t: scene.world(rig, t) for t in moments}
    todo = list(zip(sorted(moments), sorted(moments)[1:]))
    while todo:  # halved where the angles of a bone, followed in a straight line, would leave its motion
        t0, t1 = todo.pop()
        if t1 - t0 < 1 / 160:
            continue
        fast = []
        for n in names:
            start = np.array(euler_anim(worlds[t0][n][3]))
            end = np.array(euler_anim(worlds[t1][n][3], start))
            if np.abs(end - start).max() > 12:
                fast.append((n, turn((start + end) / 2)))
        if fast:
            middle = (t0 + t1) / 2
            world = scene.world(rig, middle)
            if any((np.trace(r.T @ world[n][3]) - 1) / 2 < math.cos(math.radians(4)) for n, r in fast):
                worlds[middle] = world
                todo += [(t0, middle), (middle, t1)]
    times = sorted(worlds)
    rest = {n: np.array(rig.bones[n].rotation, dtype=float) * (-1, -1, 1) for n in names}
    moves = {n: {"rotation": [], "position": [], "scale": []} for n in names}
    for t in times:
        for n in names:
            _, _, _, local, at, size = worlds[t][n]
            before = moves[n]["rotation"][-1] if moves[n]["rotation"] else np.zeros(3)
            moves[n]["rotation"].append(np.array(euler_anim(local, before + rest[n])) - rest[n])
            moves[n]["position"].append(np.array(at, dtype=float) * (-1, 1, 1))
            moves[n]["scale"].append(np.array(size, dtype=float))
    bones = {}
    for n in names:
        bones[n] = {}
        for channel, values in moves[n].items():
            close = CLOSE[channel] * (0.5 if scene.loose else 1)
            keys = [(t, [round(float(c), 2) + 0.0 for c in values[k]], None) for k, t in kept(times, values, close)]
            if channel == "rotation":  # the same place without the turns it made, which the next animation would undo
                last = np.round(np.array(euler_anim(worlds[scene.length][n][3], rest[n])) - rest[n], 2)
                if np.abs(last - keys[-1][1]).max() > 1:
                    keys[-1] = (round(scene.length - 0.001, 4), keys[-1][1], None)
                    keys.append((scene.length, [float(c) for c in last], None))
            bones[n][channel] = keys
    return {"length": scene.length, "loop": scene.loop, "sounds": scene.sounds, "bones": bones}


def kept(times, values, close):
    """The fewest (index, time) between which a straight line stays `close` to the values."""
    values = np.array(values)
    if np.abs(values - values[0]).max() <= close * 0.5:
        return [(0, 0)]
    keep, todo = {0, len(times) - 1}, [(0, len(times) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        u = np.array([(times[k] - times[a]) / (times[b] - times[a]) for k in range(a + 1, b)])[:, None]
        off = np.abs(values[a + 1:b] - (values[a] * (1 - u) + values[b] * u)).max(1)
        if off.max() > close:
            k = a + 1 + int(off.argmax())
            keep.add(k)
            todo += [(a, k), (k, b)]
    return [(k, times[k]) for k in sorted(keep)]


# --- his animations -----------------------------------------------------------------------------------------------

# when the spells leave in their animations, and their lengths
RELEASES = {"attack": (0.8, 1.3), "cast": (1.15, 1.75), "summon": (0.5, 1.1)}


def cycle(t, length, start, stance, front, back, lift):
    """A foot of a gait: on the ground from `start` for `stance` (parts of the length), going from `front` to `back`,
    then brought forward, lifted by `lift`. Returns (z, height)."""
    u = (t / length - start) % 1.0
    if u <= stance:
        return front + (back - front) * u / stance, 0.0
    v = (u - stance) / (1 - stance)
    return back + (front - back) * EASES[S](v), lift * math.sin(math.pi * v)


def gait(length, stride, lift, bounce, lean, sound):
    """His heavy march, his shield and his sword held still before him: he sways over the foot which carries him."""
    def steps(t):
        more = {}
        for name, s in SIDES:
            z, y = cycle(t, length, 0.0 if s > 0 else 0.5, 0.56, -stride, stride, lift)
            more[f"foot_{name}"] = np.array([0, y, z])
        a = 2 * math.pi * t / length
        more["body"] = np.array([0.9 * math.sin(a + 0.6), -0.9 + bounce * math.cos(2 * (a - 0.9)), 0])
        more["body_turn"] = np.array([0, -4 * math.cos(a), 0])
        more["chest"] = np.array([lean + 1.5 * math.cos(2 * a), 5 * math.cos(a), 2.5 * math.sin(a + 0.6)])
        more["head"] = np.array([-lean * 0.7 - 2 * math.cos(2 * a), -2 * math.cos(a), -2 * math.sin(a + 0.6)])
        more["grip"] = np.array([0, 0.8 * math.cos(2 * a - 1.2), 0.8 * math.sin(a)])
        more["shield_at"] = np.array([0, 0.8 * math.cos(2 * a - 1.2), -1.2 * math.sin(a)])
        more["sword"] = np.array([0, 0, 0.06 * math.cos(2 * a - 0.8)])
        return more

    return Scene(length, loop="loop", sounds=[(0.0, sound), (length / 2, sound)], motion=steps)


def idle():
    """He breathes, heavily (AnimAttaque3), then strikes his shield twice with his sword (AnimAttaque4)."""
    length, start = 6.4, 3.4

    def at(frame):
        return round(start + frame / 25, 3)

    out = {"body": (0, -0.5, 0), "chest": (2.5, 0, 0), "head": (1, 0, 0), "shrug": (0.4,), "grip": (-15.8, 15, -6)}
    look = {"head": (0, 16, 0), "chest": (0, 3, 0)}
    low = {"grip": (-17, 17, -8), "sword": (-0.75, 0.6, -0.4), "shield_at": (17, 14, 2), "body": (0, -0.5, 0),
           "chest": (2, 4, 0)}
    up = {"grip": (-18, 27, -4), "sword": (-0.1, 1, -0.05), "shield_at": (16, 13, 1), "chest": (-2, -4, 0)}
    back = {"grip": (-15, 38, -1), "sword": (0.4, 0.85, 0.3), "shield_at": (10, 14, -7), "shield_face": (0.5, 0, -0.85),
            "chest": (-5, -10, -4), "head": (0, 8, 2), "body": (0, 0.4, 0)}
    bang = {"grip": (-15, 23, -14), "sword": (0.9, -0.36, -0.12), "sword_side": (0.3, 1, 0), "shield_at": (4, 17, -12),
            "shield_face": (-0.1, 0, -1), "chest": (3, 8, 0), "head": (3, -4, 0), "body": (0, -0.9, 0), "jaw": (8,)}
    held = {**bang, "chest": (2, 7, 0), "body": (0, -0.6, 0), "jaw": (0,), "shield_at": (4, 16.5, -11.5),
            "grip": (-15, 22.5, -13.5)}
    away = {"grip": (-18, 25, -10), "sword": (-0.85, 0.35, -0.45), "shield_at": (7, 15, -10), "chest": (0, 0, 0),
            "shield_face": (0.2, 0, -1)}
    raised = {**up, "shield_at": (8, 15, -9), "shield_face": (0.3, 0, -1)}
    swing = {**away, "sword": (-0.8, -0.15, -0.6), "sword_side": (0.7, 0.4, -0.6)}
    through = {"grip": (-16, 24, -13), "sword": (0.1, -0.5, -0.85), "sword_side": (0.9, 0.4, 0)}
    return Scene(length, [
        (0, {}, None), (0.8, out, S), (1.6, {}, S), (2.0, {**look, "body": (0, -0.3, 0)}, S), (2.5, {**out, **look}, S),
        (3.1, {}, S), (start, {}, None),
        (at(8), low, S), (at(11), up, S), (at(14), back, S), (at(15.5), {**back, "sword": (0.2, 0.9, -0.4)}, S),
        (at(17), bang, I), (at(19), held, S), (at(22), held, None), (at(23), {**held, **through}, S),
        (at(24), away, S), (at(26), raised, S), (at(28), back, S), (at(30), back, None),
        (at(31.2), {**back, "grip": (-17, 32, -9), "sword": (0.1, 0.8, -0.7)}, I), (at(32.4), bang, I),
        (at(34.5), held, S), (at(43), {**held, "body": (0, -0.9, 0)}, S), (at(44.5), {**held, **through}, S),
        (at(46), swing, S), (at(48), away, S), (at(52), {"grip": (-17, 19, -7), "sword": (-0.2, 0.95, -0.1)}, S),
        (at(56), {}, S), (length, {}, None)], "loop")


def attack(release, length):
    """Casse-crâne (AnimAttaque0): twists, his shield forward, his sword raised until it hangs behind his head, held
    there; then a huge blow straight down in front of him, bent in two, his shield thrown back."""
    coil = {"body": (0, -1.6, 0.5), "chest": (4, -22, 0), "head": (2, 14, 0), "grip": (-15, 24, -3), "fixed_left": (1,),
            "sword": (-0.05, 1, -0.05), "shield_at": (12, 14, -3), "shield_face": (0.5, 0, -0.85)}
    lift = {"body": (0, 0.2, 0.5), "chest": (-4, -30, -4), "head": (0, 22, 4), "grip": (-13, 41, -1),
            "fixed_left": (1,), "sword": (0.3, 0.9, 0.3), "shield_at": (11, 15, -5), "shield_face": (0.3, 0, -1),
            "shrug": (1,)}
    over = {**lift, "body": (0, 1, 0.8), "chest": (-9, -34, -6), "head": (2, 28, 6), "grip": (-8, 47, 2),
            "sword": (0.35, 0.5, 0.8), "shrug": (1.5,)}
    hung = {**over, "body": (0, 1.3, 1), "chest": (-12, -36, -6), "grip": (-8, 47.5, 4), "sword": (0.3, 0.1, 0.95),
            "jaw": (14,)}
    fall = {"body": (0, -0.6, -1), "chest": (8, -8, 0), "head": (6, 6, 0), "grip": (-10, 41, -13), "fixed_left": (1,),
            "sword": (0.05, 0.9, -0.45), "shield_at": (16, 20, 2), "jaw": (24,)}
    struck = {"body": (0, -4, -2), "chest": (34, 8, 0), "head": (-18, -6, 0), "grip": (-9, 7.5, -17),
              "fixed_left": (1,), "sword": (0.06, -0.2, -1), "shield_at": (20, 25, 4), "fixed_right": (1,),
              "shield_face": (0.8, 0.1, -0.6), "jaw": (28,), "foot_left": (-7.2, 0, -5),
              "foot_right": (7.2, 0, 2)}
    after = {**struck, "body": (0, -4.6, -2), "chest": (37, 8, 0), "jaw": (18,)}
    lifts = {"body": (0, -2, -1), "chest": (16, 4, 0), "head": (-8, 0, 0), "grip": (-12, 10, -14), "fixed_left": (1,),
             "sword": (-0.25, 0.04, -0.95), "shield_at": (18, 18, 4), "fixed_right": (1,), "foot_left": (-7.2, 0, -5),
             "foot_right": (7.2, 0, 2)}
    back = {"body": (0, -1, 0), "chest": (6, 2, 0), "grip": (-15, 14, -9), "sword": (-0.4, 0.5, -0.75),
            "foot_left": (-7.2, 0, -2), "foot_right": (7.2, 0, 0)}
    return Scene(length, [
        (0, {}, None), (0.2, coil, S), (0.36, lift, S), (0.5, over, S), (release - 0.1, hung, S),
        (release - 0.05, fall, I), (release, struck, I), (release + 0.07, after, O), (release + 0.2, struck, S),
        (release + 0.31, lifts, S), (release + 0.39, back, S), (length, {}, S)])


def cast(release, length):
    """Craquement d'Os (AnimAttaque1): he tenses up, shakes harder and harder, then bursts, upright, his chest out."""
    tense = {"body": (0, -1.6, 0.4), "chest": (9, 0, 0), "head": (5, 0, 0), "jaw": (12,), "shrug": (1,),
             "grip": (-15, 14.5, -7), "shield_at": (14.5, 13, 1)}
    more = {**tense, "body": (0, -2.4, 0.4), "chest": (14, 0, 0), "head": (8, 0, 0), "jaw": (6,), "shrug": (1.8,),
            "chest_size": (0.98, 0.97, 1.0)}
    burst = {"body": (0, 1, 0), "chest": (-15, 0, 0), "head": (-13, 0, 0), "jaw": (40,), "shrug": (0.5,),
             "chest_size": (1.07, 1.04, 1.07), "grip": (-18.5, 18, -5), "sword": (-0.5, 0.85, -0.1),
             "shield_at": (18, 18, 1)}
    held = {**burst, "chest": (-12, 0, 0), "chest_size": (1.03, 1.02, 1.03), "jaw": (36,)}
    spent = {"body": (0, -1.4, 0), "chest": (8, 0, 0), "head": (4, 0, 0), "jaw": (10,)}

    def shakes(t):
        if t >= release:
            k = 0.4 * max(0.0, 1 - (t - release) / 0.16)
        else:
            k = max(0.0, min(1.0, (t - 0.15) / (release - 0.25)))
        a, b = math.sin(2 * math.pi * 10 * t), math.cos(2 * math.pi * 13 * t)
        return {"body": np.array([0.6 * k * a, 0.2 * k * b, 0]),
                "chest": np.array([1.5 * k * b, 2 * k * b, 2.6 * k * a]),
                "head": np.array([2 * k * a, 4 * k * b, -3 * k * a]), "grip": np.array([0, 0.7 * k * b, 0]),
                "jaw": np.array([5 * k * max(0, a)])}

    return Scene(length, [(0, {}, None), (0.18, tense, S), (release - 0.12, more, S), (release - 0.05, more, None),
                          (release, burst, O), (release + 0.18, held, S), (release + 0.34, spent, S), (length, {}, S)],
                 motion=shakes)


def summon(release, length):
    """Appel de Kardorib (AnimAttaque2): lowers himself, his sword down to his side, then thrusts it straight to the
    sky, stretched in all his height; holds it there, and comes back by the same way."""
    ready = {"body": (0, 0.3, 0), "grip": (-15.3, 16.5, -6), "chest": (-2, 0, 0)}
    dip = {"body": (0, -3, 0), "chest": (10, 8, 3), "head": (4, 0, 0), "grip": (-16.5, 13.5, -8),
           "sword": (-0.62, 0.55, -0.5), "shield_at": (15, 12.5, 1)}
    sky = {"body": (-1, 1.4, 0), "chest": (-6, -10, -11), "head": (-12, 4, 8), "jaw": (26,), "grip": (-13.5, 49, -3),
           "fixed_left": (1,), "sword": (0, 1, 0), "shield_at": (15, 12, 4), "shrug": (0.6,)}
    still = {**sky, "body": (-1, 1, 0), "grip": (-13.5, 48.5, -3), "jaw": (20,)}
    falling = {"body": (0, -0.5, 0), "chest": (2, 0, -3), "grip": (-16, 29, -8), "sword": (-0.35, 0.9, -0.25),
               "fixed_left": (1,)}
    return Scene(length, [(0, {}, None), (0.1, ready, S), (release - 0.12, dip, S), (release - 0.07, dip, None),
                          (release, sky, O), (release + 0.1, still, S), (release + 0.3, still, None),
                          (release + 0.38, falling, I), (release + 0.45, {**dip, "body": (0, -2, 0)}, O),
                          (length, {}, S)])


# --- the heap: his entrance, his head lost, his death ---------------------------------------------------------------

def waves(amount):
    """Each piece of a heap shivers in its turn, twice every two seconds."""

    def shake(name, t):
        phase = sum(map(ord, name)) % 11 / 11
        return amount(t) * max(0.0, math.sin(2 * math.pi * (t + phase))) ** 2

    return shake


def heaped(shake=None):
    """The places of the pieces in the heap."""
    return {name: resting(*where, shake=shake) for name, where in HEAP.items()}


def joins(place, start, end, hop, easing=S):
    """A piece of the heap which jumps in its place."""
    return [(0, place, None, 0), (start, place, None, 0), (end, home, easing, hop)]


def falls(place, start, end, bounce=1.5, hop=0.0):
    """A piece which leaves its place and falls in the heap, with a bounce."""
    return [(0, home, None, 0), (start, home, None, 0), (end, place, "fall", hop),
            (round(end + 0.12, 3), place, None, bounce)]


def collapse():
    """Falls apart from the top: his head pops up at 0.25, gone at 0.45, then his shoulders, his arms, his armour, his
    legs. Ends in the heap."""
    places = heaped()
    wobble = {"chest": (-8, 0, 6), "head": (-8, 0, -10), "jaw": (24,), "body": (0, 0.2, 0), "shield_at": (19, 19, 1)}
    sag = {"chest": (8, 0, -4), "head": (6, 0, 8), "jaw": (6,), "body": (0, -1.4, 0)}
    gone = {**FREE, "head_size": (0, 0, 0)}
    layers = {"head_size": [(0, (1, 1, 1), None), (0.425, (1, 1, 1), None), (0.45, (0, 0, 0), None)]}
    starts = {"pauldron_right": (0.26, 0.6, 1.5), "pauldron_left": (0.3, 0.64, 1.5), "arm_left": (0.28, 0.58, 1),
              "arm_right": (0.34, 0.66, 1), "shield": (0.28, 0.62, 2), "sword": (0.28, 0.64, 1.2),
              "chest": (0.4, 0.74, 1.5), "body": (0.5, 0.82, 1), "leg_right": (0.54, 0.86, 1),
              "leg_left": (0.52, 0.84, 1)}
    loose = {name: falls(places[name], *when) for name, when in starts.items()}
    loose["head"] = [(0, home, None, 0), (0.2, home, None, 0), (0.25, near((0, 2, 0), (-6, 0, 4)), I, 0),
                     (0.45, near((-2, 15, -5), (-30, 40, 24), SKULL_MIDDLE), O, 0)]
    return Scene(1.0, [(0, {}, None), (0.1, wobble, S), (0.22, sag, S), (0.3, sag, None), (0.7, gone, S),
                       (1.0, gone, None)], "hold", layers, loose=loose)


def groping(t):
    """His left arm in the heap, which turns around its shoulder, its hand feeling the ground. At 0 and 2 seconds where
    the heap has it."""
    x, z, _, (_, heading, _) = HEAP["arm_left"]
    here = heading + 30 * math.sin(math.pi * t)
    lift = max(0.0, math.sin(3 * math.pi * t)) ** 2

    def way(angle):
        return np.array([-math.sin(math.radians(angle)), -math.cos(math.radians(angle))])

    x, z = np.array([x, z]) - 8 * way(heading) + 8 * way(here)
    return x, z, 0.0, (90 + 14 * lift, here, 0)


def scattered():
    """The heap without his head, trembling, the hand of his sword looking for something around it."""
    places = heaped(waves(lambda t: 0.8 * math.sin(math.pi * t / 2) ** 2))
    loose = {name: [(0, place, None, 0)] for name, place in places.items()}
    loose["arm_left"] = [(0, resting(groping), None, 0)]
    return Scene(2.0, [(0, {**FREE, "head_size": (0, 0, 0)}, None)], "loop", loose=loose)


def rise():
    """Pulls himself together in a hurry, from the feet up; his head drops back on his neck at 1.1."""
    places = heaped(waves(lambda t: min(1.0, t * 5)))
    when = {"leg_left": (0.08, 0.34, 5), "leg_right": (0.12, 0.38, 5), "body": (0.2, 0.46, 7),
            "chest": (0.4, 0.68, 8), "pauldron_right": (0.5, 0.78, 10), "pauldron_left": (0.54, 0.82, 10),
            "arm_right": (0.6, 0.86, 5), "shield": (0.66, 0.92, 7), "arm_left": (0.7, 0.95, 5),
            "sword": (0.92, 1.16, 8)}
    loose = {name: joins(places[name], *times) for name, times in when.items()}
    loose["head"] = [(0, near((0, 14, -2), (0, -60, 0)), None, 0), (1.05, near((0, 14, -2), (0, -60, 0)), None, 0),
                     (1.2, home, I, 0)]
    free = {**FREE, "grip": (-17, 16, -7)}
    risen, landed = {**free, "body": (0, -0.6, 0)}, {**free, "body": (0, -2.4, 0), "chest": (6, 0, 0)}
    waiting = {**free, "grip": (-18, 18, -8), "chest": (-3, 0, 0)}
    hit = {"body": (0, -2.2, 0), "chest": (8, 0, 0), "jaw": (20,), "shield_at": (17, 14, 0)}
    shiver = [(round(1.28 + 0.05 * k, 2), {"head": (0, 12 * (-1) ** k * (1 - k / 6), 0), "jaw": (8,),
                                           "chest": (0, -5 * (-1) ** k * (1 - k / 6), 0), "body": (0, -0.3, 0)}, S)
              for k in range(5)]
    layers = {"head_size": [(0, (0, 0, 0), None), (1.075, (0, 0, 0), None), (1.1, (1, 1, 1), None)],
              "holds": [(0, (0,), None), (0.95, (0,), None), (1.15, (1,), S)]}
    return Scene(1.6, [(0, free, None), (0.46, risen, S), (0.68, risen, None), (0.74, landed, O), (0.95, waiting, S),
                       (1.2, {}, S), (1.25, hit, O), *shiver, (1.6, {}, S)], "hold", layers, loose=loose)


def spawn():
    """His entrance: a heap of armour and bones which shivers, then stands up bit by bit, feels for its head on the
    ground and puts it on backwards."""

    def strength(t):
        return 1.1 * min(1, t / 0.7) if t < 0.8 else 0.5

    places = heaped(waves(strength))
    when = {"leg_left": (0.8, 1.02, 5), "leg_right": (0.84, 1.08, 5), "body": (0.94, 1.18, 8),
            "chest": (1.4, 1.72, 11), "pauldron_right": (1.6, 1.88, 13), "pauldron_left": (1.66, 1.94, 13),
            "arm_right": (2.0, 2.2, 7), "shield": (2.05, 2.27, 9), "arm_left": (2.3, 2.52, 16),
            "sword": (3.42, 3.6, 12)}
    loose = {name: joins(places[name], *times) for name, times in when.items()}
    # the head: found, carried by a horn, screwed on the wrong way round, then turned with a jerk
    turns = [(2.92, (90,), None), (3.0, (180,), O), (3.06, (174,), S), (3.3, (174,), None), (3.38, (-14,), I),
             (3.46, (6,), S), (3.54, (0,), S)]
    axis = SKULL_MIDDLE

    def twist(t):
        return 0, between(turns, t)[0], 0

    loose["head"] = [(0, places["head"], None, 0), (2.78, places["head"], None, 0),
                     (2.9, near((0, 7, 0), twist, axis), S, 0), (3.0, near((0, 0, 0), twist, axis), I, 0),
                     (3.54, near((0, 0, 0), twist, axis), None, 0), (3.55, home, None, 0)]
    free = {**FREE, "grip": (-17, 15, -6)}
    stood, dip = {**free, "body": (0, -0.4, 0)}, {**free, "body": (0, -3.2, 0)}
    chested = {**free, "chest": (-4, 0, 0)}
    right = {**chested, "chest": (2, 9, 4), "body": (0.8, -0.6, 0), "shield_at": (17, 15, 1)}
    left = {**chested, "chest": (2, -9, -4), "body": (-0.8, -0.6, 0)}
    low = {**free, "body": (-1, -5.6, -1), "body_turn": (8, -4, -4), "chest": (36, -2, -2), "fixed_left": (1,),
           "shield_at": (17, 16, 4)}
    pat1, pat2 = {**low, "grip": (-2, 6.5, -18)}, {**low, "grip": (-5, 9, -18)}
    pat3, found = {**low, "grip": (-5.5, 6.5, -17)}, {**low, "grip": (-13, 14, -12)}
    above = {**free, "body": (0, -0.6, 0), "fixed_left": (1,), "grip": (-8.5, 43, -7)}
    screwed = {**above, "grip": (-10, 35, -8), "body": (0, -2.2, 0), "chest": (4, 0, 0)}
    proud = {**free, "chest": (-7, 0, 0), "grip": (-22, 18, -4), "shield_at": (19, 17, 1)}
    puzzled = {**proud, "chest": (-5, 9, -4)}
    slap = {**above, "grip": (-11.5, 35, -11), "chest": (0, -10, 0)}
    jerk = {**above, "body": (0, -1, 0), "grip": (-5, 33, -19), "chest": (4, 12, 0)}
    reach = {**free, "body": (0, -1, 0), "chest": (4, -4, 0), "head": (2, 12, 0), "grip": (-20, 20, -10),
             "fixed_left": (1,)}
    caught = {**reach, "body": (0, -1.8, 0), "grip": (-19, 17, -9), "sword": (-0.4, 0.8, -0.5)}
    rising = {"body": (0, -0.6, 0), "chest": (2, -8, 0), "grip": (-16, 31, -9), "sword": (-0.2, 0.95, -0.2),
              "fixed_left": (1,), "shield_at": (17, 15, 0)}
    roar = {"body": (0, 1, 0), "body_turn": (-3, 0, 0), "chest": (-14, -6, -6), "head": (-16, 0, 4), "jaw": (42,),
            "grip": (-14.5, 47.5, -2), "fixed_left": (1,), "sword": (0.02, 1, 0.05), "shield_at": (20, 19, 2),
            "shrug": (0.8,)}
    roars = [(round(3.94 + 0.065 * k, 3), {**roar, "head": (-16, 5 * (-1) ** k, 4), "jaw": (38 + 4 * (-1) ** k,)}, S)
             for k in range(5)]
    lowering = {"chest": (3, 0, 0), "grip": (-17, 26, -8), "sword": (-0.4, 0.9, -0.3), "jaw": (6,),
                "body": (0, -0.8, 0)}
    return Scene(4.5, [
        (0, free, None), (0.9, free, None), (1.18, stood, S), (1.24, {**stood, "body": (0, -1.6, 0)}, O),
        (1.4, stood, S), (1.72, stood, None), (1.79, dip, O), (1.98, chested, S), (2.2, chested, None),
        (2.27, right, O), (2.4, chested, S), (2.5, {**chested, **left}, S), (2.6, pat1, S), (2.64, pat2, O),
        (2.68, pat3, I), (2.74, found, S), (2.79, found, None), (2.9, above, S), (3.0, screwed, I),
        (3.08, {**proud, "body": (0, -0.8, 0)}, S), (3.15, proud, S), (3.23, puzzled, S), (3.3, slap, S),
        (3.38, jerk, I), (3.46, {**jerk, "chest": (2, 6, 0)}, S), (3.56, reach, S), (3.6, reach, None),
        (3.66, caught, O), (3.76, rising, S), (3.9, roar, OVER), *roars, (4.34, lowering, S), (4.5, {}, S)], "hold", {
            "holds": [(0, (0,), None), (3.44, (0,), None), (3.58, (1,), S), (4.5, (1,), None)]}, loose=loose)


def stunned():
    """On one knee, leaning on his sword stuck in the ground, his helmet askew, his head wobbling."""
    length = 2.4
    still = {"body": (0, -6, 1), "body_turn": (2, 0, 4), "chest": (9, -6, 6), "grip": (-19.5, 27, -17),
             "fixed_left": (1,), "sword": (0.1, -1, -0.04), "sword_side": (-1, 0, 0.2), "shield_at": (16.5, 9, 3),
             "fixed_right": (1,), "shield_face": (0.75, 0.15, -0.65), "foot_right": (6.5, 0, 9),
             "foot_left": (-7.5, 0, -6), "head": (-2, 10, 18), "jaw": (12,)}

    def dizzy(t):
        a = 2 * math.pi * t / length
        return {"head": np.array([8 * math.cos(a), 9 * math.sin(2 * a), 9 * math.sin(a)]),
                "jaw": np.array([7 * math.sin(2 * a + 1)]),
                "body": np.array([0.8 * math.sin(a), 0.3 * math.cos(2 * a), 0]),
                "chest": np.array([2.5 * math.cos(a), 0, 3 * math.sin(a)])}

    return Scene(length, [(0, still, None)], "loop", motion=dizzy)


def death():
    """AnimMort: a start, bent under the blow, then thrown upright, his head back, his sword falling aside; there he
    shrinks and burns away."""
    start = {"body": (0, 0.6, 0), "chest": (-3, 0, 0)}
    bent = {"body": (0, -2.6, 0.5), "chest": (17, 0, 4), "head": (16, 0, 0), "grip": (-15, 14, -7), "shrug": (1,)}
    thrown = {"body": (0, 1, 0), "chest": (-13, 0, -3), "head": (-16, 0, -6), "jaw": (40,), "grip": (-17.5, 16, -8),
              "sword": (-0.75, 0.55, -0.45), "shield_at": (17, 14, 2), "shrug": (0.6,)}
    sinking = {**thrown, "body": (0, -1.5, 0), "chest": (2, 0, 4), "head": (-4, 0, 10), "jaw": (30,)}

    def shakes(t):
        k = max(0.0, min(1.0, (t - 0.26) / 0.1)) * max(0.0, min(1.0, (1.1 - t) / 0.3))
        a = math.sin(2 * math.pi * 9 * t)
        return {"body": np.array([0.6 * k * a, 0, 0]), "chest": np.array([0, 0, 3 * k * a]),
                "head": np.array([0, 5 * k * a, 0])}

    sizes = [(0, (1, 1, 1), None), (0.5, (1, 1, 1), None), (0.6, (1.05, 0.94, 1.05), S), (0.8, (0.7, 0.6, 0.7), S),
             (1.0, (0, 0, 0), I), (1.6, (0, 0, 0), None)]
    return Scene(1.6, [(0, {}, None), (0.07, start, S), (0.17, bent, S), (0.28, thrown, O), (0.5, thrown, None),
                       (0.9, sinking, S), (1.6, sinking, None)], "hold", {"whole_size": sizes}, motion=shakes)


def scenes():
    return {"idle": idle(), "walk": gait(0.8, 5.5, 3, 0.7, 2, "walk"), "run": gait(0.6, 8, 4.5, 1.2, 9, "run"),
            "attack": attack(*RELEASES["attack"]), "cast": cast(*RELEASES["cast"]),
            "summon": summon(*RELEASES["summon"]), "spawn": spawn(), "collapse": collapse(), "scattered": scattered(),
            "rise": rise(), "stunned": stunned(), "death": death()}


# --- the head alone -----------------------------------------------------------------------------------------------

SKULL_STANCE = {"skull": (0, 0, 0), "skull_turn": (0, 0, 0), "skull_size": (1, 1, 1), "gape": (0,)}


class SkullRig(Rig):
    """The head alone: it stands on its jaw, its teeth open by `gape` from above, and never goes under the ground."""
    stance = SKULL_STANCE

    def ideal(self, p):
        world, at = {}, np.array(p["skull"], dtype=float)
        for _ in range(2):  # the second time raised as much as needed
            self.attach(world, SKULL)
            self.attach(world, "skull", turn(p["skull_turn"]), at, p["skull_size"])
            self.attach(world, "head", turn((-p["gape"][0], 0, 0)))
            self.attach(world, "jaw", turn((p["gape"][0], 0, 0)))
            low = min((corners(b.cubes) @ world[b.name][1].T + world[b.name][2])[:, 1].min()
                      for b in self.model.bones if b.cubes)
            at = at + (0, max(0.0, -low), 0)
        return world


SKULL_RELEASES = {"attack": (0.3, 0.7)}


def chatter(start, count, beat, wide):
    """The teeth which chatter: (time, how wide, easing)."""
    keys = [(start, (0,), None)]
    for k in range(count):
        keys += [(round(start + beat * (k + 0.5), 3), (wide,), S), (round(start + beat * (k + 1), 3), (0,), I)]
    return keys


def skull_scenes():
    """Idle: chatters, looks left then right with small hops. Walk and run: a hop a loop, landing at its start."""
    look = [(0, {}, None), (0.7, {}, None), (0.78, {"skull": (0, 2, 0), "skull_turn": (-4, -18, 0)}, O),
            (0.86, {"skull_turn": (0, -32, 0)}, I), (1.45, {"skull_turn": (0, -32, 0)}, None),
            (1.55, {"skull": (0, 2.6, 0), "skull_turn": (-4, 0, 0)}, O), (1.66, {"skull_turn": (0, 32, 0)}, I),
            (2.3, {"skull_turn": (0, 32, 0)}, None), (2.38, {"skull": (0, 2, 0), "skull_turn": (-4, 16, 0)}, O),
            (2.46, {}, I), (3.2, {}, None)]
    waiting = Scene(3.2, look, "loop", {
        "gape": chatter(0, 4, 0.13, 17) + chatter(1.0, 2, 0.14, 10) + chatter(1.8, 2, 0.14, 10)
                + chatter(2.6, 4, 0.11, 17) + [(3.2, (0,), None)]})

    def hop(length, height, lean, roll, gape, sound):
        q = length
        return Scene(length, [
            (0, {"skull_turn": (lean, 0, 0), "skull_size": (1.06, 0.9, 1.06)}, None),
            (0.14 * q, {"skull_turn": (lean * 0.4, 0, -roll * 0.4), "skull_size": (1.02, 0.97, 1.02)}, S),
            (0.22 * q, {"skull": (0, 0.6, 0), "skull_turn": (-lean * 0.6, 0, -roll), "gape": (4,)}, S),
            (0.56 * q, {"skull": (0, height, 0), "skull_turn": (-lean, 0, 0), "skull_size": (0.97, 1.04, 0.97),
                        "gape": (gape,)}, O),
            (0.82 * q, {"skull": (0, height * 0.55, 0), "skull_turn": (lean * 0.5, 0, roll), "gape": (gape,)}, I),
            (length, {"skull_turn": (lean, 0, 0), "skull_size": (1.06, 0.9, 1.06)}, I)], "loop", sounds=[(0.0, sound)])

    release, length = SKULL_RELEASES["attack"]
    laugh = [(0, {}, None), (0.14, {"skull_turn": (12, 0, 0), "skull_size": (1.08, 0.88, 1.08)}, S),
             (0.22, {"skull_turn": (-20, 0, 0), "gape": (8,)}, S),
             (release, {"skull": (0, 4, 0), "skull_turn": (-16, 0, 6), "gape": (31,)}, O),
             (0.37, {"skull_turn": (-8, 0, 2), "gape": (12,)}, I),
             (0.44, {"skull": (0, 3, 0), "skull_turn": (-12, 0, -6), "gape": (32,)}, O),
             (0.51, {"skull_turn": (-5, 0, -2), "gape": (8,)}, I),
             (0.57, {"skull": (0, 1.8, 0), "skull_turn": (-7, 0, 3), "gape": (20,)}, O), (0.64, {"gape": (2,)}, I),
             (length, {}, S)]
    return {"idle": waiting, "walk": hop(0.6, 5, 9, 7, 10, "walk"), "run": hop(0.45, 6.5, 14, 9, 16, "run"),
            "attack": Scene(length, laugh)}


# --- previews and export ------------------------------------------------------------------------------------------

BACKGROUND = (62, 70, 86, 255)
SHOTS = {
    "idle": (0.0, 0.8, 2.3, 3.72, 3.84, 3.96, 4.08, 4.36, 4.52, 4.7, 5.24, 5.32),
    "walk": (0.0, 0.1, 0.2, 0.3, 0.4, 0.6), "run": (0.0, 0.1, 0.2, 0.3, 0.4, 0.5),
    "attack": (0.2, 0.36, 0.5, 0.7, 0.75, 0.775, 0.8, 0.87, 1.0, 1.11, 1.19),
    "cast": (0.18, 0.6, 1.0, 1.15, 1.2, 1.33, 1.5), "summon": (0.1, 0.4, 0.46, 0.5, 0.7, 0.88, 0.95),
              "spawn": (0.0, 0.6, 0.9, 1.0, 1.2, 1.5, 1.6, 1.8, 2.1, 2.4, 2.6, 2.66, 2.75, 2.84, 2.9, 3.0, 3.1, 3.24,
    3.3, 3.36, 3.42, 3.52, 3.62, 3.76, 3.95, 4.34, 4.5), "collapse": (0.0, 0.1, 0.25, 0.35, 0.42, 0.5, 0.6, 0.7, 0.8,
    1.0), "scattered": (0.0, 0.3, 0.6, 1.0, 1.5), "rise": (0.0, 0.2, 0.35, 0.55, 0.7, 0.85, 1.0, 1.1, 1.15, 1.25, 1.4,
    1.6), "stunned": (0.0, 0.6, 1.2, 1.8), "death": (0.07, 0.17, 0.28, 0.5, 0.7, 0.8, 0.9, 0.96)}
SKULL_SHOTS = {"idle": (0.0, 0.07, 0.78, 1.3, 2.0), "walk": (0.0, 0.13, 0.34, 0.5), "run": (0.0, 0.1, 0.25, 0.37),
               "attack": (0.14, 0.22, 0.3, 0.37, 0.44)}
# beside the frames of its sprites: (our animation, the one of Dofus, its frames, ours at the same moments)
PAIRS = (("attack", "AnimAttaque0_1", (4, 6, 11, 13, 17, 19), (0.2, 0.36, 0.5, 0.7, 0.9, 1.11)),
         ("cast", "AnimAttaque1_1", (4, 14, 26, 30, 32, 38), (0.2, 0.6, 1.02, 1.15, 1.3, 1.5)),
         ("summon", "AnimAttaque2_1", (2, 4, 6, 10, 13, 14), (0.1, 0.4, 0.52, 0.7, 0.87, 0.95)),
         ("idle", "AnimAttaque4_1", (8, 11, 14, 17, 24, 46), (3.72, 3.84, 3.96, 4.12, 4.36, 5.24)),
         ("walk", "AnimMarche_1", (2, 5, 8, 11, 14, 17), (0.0, 0.13, 0.27, 0.4, 0.53, 0.67)),
         ("run", "AnimCourse_1", (3, 5, 8, 10, 12, 14), (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)),
         ("death", "AnimMort_1", (1, 2, 4, 5, 6, 8), (0.07, 0.1, 0.17, 0.28, 0.5, 0.7)))


def points_of(model, pose):
    """The corners of every cube in a pose (the bones hidden by their scale left out)."""
    mats, points = kit.bone_matrices(model, pose), [np.zeros((1, 3))]
    for b in model.bones:
        m, o = mats[b.name]
        if b.cubes and abs(np.linalg.det(m)) > 1e-9:
            points.append(corners(b.cubes) @ m.T + o)
    return np.vstack(points)


def shot(model, pose, azimuth, elevation, scale, size, feet):
    """A render always framed the same: the point between its feet is at `feet` in an image of `size`."""
    image = kit.render(model, azimuth, elevation, scale, pose, background=BACKGROUND)
    mats, points = kit.bone_matrices(model, pose), []
    for b in model.bones:  # the same points as the renderer, which keeps the bones scaled to nothing out
        m, o = mats[b.name]
        for cube in b.cubes:
            if abs(np.linalg.det(m)) > 1e-18:
                points.append(corners([cube]) @ m.T + o)
    points = np.vstack(points)
    lo, hi = points.min(0), points.max(0)
    points = np.vstack([points, [[lo[0], 0, lo[2]], [hi[0], 0, hi[2]], [lo[0], 0, hi[2]], [hi[0], 0, lo[2]]]])
    az, el = math.radians(azimuth), math.radians(elevation)
    cam = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    right = unit(np.cross(-cam, [0, 1, 0]))
    up = np.cross(right, -cam)
    out = Image.new("RGBA", size, BACKGROUND)
    out.paste(image, (int(feet[0] + ((points @ right).min() - 2) * scale),
                      int(feet[1] - ((points @ up).max() + 2) * scale)))
    return out


def sprite(animation, frames, scale):
    """Frames of a sprite cut to the same box, `scale` pixels for a unit of the model."""
    images = [Image.open(SPRITES / animation / f"frame_{k:02d}.png").convert("RGBA") for k in frames]
    boxes = [image.getbbox() for image in images]
    box = (*(min(b[k] for b in boxes) for k in (0, 1)), *(max(b[k] for b in boxes) for k in (2, 3)))
    result = []
    for image in images:
        image = image.crop(box)
        image = image.resize((int(image.width * scale / 8), int(image.height * scale / 8)), Image.LANCZOS)
        result.append(Image.new("RGBA", image.size, BACKGROUND))
        result[-1].alpha_composite(image)
    return result


def comparison(model, poses, out):
    """The sheet which judges the model: at rest beside its sprites, then the same moments of its animations."""
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    top = [sprite("AnimStatique_1", (0,), 12)[0], kit.render(model, 135, 14, 12, rest, background=BACKGROUND),
           sprite("AnimStatique_5", (0,), 12)[0], kit.render(model, 315, 14, 12, rest, background=BACKGROUND)]
    rows = [kit.sheet(top, 4, BACKGROUND)]
    for name, animation, frames, times in PAIRS:
        images = [shot(model, kit.pose_from_animation(poses[f"animation.model.{name}"], t), 135, 14, 5, (420, 480),
                       (200, 410)) for t in times]
        rows.append(kit.sheet(sprite(animation, frames, 5), 6, BACKGROUND, [f"{animation} {k}" for k in frames]))
        rows.append(kit.sheet(images, 6, BACKGROUND, [f"{name} {t:.2f}" for t in times]))
    sheet = Image.new("RGBA", (max(r.width for r in rows), sum(r.height for r in rows)), BACKGROUND)
    y = 0
    for row in rows:
        sheet.paste(row, (0, y))
        y += row.height
    sheet.save(out / "comparaison.png")


def skull_comparison(model, poses, out):
    """The head alone beside the one of his sprites, then its teeth which chatter and its laugh."""
    heads = []
    for animation, box in (("AnimStatique_1", (105, 10, 250, 145)), ("AnimStatique_5", (135, 0, 300, 115))):
        image = Image.open(SPRITES / animation / "frame_00.png").convert("RGBA")
        left, top, _, _ = image.getbbox()
        image = image.crop((left + box[0], top + box[1], left + box[2], top + box[3]))
        image = image.resize((image.width * 3, image.height * 3), Image.LANCZOS)
        heads.append(Image.new("RGBA", image.size, BACKGROUND))
        heads[-1].alpha_composite(image)
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    views = [kit.render(model, azimuth, 14, 22, rest, background=BACKGROUND) for azimuth in (135, 315)]
    moments = [("idle", 0.07), ("idle", 1.3), ("walk", 0.34), ("attack", 0.3)]
    images = [shot(model, kit.pose_from_animation(poses[f"animation.model.{name}"], t), 135, 14, 14, (520, 460),
                   (260, 380)) for name, t in moments]
    rows = [kit.sheet([heads[0], views[0], heads[1], views[1]], 4, BACKGROUND),
            kit.sheet(images, 4, BACKGROUND, [f"{name} {t:.2f}" for name, t in moments])]
    sheet = Image.new("RGBA", (max(r.width for r in rows), sum(r.height for r in rows)), BACKGROUND)
    sheet.paste(rows[0], (0, 0))
    sheet.paste(rows[1], (0, rows[0].height))
    sheet.save(out / "comparaison.png")


def front(model, pose):
    """The model alone at rest, as in the sheets of all the mobs, with 12 pixels around it."""
    image = kit.render(model, 150, 25, 8, pose, background=BACKGROUND)
    left, top, right, bottom = ImageChops.difference(image.convert("RGB"), Image.new("RGB", image.size,
                                                                                     BACKGROUND[:3])).getbbox()
    return ImageOps.expand(image.crop((left, top, right, bottom)), 12, BACKGROUND)


def preview(model, anims, out, shots, scale, size, feet):
    """The model at rest from all sides, its texture, and the key frames of each animation."""
    out = Path(out) / model.name
    out.mkdir(parents=True, exist_ok=True)
    poses = kit.animation_json(anims)["animations"]
    rest = kit.pose_from_animation(poses["animation.model.idle"], 0)
    views = [kit.render(model, azimuth, elevation, 11, rest, background=BACKGROUND) for azimuth,
             elevation in ((150, 20), (180, 5), (90, 5), (270, 5), (0, 5), (35, 22))]
    names = ["", "front", "its right", "its left", "back", ""]
    kit.sheet(views, 3, BACKGROUND, names).save(out / f"{model.name}_views.png")
    texture = model.texture
    texture.resize((texture.width * 6, texture.height * 6), 0).save(out / f"{model.name}_texture.png")
    for name, times in shots.items():
        images = [shot(model, kit.pose_from_animation(poses[f"animation.model.{name}"], t), 145, 16, scale, size, feet)
                  for t in times]
        kit.sheet(images, min(6, len(images)), BACKGROUND,
                  [f"{name} {t:.2f}" for t in times]).save(out / f"{model.name}_{name}.png")
    front(model, rest).save(out / "front.png")
    (comparison if model.name == BODY else skull_comparison)(model, poses, out)


def report(model, anims):
    """The lowest point of each animation, the size of its keyframes, where the sword is when the spells leave, in units
    from the feet (x to its right, y up, z forward), and whether the heaps are the same."""
    poses = kit.animation_json(anims)["animations"]
    for name, animation in poses.items():
        lows = [(points_of(model, kit.pose_from_animation(animation, t))[:, 1].min(), round(float(t), 2))
                for t in np.linspace(0, animation["animation_length"], 90)]
        keys = sum(len(v) for b in animation["bones"].values() for v in b.values())
        print(f"  {name.split('.')[-1]}: lowest {min(lows)[0]:+.2f} at {min(lows)[1]}, {keys} keys")
    if model.name != BODY:
        return

    def mats(name, t):
        return kit.bone_matrices(model, kit.pose_from_animation(poses[f"animation.model.{name}"], t))

    def at(name, t, b, point):
        m, o = mats(name, t)[b]
        x, y, z = m @ np.array(point, dtype=float) + o
        return f"x {x:+.1f}, y {y:+.1f}, z {-z:+.1f}"

    x, y, z = GRIP
    for name, (release, _) in RELEASES.items():
        print(f"  {name}: at {release}, his hand at {at(name, release, 'sword', GRIP)}, the tip of the sword "
              f"at {at(name, release, 'sword', (x, y + TIP, z))}")
    print("  collapse: the middle of the head at 0.42 at", at("collapse", 0.42, "head", SKULL_MIDDLE))
    print("  rise: the middle of the head at 1.1 at", at("rise", 1.1, "head", SKULL_MIDDLE))
    heap = mats("collapse", 1.0)
    for name, others in (("scattered", mats("scattered", 0)), ("scattered, its end", mats("scattered", 2)),
                         ("rise", mats("rise", 0)), ("spawn", mats("spawn", 0))):
        far = max(np.abs(corners(b.cubes) @ others[b.name][0].T + others[b.name][1]
                         - corners(b.cubes) @ heap[b.name][0].T - heap[b.name][1]).max()
                  for b in model.bones if b.cubes and b.name not in ("head", "jaw"))
        print(f"  the heap of {name}: {far:.2f} units away from the end of collapse at most")


def finish(args, model, rig, all_scenes, shots, scale, size, feet, box, width):
    """Paints, reports, previews and exports a model, as the other scripts do."""
    anims = {}
    for name, scene in all_scenes.items():
        rig.slid = 0.0
        anims[f"animation.model.{name}"] = bake(rig, scene)
        if rig.slid > 1:
            print(f"  {name}: a limb comes out of its body by {rig.slid:.1f} units")
    kit.separate_touching_faces(model)
    mask = paint_texture(model, width)
    low, high = points_of(model, {}).min(0), points_of(model, {}).max(0)
    print(f"  from {np.round(low, 1)} to {np.round(high, 1)}")
    report(model, anims)
    if args.preview:
        preview(model, anims, args.preview, shots, scale, size, feet)
    if args.no_export:
        return
    if (Path(args.models) / f"{model.name}.bbmodel").exists() and not args.force:
        print(f"  {model.name}.bbmodel already exists, maybe edited in Blockbench: nothing written "
              f"(--force to overwrite)")
        return
    fam.export(model, anims, model.name, args.models, box, (box[0], box[1], box[1] / 2))
    mask.save(fam.ASSETS / f"textures/entity/mob/{model.name}_glowmask.png")


def main():
    args = fam.arguments()
    body = build()
    finish(args, body, Rig(body), scenes(), SHOTS, 5, (420, 460), (210, 385), (6, 5.5, (0, 2.5, 0)), 128)
    alone = build_skull()
    finish(args, alone, SkullRig(alone), skull_scenes(), SKULL_SHOTS, 9, (330, 290), (165, 240),
           (2.5, 2, (0, 0.75, 0)), 64)


if __name__ == "__main__":
    main()
