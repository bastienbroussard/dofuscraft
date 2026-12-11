"""
Generates the Crypte de Kardorim, the dungeon of Kardorim (the beginner dungeon of Incarnam), as vanilla structure
templates (src/main/resources/data/dofuscraft/structure/crypte_de_kardorim/*.nbt), the function that places them all at
once (src/main/resources/data/dofuscraft/function/crypte_de_kardorim.mcfunction) and the plan of the dungeon it makes
then (src/main/resources/data/dofuscraft/dungeon/crypte_de_kardorim.json: its rooms, their mobs, their doors).

In game: stand where the path to the crypt should start, look where the crypt should go and run
    /function dofuscraft:crypte_de_kardorim
It is built in front of you, its chapel just ahead (the function says how far it goes).

Everything comes from the maps of Dofus 3 (dofus-tools/cartes/crypte_de_kardorim), nothing else. Outside, its small
chapel: a barrel roof of scales between two brick arches with stone studs, four thick pillars with painted flames, its
round shutter with a golden vine, low iron fences, a heap of broken coffins, dead trees, dry golden grass. The rooms
are hidden behind it in a hill of the same grass and ochre rock. Inside, five rooms with walls of big brick arches on
pillars, over panels of ochre plaster, niches of skulls and dark bays, lit by braziers and candles:

    z -10           (graves behind the arches)     z -14  +---------+        +----------+
                   +------------------+                   |  2.     |        | 3.       |  fences,
    z  -4          | 1. Premiere      >                   |  pit of >        | altar,   |  bays
    z  10 chapel > |    salle         |                   |  skulls |        | brazier  |
                   +------------------+                   +---------+        +----v-----+
    z  25                       +----------------------+             +--------------------+
    z  38  way out <------------< 5. Tombe de Kardorim <             < 4. Quatrieme salle |
    z  52                       +----------------------+             +--------------------+
         x 0      15            33       45   52       62  69        77   97

- the sas, where the group gathers, is the inside of the chapel, always open;
- each room has the size and the sides of its map, on cells of 2 blocks, turned (never mirrored, see ROOM_PLANS): its
  top and left walls are those one sees on the map, with the same bays in the same order;
- in room 5 two gates side by side, as on its map: one is the way out, by a passage through the hill, the other is
  walled up.
From a room to the next one, an arched gate 3 wide and 3 high through a wall 3 thick: its layer on the side of the room
before is the exit of that room, its layer on the side of the room after the entrance of that one (see DOORWAYS); the
dungeon closes them with iron bars while the fights go on.

Local coordinates: x forward (where the player who places it looks), z to their right, y up, y = 0 the ground under
the feet of that player (a grass block), and the floor of all the rooms. The dungeon is cut in six templates (a
structure block saves up to 48 blocks per side): each can be loaded in a structure block, retouched and saved again, the
function says where each one goes. Running this script again overwrites them.

Run with: python tools/structures/crypte_de_kardorim.py
Only the standard library is needed (and structure_kit.py next to it). With Pillow, --previews also draws plans and
sections of it in build/incarnam/crypt.
"""
import json
import math
import sys
from collections import deque
from pathlib import Path

from structure_kit import STRUCTURES, Structure, is_full, write

SEED = 67
NAME = "crypte_de_kardorim"
TITLE = "La Crypte de Kardorim"
FUNCTIONS = STRUCTURES.parent / "function"
PREVIEWS = Path(__file__).resolve().parents[2] / "build/incarnam/crypt"

BASE = -3  # bottom of the ground: 4 blocks under the feet of the player, still in a superflat world
CEILING = 24  # over the trees of the hill: the templates stay 48 high
X_MIN, X_MAX, Z_MIN, Z_MAX = -22, 116, -29, 66  # all of it
ANCHOR = (-21, 1, 10)  # the feet of the player who places it: at the start of the path, looking at the chapel
RESPAWN = (5, 1, 10)  # the players who die in the crypt come back there (feet), in the sas
DOOR_Z = 10  # the middle of the chapel, of its door and of its gate

# The hill: a rounded rectangle (x from, x to, z from, z to), its corners of this radius, its foot going up to BULGE
# blocks in of it, rising to HILL_TOP in REACH blocks, steep and rocky in places
HILL = (8, 114, -27, 64)
HILL_CORNER = 18
HILL_TOP, REACH, SLOPE = 12.0, 11.0, 1.7
BULGE = 5.0
COVER = 1  # at least this many blocks over the stone of the ceilings
# where the hill is cut for the chapel and its broken portico (x up to, z from, z to)
COURT = (12, 1, 28)

HIGH = 10  # the ceiling of the rooms is over it
SPRING = 6  # the arches start there, on their pillars
DARK_HIGH = 7  # that of the dark bays
DEEP = 5  # how deep the dark bays go behind the front of the arches

# The rooms as on their maps, seen from above, the top of the map (the upper right of the screen) at the top: one
# character is a cell of 2 blocks, o where something stands in the room. The side of the world their top looks to, the
# (x, z) of their top left corner. Their walls from their top left corner on (left and right: going down, top and
# bottom: going right): the bays between their pillars, what they are and how wide.
ROOM_PLANS = {
    1: ("east", (44, -4), [".........",
                           ".......oo",
                           ".......oo",
                           "....oo...",
                           "....oo...",
                           ".........",
                           ".........",
                           "..oo..oo.",
                           "..oo..oo.",
                           ".........",
                           ".........",
                           ".........",
                           ".........",
                           "........."]),
    2: ("east", (69, -14), [".............",
                            ".......oo....",
                            "......ooo....",
                            "..ooo.ooo....",
                            "..ooo........",
                            ".oooo........",
                            ".............",
                            ".............",
                            "............."]),
    3: ("south", (98, 15), ["oooo.......",
                            "oooo.......",
                            "...........",
                            "....o......",
                            "...........",
                            ".........oo",
                            "......oo.oo",
                            "..ooo.oo.oo",
                            "......oo.oo",
                            "........ooo",
                            "...........",
                            "...ooo.....",
                            "...........",
                            "...........",
                            "..........."]),
    4: ("east", (97, 23), [".........oo",
                           ".........oo",
                           "...........",
                           "..o...oo...",
                           "..o...oo...",
                           "......oo...",
                           "...........",
                           "...........",
                           "........ooo",
                           "...oo...ooo",
                           "...oo...ooo",
                           "...oo...oo.",
                           "...........",
                           "..........."]),
    5: ("north", (33, 25), ["...............",
                            "...............",
                            "...............",
                            "......ooo......",
                            "......ooo......",
                            "......ooo......",
                            "..oo..ooo..o...",
                            "..oo..ooo.oo...",
                            "..oo..ooo.oo...",
                            "..oo..ooo.oo...",
                            "...............",
                            "...............",
                            "...............",
                            "..............."]),
}
WALLS = {
    1: {"left": [("graves", 9), ("graves", 8), ("graves", 9)], "top": [("gate", 7), ("shelves", 10)],
        "right": [("shelves", 9), ("plain", 8), ("shelves", 9)], "bottom": [("shelves", 10), ("gate", 7)]},
    2: {"left": [("shelves", 9), ("coffin", 8)], "top": [("gate", 7), ("grave", 9), ("shelves", 8)],
        "right": [("plain", 8), ("shelves", 9)], "bottom": [("shelves", 9), ("gate", 7), ("plain", 8)]},
    3: {"left": [("shelves", 9), ("bones", 9), ("bottles", 10)], "top": [("altar", 10), ("gate", 11)],
        "right": [("plain", 10), ("shelves", 11), ("gate", 7)],
        "bottom": [("shelves", 7), ("plain", 6), ("shelves", 7)]},
    4: {"left": [("shelves", 10), ("gate", 9), ("shelves", 7)], "top": [("dark", 10), ("dark", 11)],
        "right": [("plain", 9), ("shelves", 8), ("plain", 9)], "bottom": [("shelves", 6), ("plain", 5), ("gate", 9)]},
    5: {"left": [("shelves", 9), ("gate", 7), ("walled", 10)], "top": [("shelves", 9), ("webs", 9), ("arms", 10)],
        "right": [("bowl", 10), ("gate", 9), ("plain", 7)], "bottom": [("shelves", 9), ("plain", 10), ("shelves", 9)]},
}
BAYS = {"graves", "dark", "webs"}  # those open on the dark, DEEP deep

SAS = (3, 11, 7, 13)  # the inside of the chapel
SAS_HIGH = 5
PORCH = (1, 2, 9, 11)  # the way in through its front
PASSAGE = (13, 27, 37, 39)  # the way out, through the hill
# The doorways, 3 wide and 3 high, through the walls 3 thick: the axis across the wall, its 3 layers from the side one
# comes from, the 3 cells along it, the room before it and the room after it. The layer next to the room before is
# its exit, the layer next to the room after its entrance (sealed by the dungeon), the middle one between rooms.
DOORWAYS = [
    ("x", (12, 13, 14), range(9, 12), None, 1),  # from the sas
    ("x", (47, 48, 49), range(-2, 1), 1, 2),
    ("x", (72, 73, 74), range(-12, -9), 2, 3),
    ("z", (18, 19, 20), range(81, 84), 3, 4),
    ("x", (67, 66, 65), range(39, 42), 4, 5),
    ("x", (30, 29, 28), range(37, 40), 5, None),  # to the way out
]
# where the players caught in the doorway of a room are put as it closes: just past it (feet)
ENTRIES = {1: (16, 1, 10), 2: (51, 1, -1), 3: (76, 1, -11), 4: (82, 1, 22), 5: (63, 1, 40)}
BOSS = (47, 1, 46)  # Kardorim comes out of the ground at the foot of his sarcophagus
# the sarcophagi of room 5, as on its map (columns and rows of the room in blocks): Kardorim's, open, then the others
TOMBS = [(12, 16, 6, 15), (5, 7, 13, 19), (21, 23, 13, 19)]
PIT = (4, 9, 6, 11)  # the pit of skulls of room 2 (columns, rows)

# The dungeon (written in data/dofuscraft/dungeon/crypte_de_kardorim.json, run by com.dofuscraft.dungeon): the mobs of
# each room, of the grade of the room (its number): the first BASE_MOBS from 1 to 4 players, then one each, up to 8.
BASE_MOBS = 4
ROOM_MOBS = {
    1: ["chafer_novice", "chafer_novice", "chafer_sneak", "chafer_scout",
        "chafer_novice", "chafer_sneak", "chafer_novice", "chafer_scout"],
    2: ["chafer_novice", "chafer_scout", "chafer_sneak", "chafer_pikeman",
        "chafer_novice", "chafer_scout", "chafer_sneak", "chafer_pikeman"],
    3: ["chafer_sneak", "chafer_scout", "chafer_pikeman", "chafer_sergeant",
        "chafer_novice", "chafer_sneak", "chafer_scout", "chafer_pikeman"],
    4: ["chafer_sergeant", "chafer_pikeman", "chafer_scout", "chafer_sneak",
        "chafer_pikeman", "chafer_sergeant", "chafer_scout", "chafer_novice"],
    5: ["kardorim", "chafer_sergeant", "chafer_pikeman", "chafer_scout",
        "chafer_sneak", "chafer_novice", "chafer_pikeman", "chafer_sergeant"],
}
SPREAD = 5  # the mobs of a room come out this far from each other where there is room, MIN_SPREAD at least
MIN_SPREAD = 3
# its doors are iron gates, the mobs come out of the earth under the broken paving, in a golden dust
SEAL = "minecraft:iron_bars"
GROUND_PARTICLES = "minecraft:packed_mud"
DUST = 0xC79A4B

# the light of the blocks at the feet of the players, at least (checked), in the rooms and in the dark bays; FILL: what
# the hidden lights bring it to, HIDDEN: theirs (the light of the game is at its most golden from 8 to 12)
LIGHT, LIGHT_DARK = 8, 4
FILL, FILL_DARK = {5: 11}, 5
FILL_ELSEWHERE = 10
HIDDEN = 14
GLOW = 11  # that of the lights under the arches, for their bricks

MASS = "tmp:mass"  # the earth and the rock, chosen once everything is carved
# The stones: the paving and the cream stone of the pillars, the bricks of the arches, the plaster of the walls (ochre
# at the foot, flames painted on its edge, cream over them), the dark stone behind
CREAM = "smooth_sandstone"
ARCH, ARCH_BLOCK = "bricks", "cut_red_sandstone"
LOW_PLASTER = "yellow_terracotta"
HIGH_PLASTER = "dofuscraft:plaster"
FLAME = "orange_terracotta"
FRAME = "mud_bricks"
GATE = "cut_sandstone"  # the frame of the gates
DARK = "brown_terracotta"
VAULT = "mud_bricks"
EARTH = "packed_mud"
# the stairs and the slab of each stone
CUTS = {
    "smooth_sandstone": ("smooth_sandstone_stairs", "smooth_sandstone_slab"),
    "sandstone": ("sandstone_stairs", "sandstone_slab"),
    "bricks": ("brick_stairs", "brick_slab"),
    "cut_sandstone": ("smooth_sandstone_stairs", "cut_sandstone_slab"),
    "cut_red_sandstone": ("smooth_red_sandstone_stairs", "cut_red_sandstone_slab"),
    "mud_bricks": ("mud_brick_stairs", "mud_brick_slab"),
    "polished_granite": ("polished_granite_stairs", "polished_granite_slab"),
    "dofuscraft:elm_planks": ("dofuscraft:elm_stairs", "dofuscraft:elm_slab"),
    "dofuscraft:walnut_planks": ("dofuscraft:walnut_stairs", "dofuscraft:walnut_slab"),
    "dofuscraft:chestnut_planks": ("dofuscraft:chestnut_stairs", "dofuscraft:chestnut_slab"),
}
LID = "mud_bricks"  # of the sarcophagi
COFFIN = "dofuscraft:chestnut"  # the wood of the coffins
TREE, TWIG = "dofuscraft:hazel_log", "dofuscraft:kaliptus_fence"  # the dead trees
VINE = "dofuscraft:holy_bamboo_fence"  # the golden vine of the shutter

SIDES = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
OPPOSITE = {"north": "south", "south": "north", "west": "east", "east": "west"}
LEFT_OF = {"north": "west", "west": "south", "south": "east", "east": "north"}
SKULL_TURN = {"north": 0, "east": 4, "south": 8, "west": 12}  # the rotation of a skull on the ground looking there
# the ground a mob comes out of
GROUND = ("smooth_sandstone", "sandstone", "cut_sandstone", "end_stone_bricks", "quartz_bricks", "smooth_stone",
          "sulfur_bricks", "mud_bricks", "packed_mud", "coarse_dirt", "rooted_dirt", "bone_block")
# what nobody bumps into
THIN = ("air", "light", "cobweb", "short_dry_grass", "tall_dry_grass", "dead_bush", "leaf_litter", "short_grass",
        "torch", "wall_torch", "skeleton_wall_skull", "hanging_roots")
# what isn't a whole block, besides those structure_kit knows
NOT_WHOLE = ("skull", "candle", "chain", "bars", "spike", "dripstone", "rod", "shelf", "hanging", "bush")
# the light of the blocks that give some
LAMPS = {"campfire": 15, "shroomlight": 15, "torch": 14, "wall_torch": 14}


def hash01(i, j, salt):
    h = (i * 374761393 + j * 668265263 + salt * 2246822519 + SEED * 3266489917) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 0xFFFFFFFF


def noise(x, z, cell=4.0, salt=0):
    """Smooth value noise in [0, 1]."""
    fx, fz = x / cell, z / cell
    ix, iz = math.floor(fx), math.floor(fz)
    tx, tz = fx - ix, fz - iz
    tx, tz = tx * tx * (3 - 2 * tx), tz * tz * (3 - 2 * tz)
    a = hash01(ix, iz, salt) * (1 - tx) + hash01(ix + 1, iz, salt) * tx
    b = hash01(ix, iz + 1, salt) * (1 - tx) + hash01(ix + 1, iz + 1, salt) * tx
    return a * (1 - tz) + b * tz


def pick(choices, roll):
    return choices[min(int(roll * len(choices)), len(choices) - 1)]


def rect(x1, x2, z1, z2):
    return {(x, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)}


def stair(facing, half="bottom", shape="straight"):
    """Its high side toward facing."""
    return {"facing": facing, "half": half, "shape": shape, "waterlogged": False}


def whole(name):
    """Whether a block fills its cell: masonry, earth, wood."""
    name = name.removeprefix("minecraft:")
    return name == "grass_block" or is_full(name) and name not in THIN and not any(part in name for part in NOT_WHOLE)


def in_court(x, z):
    """The ground in front of the hill, cut straight: the chapel, its portico, the end of the way out."""
    return x <= COURT[0] and (COURT[1] <= z <= COURT[2] or PASSAGE[2] - 1 <= z <= PASSAGE[3] + 1)


def side_of(dx, dz):
    return next(side for side, step in SIDES.items() if step == (dx, dz))


class Room:
    """A room on its map: columns to the right, rows down, in blocks, from its top left corner."""

    def __init__(self, number):
        up, self.corner, self.plan = ROOM_PLANS[number]
        self.number = number
        self.width, self.length = 2 * len(self.plan[0]), 2 * len(self.plan)
        left = LEFT_OF[up]
        self.side = {"up": up, "down": OPPOSITE[up], "left": left, "right": OPPOSITE[left]}
        self.walls = {name: Wall(self, name, bays) for name, bays in WALLS[number].items()}

    def at(self, column, row):
        (rx, rz), (dx, dz) = SIDES[self.side["right"]], SIDES[self.side["down"]]
        return self.corner[0] + column * rx + row * dx, self.corner[1] + column * rz + row * dz

    def floor(self):
        return {self.at(c, r) for c in range(self.width) for r in range(self.length)}


class Wall:
    """
    A wall of a room: u along it from its first corner, d out of the room (1 the front of the arches, 2 their inside, 3
    the panels, then the niches; 0 the edge of the room). Its pillars take a block between its bays.
    """

    def __init__(self, room, name, bays):
        self.room, self.name = room, name
        self.upright = name in ("left", "right")
        self.length = room.length if self.upright else room.width
        self.along = room.side["down" if self.upright else "right"]
        self.out = room.side[{"left": "left", "right": "right", "top": "up", "bottom": "down"}[name]]
        self.into = OPPOSITE[self.out]
        self.bays, u = [], 0  # (kind, first u, last u)
        for kind, width in bays:
            self.bays.append((kind, u, u + width - 1))
            u += width + 1
        assert u - 1 == self.length, (room.number, name, u - 1, self.length)
        self.pillars = [u2 + 1 for _, _, u2 in self.bays[:-1]]  # their u

    def at(self, u, d):
        room = self.room
        return {"left": lambda: room.at(-d, u), "right": lambda: room.at(room.width - 1 + d, u),
                "top": lambda: room.at(u, -d), "bottom": lambda: room.at(u, room.length - 1 + d)}[self.name]()

    def arches(self):
        """The ellipses of its arches: their middle, their half width and their rise inside."""
        return [((u1 + u2 + 1) / 2, (u2 - u1 + 1) / 2, 2.5 if u2 - u1 >= 5 else 2.0) for _, u1, u2 in self.bays]

    def bay(self, index):
        """The first and last u of a bay."""
        return self.bays[index][1:]


ROOMS = {number: Room(number) for number in ROOM_PLANS}


def door_cells():
    """The cells (x, z) of the doorways."""
    cells = set()
    for axis, layers, opening, _, _ in DOORWAYS:
        for layer in layers:
            cells |= {(layer, o) if axis == "x" else (o, layer) for o in opening}
    return cells


def places():
    """
    Where one can be inside: (x, z) -> the room (1 to 5), "sas", "passage", "porch" or "door"; those of the dark bays;
    how high each one is.
    """
    cells, dark, high = {}, set(), {}
    for name, area, top in (("passage", PASSAGE, 4), ("porch", PORCH, 3), ("sas", SAS, SAS_HIGH)):
        for cell in rect(*area):
            cells[cell], high[cell] = name, top
    for number, room in ROOMS.items():
        for cell in room.floor():
            cells[cell], high[cell] = number, HIGH
        for wall in room.walls.values():
            for u in range(wall.length):
                for d in (1, 2):
                    cells[wall.at(u, d)], high[wall.at(u, d)] = number, HIGH
            for kind, u1, u2 in wall.bays:
                if kind not in BAYS:
                    continue
                # the graves go on behind the pillars
                first, last = (0, wall.length - 1) if kind == "graves" else (u1, u2)
                for u in range(first, last + 1):
                    for d in range(3, DEEP + 1):
                        cells[wall.at(u, d)], high[wall.at(u, d)] = number, DARK_HIGH
                        dark.add(wall.at(u, d))
    for cell in door_cells():
        cells[cell], high[cell] = "door", 3
    return cells, dark, high


class Crypt:
    def __init__(self):
        self.s = Structure(SEED)
        self.doors = {}  # ("entrance" or "exit", room) -> the cells of the doorway that the dungeon seals
        self.place, self.dark, self.high = places()
        self.hill = {}  # (x, z) -> the top of the hill, 0 around it
        self.kept = set()  # (x, z) where no plant nor decoration goes
        self.spots = {}  # room -> where its mobs come out
        self.lit = {}  # (x, y, z) -> the light of the blocks there, once lit

    # --- blocks ---------------------------------------------------------------------------------------------------

    def set(self, x, y, z, name, **properties):
        self.s.set(x, y, z, name, **properties)

    def get(self, x, y, z):
        return self.s.get(x, y, z)

    def is_empty(self, x, y, z):
        return self.get(x, y, z) in (None, "air")

    def solid(self, x, y, z):
        name = self.get(x, y, z)
        return name is not None and name != "air" and whole(name)

    def stairs(self, x, y, z, stone, facing, half="bottom", shape="straight"):
        self.set(x, y, z, CUTS[stone][0], **stair(facing, half, shape))

    def slab(self, x, y, z, stone, half="bottom"):
        self.set(x, y, z, CUTS[stone][1], type=half, waterlogged=False)

    def skull(self, x, y, z, facing=None):
        """A skull on the ground, turned to a side or any way."""
        turn = SKULL_TURN[facing] if facing else int(hash01(x * 3 + y, z, 40) * 16)
        self.set(x, y, z, "skeleton_skull", rotation=turn, powered=False)

    def wall_skull(self, x, y, z, facing):
        self.set(x, y, z, "skeleton_wall_skull", facing=facing, powered=False)

    def candles(self, x, y, z, count=3):
        self.set(x, y, z, "candle", candles=count, lit=True, waterlogged=False)

    def bone(self, x, y, z, axis="y"):
        self.set(x, y, z, "bone_block", axis=axis)

    def pot(self, x, y, z, facing="north", sherd=None):
        """A jar, a picture on its front or not."""
        self.set(x, y, z, "decorated_pot", facing=facing, cracked=False, waterlogged=False)
        if sherd:
            sides = {"front": f"minecraft:{sherd}_pottery_sherd"}
            self.s.set_nbt(x, y, z, {"sherds": sides | dict.fromkeys(("back", "left", "right"), "minecraft:brick")})

    def bars(self, x, y, z):
        self.set(x, y, z, "iron_bars")

    def fire(self, x, y, z, facing="north"):
        self.set(x, y, z, "campfire", lit=True, signal_fire=False, facing=facing, waterlogged=False)

    def web(self, x, y, z):
        if self.is_empty(x, y, z):
            self.set(x, y, z, "cobweb")

    def shelf(self, x, y, z, facing, items):
        """A shelf of walnut, what is on it."""
        self.set(x, y, z, "dofuscraft:walnut_shelf", facing=facing, powered=False, side_chain="unconnected",
                 waterlogged=False)
        self.s.set_nbt(x, y, z, {"Items": [{"Slot": slot, "id": f"minecraft:{item}", "count": 1}
                                           for slot, item in enumerate(items) if item]})

    def cut(self, x, y, z, stone, filled, along):
        """
        A block of a curve seen from the front: which of its quarters are filled (lower then upper, those at the start
        of along then at its end), the closest stairs or slab. Returns whether there is something.
        """
        count = sum(filled)
        low_a, low_b, up_a, up_b = filled
        back = OPPOSITE[along]
        if count == 4 or count == 2 and low_a != low_b and low_a != up_a:
            self.set(x, y, z, stone)
        elif count == 3:
            if not low_a or not low_b:
                self.stairs(x, y, z, stone, along if not low_a else back, "top")
            else:
                self.stairs(x, y, z, stone, along if not up_a else back)
        elif low_a and low_b:
            self.slab(x, y, z, stone)
        elif up_a and up_b:
            self.slab(x, y, z, stone, "top")
        elif count == 2:
            self.stairs(x, y, z, stone, back if low_a else along, "top")
        else:
            return False
        return True

    def rubble(self, x, y, z, roll=None):
        """A piece of the broken cream stone: a block, a slab, a stair any way."""
        roll = hash01(x * 5 + y, z, 41) if roll is None else roll
        if roll < 0.3:
            self.set(x, y, z, "sandstone" if roll < 0.12 else CREAM)
        elif roll < 0.6:
            self.slab(x, y, z, CREAM if roll < 0.5 else "sandstone")
        else:
            self.stairs(x, y, z, "sandstone" if roll < 0.75 else CREAM, pick(list(SIDES), hash01(x, z, 42)))

    # --- the shape of it: the hill, the rooms carved in it -----------------------------------------------------------

    def shape_hill(self):
        """How high the hill is: low, uneven, always over the rooms, cut straight behind the chapel."""
        x1, x2, z1, z2 = HILL
        # over the ceilings and their stone, then down around them, sooner or later: (how far it goes down, from where)
        needed = {(x, z): (0.0, high + COVER + 2) for (x, z), high in self.high.items() if x > COURT[0]}
        todo = list(needed)
        for x, z in todo:
            far, y = needed[(x, z)]
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    n, step = (x + dx, z + dz), far + math.hypot(dx, dz)
                    if step < 14 and (n not in needed or y - step > needed[n][1] - needed[n][0] + 0.01):
                        needed[n] = step, y
                        todo.append(n)
        needed = {(x, z): y - SLOPE * max(0.0, far - 2.5 - 4 * noise(x, z, 8, 5))
                  for (x, z), (far, y) in needed.items()}
        for x in range(X_MIN, X_MAX + 1):
            for z in range(Z_MIN, Z_MAX + 1):
                # how far inside the rounded rectangle
                cx = min(max(x, x1 + HILL_CORNER), x2 - HILL_CORNER)
                cz = min(max(z, z1 + HILL_CORNER), z2 - HILL_CORNER)
                corner = HILL_CORNER - math.hypot(x - cx, z - cz)
                depth = corner if (x, z) != (cx, cz) else min(x - x1, x2 - x, z - z1, z2 - z)
                depth -= BULGE * noise(x, z, 12, 2)
                height = 0
                if depth > 0:
                    height = HILL_TOP * math.sin(min(1.0, depth / REACH) * math.pi / 2)
                    height += (noise(x, z, 10, 1) - 0.45) * 4.0 * min(1.0, depth / 8)
                    height += (noise(x, z, 4, 3) - 0.5) * 2.0 * min(1.0, depth / 4)
                    # in steps of rock here and there
                    if noise(x, z, 14, 4) > 0.5:
                        height = 3 * round(height / 3) + (noise(x, z, 4, 6) - 0.5)
                height = max(height, needed.get((x, z), 0))
                if depth > 4:
                    height += min(1.0, (depth - 4) / 8) * 8 * max(0.0, noise(x, z, 12, 8) - 0.45)
                self.hill[(x, z)] = 0 if in_court(x, z) else max(0, round(height))

    def build_earth(self):
        """The ground, the hill, then the rooms carved in it, the dark stone around them."""
        for (x, z), top in self.hill.items():
            for y in range(BASE, 0):
                self.set(x, y, z, "dirt")
            if top == 0:
                self.set(x, 0, z, "grass_block", snowy=False)
            else:
                for y in range(0, top + 1):
                    self.set(x, y, z, MASS)
        for (x, z), high in self.high.items():
            if (x, z) in self.place and self.place[(x, z)] != "porch":
                for dx in range(-2, 3):
                    for dz in range(-2, 3):
                        for y in range(1, high + 2):
                            if self.get(x + dx, y, z + dz) == MASS:
                                old = noise(x + dx + z + dz, y * 1.5, 4, 26) > 0.35
                                self.set(x + dx, y, z + dz, VAULT if y > high or old else "packed_mud")
        for (x, z), high in self.high.items():
            for y in range(1, high + 1):
                self.set(x, y, z, "air")

    # --- the floors ------------------------------------------------------------------------------------------------

    def build_floors(self):
        """Big irregular slabs of pale stone, some of them broken: the brown earth under them, in patches."""
        sizes = [(3, 2), (2, 3), (2, 2), (3, 3), (2, 1), (1, 2), (1, 1)]
        stones = [(CREAM, 0.6), ("end_stone_bricks", 0.16), ("quartz_bricks", 0.14), ("sulfur_bricks", 0.07),
                  ("smooth_stone", 0.03)]
        laid = {}
        for x, z in sorted(self.place, key=lambda cell: (cell[1] // 2, cell[0], cell[1])):
            if (x, z) in laid:
                continue
            first = int(hash01(x, z, 20) * len(sizes))
            for width, length in sizes[first:] + [(1, 1)]:
                cells = rect(x, x + width - 1, z, z + length - 1)
                if all(cell in self.place and cell not in laid for cell in cells):
                    break
            roll = hash01(x, z, 21)
            for stone, weight in stones:
                roll -= weight
                if roll <= 0:
                    break
            laid.update(dict.fromkeys(cells, stone))
        for (x, z), place in self.place.items():
            stone = laid[(x, z)]
            if place == "door":
                stone = FRAME
            elif (x, z) in self.dark:
                stone = pick(("coarse_dirt", EARTH, FRAME), max(0.0, noise(x, z, 2.5, 22) * 1.3 - 0.15))
            elif place == "passage":
                stone = EARTH if noise(x, z, 3, 23) > 0.45 else "coarse_dirt"
            elif isinstance(place, int) and noise(x, z, 4.5, 24) > 0.74:
                stone = EARTH if noise(x, z, 1.5, 25) > 0.35 else "coarse_dirt"
            self.set(x, 0, z, stone)

    # --- the walls: the pillars, the arches, the panels -------------------------------------------------------------

    def build_walls(self):
        for room in ROOMS.values():
            for wall in room.walls.values():
                self.panels(wall)
                self.arches(wall)
                for u in wall.pillars:
                    self.pillar({wall.at(u, 1)})
            self.ribs(room)
            for c in (-1, room.width):
                for r in (-1, room.length):
                    self.corner(room, c, r)

    def ribs(self, room):
        """Ribs of brick under the ceiling, from the pillars of the left wall to the other side."""
        for r in room.walls["left"].pillars:
            for c in range(-1, room.width + 1):
                x, z = room.at(c, r)
                self.set(x, HIGH, z, ARCH)
            for c, facing in ((0, "left"), (room.width - 1, "right")):
                x, z = room.at(c, r)
                self.stairs(x, HIGH - 1, z, ARCH, room.side[facing], "top")

    def panels(self, wall):
        """The plaster behind the arches: ochre, flames painted on its edge, cream over them."""
        for u in range(-1, wall.length + 1):
            x, z = wall.at(u, 3)
            if (x, z) in self.place and self.place[(x, z)] != "door":
                continue
            for y in range(6 if (x, z) in self.place else 1, HIGH + 1):
                self.set(x, y, z, self.plaster(wall, u, y))

    def plaster(self, wall, u, y):
        tongue = (0, 1, 2, 0, 1, 0, 2, 1)[(u + 3 * wall.room.number + len(wall.name)) % 8]
        if y <= 3 + (tongue == 0):
            return LOW_PLASTER
        return FLAME if y <= 3 + tongue else HIGH_PLASTER

    def arches(self, wall):
        """
        The brick arches, 2 deep, from a pillar to the next one, their front standing out a block from the wall over
        them, and the cream studs on their back.
        """
        arches, thick = wall.arches(), 1.5

        def inside(u, y, more):
            return any(((u - middle) / (half + more)) ** 2 + ((y - SPRING) / (rise + more)) ** 2 <= 1
                       for middle, half, rise in arches)

        def quarters(u, y, test):
            return [test(u + du, y + dy) for dy in (0.25, 0.75) for du in (0.25, 0.75)]

        for u in range(wall.length):
            for y in range(SPRING, HIGH + 1):
                over_pillar = not any(u1 <= u <= u2 for _, u1, u2 in wall.bays)
                front = quarters(u, y, lambda a, b: not inside(a, b, 0) and
                                 (inside(a, b, thick) or over_pillar and b < SPRING + 1))
                stone = self.arch_stone(wall, u, y)
                x, z = wall.at(u, 1)
                if not self.cut(x, y, z, stone, front, wall.along):
                    self.set(x, y, z, "air")
                # over its inside, the wall
                x, z = wall.at(u, 2)
                hole = quarters(u, y, lambda a, b: not inside(a, b, 0))
                if not any(quarters(u, y, lambda a, b: inside(a, b, thick))) and not over_pillar:
                    self.set(x, y, z, HIGH_PLASTER)
                elif not self.cut(x, y, z, stone, hole, wall.along):
                    self.set(x, y, z, "air")
        for middle, half, rise in arches:
            x, z = wall.at(math.floor(middle), 0)
            if wall.room.number and self.is_empty(x, SPRING + 1, z):
                self.set(x, SPRING + 1, z, "light", level=GLOW, waterlogged=False)
            for far in (-0.82, -0.3, 0.3, 0.82):
                if half < 4 and abs(far) < 0.5:
                    continue
                u = math.floor(middle + far * (half + thick))
                top = SPRING + (rise + thick) * math.sqrt(1 - far * far)
                y = min(HIGH, math.floor(top + 0.3))
                if 0 <= u < wall.length:
                    x, z = wall.at(u, 1)
                    self.set(x, y - 1, z, ARCH)
                    self.stud(x, y, z)

    def arch_stone(self, wall, u, y):
        """Its bricks, a big carved block among them now and then, all around."""
        middle, half, rise = min(wall.arches(), key=lambda arch: abs(u + 0.5 - arch[0]))
        return self.voussoir((u + 0.5 - middle) / half, (y + 0.5 - SPRING) / rise)

    @staticmethod
    def voussoir(across, up):
        turn = math.atan2(up, across) / math.pi
        return ARCH_BLOCK if 0 < turn < 1 and int(turn * 11) % 3 == 1 else ARCH

    def stud(self, x, y, z):
        self.set(x, y, z, "sandstone_wall")

    def pillar(self, cells, high=5):
        """
        A thick pillar over these cells: a cream base, a red shaft with its painted flames, a cream capital
        with its hollows; the base and the capital go a block over the cells around, where these are free.
        """
        ring = self.ring(cells)
        for x, z in cells:
            self.set(x, 1, z, CREAM)
            self.shaft(x, z, high)
            self.set(x, high - 1, z, "cut_sandstone")
            self.set(x, high, z, CREAM)
        for (x, z), (facing, shape) in ring.items():
            if self.is_empty(x, 1, z):
                self.stairs(x, 1, z, CREAM, facing, "bottom", shape)
            if self.is_empty(x, high, z):
                self.stairs(x, high, z, CREAM, facing, "top", shape)

    def shaft(self, x, z, high):
        for y in range(2, high):
            self.set(x, y, z, "chiseled_red_sandstone" if y == 2 else "red_terracotta")

    def ring(self, cells):
        """The cells around a square: the way the stairs there face to it, their shape."""
        x1, x2 = min(x for x, _ in cells), max(x for x, _ in cells)
        z1, z2 = min(z for _, z in cells), max(z for _, z in cells)
        ring = {}
        for x, z in rect(x1 - 1, x2 + 1, z1 - 1, z2 + 1) - cells:
            dx, dz = (x < x1) - (x > x2), (z < z1) - (z > z2)
            if dx and dz:
                facing, other = side_of(dx, 0), side_of(0, dz)
                ring[(x, z)] = facing, "outer_left" if LEFT_OF[facing] == other else "outer_right"
            else:
                ring[(x, z)] = side_of(dx, dz), "straight"
        return ring

    def corner(self, room, c, r):
        """The pillar of a corner, the bricks of its two arches over it."""
        step_c, step_r = -1 if c < 0 else 1, -1 if r < 0 else 1
        self.pillar({room.at(c, r)})
        for dc, dr in ((0, 0), (step_c, 0), (0, step_r)):
            x, z = room.at(c + dc, r + dr)
            for y in range(1, HIGH + 1):
                if y >= SPRING or dc or dr:
                    self.set(x, y, z, CREAM if y < SPRING else ARCH if y <= SPRING + 2 else HIGH_PLASTER)

    # --- the doorways ----------------------------------------------------------------------------------------------

    def build_doorways(self):
        """The arched gates: their frame of stone, bars in the round of the arch, an orange light between them."""
        for axis, layers, opening, before, after in DOORWAYS:
            for i, layer in enumerate(layers):
                def at(o):
                    return (layer, o) if axis == "x" else (o, layer)
                side = "south" if axis == "x" else "east"  # where o grows
                for o in range(opening.start - 2, opening.stop + 2):
                    x, z = at(o)
                    jamb = o not in opening
                    if i == 1:
                        for y in range(1, 6):
                            self.set(x, y, z, FLAME if jamb or y == 5 else "air")
                        if not jamb:
                            self.set(x, 4, z, "shroomlight" if o == opening[1] else FLAME)
                        continue
                    if o in (opening.start - 2, opening.stop + 1):
                        if i in (0, 2) and self.get(x, 4, z) is None:
                            self.set(x, 4, z, GATE)
                        continue
                    for y in range(1, 6):
                        self.set(x, y, z, GATE if jamb or y == 5 else "air")
                    if o == opening[1]:
                        self.bars(x, 4, z)
                    elif not jamb:
                        self.stairs(x, 4, z, GATE, OPPOSITE[side] if o < opening[1] else side, "top")
                    else:
                        self.set(x, 5, z, HIGH_PLASTER)  # the arch is round
                for o in opening:
                    x, z = at(o)
                    for y in (1, 2, 3):
                        if i == 0 and before is not None:
                            self.doors.setdefault(("exit", before), []).append((x, y, z))
                        if i == 2 and after is not None:
                            self.doors.setdefault(("entrance", after), []).append((x, y, z))

    # --- what stands in several rooms --------------------------------------------------------------------------------

    def brazier(self, x, z, facing="north"):
        """A block of cream stone, a fire on it."""
        self.set(x, 1, z, "chiseled_sandstone")
        self.fire(x, 2, z, facing)

    def coffin(self, cells, full=True):
        """An open coffin of dark stone, full of bones or not: its rim of stairs, their high side out."""
        x1, x2 = min(x for x, _ in cells), max(x for x, _ in cells)
        z1, z2 = min(z for _, z in cells), max(z for _, z in cells)
        for x, z in cells:
            dx, dz = (x == x2) - (x == x1), (z == z2) - (z == z1)
            if dx and dz:
                facing, other = side_of(dx, 0), side_of(0, dz)
                shape = "inner_left" if LEFT_OF[facing] == other else "inner_right"
                self.stairs(x, 1, z, FRAME, facing, "bottom", shape)
            elif dx or dz:
                self.stairs(x, 1, z, FRAME, side_of(dx, dz))
            elif full:
                self.skull(x, 1, z) if hash01(x, z, 50) < 0.7 else self.bone(x, 1, z, "x")
            else:
                self.web(x, 1, z)

    def column(self, cells, broken=False):
        """A free standing pillar, whole or broken over its base."""
        if not broken:
            self.pillar(cells)
            return
        for (x, z), (facing, shape) in self.ring(cells).items():
            if self.is_empty(x, 1, z):
                self.stairs(x, 1, z, CREAM, facing, "bottom", shape)
        for i, (x, z) in enumerate(sorted(cells)):
            self.set(x, 1, z, CREAM)
            self.set(x, 2, z, "chiseled_red_sandstone")
            if i % 3 == 0:
                self.stairs(x, 3, z, "polished_granite", "west")

    def ruin(self, cells, tops=()):
        """Blocks of a fallen wall, a skull, candles or nothing on them (one letter per cell: s, c, b, .)."""
        for i, (x, z) in enumerate(cells):
            top = tops[i] if i < len(tops) else "."
            if top == ".":
                self.rubble(x, 1, z)
                continue
            self.set(x, 1, z, "cut_sandstone" if hash01(x, z, 51) < 0.5 else CREAM)
            if top == "s":
                self.skull(x, 2, z)
            elif top == "c":
                self.candles(x, 2, z, 3)
            elif top == "b":
                self.bone(x, 2, z, "z")

    def heap(self, x, z, rows):
        """A heap of skulls: rows of digits, 1 a skull on the floor, 2 one on a bone block."""
        for j, row in enumerate(rows):
            for i, high in enumerate(row):
                if high == "." or not self.is_empty(x + i, 1, z + j):
                    continue
                if high == "2":
                    self.bone(x + i, 1, z + j, "x")
                self.skull(x + i, int(high), z + j)

    def bowl(self, x, z):
        """A big dark bowl full of bones."""
        for (bx, bz), (facing, shape) in self.ring({(x, z)}).items():
            self.set(bx, 1, bz, "dofuscraft:ebony_stairs", **stair(facing, "top", shape))
        self.bone(x, 1, z, "x")
        self.skull(x, 2, z)

    def leaning_coffin(self, x, z, facing):
        """A wooden coffin stood up against what is behind it: 2 high, its lid to the room."""
        for y, half in ((1, "lower"), (2, "upper")):
            self.set(x, y, z, COFFIN + "_door", facing=OPPOSITE[facing], half=half, hinge="left", open=False,
                     powered=False)

    # --- the bays ---------------------------------------------------------------------------------------------------

    def build_bays(self):
        for room in ROOMS.values():
            for wall in room.walls.values():
                for kind, u1, u2 in wall.bays:
                    getattr(self, "bay_" + kind)(wall, u1, u2)

    def bay_plain(self, wall, u1, u2):
        if u2 - u1 >= 5:
            x, z = wall.at(u1, 1)
            self.web(x, 7, z)

    def bay_gate(self, wall, u1, u2):
        """The gate itself is made with the doorways; stones at the foot of the pillars."""
        for u in (u1, u2):
            x, z = wall.at(u, 1)
            self.web(x, 7, z) if hash01(x, z, 52) < 0.5 else None

    def bay_shelves(self, wall, u1, u2):
        """A niche with its shelves in the plaster, skulls, bones and jars on them."""
        width = u2 - u1 + 1
        levels = 3 if wall.room.number == 4 else 2
        if width >= 11:
            self.niche(wall, u1 + 2, 3, levels)
            self.niche(wall, u2 - 4, 3, levels)
        else:
            wide = max(3, min(5, width - 4))
            self.niche(wall, u1 + (width - wide) // 2, wide, levels)

    def niche(self, wall, first, wide, levels):
        bottoms = (2, 4) if levels == 2 else (1, 3, 5)
        for u in range(first, first + wide):
            x, z = wall.at(u, 3)
            bx, bz = wall.at(u, 4)
            for y in range(bottoms[0], bottoms[-1] + 1):
                self.set(bx, y, bz, DARK)
                if y in bottoms:
                    self.set(x, y, z, "air")
                else:
                    self.slab(x, y, z, CREAM, "top")
            for y in bottoms:
                self.on_shelf(x, y, z, wall, hash01(x * 7 + y, z, 53))

    def on_shelf(self, x, y, z, wall, roll):
        if roll < 0.42:
            self.skull(x, y, z, wall.into)
        elif roll < 0.54:
            self.pot(x, y, z, wall.into)
        elif roll < 0.7:
            self.shelf(x, y, z, wall.into, pick((("bone", "skeleton_skull", "bone"), ("bone", "bone", None),
                                                 ("skeleton_skull", None, "bone")), hash01(x, z + y, 54)))
        elif roll < 0.8:
            self.web(x, y, z)
        elif roll < 0.86:
            self.bone(x, y, z, "x" if wall.out in ("north", "south") else "z")

    def ledge(self, wall, u1, u2, fence=True, d=2, gaps=0.0):
        """The broken low wall of a bay, its iron fence on it."""
        for u in range(u1, u2 + 1):
            x, z = wall.at(u, d)
            if not self.is_empty(x, 1, z) or hash01(x, z, 55) < gaps:
                continue
            if fence and hash01(x, z, 56) < 0.85:
                self.set(x, 1, z, "cut_sandstone" if hash01(x, z, 57) < 0.4 else CREAM)
                self.bars(x, 2, z)
            else:
                self.rubble(x, 1, z, hash01(x, z, 58) * 0.6)

    def bay_graves(self, wall, u1, u2):
        """Room 1: the graves in the dark behind its big arches, old coffins of stone, bones, a broken wall before."""
        self.ledge(wall, u1, u2, fence=False, gaps=0.12)
        index = u1 // 10
        for k in (0, 1, 2):
            for d in (4, 5):
                x, z = wall.at(u1 + 2 + k + (index == 1), d)
                self.set(x, 1, z, FRAME)
                if index == 1 and k == 2:
                    self.skull(x, 2, z, wall.into)
                else:
                    self.slab(x, 2, z, FRAME)
        for u, d in ((u1, 3), (u2 - 1, 4), (u2, 5)):
            x, z = wall.at(u, d)
            if self.is_empty(x, 1, z):
                self.skull(x, 1, z)
        for u, d, y in ((u1, 3, 7), (u2, 3, 6), (u1, 5, 5), (u2 - 2, 5, 7), (u1, 2, 6)):
            x, z = wall.at(u, d)
            self.web(x, y, z)
        if u2 + 2 < wall.length:
            # an older pillar behind those of the front
            x, z = wall.at(u2 + 1, 5)
            self.pillar({(x, z)}, 4)
            self.set(x, 4, z, "red_terracotta")
            self.stairs(x, 5, z, "polished_granite", wall.out)

    def bay_coffin(self, wall, u1, u2):
        """Room 2: a coffin stood up against the wall, a niche, a fence before."""
        self.niche(wall, u1 + 3, 4, 2)
        x, z = wall.at(u1 + 1, 2)
        self.leaning_coffin(x, z, wall.into)
        self.ledge(wall, u1 + 3, u2, d=1)
        for u in range(u1 + 3, u2 + 1):
            x, z = wall.at(u, 2)
            if hash01(x, z, 59) < 0.4:
                self.skull(x, 1, z)

    def bay_grave(self, wall, u1, u2):
        """Room 2: a grave dug in the earth, its stones around, skulls in it, a niche over it."""
        self.niche(wall, u1 + 2, 4, 2)
        for u in range(u1, u2 + 1):
            for d in (0, 1, 2):
                x, z = wall.at(u, d)
                self.set(x, 0, z, EARTH if hash01(x, z, 60) < 0.75 else "packed_mud")
                if d and self.is_empty(x, 1, z) and u1 + 1 < u < u2:
                    roll = hash01(x, z, 61)
                    if roll < 0.35:
                        self.rubble(x, 1, z, roll)
                    elif roll < 0.6:
                        self.skull(x, 1, z)

    def bay_bones(self, wall, u1, u2):
        """Room 3: a skeleton behind a fence, a round niche with a skull over it."""
        x, z = wall.at((u1 + u2) // 2, 3)
        bx, bz = wall.at((u1 + u2) // 2, 4)
        self.set(x, 4, z, "air")
        self.set(bx, 4, bz, DARK)
        self.skull(x, 4, z, wall.into)
        self.ledge(wall, u1, u2, d=1)
        axis = "z" if wall.out in ("east", "west") else "x"
        for u, part in ((u1 + 2, "skull"), (u1 + 3, "bone"), (u1 + 4, "bone"), (u1 + 6, "skull")):
            x, z = wall.at(u, 2)
            self.skull(x, 1, z, wall.into) if part == "skull" else self.bone(x, 1, z, axis)
        for u in range(u1, u2 + 1):
            x, z = wall.at(u, 2)
            self.set(x, 0, z, EARTH)

    def bay_bottles(self, wall, u1, u2):
        """Room 3: jars and vials on a low wall, a fence on both sides."""
        self.niche(wall, u1 + 3, 3, 2)
        self.ledge(wall, u1, u2, d=1)
        for u in range(u1, u2 + 1):
            x, z = wall.at(u, 2)
            self.set(x, 1, z, "cut_sandstone")
            roll = (u - u1) % 5
            if roll == 0:
                self.pot(x, 2, z, wall.into)
            elif roll == 1:
                self.set(x, 2, z, "blue_candle", candles=2, lit=False, waterlogged=False)
            elif roll == 2:
                self.skull(x, 2, z, wall.into)
            elif roll == 3:
                self.set(x, 2, z, "red_candle", candles=1, lit=False, waterlogged=False)
            else:
                self.candles(x, 2, z, 2)

    def bay_altar(self, wall, u1, u2):
        """Room 3: a step of earth in the corner, a giant skull on its pedestal, jars, candles, a garland of bones."""
        room = wall.room
        for c in range(0, 8):
            for r in range(-2, 2):
                x, z = room.at(c, r)
                if not self.is_empty(x, 1, z):
                    continue
                if c == 7 or r == 1:
                    self.slab(x, 1, z, FRAME)
                else:
                    self.set(x, 1, z, "packed_mud" if hash01(x, z, 62) < 0.7 else FRAME)
        self.giant_skull(wall, 5)
        for c, r in ((1, -2), (2, -2)):
            x, z = room.at(c, r)
            self.pot(x, 2, z, wall.into)
        for c, r, count in ((0, 0, 4), (1, 0, 3), (7, -1, 4), (7, -2, 3)):
            x, z = room.at(c, r)
            self.set(x, 1, z, "packed_mud")
            self.candles(x, 2, z, count)
        for c, r in ((2, 0), (3, -1), (6, 0)):
            x, z = room.at(c, r)
            self.skull(x, 2, z)
        # the garland: a chain from a pillar to the other, skulls on it
        axis = "x" if wall.out in ("north", "south") else "z"
        for u, y in ((0, 6), (1, 5), (7, 5), (8, 6)):
            x, z = wall.at(u, 2)
            if self.is_empty(x, y, z):
                self.set(x, y, z, "iron_chain", axis=axis, waterlogged=False)
        for u in (2, 8):
            x, z = wall.at(u, 2)
            if self.is_empty(x, 4, z):
                self.wall_skull(x, 4, z, wall.into)

    def giant_skull(self, wall, u):
        """A skull 3 wide on a pedestal against the wall, seen from the room."""
        a = wall.along
        for y in (2,):
            x, z = wall.at(u, 1)
            self.set(x, y, z, "polished_andesite")
        for k in (-1, 0, 1):
            for d in (1, 2):
                x, z = wall.at(u + k, d)
                back = a if k < 0 else OPPOSITE[a]
                if k:
                    self.stairs(x, 3, z, CREAM, back, "top")
                    self.set(x, 4, z, "black_terracotta" if d == 1 else CREAM)
                    self.stairs(x, 5, z, CREAM, back)
                else:
                    self.set(x, 3, z, "chiseled_sandstone")
                    self.set(x, 4, z, CREAM)
                    self.set(x, 5, z, CREAM)

    def bay_dark(self, wall, u1, u2):
        """Room 4: the dark end of the room behind its fences, skulls in heaps, urns, broken stones."""
        self.ledge(wall, u1, u2, d=2)
        second = u1 > 0
        for u in range(u1, u2 + 1):
            for d in range(3, DEEP + 1):
                x, z = wall.at(u, d)
                roll = hash01(x, z, 63)
                if roll < 0.22:
                    self.skull(x, 1, z)
                elif roll < 0.3:
                    self.rubble(x, 1, z)
                elif roll < 0.36 or second and roll < 0.46:
                    self.pot(x, 1, z, wall.into)
                elif roll > 0.94:
                    self.bone(x, 1, z, "x")
        for u, d, y in ((u1, 3, 6), (u1 + 4, 4, 6), (u2, 5, 5), (u2 - 1, 3, 6)):
            x, z = wall.at(u, d)
            self.web(x, y, z)

    def bay_walled(self, wall, u1, u2):
        """Room 5: the other gate, closed for ever: its bars, the orange light of a wall right behind."""
        middle = (u1 + u2) // 2
        side = wall.along
        for u in range(middle - 2, middle + 3):
            jamb = abs(u - middle) == 2
            x, z = wall.at(u, 3)
            for y in range(1, 6):
                self.set(x, y, z, GATE if jamb or y == 5 else "iron_bars")
            if jamb:
                self.set(x, 5, z, HIGH_PLASTER)
            elif u != middle:
                self.stairs(x, 4, z, GATE, OPPOSITE[side] if u < middle else side, "top")
            for y in range(0, 6):
                x, z = wall.at(u, 4)
                self.set(x, y, z, FLAME if jamb or y in (0, 5) else "light", **({} if jamb or y in (0, 5) else
                                                                           {"level": 9, "waterlogged": False}))
                x, z = wall.at(u, 5)
                self.set(x, y, z, "shroomlight" if y in (2, 3) and abs(u - middle) < 2 else FLAME)

    def bay_webs(self, wall, u1, u2):
        """Room 5: a dark bay hung with webs, behind stones too high to jump on."""
        for u in range(u1, u2 + 1):
            x, z = wall.at(u, 2)
            if self.is_empty(x, 1, z):
                self.set(x, 1, z, "cut_sandstone" if hash01(x, z, 64) < 0.4 else CREAM)
                self.slab(x, 2, z, CREAM) if hash01(x, z, 65) < 0.7 else self.set(x, 2, z, CREAM)
            for y in range(3, 8):
                if hash01(x * 3 + y, z, 66) < 0.16 + 0.12 * (y - 3):
                    self.web(x, y, z)
            for d in range(3, DEEP + 1):
                x, z = wall.at(u, d)
                for y in range(1, DARK_HIGH + 1):
                    if hash01(x * 5 + y, z, 67) < 0.06 + 0.04 * y:
                        self.web(x, y, z)
                if hash01(x, z, 68) < 0.2:
                    self.skull(x, 1, z) if self.is_empty(x, 1, z) else None

    def bay_arms(self, wall, u1, u2):
        """Room 5: a shield and two swords on the wall, stones and a skeleton under them."""
        middle = (u1 + u2) // 2
        for u, items in ((middle - 1, (None, "shield", None)), (middle + 1, ("iron_sword", None, "golden_sword"))):
            x, z = wall.at(u, 2)
            self.shelf(x, 3, z, wall.into, items)

    def bay_bowl(self, wall, u1, u2):
        """Room 5: a bowl of bones on broken slabs, a skeleton, candles."""
        for u in range(u1, u2 + 1):
            for d in (1, 2):
                x, z = wall.at(u, d)
                if self.is_empty(x, 1, z):
                    self.set(x, 1, z, "cut_sandstone" if hash01(x, z, 69) < 0.4 else CREAM)
        x, z = wall.at(u1 + 3, 1)
        self.candles(x, 2, z, 4)
        x, z = wall.at(u1 + 2, 1)
        self.candles(x, 2, z, 3)
        x, z = wall.at(u1 + 5, 2)
        self.skull(x, 2, z, wall.into)
        x, z = wall.at(u1 + 6, 1)
        self.bone(x, 2, z, "z")

    # --- the rooms ---------------------------------------------------------------------------------------------------

    def cells(self, number, c1, c2, r1, r2):
        """Cells of a room given by its columns and rows."""
        return {ROOMS[number].at(c, r) for c in range(c1, c2 + 1) for r in range(r1, r2 + 1)}

    def torches(self, number, spots):
        """Torches on the pillars: (wall, index of the pillar)."""
        for name, index in spots:
            wall = ROOMS[number].walls[name]
            x, z = wall.at(wall.pillars[index], 0)
            self.set(x, 3, z, "wall_torch", facing=wall.into)

    def build_room_1(self):
        """Premiere salle: a brazier and a coffin full of bones in its middle, a broken pillar, a whole one, a bowl."""
        room = ROOMS[1]
        self.brazier(*room.at(9, 9))
        for c, r in ((8, 9), (9, 10)):
            x, z = room.at(c, r)
            self.slab(x, 1, z, CREAM)
        self.coffin(self.cells(1, 8, 10, 5, 8))
        self.skull(*self.low(room.at(10, 10)), "south")
        self.column({room.at(5, 15)}, broken=True)
        self.column({room.at(13, 15)})
        for c, r in ((4, 17), (5, 17)):
            x, z = room.at(c, r)
            self.set(x, 1, z, CREAM)
            self.skull(x, 2, z)
        self.bowl(*room.at(15, 4))
        self.candles(*self.low(room.at(17, 2)), 3)
        # the iron lid of a well in the paving
        x, z = room.at(3, 2)
        self.set(x, 0, z, "iron_trapdoor", facing="north", half="top", open=False, powered=False, waterlogged=False)
        # a wooden coffin stood against the first pillar, a skull with two candles by it
        self.leaning_coffin(*room.at(0, 7), room.side["right"])
        x, z = room.at(0, 12)
        self.candles(x, 1, z, 2)
        self.torches(1, [("right", 0), ("bottom", 0)])

    @staticmethod
    def over(cell, y):
        return cell[0], y, cell[1]

    def low(self, cell):
        """The cell on the floor there."""
        return self.over(cell, 1)

    def build_room_2(self):
        """Deuxieme salle: the pit of skulls, the statue of a skeleton in its hood, a tomb half open, a brazier."""
        room = ROOMS[2]
        c1, c2, r1, r2 = PIT
        for c in range(c1, c2 + 1):
            for r in range(r1, r2 + 1):
                x, z = room.at(c, r)
                self.set(x, 0, z, "air")
                self.set(x, BASE, z, "dirt")
                self.set(x, -2, z, "bone_block", axis="x" if hash01(x, z, 70) < 0.5 else "z")
                if (c, r) in ((c2, r2), (c2 - 1, r2)):
                    self.set(x, -1, z, CREAM)  # the stones one climbs out by
                else:
                    self.skull(x, -1, z)
                if (c - c1, r - r1) in ((1, 1), (4, 1), (1, 4), (4, 4)):
                    self.set(x, 0, z, "light", level=13, waterlogged=False)
        for c in range(c1 - 1, c2 + 2):
            for r in range(r1 - 1, r2 + 2):
                x, z = room.at(c, r)
                if not (c1 <= c <= c2 and r1 <= r <= r2):
                    for y in (-1, -2):
                        self.set(x, y, z, FRAME)
                    if self.get(x, 0, z) in (EARTH, "packed_mud"):
                        self.set(x, 0, z, CREAM)
        self.brazier(*room.at(12, 7))
        # the tomb: its slab pushed aside
        self.coffin(self.cells(2, 14, 16, 5, 8), full=False)
        for c, r in ((15, 5), (16, 5), (17, 5), (15, 6), (16, 6), (17, 6), (15, 7), (16, 7)):
            x, z = room.at(c, r)
            self.slab(x, 2, z, CREAM)
        self.statue(room, 15, 3)
        for c, r, sherd in ((3, 10, "skull"), (13, 4, None), (9, 16, "mourner")):
            x, z = room.at(c, r)
            self.pot(x, 1, z, room.side["down"], sherd)
        for c, r, count in ((1, 0, 4), (0, 1, 3), (2, 0, 2), (8, 0, 4), (9, 0, 3), (24, 12, 4), (25, 11, 3)):
            self.candles(*self.low(room.at(c, r)), count)
        for c, r in ((0, 8), (0, 9), (18, 0), (25, 6), (25, 7), (24, 7), (17, 17), (18, 17)):
            x, z = room.at(c, r)
            if self.is_empty(x, 1, z):
                self.rubble(x, 1, z)
        self.heap(*room.at(25, 17), ["1"])
        self.torches(2, [("right", 0), ("bottom", 1)])

    def statue(self, room, c, r):
        """A skeleton in its hood, of cream stone, on two steps: it looks down the room."""
        front, left = room.side["down"], room.side["left"]
        for dc in (-1, 0, 1):
            x, z = room.at(c + dc, r)
            if dc == 0:
                self.set(x, 1, z, "chiseled_sandstone")
                self.set(x, 2, z, "sandstone_wall")
                self.set(x, 3, z, "bone_block", axis="y")
                self.skull(x, 4, z, front)
            else:
                self.stairs(x, 1, z, CREAM, left if dc > 0 else OPPOSITE[left])
                self.set(x, 3, z, "sandstone_wall")
        x, z = room.at(c, r - 1)
        self.set(x, 1, z, CREAM)
        self.set(x, 2, z, CREAM)
        self.set(x, 3, z, CREAM)
        self.set(x, 4, z, CREAM)
        self.stairs(x, 5, z, CREAM, front)
        self.slab(*self.over(room.at(c, r), 5), CREAM)

    def build_room_3(self):
        """Troisieme salle: the brazier, the altar of the corner, low broken walls, a coffin of bones, a pillar."""
        room = ROOMS[3]
        self.brazier(*room.at(8, 6))
        for c, r in ((8, 7), (9, 7)):
            x, z = room.at(c, r)
            self.rubble(x, 1, z, 0.4)
        self.ruin([room.at(c, 15) for c in range(4, 10)], "b.s.c.")
        self.ruin([room.at(c, 14) for c in (4, 5, 8, 9)], "ss..")
        self.ruin([room.at(c, 23) for c in range(7, 11)], ".c..")
        self.coffin(self.cells(3, 13, 15, 13, 16))
        self.column({room.at(18, 13)})
        self.column({room.at(18, 18)}, broken=True)
        self.ruin([room.at(c, 17) for c in (13, 14)], "..")
        self.skull(*self.low(room.at(15, 18)))
        for r in (8, 9):
            x, z = room.at(0, r)
            self.pot(x, 1, z, room.side["right"], "skull" if r == 9 else None)
        for c, r, count in ((0, 4, 4), (0, 5, 3), (1, 19, 4), (0, 20, 3)):
            self.candles(*self.low(room.at(c, r)), count)
        x, z = room.at(6, 26)
        self.set(x, 0, z, "iron_trapdoor", facing="north", half="top", open=False, powered=False, waterlogged=False)
        self.torches(3, [("right", 1), ("left", 1)])

    def build_room_4(self):
        """Quatrieme salle: a fire in a broken statue, a low tomb, a skull over the gate, heaps of skulls, a bowl."""
        room = ROOMS[4]
        self.brazier(*room.at(13, 9))
        self.ruin([room.at(c, 8) for c in (12, 13, 14)] + [room.at(13, 7), room.at(14, 7)], ".s.b.")
        self.ruin([room.at(4, 7), room.at(5, 7), room.at(5, 6)], "...")
        self.set(*self.low(room.at(4, 7)), CREAM)
        # the low tomb on its step, a candle on it
        for c in range(6, 10):
            for r in range(18, 24):
                x, z = room.at(c, r)
                self.slab(x, 1, z, CREAM)
        self.low_tomb(self.cells(4, 7, 8, 19, 22))
        x, z = room.at(9, 18)
        self.set(x, 1, z, CREAM)
        self.candles(x, 2, z, 1)
        self.column({room.at(18, 17)}, broken=True)
        self.coffin(self.cells(4, 17, 19, 20, 23), full=False)
        for c, r in ((18, 20), (19, 20), (18, 21), (19, 21)):
            x, z = room.at(c, r)
            self.slab(x, 2, z, CREAM)
        # the skull over the gate, those at the foot of the pillar
        wall = room.walls["left"]
        x, z = wall.at(15, 2)
        self.wall_skull(x, 6, z, wall.into)
        for c, r in ((0, 20), (0, 21), (1, 20), (0, 8), (21, 0)):
            x, z = room.at(c, r)
            if self.is_empty(x, 1, z):
                self.skull(x, 1, z)
        self.bowl(*room.at(19, 1))
        for c, r, count in ((10, 0, 4), (11, 0, 3), (21, 10, 4), (20, 27, 3)):
            self.candles(*self.low(room.at(c, r)), count)
        self.torches(4, [("left", 0), ("right", 1), ("bottom", 0)])

    def low_tomb(self, cells):
        """A low stone tomb: its carved side, its slab."""
        for x, z in cells:
            self.set(x, 1, z, "chiseled_sandstone")
            self.slab(x, 2, z, FRAME)

    def build_room_5(self):
        """La Tombe de Kardorim: three sarcophagi, his in the middle, open; flat and open all around them."""
        room = ROOMS[5]
        (c1, c2, r1, r2), *others = TOMBS
        for tomb in others:
            self.sarcophagus(room, *tomb)
        # his: wider, longer, its lid pushed toward its head, webs in it, the brazier at its foot
        for c in range(c1, c2 + 1):
            for r in range(r1, r2 + 1):
                x, z = room.at(c, r)
                rim = c in (c1, c2) or r in (r1, r2)
                self.set(x, 1, z, CREAM if rim else DARK)
                if rim:
                    self.set(x, 2, z, "chiseled_sandstone")
                elif r > r1 + 5:
                    self.set(x, 2, z, "air")
                else:
                    self.set(x, 2, z, CREAM)
        for c, r in ((c1 + 1, r2 - 1), (c2 - 1, r1 + 6)):
            x, z = room.at(c, r)
            self.web(x, 2, z)
        for c in range(c1, c2 + 1):
            for r in range(r1, r1 + 7):
                x, z = room.at(c, r)
                self.slab(x, 3, z, LID)
        self.figure(room, (c1 + c2) // 2, r1, 3, 7)
        x, z = room.at((c1 + c2) // 2, r2 + 1)
        self.brazier(x, z, room.side["down"])
        for c in (c1 + 1, c2 - 1):
            self.slab(*self.low(room.at(c, r2 + 1)), CREAM)
        # the torch of the pillar by the gate, big, on a stone of it
        wall = room.walls["left"]
        x, z = wall.at(wall.pillars[0], 0)
        self.stairs(x, 3, z, CREAM, wall.out, "top")
        self.fire(x, 4, z, wall.into)
        self.torches(5, [("top", 0), ("right", 1), ("bottom", 0), ("bottom", 1)])
        for c, r, count in ((0, 18, 3),):
            self.candles(*self.low(room.at(c, r)), count)

    def sarcophagus(self, room, c1, c2, r1, r2):
        """A sarcophagus of cream stone with a carved band, its lid darker, somebody lying on it."""
        for c in range(c1, c2 + 1):
            for r in range(r1, r2 + 1):
                x, z = room.at(c, r)
                self.set(x, 1, z, "chiseled_sandstone")
                self.slab(x, 2, z, LID)
        self.figure(room, (c1 + c2) // 2, r1, 2, r2 - r1 + 1)

    def figure(self, room, c, r, y, long):
        """Somebody lying on a lid, 3 wide, carved in the stone: the skull in its hood, the arms, the legs, the feet."""
        up, down = room.side["up"], room.side["down"]
        toward = {-1: room.side["right"], 1: room.side["left"]}
        for side in (-1, 0, 1):
            # the hood goes round over the head
            x, z = room.at(c + side, r)
            self.set(x, y, z, CREAM)
            if side:
                self.stairs(x, y + 1, z, CREAM, toward[side])
            else:
                self.set(x, y + 1, z, CREAM)
            for i in range(1, long):
                x, z = room.at(c + side, r + i)
                if i == long - 1 and not side:
                    self.stairs(x, y, z, CREAM, up)  # the feet
                elif not side:
                    self.set(x, y, z, CREAM)
                elif i < 3:
                    self.stairs(x, y, z, CREAM, toward[side])
        x, z = room.at(c, r + 1)
        self.skull(x, y + 1, z, down)
        x, z = room.at(c, r + 2)
        self.slab(x, y + 1, z, CREAM)  # the hands on the chest

    # --- the sas, the way out ----------------------------------------------------------------------------------------

    def build_passage(self):
        """The way out: a low passage in the earth, held by arches of brick, candles and skulls in holes."""
        x1, x2, z1, z2 = PASSAGE
        for x in range(x1, x2 + 1):
            for z in (z1 - 1, z2 + 1):
                for y in (1, 2, 3, 4):
                    self.set(x, y, z, "sandstone" if noise(x, y * 3 + z, 2.5, 80) > 0.5 else "packed_mud")
            if x % 5 == 1 and x > x1:
                for z, facing in ((z1, "north"), (z2, "south")):
                    self.stairs(x, 4, z, ARCH, facing, "top")
                self.slab(x, 4, (z1 + z2) // 2, ARCH, "top")
                for z in (z1 - 1, z2 + 1):
                    for y in (1, 2, 3):
                        self.set(x, y, z, CREAM if y == 1 else "red_terracotta" if y == 2 else "chiseled_sandstone")
                    self.set(x, 4, z, ARCH)
            elif x % 5 == 3:
                side = z1 - 1 if x % 2 else z2 + 1
                self.set(x, 2, side, "air")
                self.candles(x, 2, side, 4)
                other = z2 + 1 if x % 2 else z1 - 1
                self.set(x, 2, other, "air")
                self.skull(x, 2, other, "south" if other < z1 else "north")

    # --- the chapel ---------------------------------------------------------------------------------------------------

    def build_chapel(self):
        """
        The chapel in front of the hill, the sas in it: its barrel roof goes from side to side (along z) between two big
        arches, its front is open between two pillars on a wall painted with flames, its door in the middle.
        """
        z0 = DOOR_Z
        middle, spring = 6.0, 6  # of the arches: x -1 to 12, their inside 10 wide
        for x in range(1, 13):
            for z in range(z0 - 5, z0 + 6):
                for y in range(1, SAS_HIGH + 2):
                    if self.place.get((x, z)) in ("sas", "porch") and y <= self.high[(x, z)]:
                        continue
                    if self.place.get((x, z)) == "door" and y <= 5:
                        continue
                    u, outside = (z, x == 1) if x in (1, 2, 12) else (x, z in (z0 - 5, z0 + 5))
                    self.set(x, y, z, self.chapel_wall(u, y, outside))
        # the beam of the front, from a pillar to the other, the roof comes down on it
        for z in range(z0 - 5, z0 + 6):
            self.set(0, 5, z, "cut_sandstone")
            self.set(0, 6, z, CREAM)
        for cells in [rect(x, x + 1, z, z + 1) for x in (-1, 11) for z in (z0 - 7, z0 + 6)]:
            self.pillar(cells)
            for x, z in cells:
                self.set(x, 5, z, CREAM)
            self.kept |= set(self.ring(cells)) | cells

        def inside(x, y, half, rise):
            return ((x - middle) / half) ** 2 + ((y - spring) / rise) ** 2 <= 1

        def quarters(x, y, test):
            return [test(x + dx, y + dy) for dy in (0.25, 0.75) for dx in (0.25, 0.75)]

        for x in range(-1, 13):
            for y in range(spring, 13):
                ring = quarters(x, y, lambda a, b: inside(a, b, 7.0, 5.6) and not inside(a, b, 5.0, 3.6))
                stone = self.voussoir((x + 0.5 - middle) / 7.0, (y + 0.5 - spring) / 5.6)
                if any(ring):
                    for z in (z0 - 7, z0 - 6, z0 + 6, z0 + 7):
                        self.cut(x, y, z, stone, ring, "east")
                roof = quarters(x, y, lambda a, b: inside(a, b, 6.2, 4.7))
                for z in range(z0 - 5, z0 + 6):
                    if all(roof) and all(quarters(x, y + 1, lambda a, b: inside(a, b, 6.2, 4.7))):
                        self.set(x, y, z, VAULT if z not in (z0 - 5, z0 + 5) else HIGH_PLASTER)
                    elif any(roof) and x >= 0:
                        self.cut(x, y, z, self.scale(x, y, z), roof, "east")
        for z in (z0 - 7, z0 + 6):
            for far in (-0.86, -0.42, 0.42, 0.86):
                x = math.floor(middle + far * 7.0)
                y = math.floor(spring + 5.6 * math.sqrt(1 - far * far) + 0.3)
                for dz in (0, 1):
                    self.set(x, y - 1, z + dz, ARCH)
                self.set(x, y, z + (1 if z > z0 else 0), "sandstone_wall")
        self.shutter(middle, z0 + 5)
        self.sas()
        # the flames of the front
        for z in (z0 - 6, z0 + 6):
            self.set(-2, 3, z, "wall_torch", facing="west")
        self.kept |= rect(-2, 13, z0 - 8, z0 + 8)

    def chapel_wall(self, u, y, outside):
        """The plaster of the chapel: flames painted on it, golden at their heart."""
        flame = {-5: 4, -4: 2, -3: 3, -2: 1, 2: 2, 3: 4, 4: 1, 5: 3}.get(u - DOOR_Z, 0) if outside else (2, 1, 3)[u % 3]
        return HIGH_PLASTER if y > flame else FLAME if y == flame else LOW_PLASTER

    def scale(self, x, y, z):
        """The scales of the roof, in staggered rows of two browns."""
        return "dofuscraft:elm_planks" if (z // 2 + x) % 3 else "dofuscraft:walnut_planks"

    def shutter(self, middle, z):
        """The round wooden shutter of its side, under the arch, its golden vine."""
        for x in range(1, 11):
            for y in range(1, 10):
                if self.get(x, y, z) is None:
                    continue
                away = math.hypot(x + 0.5 - middle, y - 3.0)
                if away <= 3.4:
                    self.set(x, y, z, "dofuscraft:oak_planks" if x % 3 else "dofuscraft:stripped_oak_log",
                             **({} if x % 3 else {"axis": "y"}))
                elif y >= 5 or away > 4.4:
                    self.set(x, y, z, HIGH_PLASTER if hash01(x, y, 90) < 0.7 else CREAM)
                else:
                    self.set(x, y, z, "cut_sandstone")
        # the vine, from the ground to the top of the shutter, curling
        for x, y in ((2, 1), (2, 2), (3, 2), (3, 3), (3, 4), (4, 4), (4, 5), (5, 5), (6, 5), (6, 6), (7, 6), (8, 6),
                     (8, 5), (5, 3), (5, 4), (6, 3)):
            self.set(x, y, z + 1, VINE)

    def sas(self):
        """Inside: niches of skulls on both sides, jars and candles in the corners."""
        x1, x2, z1, z2 = SAS
        for z, facing in ((z1 - 1, "south"), (z2 + 1, "north")):
            for x in (6, 7, 8):
                for y in (2, 3):
                    self.set(x, y, z, "air")
                self.skull(x, 2, z, facing) if x != 7 else self.candles(x, 2, z, 4)
        for x, z in ((x1, z1), (x1, z2)):
            self.pot(x, 1, z, "east", "skull" if z == z1 else None)
        for x, z, count in ((x2, z1, 4), (x2, z2, 4), (x2 - 1, z1, 3)):
            self.candles(x, 1, z, count)
        self.web(x1, SAS_HIGH, z1)
        self.web(x2, SAS_HIGH, z2)

    def build_court(self):
        """In front of the chapel: its fences, the pillars standing free, the broken coffins, stones, the portico."""
        z0 = DOOR_Z
        # the paving, lost in the grass, its carved slabs
        for x in range(X_MIN, 1):
            for z in range(z0 - 4, z0 + 5):
                away = abs(z - z0)
                if noise(x, z, 3, 91) < 0.78 - 0.11 * away or x >= -1 and away <= 4:
                    roll = hash01(x // 2, z // 2, 92)
                    carved = -16 <= x <= -11 and (x + z) % 3 != 1 and away <= 3
                    self.set(x, 0, z, "chiseled_sandstone" if carved and roll < 0.35 else "sulfur_bricks"
                             if roll < 0.25 else "polished_sulfur" if roll < 0.45 else "sandstone"
                             if roll < 0.7 else CREAM)
                    self.kept.add((x, z))
        # the two fences of the way in, from the pillars of the front to those standing free
        for z in (z0 - 6, z0 + 6):
            for x in range(-9, -2):
                if hash01(x, z, 93) < 0.85:
                    self.bars(x, 1, z)
                self.kept.add((x, z))
        north = {(x, z) for x in (-12, -11) for z in (z0 - 6, z0 - 5)}
        self.pillar(north, 5)
        for x, z in north:
            self.fire(x, 6, z)
        south = {(x, z) for x in (-12, -11) for z in (z0 + 5, z0 + 6)}
        self.column(south, broken=True)
        self.kept |= north | south | set(self.ring(north)) | set(self.ring(south))
        # the portico, beside the chapel
        for zp in (z0 + 11, z0 + 15):
            cells = {(x, z) for x in (7, 8) for z in (zp, zp + 1)}
            self.pillar(cells)
            self.kept |= cells | set(self.ring(cells))
        for x in range(6, 10):
            for z in range(z0 + 10, z0 + 18):
                edge = x in (6, 9) or z in (z0 + 10, z0 + 17)
                self.set(x, 5, z, "red_terracotta" if edge else CREAM)
                if not edge and z - z0 in (11, 12, 15, 16):
                    self.set(x, 6, z, "chiseled_sandstone")
                    self.slab(x, 7, z, CREAM)
                else:
                    self.slab(x, 6, z, CREAM)
        # stones fallen at the corner of the chapel
        for x, z, high in ((-2, 20, 1), (-1, 20, 2), (0, 20, 1), (-1, 21, 1), (0, 21, 2), (1, 21, 1), (-3, 19, 1),
                           (2, 20, 1), (-2, 22, 1), (4, 19, 1), (-13, 4, 1), (-14, 5, 1), (-13, 16, 1)):
            for y in range(1, high):
                self.set(x, y, z, CREAM)
            self.rubble(x, high, z)
            self.kept.add((x, z))
        self.broken_coffins(-15, -4)

    def broken_coffins(self, x0, z0):
        """A heap of old wooden coffins, broken, a skull and a web in it."""
        wood = COFFIN + "_planks"
        art = {1: ["PPP..s.",
                   "PePnPP.",
                   ".PPP.P.",
                   "wPsPPe.",
                   "..P.PP."],
               2: [".......",
                   "sPP....",
                   ".PnTe..",
                   "..PP...",
                   "......."],
               3: [".......",
                   ".S.....",
                   "..T....",
                   ".......",
                   "......."]}
        for y, rows in art.items():
            for j, row in enumerate(rows):
                for i, kind in enumerate(row):
                    x, z = x0 + i, z0 + j
                    if kind == "P":
                        self.set(x, y, z, wood if hash01(x + y, z, 94) < 0.7 else COFFIN + "_log",
                                 **({} if hash01(x + y, z, 94) < 0.7 else {"axis": "x"}))
                    elif kind in "nsew" and kind != "w" or kind == "w":
                        facing = {"n": "north", "s": "south", "e": "east", "w": "west"}[kind]
                        self.stairs(x, y, z, wood, facing)
                    elif kind == "T":
                        self.set(x, y, z, COFFIN + "_trapdoor", facing="north", half="bottom", open=True, powered=False,
                                 waterlogged=False)
                    elif kind == "S":
                        self.skull(x, y, z, "west")
                    if kind != ".":
                        self.kept.add((x, z))

    # --- the land ----------------------------------------------------------------------------------------------------

    def rock(self, x, y, z):
        """The ochre rock, in beds."""
        n = noise(x + z * 0.6, y * 2.6, 6, 100) + (hash01(x * 3 + y, z, 101) - 0.5) * 0.12
        beds = ("packed_mud", "coarse_dirt", LOW_PLASTER, LOW_PLASTER, "sulfur", "packed_mud")
        return pick(beds, max(0.0, (n - 0.2) * 1.5))

    def ground(self, x, z, rim):
        """The ground of dry grass: golden, earth showing, greener at its rim."""
        roll = hash01(x, z, 103)
        n, m = noise(x, z, 6, 102) + (roll - 0.5) * 0.16, noise(x, z, 3, 107) + (roll - 0.5) * 0.2
        if roll * 0.6 + noise(x, z, 4, 106) * 0.4 < rim * 0.9:
            return "grass_block"
        if n > 0.68:
            return "coarse_dirt" if m < 0.6 else "rooted_dirt"
        return "podzol" if m > 0.7 else "dirt_path"

    def build_land(self):
        """The skin of the hill: its golden grass, its rock where it is steep; what is under it."""
        for (x, z), top in self.hill.items():
            around = [self.hill.get((x + dx, z + dz), 0) for dx, dz in SIDES.values()]
            steep = top - min(around) >= 3
            rim = 1 - min(1.0, min(x - X_MIN, X_MAX - x, z - Z_MIN, Z_MAX - z) / 7.0)
            for y in range(0, top + 1):
                bare = y > min(around)
                if self.get(x, y, z) == MASS or bare and self.get(x, y, z) == VAULT:
                    if y == top and not (steep and noise(x, z, 3, 104) > 0.45):
                        self.lay(x, y, z, rim)
                    elif bare:
                        self.set(x, y, z, self.rock(x, y, z) if top - min(around) >= 2 else "coarse_dirt")
                    else:
                        self.set(x, y, z, "dirt" if top - y <= 3 or y == 0 else "stone")
            if top == 0 and self.get(x, 0, z) == "grass_block":
                self.lay(x, 0, z, rim)

    def lay(self, x, y, z, rim):
        name = self.ground(x, z, rim)
        if name == "dirt_path" and not self.is_empty(x, y + 1, z):
            name = "coarse_dirt"
        self.set(x, y, z, name, **({"snowy": False} if name in ("grass_block", "podzol") else {}))

    def build_wilds(self):
        """The rocks sticking out, the dead trees, the webs between them, the dry grass."""
        for x, z, size in ((-19, -3, 2), (-18, 0, 1), (20, -20, 3), (52, -24, 2), (80, 56, 3), (40, 59, 2),
                           (108, 10, 3), (14, 45, 2), (60, 14, 2), (26, 20, 2), (95, 50, 2), (4, 31, 2), (9, -6, 2),
                           (70, 17, 1)):
            self.boulder(x, z, size)
        for x, z, height, turn in ((-12, -10, 6, 0), (6, -3, 7, 1), (10, 30, 6, 2), (-18, 17, 5, 3), (30, 2, 5, 1),
                                   (46, 40, 6, 0), (64, -8, 5, 2), (88, 4, 6, 3), (78, 36, 5, 1), (28, 44, 5, 2),
                                   (-4, 30, 5, 0), (102, 34, 5, 1), (3, 24, 4, 0)):
            self.dead_tree(x, z, height, turn)
        for (x, z), top in self.hill.items():
            if (x, z) in self.kept or not self.is_empty(x, top + 1, z):
                continue
            ground = self.get(x, top, z)
            n, roll = noise(x, z, 5, 130), hash01(x, z, 131)
            if ground in ("grass_block", "podzol", "coarse_dirt", "rooted_dirt", "yellow_terracotta"):
                if roll < 0.25 + 0.6 * n:
                    self.set(x, top + 1, z, "tall_dry_grass" if hash01(x, z, 132) < 0.35 else "short_dry_grass")
                elif roll > 0.985:
                    self.set(x, top + 1, z, "dead_bush")

    def boulder(self, x, z, size):
        top = self.hill[(x, z)]
        for dx in range(-size, size + 1):
            for dz in range(-size, size + 1):
                for dy in range(-2, size + 1):
                    cell = (x + dx, top + dy, z + dz)
                    r = math.hypot(dx / 1.2, dy / 0.8, dz) + (hash01(x + dx * 3 + dy, z + dz, 105) - 0.5) * 0.7
                    column = (x + dx, z + dz)
                    if r > size * 0.9 or column not in self.hill or top + dy <= 0 or column in self.kept:
                        continue
                    if self.get(*cell) in (None, "dirt_path", "coarse_dirt", "podzol", "grass_block", "rooted_dirt",
                                           "dirt"):
                        self.set(*cell, self.rock(*cell))
                        self.earth_under(*cell)
        self.kept |= {(x + dx, z + dz) for dx in range(-size, size + 1) for dz in range(-size, size + 1)
                      if not self.is_empty(x + dx, self.hill.get((x + dx, z + dz), 0) + 1, z + dz)}

    def earth_under(self, x, y, z):
        """Grass and paths go to dirt under a block."""
        if self.get(x, y - 1, z) in ("grass_block", "podzol", "dirt_path"):
            self.set(x, y - 1, z, "dirt")

    def dead_tree(self, x, z, height, turn):
        """A dead tree without a leaf, bent, its bare branches going up."""
        base = self.hill[(x, z)]
        if (x, z) in self.kept or not self.is_empty(x, base + 1, z):
            return
        self.earth_under(x, base + 1, z)
        sides = list(SIDES.values())
        tx, tz = x, z
        for dy in range(1, height + 1):
            self.set(tx, base + dy, tz, TREE, axis="y")
            if dy in (height // 2, height - 1):
                # it bends
                tx, tz = tx + sides[turn][0], tz + sides[turn][1]
                self.set(tx, base + dy, tz, TREE, axis="y")
            if dy >= 2 and dy < height and dy % 2 == height % 2:
                self.branch(tx, base + dy, tz, sides[(turn + dy) % 4], 2 + int(hash01(x + dy, z, 111) * 2.4))
        for k in (0, 1, 3):
            self.branch(tx, base + height, tz, sides[(turn + k) % 4], 2 if k else 3)
        self.s.set_if_empty(tx, base + height + 1, tz, TWIG)
        self.web(x + sides[(turn + 2) % 4][0], base + height - 1, z + sides[(turn + 2) % 4][1])
        self.kept |= {(x, z), (tx, tz)}

    def branch(self, x, y, z, side, length):
        """A bare branch going up and away from a trunk."""
        dx, dz = side
        for k in range(1, length + 1):
            for cy in (y + (k - 1) // 2 * 1 + (k > 1) * 0, y + k // 2):
                if not self.is_empty(x + k * dx, cy, z + k * dz):
                    if self.get(x + k * dx, cy, z + k * dz) == TWIG:
                        continue
                    return
                self.set(x + k * dx, cy, z + k * dz, TWIG)

    # --- the mobs, their ground -----------------------------------------------------------------------------------

    def floor_at(self, x, z):
        """How high the feet are there: on the floor or on a block put on it, None where there is none."""
        for feet in (2, 1):
            if self.get(x, feet - 1, z) in GROUND and all(self.get(x, y, z) in THIN for y in range(feet, feet + 3)):
                return feet
        return None

    def place_mobs(self):
        """Where the mobs of each room come out, then the paving broken there, down to the earth."""
        for room in range(1, 6):
            taken, points = [], []
            if ROOM_MOBS[room][0] == "kardorim":
                points.append(BOSS)
                taken.append((BOSS[0], BOSS[2]))
            points += self.spawn_points(room, len(ROOM_MOBS[room]) - len(points), taken)
            self.spots[room] = points
        for room, points in self.spots.items():
            for px, py, pz in points:
                for x, z in rect(px - 1, px + 1, pz - 1, pz + 1):
                    near = (x, z) == (px, pz) or hash01(x, z, 91) < (0.8 if x == px or z == pz else 0.25)
                    inside = self.place.get((x, z)) == room and (x, z) not in self.dark
                    if near and inside and self.get(x, py - 1, z) in GROUND:
                        self.set(x, py - 1, z, EARTH)

    def spawn_points(self, room, count, taken):
        """
        In the half of the room one gets to last (walking from its entrance), with room around (nothing in the way next
        to it), each as far as can be from the others, up to SPREAD blocks.
        """
        away = self.walk(room)
        half = max(away.values()) / 2
        candidates = []
        for (x, z), steps in away.items():
            feet = self.floor_at(x, z)
            if feet is None or steps < half or (x, z) in self.dark:
                continue
            if all(self.floor_at(x + dx, z + dz) == feet for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
                candidates.append((x, feet, z, steps))
        points = []
        for _ in range(count):
            def score(c):
                spread = min([math.hypot(c[0] - tx, c[2] - tz) for tx, tz in taken] + [SPREAD])
                return round(spread, 3), -abs(c[3] - 1.4 * half), hash01(c[0], c[2], 92)
            x, y, z, _ = max(candidates, key=score)
            taken.append((x, z))
            points.append((x, y, z))
        return points

    def walk(self, room):
        """How many steps from the entrance of the room to each of its cells one can stand on."""
        ex, _, ez = ENTRIES[room]
        steps, todo = {(ex, ez): 0}, deque([(ex, ez)])
        while todo:
            x, z = todo.popleft()
            for dx, dz in SIDES.values():
                n = (x + dx, z + dz)
                if n not in steps and self.place.get(n) == room and self.stand(*n) is not None:
                    steps[n] = steps[(x, z)] + 1
                    todo.append(n)
        return steps

    def stand(self, x, z):
        """How high the feet of somebody standing there are, up to a block over the floor, None if nobody can."""
        for feet in (1, 2):
            under = self.get(x, feet - 1, z)
            if under not in THIN + (None,) and not under.endswith(("_wall", "_fence", "bars")) \
                    and all(self.get(x, y, z) in THIN + (None,) for y in (feet, feet + 1)):
                return feet
        return None

    # --- the light ------------------------------------------------------------------------------------------------

    def emits(self, cell):
        block = self.s.blocks.get(cell)
        if block is None:
            return 0
        name, properties = block[0].removeprefix("minecraft:"), block[1]
        if name == "light":
            return int(properties["level"])
        if name.endswith("candle"):
            return 3 * int(properties["candles"])
        return LAMPS.get(name, 0)

    def shine(self, cell, level):
        """The light of a block spread around it, one less each block, through all but the whole blocks."""
        todo = deque([(cell, level)])
        while todo:
            (x, y, z), light = todo.popleft()
            if light <= self.lit.get((x, y, z), 0):
                continue
            self.lit[(x, y, z)] = light
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                n = (x + dx, y + dy, z + dz)
                if self.lets_light(*n):
                    todo.append((n, light - 1))

    def lets_light(self, x, y, z):
        """All but the whole blocks, and the slabs and the stairs to be on the safe side."""
        name = self.get(x, y, z)
        return name is None or not (self.solid(x, y, z) or name.endswith(("_stairs", "_slab")))

    def lit_from(self, cell, far):
        """The cells whose light gets to that cell, up to far blocks away."""
        away, todo = {cell: 0}, deque([cell])
        while todo:
            x, y, z = at = todo.popleft()
            if away[at] == far:
                continue
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                n = (x + dx, y + dy, z + dz)
                if n not in away and self.lets_light(*n):
                    away[n] = away[at] + 1
                    todo.append(n)
        return away

    def feet_cells(self):
        """Where the feet of the players can be inside: the cell -> the place, "dark" in the dark bays."""
        cells = {}
        for (x, z), place in self.place.items():
            feet = self.stand(x, z)
            if feet is not None:
                cells[(x, feet, z)] = "dark" if (x, z) in self.dark else place
        return cells

    @staticmethod
    def wanted(place):
        return FILL_DARK if place == "dark" else FILL.get(place, FILL_ELSEWHERE)

    def build_lights(self):
        """
        Hidden lights under the vaults, where the fires and the candles don't light the floor enough: next to them
        when it can be, so that the light seems to be theirs.
        """
        lamps = [cell for cell in self.s.blocks if self.emits(cell)]
        for cell in lamps:
            self.shine(cell, self.emits(cell))
        cells = self.feet_cells()
        count = 0
        while True:
            dark = [(self.lit.get(cell, 0), cell) for cell, place in cells.items()
                    if self.lit.get(cell, 0) < self.wanted(place)]
            if not dark:
                break
            _, (x, y, z) = min(dark)
            wanted = self.wanted(cells[(x, y, z)])
            level = HIDDEN if cells[(x, y, z)] != "dark" else 8
            best = None
            for spot in self.lit_from((x, y, z), level - wanted):
                if spot[1] not in ((3, 4) if level == HIDDEN else (2, 3, 4)) or self.get(*spot) != "air":
                    continue
                if self.place.get((spot[0], spot[2])) == "door":
                    continue
                near = min((sum(abs(a - b) for a, b in zip(lamp, spot)) for lamp in lamps), default=99)
                score = (sum(1 for _, cell in dark if sum(abs(a - b) for a, b in zip(cell, spot)) <= level - wanted)
                         + (6 if near <= 3 else 0) + (1 if spot[1] == 4 else 0))
                if best is None or score > best[0]:
                    best = (score, spot)
            assert best is not None, (x, y, z)
            spot = best[1]
            self.set(*spot, "light", level=level, waterlogged=False)
            self.shine(spot, level)
            assert self.lit[(x, y, z)] >= wanted, (x, y, z, spot)
            count += 1
        print(f"light: {len(lamps)} gates, candles and fires, {count} hidden lights")

    # --- the end ---------------------------------------------------------------------------------------------------

    def connect(self):
        """The walls, the fences and the bars joined to their neighbours, as the game does when it places them."""
        blocks = self.s.blocks

        def joins(name, other, side):
            if other is None:
                return False
            kind, properties = other
            if name.endswith("_fence"):
                return kind.endswith("_fence") or whole(kind)
            same = kind.endswith(("_wall", "bars"))
            return same or whole(kind)

        for (x, y, z), (name, properties) in list(blocks.items()):
            if not name.endswith(("_fence", "_wall", "bars")):
                continue
            joined = dict(properties)
            sides = {side: joins(name, blocks.get((x + dx, y, z + dz)), side) for side, (dx, dz) in SIDES.items()}
            above = blocks.get((x, y + 1, z))
            if name.endswith("_wall"):
                for side, on in sides.items():
                    joined[side] = ("tall" if above and whole(above[0]) else "low") if on else "none"
                straight = sides["north"] == sides["south"] != sides["west"] == sides["east"]
                over = above is not None and above[0] != "minecraft:air"
                joined["up"] = str(not straight or over).lower()
            else:
                joined.update((side, str(on).lower()) for side, on in sides.items())
            joined["waterlogged"] = "false"
            blocks[(x, y, z)] = (name, joined)

    def clear_air(self):
        """Air over it all, so that the crypt takes the place of what was there (trees, hills, water)."""
        for (x, z), top in self.hill.items():
            for y in range(top + 1, CEILING + 1):
                self.s.set_if_empty(x, y, z, "air")


# --- the checks -----------------------------------------------------------------------------------------------------

def standing(crypt, cell):
    """Whether somebody can stand with his feet in that cell."""
    x, y, z = cell
    under = crypt.get(x, y - 1, z)
    return (under is not None and under not in THIN and not under.endswith(("_wall", "_fence", "bars"))
            and all(crypt.get(x, cy, z) in THIN + (None,) for cy in (y, y + 1)))


def check_way(crypt):
    """From where the player stands, one walks through all the rooms in their order and back out of the hill."""
    seen, todo = {ANCHOR: 0}, deque([ANCHOR])
    while todo:
        cell = todo.popleft()
        x, y, z = cell
        for dx, dz in SIDES.values():
            for dy in (0, 1, -1):
                n = (x + dx, y + dy, z + dz)
                # not by the way out, from outside
                if n not in seen and X_MIN <= n[0] <= X_MAX and Z_MIN <= n[2] <= Z_MAX and standing(crypt, n) \
                        and not (n[0] == PASSAGE[0] - 1 and crypt.place.get((n[0] + 1, n[2])) == "passage"):
                    seen[n] = seen[cell] + 1
                    todo.append(n)
    for room, entry in ENTRIES.items():
        assert entry in seen, f"room {room} can't be reached"
    out = (PASSAGE[0], 1, (PASSAGE[2] + PASSAGE[3]) // 2)
    outside = [(out[0] - k, out[2]) for k in (1, 2, 3)]
    assert RESPAWN in seen and out in seen
    assert all(standing(crypt, (x, crypt.hill[(x, z)] + 1, z)) and crypt.hill[(x, z)] <= 1 for x, z in outside), outside
    order = [seen[ENTRIES[room]] for room in range(1, 6)] + [seen[out]]
    assert order == sorted(order), order
    # with the doors sealed, each room is closed: nothing of it leads out but its doors
    for room in range(1, 6):
        sealed = {cell for key, cells in crypt.doors.items() for cell in cells}
        ex, ey, ez = ENTRIES[room]
        air, todo = {(ex, ey, ez)}, deque([(ex, ey, ez)])
        while todo:
            x, y, z = todo.popleft()
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                n = (x + dx, y + dy, z + dz)
                if n in air or n in sealed or crypt.solid(*n) or crypt.get(*n) == "iron_bars":
                    continue
                name = crypt.get(*n)
                if name is not None and name.endswith(("_stairs", "_slab")) and n[1] > 3:
                    continue  # the slabs of the vault
                near = n[1] <= 0 or any(crypt.place.get(cell) == room
                                        for cell in rect(n[0] - 1, n[0] + 1, n[2] - 1, n[2] + 1))
                assert near and BASE < n[1] <= HIGH, f"room {room} is open at {n}"
                assert crypt.place.get((n[0], n[2])) in (None, room), f"room {room} goes into another one at {n}"
                air.add(n)
                todo.append(n)
    print("way: " + ", ".join(map(str, order)) + " steps from the path to the rooms then out; the rooms closed")


def check_rooms(crypt, rooms):
    """The columns of the rooms hold everywhere one can stand in them, and nothing over the hill."""
    for index, room in enumerate(rooms, 1):
        columns = {(x, z) for z, x1, x2 in room["columns"] for x in range(x1, x2 + 1)}
        low, high = room["y"]
        cells = {cell for cell, place in crypt.place.items() if place == index}
        assert cells <= columns, index
        for x, z in columns:
            assert crypt.place.get((x, z)) in (None, index), (index, x, z)
            assert crypt.hill[(x, z)] + 1 > high, f"room {index}: one on the hill at {x} {z} would be in it"
        for x, z in cells:
            assert crypt.high[(x, z)] <= high, (index, x, z)
            assert crypt.hill[(x, z)] > crypt.high[(x, z)] + COVER, f"the ceiling sticks out at {x} {z}"
            assert any(crypt.solid(x, y, z) or crypt.get(x, y, z) == "iron_trapdoor" for y in (0, -1, -2)) and low <= -1


def check_mobs(crypt):
    for room, points in crypt.spots.items():
        away = crypt.walk(room)
        half = max(away.values()) / 2
        for index, (x, y, z) in enumerate(points):
            assert crypt.place[(x, z)] == room and crypt.get(x, y - 1, z) == EARTH, (room, x, z)
            high = 4 if (x, y, z) == BOSS else 3
            assert all(crypt.get(x, cy, z) in ("air", "light") for cy in range(y, y + high)), (room, x, z)
            assert away[(x, z)] >= half or (x, y, z) == BOSS, (room, x, z)
            for ox, _, oz in points[:index]:
                assert math.hypot(x - ox, z - oz) >= MIN_SPREAD, (room, x, z)
        closest = min(math.hypot(a[0] - b[0], a[2] - b[2]) for a in points for b in points if a != b)
        print(f"room {room}: {len(points)} mobs, at least {closest:.1f} blocks apart")


def check_tomb(crypt):
    """The skull of Kardorim can hop all around: 3 blocks between the obstacles, no dead end."""
    floor = {cell for cell, place in crypt.place.items() if place == 5}
    free = {(x, z) for x, z in floor if crypt.stand(x, z) is not None}
    flat = {(x, z) for x, z in free if crypt.stand(x, z) == 1 and (x, z) not in crypt.dark}
    # the obstacles: the sarcophagi, the walls with what stands against them
    main = ROOMS[5].floor()
    blocked = (main | {(x + dx, z + dz) for x, z in main for dx in (-1, 0, 1) for dz in (-1, 0, 1)}) - flat
    parts = []
    while blocked:
        part, todo = set(), [blocked.pop()]
        while todo:
            x, z = todo.pop()
            part.add((x, z))
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if (x + dx, z + dz) in blocked:
                        blocked.remove((x + dx, z + dz))
                        todo.append((x + dx, z + dz))
        parts.append(part)
    walls = [part for part in parts if part - main]
    parts = [set().union(*walls)] + [part for part in parts if part <= main]
    assert len(parts) == 1 + len(TOMBS), [min(p) for p in parts]
    gap = min(max(abs(ax - bx), abs(az - bz)) - 1
              for i, a in enumerate(parts) for b in parts[:i] for ax, az in a for bx, bz in b)
    assert gap >= 3, gap
    # a 3 by 3 square goes everywhere on the flat floor, in one piece
    middles = {(x, z) for x, z in flat if rect(x - 1, x + 1, z - 1, z + 1) <= flat}
    covered = {cell for x, z in middles for cell in rect(x - 1, x + 1, z - 1, z + 1)}
    assert flat & main <= covered, sorted((flat & main) - covered)
    seen, todo = set(), [next(iter(middles))]
    while todo:
        x, z = todo.pop()
        if (x, z) in seen or (x, z) not in middles:
            continue
        seen.add((x, z))
        todo += [(x + dx, z + dz) for dx, dz in SIDES.values()]
    assert middles & main <= seen
    print(f"tomb: {len(flat)} blocks of flat floor, {gap} blocks between the {len(parts) - 1} obstacles and the walls, "
          "no dead end")


def check_light(crypt):
    lows = {}
    for cell, place in crypt.feet_cells().items():
        lows[place] = min(lows.get(place, 15), crypt.lit.get(cell, 0))
    for place, low in lows.items():
        assert low >= (LIGHT_DARK if place == "dark" else LIGHT), (place, low)
    print("light at the feet, at least: " + ", ".join(f"{place} {low}" for place, low in sorted(lows.items(), key=str)))


def check_supports(crypt):
    """What hangs or stands on something does, in the same template (the game drops it otherwise)."""
    for (x, y, z), (full_name, properties) in crypt.s.blocks.items():
        name = full_name.removeprefix("minecraft:")
        if name.endswith("candle"):
            other = (x, y - 1, z)
            held = (crypt.solid(*other) or crypt.s.blocks[other][1].get("type") == "top"
                    or crypt.get(*other).endswith("_wall"))
        elif name == "wall_torch":
            dx, dz = SIDES[OPPOSITE[properties["facing"]]]
            other = (x + dx, y, z + dz)
            held = crypt.solid(*other)
        elif name.endswith("_door"):
            other = (x, y - 1, z)
            held = crypt.solid(*other) or crypt.get(*other) == name
        elif name in ("short_dry_grass", "tall_dry_grass", "dead_bush"):
            other = (x, y - 1, z)
            held = crypt.get(*other) in ("grass_block", "podzol", "coarse_dirt", "rooted_dirt", "dirt", LOW_PLASTER)
        else:
            continue
        assert held and tile(*other) == tile(x, y, z), (name, x, y, z, crypt.get(*other))


def check_open(crypt):
    """The rooms are as open as on their maps: what stands in them is where their plans say, or against their walls."""
    for number, room in ROOMS.items():
        for c in range(2, room.width - 2):
            for r in range(2, room.length - 2):
                x, z = room.at(c, r)
                name = crypt.get(x, 1, z)
                if name not in THIN and not name.endswith(("candle", "skull", "pot")):
                    near = any(room.plan[b // 2][a // 2] == "o" for a, b in rect(c - 1, c + 1, r - 1, r + 1))
                    assert near, (number, c, r, name)


# --- the templates, the functions, the plan ---------------------------------------------------------------------------

def tile(x, y, z):
    """The dungeon is cut in six: three along x, two along z."""
    return ("nord" if z < 19 else "sud") + "_" + ("1" if x < 22 else "2" if x < 69 else "3")


def tiles(structure):
    parts = {}
    for position, block in structure.blocks.items():
        part = parts.setdefault(tile(*position), Structure(SEED))
        part.blocks[position] = block
        if position in structure.nbt:
            part.nbt[position] = structure.nbt[position]
    return parts


# where local x, z go when the player looks to each side (local x goes where they look), and the rotation of the
# templates that does it
FACINGS = {
    "sud": ("clockwise_90", lambda x, z: (-z, x)),
    "ouest": ("180", lambda x, z: (-x, -z)),
    "nord": ("counterclockwise_90", lambda x, z: (z, -x)),
    "est": ("none", lambda x, z: (x, z)),
}
# the range of the player's yaw for each side they look to
YAWS = {"sud": ["-45..45"], "ouest": ["45.01..135"], "nord": ["135.01..180", "-180..-135.01"], "est": ["-135..-45.01"]}


def write_functions(placed):
    root = FUNCTIONS / NAME
    root.mkdir(parents=True, exist_ok=True)
    ahead, left, right = X_MAX - ANCHOR[0], ANCHOR[2] - Z_MIN, Z_MAX - ANCHOR[2]
    main = [
        f"# Places the Crypte de Kardorim (dungeon of Kardorim) made by tools/structures/{NAME}.py.",
        "# Stand where the path to its chapel should start and look where it should go: it is built in front of you,",
        f"# {ahead} blocks ahead, {left} on your left, {right} on your right. Its templates are placed by the function",
        "# of that side.",
    ]
    for facing, yaws in YAWS.items():
        for yaw in yaws:
            main.append(f"execute if entity @s[y_rotation={yaw}] run function dofuscraft:{NAME}/{facing}")
    (FUNCTIONS / f"{NAME}.mcfunction").write_text("\n".join(main) + "\n", encoding="utf-8", newline="\n")

    storage = f"dofuscraft:{NAME}"
    tag = f"dofuscraft.{NAME}"
    all_placed = "data.placed{" + ",".join(f"{name}:1b" for name in placed) + "}"
    place = [
        f"# Every second after {NAME}: the dungeon is placed from each marker it left where the player stood.",
    ]
    for facing, (rotation, turn) in FACINGS.items():
        place.append(f"execute as @e[type=minecraft:marker,tag={tag}.{facing}] at @s run "
                     f"function dofuscraft:{NAME}/placer_{facing}")
        x1, z1, x2, z2 = chunks_to_load(placed, turn)
        area = f"~{x1} ~{z1} ~{x2} ~{z2}"
        chunks = ((x2 - x1) // 16 + 2) * ((z2 - z1) // 16 + 2)  # wherever the player stands
        assert chunks <= 256, f"forceload loads up to 256 chunks, not {chunks}"
        lines = [
            f"# The Crypte de Kardorim, built toward the {facing} (made by tools/structures/{NAME}.py).",
            "# place template only places a template if all its chunks are loaded (counted as if it were not turned),",
            "# so they are loaded here, and the dungeon is placed from a marker where the player is, once they are.",
            f"data remove storage {storage} placed",
            f"forceload add {area}",
            f"summon minecraft:marker ~ ~ ~ {{Tags:[\"{tag}\",\"{tag}.{facing}\"]}}",
            f'tellraw @s {{"text":"{TITLE} se construit...","color":"gold"}}',
            f"schedule function dofuscraft:{NAME}/placer 20t append",
        ]
        (root / f"{facing}.mcfunction").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

        lines = [
            f"# The Crypte de Kardorim, built toward the {facing}, placed from the marker of {NAME}/{facing}:",
            "# every second, the templates not placed yet (their chunks may still be generated), for up to 30 seconds.",
            f"# Which ones are placed is kept on the marker, and copied in the storage {storage}.",
            "data modify entity @s data.tries append value 1b",
        ]
        for name, (origin, size) in placed.items():
            dx, dy, dz = origin[0] - ANCHOR[0], origin[1] - ANCHOR[1], origin[2] - ANCHOR[2]
            rx, rz = turn(dx, dz)
            lines.append(f"# {name}: {size[0]} x {size[1]} x {size[2]}")
            lines.append(f"execute unless data entity @s data.placed{{{name}:1b}} "
                         f"store success entity @s data.placed.{name} byte 1 run "
                         f"place template dofuscraft:{NAME}/{name} ~{rx} ~{dy} ~{rz} {rotation}")
        lines += [
            f"data modify storage {storage} placed set from entity @s data.placed",
            f"execute if data entity @s {all_placed} run "
            f'tellraw @a[distance=..150] {{"text":"{TITLE} est posée.","color":"gold"}}',
            "# its rooms and its doors work from then on (com.dofuscraft.dungeon, plan in data/dofuscraft/dungeon)",
            f"execute if data entity @s {all_placed} run dofuscraft dungeon add {NAME} ~ ~ ~ {rotation}",
            f"execute unless data entity @s {all_placed} if data entity @s data.tries[29] run "
            f'tellraw @a[distance=..150] {{"text":"{TITLE} n\'a pas pu être posée en entier : des chunks ne se '
            'sont pas chargés en 30 secondes, ou elle dépasse du monde. Relance la fonction au même endroit, en '
            'regardant du même côté.",'
            '"color":"red"}',
            f"execute if data entity @s {all_placed} run data modify entity @s data.done set value 1b",
            "execute if data entity @s data.tries[29] run data modify entity @s data.done set value 1b",
            f"execute unless data entity @s data.done run schedule function dofuscraft:{NAME}/placer 20t append",
            "# placed or given up: the chunks are let go (also those someone would have force loaded there)",
            f"execute if data entity @s data.done run forceload remove {area}",
            "execute if data entity @s data.done run kill @s",
        ]
        (root / f"placer_{facing}.mcfunction").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (root / "placer.mcfunction").write_text("\n".join(place) + "\n", encoding="utf-8", newline="\n")


def chunks_to_load(placed, turn):
    """The area, from the player, of the dungeon's blocks and of the chunks place template wants loaded to place them:
    from the position of each template to the position plus its size, as if it were not turned."""
    xs, zs = [], []
    for origin, size in placed.values():
        dx, dz = origin[0] - ANCHOR[0], origin[2] - ANCHOR[2]
        for cx in (dx, dx + size[0] - 1):
            for cz in (dz, dz + size[2] - 1):
                x, z = turn(cx, cz)
                xs.append(x)
                zs.append(z)
        rx, rz = turn(dx, dz)
        xs += [rx, rx + size[0]]
        zs += [rz, rz + size[2]]
    return min(xs) - 1, min(zs) - 1, max(xs) + 1, max(zs) + 1


def room_columns(crypt, room):
    """The columns of a room: rows of cells (z, x from, x to), its pillars of 3 blocks or less in them."""
    cells = {cell for cell, place in crypt.place.items() if place == room}
    rows = []
    for z in sorted({z for _, z in cells}):
        xs = sorted(x for x, cz in cells if cz == z)
        start = last = xs[0]
        for x in xs[1:]:
            if x > last + 1:
                rows.append([z, start, last])
                start = x
            last = x
        rows.append([z, start, last])
    return rows


def write_plan(crypt):
    """The plan of the dungeon in local coordinates, for com.dofuscraft.dungeon.DungeonPlan."""
    rooms = []
    for room in range(1, 6):
        ex, ey, ez = ENTRIES[room]
        assert crypt.place[(ex, ez)] == room and crypt.get(ex, ey - 1, ez) in GROUND, room
        assert all(crypt.get(ex, y, ez) in ("air", "light") for y in (ey, ey + 1)), room
        high = HIGH
        rooms.append({
            "name": f"dungeon.dofuscraft.{NAME}.room.{room}",
            # where the players are in the room: these columns, from under its floor up to its vault (not on the hill)
            "y": [-2, high],
            "columns": room_columns(crypt, room),
            "entry": list(ENTRIES[room]),
            # its doors: open while it waits for players, the entrance closed from the fight on, the exit open once
            # its mobs are dead until its players went through it
            **{side: [list(cell) for cell in sorted(crypt.doors[(side, room)], key=lambda c: (c[1], c[0], c[2]))]
               for side in ("entrance", "exit")},
            "grade": room,
            "base": BASE_MOBS,  # those always there, the others one per player after the fourth, in this order
            "mobs": [{"type": f"dofuscraft:{mob}", "pos": list(pos)}
                     for mob, pos in zip(ROOM_MOBS[room], crypt.spots[room])],
        })
    for key, cells in crypt.doors.items():
        assert len(cells) == 9 and all(crypt.get(*cell) == "air" for cell in cells), key
        # nothing beside a door but masonry: one doesn't get around it
        for x, y, z in cells:
            around = [(x + dx, y, z + dz) for dx, dz in SIDES.values()]
            assert all(n in cells or crypt.solid(*n) or (n[0], n[2]) in crypt.place for n in around), (key, x, y, z)
            assert crypt.solid(x, 0, z), (key, x, z)
            assert crypt.solid(x, 4, z) or crypt.get(x, 4, z).endswith(("bars", "_stairs")), (key, x, z)
    rx, ry, rz = RESPAWN
    assert crypt.place[(rx, rz)] == "sas" and crypt.solid(rx, ry - 1, rz)
    assert all(crypt.get(rx, y, rz) in ("air", "light") for y in (ry, ry + 1))
    check_rooms(crypt, rooms)
    plan = {
        "_comment": f"made by tools/structures/{NAME}.py: local coordinates of the dungeon (x forward, "
                    "z to the right, y up), the anchor is where the player who placed it stood",
        "name": f"dungeon.dofuscraft.{NAME}",
        "anchor": list(ANCHOR),
        # the hill and the chapel: players there keep the dungeon as it is
        "bounds": [X_MIN, BASE, Z_MIN, X_MAX, CEILING + 3, Z_MAX],
        # the players who die in it come back there, in the sas
        "respawn": list(RESPAWN),
        # its doors are iron gates, its mobs come out of the earth under the paving
        "seal": SEAL,
        "ground": GROUND_PARTICLES,
        "dust": DUST,
        "rooms": rooms,
    }
    path = STRUCTURES.parent / "dungeon" / f"{NAME}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8", newline="\n")
    for room in rooms:
        print(f"{room['name']}: mobs at " + ", ".join(str(m["pos"]) for m in room["mobs"]))
    print("doors (entrance/exit): " + ", ".join(f"{len(r['entrance'])}/{len(r['exit'])}" for r in rooms) + " cells")


# --- the previews ---------------------------------------------------------------------------------------------------

COLORS = [
    ("campfire", "#FFB347"), ("torch", "#FFB347"), ("shroomlight", "#F09246"), ("candle", "#F5D98A"), ("light", None),
    ("cobweb", "#D9DEE2"), ("skull", "#F2EFE2"), ("bone_block", "#E1DCC4"), ("decorated_pot", "#A2573F"),
    ("chiseled_red", "#B7601B"), ("sandstone", "#DFD6AA"), ("sulfur", "#BCAA5B"), ("end_stone", "#DAE0A2"),
    ("red_terracotta", "#8F3D2E"), ("orange_terracotta", "#A15325"), ("yellow_terracotta", "#BA8523"),
    ("brown_terracotta", "#4D3323"), ("black_terracotta", "#251610"), ("plaster", "#EFE2C8"), ("mud_brick", "#89674F"),
    ("packed_mud", "#8E6A4F"), ("brick", "#966153"), ("granite", "#9A6A59"), ("walnut", "#83522A"), ("elm", "#9C621D"),
    ("oak", "#AB823A"), ("hazel", "#5C4920"), ("kaliptus", "#7A5B1C"), ("holy_bamboo", "#DFB33A"), ("iron", "#888B87"),
    ("blackstone", "#302A31"), ("andesite", "#848685"), ("grass_block", "#8E9A4E"), ("podzol", "#5B3F18"),
    ("coarse_dirt", "#77553B"), ("rooted_dirt", "#90674C"), ("dirt_path", "#947941"), ("dirt", "#866043"),
    ("stone", "#7D7D7D"), ("dry_grass", "#C4AB7A"), ("dead_bush", "#6B4E28"), ("chain", "#4A4F5A"),
]


def color_of(name):
    for part, color in COLORS:
        if part in name:
            return color and tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 255, 0, 255


def draw_previews(crypt):
    """Plans (from the top, cut 4 blocks over the floor, over the whole) and sections along x and z."""
    from PIL import Image, ImageDraw
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    size = 8

    def draw(name, columns, rows, at, marks=()):
        """at(column, row): the cells behind that pixel, from the front."""
        image = Image.new("RGB", (len(columns) * size, len(rows) * size), (24, 26, 34))
        pen = ImageDraw.Draw(image)
        for i, column in enumerate(columns):
            for j, row in enumerate(rows):
                for depth, cell in enumerate(at(column, row)):
                    block = crypt.get(*cell)
                    color = color_of(block) if block not in (None, "air") else None
                    if color:
                        dim = max(0.3, 1 - 0.09 * depth)
                        pen.rectangle([i * size, j * size, i * size + size - 1, j * size + size - 1],
                                      fill=tuple(round(c * dim) for c in color))
                        break
        for column, row, color in marks:
            i, j = columns.index(column), rows.index(row)
            pen.ellipse([i * size, j * size, i * size + size, j * size + size], fill=color, outline=(0, 0, 0))
        image.save(PREVIEWS / f"{name}.png")

    xs, zs = list(range(X_MIN, X_MAX + 1)), list(range(Z_MIN, Z_MAX + 1))
    ys = list(range(CEILING, BASE - 1, -1))
    marks = [(x, z, "#FF5040" if (x, y, z) == BOSS else "#FFB030")
             for points in crypt.spots.values() for x, y, z in points]
    marks += [(x, z, "#50C0FF") for x, _, z in list(ENTRIES.values()) + [RESPAWN, ANCHOR]]
    draw("plan_rooms", xs, zs, lambda x, z: [(x, y, z) for y in range(3, BASE - 1, -1)], marks)
    draw("plan_top", xs, zs, lambda x, z: [(x, y, z) for y in range(CEILING, BASE - 1, -1)])
    for z in (-11, -1, 10, 25, 38):
        draw(f"section_z{z}", xs, ys, lambda x, y: [(x, y, z - k) for k in range(8)])
    for x in (-1, 7, 30, 47, 60, 83, 90):
        draw(f"section_x{x}", zs, ys, lambda z, y: [(x + k, y, z) for k in range(8)])
    print(f"previews in {PREVIEWS}")


def build():
    crypt = Crypt()
    crypt.shape_hill()
    crypt.build_earth()
    crypt.build_floors()
    crypt.build_walls()
    crypt.build_chapel()
    crypt.build_doorways()
    crypt.build_bays()
    crypt.build_room_1()
    crypt.build_room_2()
    crypt.build_room_3()
    crypt.build_room_4()
    crypt.build_room_5()
    crypt.build_passage()
    crypt.place_mobs()
    crypt.build_court()
    crypt.build_lights()
    crypt.build_land()
    crypt.build_wilds()
    crypt.connect()
    crypt.clear_air()
    return crypt


def main():
    crypt = build()
    check_way(crypt)
    check_mobs(crypt)
    check_tomb(crypt)
    check_open(crypt)
    check_light(crypt)
    check_supports(crypt)
    placed = {}
    for name, part in sorted(tiles(crypt.s).items()):
        origin, _ = part.bounds()
        size, palette, count = write(part, STRUCTURES / NAME / f"{name}.nbt")
        assert max(size) <= 48, f"{name} is {size}: a structure block saves up to 48 blocks per side"
        placed[name] = (origin, size)
        print(f"{NAME}/{name}: {size[0]} x {size[1]} x {size[2]} from {origin}, {count} blocks, {palette} states")
    write_functions(placed)
    write_plan(crypt)
    if "--previews" in sys.argv:
        draw_previews(crypt)


if __name__ == "__main__":
    main()
