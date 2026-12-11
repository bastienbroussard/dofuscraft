"""
Generates the Cour du Bouftou Royal, the dungeon of the Bouftou Royal (the first dungeon of Dofus), as vanilla structure
templates (src/main/resources/data/dofuscraft/structure/cour_du_bouftou_royal/*.nbt), the function that places them all
at once (src/main/resources/data/dofuscraft/function/cour_du_bouftou_royal.mcfunction) and the plan of the dungeon it
makes then (src/main/resources/data/dofuscraft/dungeon/cour_du_bouftou_royal.json: its rooms, their mobs, their doors).

In game: stand where its gate should be, look where the courtyards should go and run
    /function dofuscraft:cour_du_bouftou_royal
They are built in front of you, the gate just ahead (the function says how far they go).

Like in Dofus 3: courtyards of grass and of beaten earth and sand open to the sky, between walls of smooth sandstone in a
frame of dark wood under a coping of blue slate, houses of the same along the north side; orange lean-tos, bins of wool,
sacks, crates, carts of wool, hammocks, hay; gobball statues to hide behind when the Bouftou Royal charges. One goes
through them in a U:

    z -37  ######################### the houses of the village (their roofs) ###########################
    z -29  |                          |                              |                                |
           | 2. Abreuvoir             >  3. Cour des hamacs          >  4. Cour du foin               |
           |                          |                              |                                |
    z -2   +--------v-----------------+------------------------------+------------v-------------------+
           | sas |  1. Cour de la tonte  | yard |  5. the Bouftou Royal, before his house  [royal house]
   gate >  |     >                       |  <   |                                          [  (the   ]
           |     |                       |  v   |                                          [  head)  ]
    z 30   +-------------------------------south gate--------------------------------------+
           x -1  11                      41    55                                         91       101

- the sas (x 2-10), where the group gathers: the west gate opens on it between two watchtowers, always open;
- 1. the shearing yard, 2. the drinking trough, 3. the yard of the hammocks, 4. the hay yard, 5. the boss: the court of
  the house of the Bouftou Royal, its roof a giant gobball head, a ring of statues in its middle (cover against his
  charge, see ChargeBehavior), its middle flat (his stomp sends a shockwave along the ground);
- the yard between room 1 and room 5: the way out, by the south gate.
From a room to the next one, a doorway 3 wide and 3 high through a wall 3 thick: its layer on the side of the room
before is the exit of that room, its layer on the side of the room after the entrance of that one (see DOORWAYS); the
dungeon seals them with wool while the fights go on.

Local coordinates: x forward (where the player who places it looks), z to their right, y up, y = 0 the ground under
the feet of that player (a grass block). The dungeon is cut in six templates (a structure block saves up to 48 blocks
per side): each can be loaded in a structure block, retouched and saved again, the function says where each one goes.
Running this script again overwrites them.

Run with: python tools/structures/cour_du_bouftou_royal.py
Only the standard library is needed (and structure_kit.py next to it).
"""
import json
import math

from structure_kit import STRUCTURES, Structure, write

SEED = 41
NAME = "cour_du_bouftou_royal"
TITLE = "La Cour du Bouftou Royal"
FUNCTIONS = STRUCTURES.parent / "function"

BASE = -3  # bottom of the ground: 4 blocks under the feet of the player, still in a superflat world
CEILING = 24  # over the giant head of the royal house: the templates stay 48 high
MEADOW = 6  # the meadow around
WALL_TOP = 4  # the beam on top of the walls, their coping of slate slabs just over it
# the invisible walls (barriers) this high over the walls and the roofs: higher than one jumps from what stands in the
# rooms (a stack of hay), and Bond doesn't land on them
GUARD = 7
ANCHOR = (-4, 1, 14)  # the feet of the player who places it: in front of the gate, looking at it
RESPAWN = (6, 1, 14)  # the players who die in it come back there (feet), in the sas

# the rooms (x from, x to, z from, z to), the sas and the yard: what is between the walls
ROOMS = {1: (14, 40, 1, 27), 2: (2, 28, -29, -3), 3: (32, 58, -29, -3), 4: (62, 90, -29, -3), 5: (58, 90, 1, 27)}
SAS = (2, 10, 1, 27)
YARD = (44, 54, 1, 27)
COURT = (2, 90, -29, 27)  # all of them, within the outer walls
# the walls, 3 thick (x from, x to, z from, z to): the outer ones but the north side (the houses), the middle one
# between the two rows of rooms, those between the rooms
WALLS = [
    (-1, 1, -29, 30),  # west, the gate in it
    (2, 93, 28, 30),  # south, the gate of the yard in it
    (91, 93, -29, 2), (91, 93, 26, 27),  # east, on both sides of the royal house
    (2, 90, -2, 0),
    (11, 13, 1, 27), (41, 43, 1, 27), (55, 57, 1, 27),
    (29, 31, -29, -3), (59, 61, -29, -3),
]
# the houses along the north side (x from, x to, the top of their walls), their fronts at z -30, their backs at z -36
HOUSES = [(-1, 9, 8), (10, 19, 7), (20, 31, 8), (32, 40, 7), (41, 52, 8), (53, 61, 7), (62, 73, 8), (74, 83, 7),
          (84, 93, 8)]
HOUSE_FRONT, HOUSE_BACK = -30, -36
# the house of the Bouftou Royal, east of room 5 (x from, x to, z from, z to), its walls this high, a giant gobball head
# on the front of its roof
ROYAL = (91, 101, 3, 25)
ROYAL_EAVE = 9
HEAD = (94.0, 13.5, 14.0)  # the middle of the giant head
HEAD_RADII = (4.2, 4.4, 6.0)
# the watchtowers on both sides of the west gate (their middle)
TOWERS = [(-2, 10), (-2, 18)]
# The doorways, 3 wide and 3 high, through the walls 3 thick: the axis across the wall, its 3 layers from the side one
# comes from, the 3 cells along it, the room before it and the room after it. The layer next to the room before is
# its exit, the layer next to the room after its entrance (sealed by the dungeon), the middle one between rooms.
DOORWAYS = [
    ("x", (11, 12, 13), range(13, 16), None, 1),  # from the sas
    ("z", (0, -1, -2), range(20, 23), 1, 2),
    ("x", (29, 30, 31), range(-17, -14), 2, 3),
    ("x", (59, 60, 61), range(-17, -14), 3, 4),
    ("z", (-2, -1, 0), range(74, 77), 4, 5),
    ("x", (57, 56, 55), range(13, 16), 5, None),  # to the yard
]
# the gates of the outer walls, always open: the way in (west) and the way out (south, from the yard)
GATES = [("x", (-1, 0, 1), range(13, 16)), ("z", (28, 29, 30), range(48, 51))]
# where the players caught in the doorway of a room are put as it closes: just past it (feet)
ENTRIES = {1: (15, 1, 14), 2: (21, 1, -4), 3: (33, 1, -16), 4: (63, 1, -16), 5: (75, 1, 2)}
BOSS = (74, 1, 14)  # the Bouftou Royal, in the middle of his court
# the statues around him (x, z): like in the arena of old, a ring mirrored on both axes
STATUES = [(70, 7), (78, 7), (66, 14), (82, 14), (70, 21), (78, 21)]

# The dungeon (written in data/dofuscraft/dungeon/cour_du_bouftou_royal.json, run by com.dofuscraft.dungeon): the mobs
# of each room, of the grade of the room (its number): the first BASE_MOBS from 1 to 4 players, then one each, up to 8.
# The groups of Dofus (8 each, dofus.jeuxonline.info): one of each kind first, the second of each after.
BASE_MOBS = 4
ROOM_MOBS = {
    1: ["gobball", "white_gobbly", "black_gobbly", "gobball_war_chief",
        "gobball", "white_gobbly", "black_gobbly", "gobball_war_chief"],
    2: ["white_gobbly", "gobball_war_chief", "black_gobball", "black_gobbly",
        "white_gobbly", "gobball_war_chief", "black_gobball", "black_gobbly"],
    3: ["white_gobbly", "gobball", "black_gobball", "black_gobbly",
        "white_gobbly", "gobball", "black_gobball", "black_gobbly"],
    4: ["gobball", "white_gobbly", "black_gobbly", "gobball_war_chief",
        "gobball", "white_gobbly", "black_gobbly", "gobball_war_chief"],
    5: ["royal_gobball", "black_gobball", "gobball_war_chief", "gobball",
        "black_gobball", "gobball", "gobball_war_chief", "black_gobball"],
}
# the doors of the dungeon are of wool, the mobs come out of the earth, its dust brown
SEAL = "dofuscraft:wool_seal"
GROUND_PARTICLES = "minecraft:coarse_dirt"
DUST = 0x8B6B47

TILES = "dofuscraft:blue_slate_tiles"
TILE_STAIRS = "dofuscraft:blue_slate_tile_stairs"
TILE_SLAB = "dofuscraft:blue_slate_tile_slab"
WALL = "smooth_sandstone"
STATUE = "dofuscraft:gobball_statue"
LOG = "dofuscraft:chestnut_log"
STRIPPED = "dofuscraft:stripped_chestnut_log"
PLANKS = "dofuscraft:chestnut_planks"
SLAB = "dofuscraft:chestnut_slab"
STAIRS = "dofuscraft:chestnut_stairs"
TRAPDOOR = "dofuscraft:chestnut_trapdoor"
DOOR = "dofuscraft:chestnut_door"
FENCE = "dofuscraft:chestnut_fence"
# the blue door of the royal house: of copper gone green (the woods of Minecraft become those of Dofus, see
# VanillaWood, and none of these is blue)
ROYAL_DOOR = "waxed_oxidized_copper_door"
POST = STRIPPED
BEAM = STRIPPED
# what the mobs come out of, and what stands on the ground without being in the way
GROUND = ("grass_block", "dirt_path", "coarse_dirt", "packed_mud", "sand", "dirt", "podzol")
FLOWERS = ("dandelion", "poppy", "oxeye_daisy", "azure_bluet", "cornflower")
PLANTS = ("short_grass", "fern") + FLOWERS
# what a fence (or a pane) leans on
SOLID = ("_log", "_planks", "_wood", "cobblestone", "hay_block", "bricks", "smooth_sandstone", "_wool", "barrel")
DIRS = {(0, -1): "north", (0, 1): "south", (-1, 0): "west", (1, 0): "east"}
TREE_TYPES = [
    (("dofuscraft:ash_log", [("dofuscraft:ash_leaves", 5), ("dofuscraft:yew_leaves", 1)]), 4),
    (("dofuscraft:chestnut_log", [("dofuscraft:chestnut_leaves", 1)]), 2),
    (("dofuscraft:ash_log", [("dofuscraft:ash_leaves", 3), ("dofuscraft:cherry_leaves", 2)]), 1),
]
# the meadow around, all of it
X_MIN, X_MAX = -1 - MEADOW, ROYAL[1] + 1 + MEADOW
Z_MIN, Z_MAX = HOUSE_BACK - 1 - MEADOW, 30 + MEADOW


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


def inside(area, x, z):
    x1, x2, z1, z2 = area
    return x1 <= x <= x2 and z1 <= z <= z2


def room_of(x, z):
    """The room a column belongs to (1 to 5), None for the walls, the doorways, the sas, the yard and outside."""
    for room, area in ROOMS.items():
        if inside(area, x, z):
            return room
    return None


def area_of(x, z):
    """The room, the sas or the yard a column is in, None elsewhere."""
    for area in list(ROOMS.values()) + [SAS, YARD]:
        if inside(area, x, z):
            return area
    return None


def rect(x1, x2, z1, z2):
    return {(x, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)}


def stair(facing, half="bottom", shape="straight"):
    return {"facing": facing, "half": half, "shape": shape, "waterlogged": False}


class Court:
    def __init__(self):
        self.s = Structure(SEED)
        self.floor = {}  # (x, z) -> height of the block one walks on there: the air above it is cleared
        self.doors = {}  # ("entrance" or "exit", room) -> the cells of the doorway that the dungeon seals
        self.guarded = set()  # (x, z) of the walls and the roofs: invisible walls over them
        self.reserved = set()  # (x, z) of the paths and doorways: no plant nor decoration there
        self.walls = set()
        for x1, x2, z1, z2 in WALLS:
            self.walls |= rect(x1, x2, z1, z2)
        # the houses, the royal house and the towers, with the eaves of their roofs: neither walls nor ground
        self.houses = rect(HOUSES[0][0], HOUSES[-1][1], HOUSE_BACK, HOUSE_FRONT)
        self.royal = rect(*ROYAL)
        self.towers = set()
        for cx, cz in TOWERS:
            self.towers |= rect(cx - 2, cx + 2, cz - 2, cz + 2)
        self.walls -= self.houses | self.royal | self.towers
        self.built = (self.walls | self.houses | self.royal | self.towers
                      | rect(HOUSES[0][0] - 1, HOUSES[-1][1] + 1, HOUSE_BACK - 1, HOUSE_FRONT + 1)
                      | rect(ROYAL[0] - 1, ROYAL[1] + 1, ROYAL[2] - 1, ROYAL[3] + 1))

    # --- blocks ---------------------------------------------------------------------------------------------------

    def set(self, x, y, z, name, **properties):
        self.s.set(x, y, z, name, **properties)

    def get(self, x, y, z):
        return self.s.get(x, y, z)

    def is_empty(self, x, y, z):
        return self.get(x, y, z) in (None, "air")

    def open(self, x, z):
        """Ground: neither a wall nor a house nor a tower."""
        return (x, z) not in self.walls and (x, z) not in self.houses and (x, z) not in self.royal \
            and (x, z) not in self.towers

    def path(self, x1, x2, z1, z2):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                self.set(x, 0, z, "dirt_path")
                self.reserved.add((x, z))

    def stones(self):
        return self.s.pick([("stone_bricks", 7), ("mossy_stone_bricks", 2), ("cracked_stone_bricks", 1)])

    def hay(self, x, z, height=1, axis="y"):
        for y in range(1, height + 1):
            self.set(x, y, z, "hay_block", axis=axis)

    def lantern_post(self, x, z, height=2):
        for y in range(1, height + 1):
            self.set(x, y, z, FENCE)
        self.set(x, height + 1, z, "lantern", hanging=False, waterlogged=False)

    def statue(self, x, z, facing):
        """A gobball statue on a pedestal of smooth stone: something to hide behind when the Bouftou Royal charges."""
        self.set(x, 1, z, "smooth_stone")
        self.set(x, 2, z, STATUE, facing=facing)

    def barrels(self, cells):
        for x, y, z in cells:
            self.set(x, y, z, "barrel", facing="up", open=False)

    def crates(self, cells):
        for x, y, z in cells:
            self.set(x, y, z, "composter", level=0)

    def sacks(self, cells):
        for x, z, facing in cells:
            self.set(x, 1, z, "decorated_pot", facing=facing, cracked=False, waterlogged=False)

    def tub(self, x, z):
        """A tub of wool: a cauldron heaped with it."""
        self.set(x, 1, z, "cauldron")
        self.set(x, 2, z, "white_wool")

    def bench(self, x1, x2, z, facing):
        """A bench along x, its back toward facing."""
        for x in range(x1, x2 + 1):
            self.set(x, 1, z, STAIRS, **stair(facing))

    def bush(self, x, z, height=1):
        for y in range(1, height + 1):
            self.s.set_if_empty(x, y, z, self.s.pick([("dofuscraft:yew_leaves", 2), ("dofuscraft:cherry_leaves", 1)]),
                                persistent=True, distance=1, waterlogged=False)

    def boulder(self, x, z):
        for dx, dz, height in ((0, 0, 2), (1, 0, 1), (0, 1, 1), (-1, 0, 1), (1, 1, 1), (0, -1, 1)):
            for y in range(1, height + 1):
                self.set(x + dx, y, z + dz, self.s.pick([("cobblestone", 3), ("mossy_cobblestone", 2), ("andesite", 2)]))

    def cart(self, x, z, load="white_wool"):
        """A cart 3 long along x and 2 wide from x, z: its bed, its load, its wheels on its sides and its shafts."""
        for dx in range(3):
            for dz in range(2):
                self.set(x + dx, 1, z + dz, SLAB, type="top", waterlogged=False)
                if load and (dx < 2 or self.s.chance(0.5)):
                    self.set(x + dx, 2, z + dz, load, **({"axis": "x"} if load == "hay_block" else {}))
        for wz, facing in ((z - 1, "north"), (z + 2, "south")):
            self.set(x + 1, 1, wz, TRAPDOOR, facing=facing, half="bottom", open=True, powered=False,
                     waterlogged=False)
        for dz in range(2):
            self.set(x + 3, 1, z + dz, FENCE)

    def wool_bin(self, x1, x2, z1, z2):
        """A bin of planks heaped with wool."""
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    self.set(x, 1, z, "dofuscraft:ash_planks")
                else:
                    self.set(x, 1, z, "white_wool")
                    if self.s.chance(0.6):
                        self.set(x, 2, z, "white_wool" if self.s.chance(0.4) else "white_carpet")

    def lean_to(self, x1, x2, back, front, under=None):
        """
        A lean-to of orange canvas against a wall north of it (from z back to z front): posts in front, a roof of
        planks on beams, the canvas over it, banners hanging from its front beam.
        """
        middle = (x1 + x2) // 2
        for x in (x1, middle, x2):
            for y in range(1, WALL_TOP):
                self.set(x, y, front, LOG, axis="y")
        for x in range(x1, x2 + 1):
            for z in range(back, front + 1):
                if z == front:
                    self.set(x, WALL_TOP, z, BEAM, axis="x")
                elif x in (x1, x2):
                    self.set(x, WALL_TOP, z, BEAM, axis="z")
                else:
                    self.set(x, WALL_TOP, z, PLANKS)
                self.set(x, WALL_TOP + 1, z, "orange_carpet")
        for x in range(x1 + 1, x2, 2):
            if x != middle:
                self.set(x, WALL_TOP, front + 1, "orange_wall_banner", facing="south")
        self.set(middle, WALL_TOP - 1, back + 1, "lantern", hanging=True, waterlogged=False)

    # --- the ground, the walls ------------------------------------------------------------------------------------

    def build_ground(self):
        """Grass, and in the courtyards a tangle of beaten earth and sand in their middle, grass along their walls."""
        for x in range(X_MIN, X_MAX + 1):
            for z in range(Z_MIN, Z_MAX + 1):
                for y in range(BASE, 0):
                    self.set(x, y, z, "dirt")
                self.floor[(x, z)] = 0
                area = area_of(x, z)
                if not self.open(x, z):
                    self.set(x, 0, z, "cobblestone")
                    continue
                block = "grass_block"
                if area:
                    x1, x2, z1, z2 = area
                    edge = min(x - x1, x2 - x, z - z1, z2 - z)
                    from_middle = max(abs(x - (x1 + x2) / 2) / max(1, (x2 - x1) / 2),
                                      abs(z - (z1 + z2) / 2) / max(1, (z2 - z1) / 2))
                    grassiness = noise(x, z, 6.0, 1) + max(0, 3 - edge) * 0.12 + (from_middle - 0.6) * 0.6
                    if grassiness <= 0.5:
                        m = noise(x, z, 3.0, 2)
                        block = "coarse_dirt" if m < 0.3 else "packed_mud" if m < 0.68 else "sand"
                if block == "grass_block":
                    self.set(x, 0, z, block, snowy=False)
                else:
                    self.set(x, 0, z, block)

    def build_walls(self):
        """
        The walls: a footing of stone bricks, smooth sandstone in a frame of dark posts every 4 blocks on their faces, a
        beam on top, a coping of slate slabs.
        """
        for (x, z) in self.walls:
            sides = [(dx, dz) for (dx, dz) in DIRS if self.open(x + dx, z + dz)]
            face_x = any(dz for _, dz in sides)  # a face along x (ground north or south of it)
            face_z = any(dx for dx, _ in sides)
            corner = face_x and face_z
            post = corner or face_x and x % 4 == 0 or face_z and z % 4 == 0
            self.set(x, 1, z, self.stones())
            for y in range(2, WALL_TOP):
                if not sides:
                    self.set(x, y, z, "stone_bricks")  # inside the wall
                elif post:
                    self.set(x, y, z, POST, axis="y")
                else:
                    self.set(x, y, z, WALL)
            if corner or post:
                self.set(x, WALL_TOP, z, POST, axis="y")
            elif face_x:
                self.set(x, WALL_TOP, z, BEAM, axis="x")
            elif face_z:
                self.set(x, WALL_TOP, z, BEAM, axis="z")
            else:
                self.set(x, WALL_TOP, z, PLANKS)
            self.set(x, WALL_TOP + 1, z, TILE_SLAB, type="bottom", waterlogged=False)
            self.guarded.add((x, z))

    def build_eaves(self):
        """Eaves of slate stairs along both faces of the walls, with their inner and outer corners."""
        eaves = {}
        for (x, z) in self.walls:
            for dx, dz in DIRS:
                if self.open(x + dx, z + dz):
                    eaves.setdefault((x + dx, z + dz), set()).add((-dx, -dz))  # toward the wall
        for (x, z), towards in eaves.items():
            along_z = [d for d in towards if d[1] != 0]
            along_x = [d for d in towards if d[0] != 0]
            if along_z and along_x:
                wz, wx = along_z[0][1], along_x[0][0]
                # "left" is counterclockwise from facing
                self.set(x, WALL_TOP, z, TILE_STAIRS, **stair(DIRS[(0, wz)], shape="inner_left" if wx == wz else "inner_right"))
            else:
                self.set(x, WALL_TOP, z, TILE_STAIRS, **stair(DIRS[next(iter(towards))]))
        for (x, z) in self.walls:
            for ddx in (-1, 1):
                for ddz in (-1, 1):
                    cx, cz = x + ddx, z + ddz
                    if (self.open(cx, cz) and (cx, cz) not in eaves and (x + ddx, z) in eaves and (x, z + ddz) in eaves
                            and self.open(x + ddx, z) and self.open(x, z + ddz)):
                        self.set(cx, WALL_TOP, cz, TILE_STAIRS,
                                 **stair(DIRS[(0, -ddz)], shape="outer_left" if ddx == ddz else "outer_right"))

    def build_torches(self):
        """Torches on the faces of the walls toward the courtyards, every 6 blocks."""
        for (x, z) in self.walls:
            for (dx, dz), facing in DIRS.items():
                tx, tz = x + dx, z + dz
                if not inside(COURT, tx, tz) or not self.open(tx, tz):
                    continue
                if (x if dz else z) % 6 == 3 and self.get(x, 3, z) in (WALL, POST):
                    self.s.set_if_empty(tx, 3, tz, "wall_torch", facing=facing)

    def build_gates(self):
        for axis, layers, opening in GATES:
            for i, layer in enumerate(layers):
                for o in opening:
                    x, z = (layer, o) if axis == "x" else (o, layer)
                    for y in (1, 2, 3):
                        self.set(x, y, z, "air")
                    self.set(x, 0, z, "dirt_path")
                    self.set(x, WALL_TOP, z, BEAM, axis="z" if axis == "x" else "x")
                    self.reserved.add((x, z))
                if i in (0, 2):
                    self.frame(axis, layer, opening)

    def frame(self, axis, layer, opening):
        """A frame of dark posts on a face of a wall, around an opening, its lintel a beam."""
        for o in (opening.start - 1, opening.stop):
            x, z = (layer, o) if axis == "x" else (o, layer)
            if (x, z) not in self.walls:
                continue  # a tower there
            for y in range(1, WALL_TOP + 1):
                self.set(x, y, z, POST, axis="y")
        for o in opening:
            x, z = (layer, o) if axis == "x" else (o, layer)
            self.set(x, WALL_TOP, z, BEAM, axis="z" if axis == "x" else "x")

    def build_doorways(self):
        for axis, layers, opening, before, after in DOORWAYS:
            for i, layer in enumerate(layers):
                for o in opening:
                    x, z = (layer, o) if axis == "x" else (o, layer)
                    for y in (1, 2, 3):
                        self.set(x, y, z, "air")
                        if i == 0 and before is not None:
                            self.door("exit", before, (x, y, z))
                        if i == 2 and after is not None:
                            self.door("entrance", after, (x, y, z))
                    self.set(x, 0, z, "dirt_path")
                    self.reserved.add((x, z))
                if i in (0, 2):
                    self.frame(axis, layer, opening)

    def door(self, kind, room, cell):
        self.doors.setdefault((kind, room), []).append(cell)

    # --- the houses -----------------------------------------------------------------------------------------------

    def build_houses(self):
        """
        The houses along the north side, side by side: two storeys of smooth sandstone in a frame of dark posts, their roofs of
        slate, their ridges along x, every other one higher. Full inside (dark planks behind their windows).
        """
        for index, (x1, x2, eave) in enumerate(HOUSES):
            first, last = index == 0, index == len(HOUSES) - 1
            bays = [x for x in range(x1 + 1, x2) if (x - x1) % 4 == 2]
            door_x = bays[len(bays) // 2] if bays else (x1 + x2) // 2
            for x in range(x1, x2 + 1):
                for z in range(HOUSE_BACK, HOUSE_FRONT + 1):
                    face = z in (HOUSE_FRONT, HOUSE_BACK) or x == x1 and first or x == x2 and last
                    end = x in (x1, x2)
                    for y in range(1, eave + 1):
                        if not face:
                            self.set(x, y, z, PLANKS if z in (HOUSE_FRONT - 1, HOUSE_BACK + 1) else WALL)
                        elif y == 1:
                            self.set(x, y, z, self.stones())
                        elif end and z in (HOUSE_FRONT, HOUSE_BACK) or (x - x1) % 4 == 0 and z in (HOUSE_FRONT, HOUSE_BACK):
                            self.set(x, y, z, POST, axis="y")
                        elif y in (4, eave):
                            self.set(x, y, z, BEAM, axis="x" if z in (HOUSE_FRONT, HOUSE_BACK) else "z")
                        else:
                            self.set(x, y, z, WALL)
            # windows, a door
            for front, facing in ((HOUSE_FRONT, "north"), (HOUSE_BACK, "south")):
                for x in bays:
                    if front == HOUSE_FRONT and x == door_x:
                        self.set(x, 1, front, DOOR, facing=facing, half="lower", hinge="left", open=False, powered=False)
                        self.set(x, 2, front, DOOR, facing=facing, half="upper", hinge="left", open=False, powered=False)
                        self.set(x, 3, front, BEAM, axis="x")
                    else:
                        for y in (2, 3):
                            self.set(x, y, front, "glass_pane")
                    for y in (5, 6):
                        self.set(x, y, front, "glass_pane")
            self.house_roof(x1, x2, eave, first, last, chimney=x1 + 2 if index % 3 == 1 else None)
            for x in range(x1 - first, x2 + last + 1):
                for z in range(HOUSE_BACK - 1, HOUSE_FRONT + 2):
                    self.guarded.add((x, z))
            # torches on the posts of its front
            for x in range(x1 + 4, x2, 8):
                if self.get(x, 3, HOUSE_FRONT) == POST:
                    self.set(x, 3, HOUSE_FRONT + 1, "wall_torch", facing="south")

    def house_roof(self, x1, x2, eave, first, last, chimney=None):
        """
        A roof of slate along x over z HOUSE_BACK to HOUSE_FRONT (one more on each side, and at the ends of the row),
        its gables of smooth sandstone.
        """
        middle = (HOUSE_BACK + HOUSE_FRONT) // 2
        for x in range(x1 - first, x2 + last + 1):
            for z in range(HOUSE_BACK - 1, HOUSE_FRONT + 2):
                d = min(z - (HOUSE_BACK - 1), (HOUSE_FRONT + 1) - z)
                y = eave + d
                if z == middle:
                    self.set(x, y, z, TILE_SLAB, type="bottom", waterlogged=False)
                else:
                    self.set(x, y, z, TILE_STAIRS, **stair("south" if z < middle else "north"))
                if HOUSE_BACK <= z <= HOUSE_FRONT and x1 <= x <= x2:
                    for gy in range(eave + 1, y):
                        self.set(x, gy, z, WALL)
        if chimney:
            for y in range(eave + 1, eave + 7):
                self.set(chimney, y, HOUSE_BACK + 2, "bricks")
            self.set(chimney, eave + 7, HOUSE_BACK + 2, "campfire", lit=True, signal_fire=False, facing="north",
                     waterlogged=False)

    def build_royal_house(self):
        """
        The house of the Bouftou Royal, east of his court: smooth sandstone in a frame of dark posts, a blue door between blue
        banners, its roof of slate, its ridge along z, a giant gobball head on the front of it looking at the court.
        """
        x1, x2, z1, z2 = ROYAL
        door_z = (z1 + z2) // 2
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                face = x in (x1, x2) or z in (z1, z2)
                corner = x in (x1, x2) and z in (z1, z2)
                post = corner or x in (x1, x2) and (z - z1) % 4 == 0 or z in (z1, z2) and (x - x1) % 4 == 0
                for y in range(1, ROYAL_EAVE):
                    if not face:
                        self.set(x, y, z, PLANKS if x == x1 + 1 else WALL)
                    elif y == 1:
                        self.set(x, y, z, self.stones())
                    elif post:
                        self.set(x, y, z, POST, axis="y")
                    elif y in (5, ROYAL_EAVE - 1):
                        self.set(x, y, z, BEAM, axis="z" if x in (x1, x2) else "x")
                    else:
                        self.set(x, y, z, WALL)
        # its windows, its door
        for z in (z1 + 2, z1 + 3, z2 - 3, z2 - 2, door_z - 4, door_z + 4):
            for y in (2, 3, 6, 7):
                if self.get(x1, y, z) == WALL:
                    self.set(x1, y, z, "glass_pane")
        for z in (door_z - 1, door_z + 1):
            for y in range(1, 5):
                self.set(x1, y, z, POST, axis="y")
        self.set(x1, 1, door_z, ROYAL_DOOR, facing="east", half="lower", hinge="left", open=False, powered=False)
        self.set(x1, 2, door_z, ROYAL_DOOR, facing="east", half="upper", hinge="left", open=False, powered=False)
        self.set(x1, 3, door_z, BEAM, axis="z")
        self.set(x1, 4, door_z, BEAM, axis="z")
        for z in (door_z - 2, door_z + 2):
            self.set(x1 - 1, 4, z, "blue_wall_banner", facing="west")
            self.set(x1 - 1, 3, z + (1 if z > door_z else -1), "wall_torch", facing="west")
        # its roof, its gables
        middle = (x1 + x2) // 2
        for x in range(x1 - 1, x2 + 2):
            for z in range(z1 - 1, z2 + 2):
                d = min(x - (x1 - 1), (x2 + 1) - x)
                y = ROYAL_EAVE + d
                if x == middle:
                    self.set(x, y, z, TILE_SLAB, type="bottom", waterlogged=False)
                else:
                    self.set(x, y, z, TILE_STAIRS, **stair("east" if x < middle else "west"))
                if x1 <= x <= x2 and z1 <= z <= z2:
                    for gy in range(ROYAL_EAVE, y):
                        self.set(x, gy, z, WALL)
        self.giant_head()
        for x in range(x1 - 1, x2 + 2):
            for z in range(z1 - 1, z2 + 2):
                self.guarded.add((x, z))
        for z in range(round(HEAD[2]) - 2, round(HEAD[2]) + 3):
            self.guarded.add((x1 - 2, z))  # over the muzzle

    def giant_head(self):
        """
        A giant gobball head of wool on the front of the roof of the royal house: its face beige, sleepy eyes, a muzzle,
        horns curled on its sides, darker than the slate of the roof.
        """
        hx, hy, hz = HEAD
        rx, ry, rz = HEAD_RADII
        front = {}  # (y, z) -> the x of the face of the head there
        for x in range(math.floor(hx - rx), math.ceil(hx + rx) + 1):
            for y in range(math.floor(hy - ry), math.ceil(hy + ry) + 1):
                for z in range(math.floor(hz - rz), math.ceil(hz + rz) + 1):
                    if ((x - hx) / rx) ** 2 + ((y - hy) / ry) ** 2 + ((z - hz) / rz) ** 2 <= 1:
                        self.set(x, y, z, "white_wool")
                        front[(y, z)] = min(front.get((y, z), x), x)
        # its face, under the wool of its brow
        for (y, z), x in front.items():
            if ((z - hz) / 3.8) ** 2 + ((y - (hy - 1)) / 3.2) ** 2 <= 1:
                self.set(x, y, z, "white_terracotta")
        # its eyes, black under a brown lid, half closed
        ey = round(hy + 0.5)
        for z in (11, 12, 16, 17):
            self.set(front[(ey, z)], ey, z, "black_wool")
            self.set(front[(ey + 1, z)], ey + 1, z, "brown_wool")
        # its muzzle, standing out of its face, its nostrils
        mz = round(hz)
        for y in (ey - 3, ey - 2):
            for z in range(mz - 1, mz + 2):
                self.set(front[(y, z)] - 1, y, z, "white_terracotta")
        for z in (mz - 1, mz + 1):
            self.set(front[(ey - 2, z)] - 1, ey - 2, z, "black_terracotta")
        # its horns: on each side a ring standing across the roof, open toward the bottom of its cheek
        cy = hy + 0.5
        for side in (-1, 1):
            cz = hz + side * (rz + 1)
            for y in range(math.floor(cy - 3), math.ceil(cy + 3) + 1):
                for z in range(math.floor(cz - 3), math.ceil(cz + 3) + 1):
                    r = math.hypot(y - cy, z - cz)
                    inward = (z - cz) * side < 0
                    if 1.1 <= r <= 2.7 and not (inward and y < cy - 0.5):
                        for x in (round(hx) - 1, round(hx)):
                            self.set(x, y, z, "cyan_terracotta")

    def build_towers(self):
        """The watchtowers on both sides of the west gate: stone, a room of planks on top, a slate roof."""
        for cx, cz in TOWERS:
            x1, x2, z1, z2 = cx - 2, cx + 2, cz - 2, cz + 2
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1):
                    edge = x in (x1, x2) or z in (z1, z2)
                    corner = x in (x1, x2) and z in (z1, z2)
                    for y in range(1, 6):
                        self.set(x, y, z, self.s.pick([("stone_bricks", 6), ("mossy_stone_bricks", 2), ("cobblestone", 1)]))
                    for y in range(6, 9):
                        if corner:
                            self.set(x, y, z, POST, axis="y")
                        elif edge:
                            middle = x == cx or z == cz
                            self.set(x, y, z, "air" if middle and y == 7 else PLANKS)
                        else:
                            self.set(x, y, z, "air")
                    self.set(x, 9, z, PLANKS)
                    self.guarded.add((x, z))
            self.set(cx, 8, cz, "lantern", hanging=True, waterlogged=False)
            for level, inset in enumerate(range(-1, 2)):
                y = 9 + level
                a1, a2, b1, b2 = x1 + inset, x2 - inset, z1 + inset, z2 - inset
                for x in range(a1, a2 + 1):
                    self.set(x, y, b1, TILE_STAIRS, **stair("south"))
                    self.set(x, y, b2, TILE_STAIRS, **stair("north"))
                for z in range(b1, b2 + 1):
                    self.set(a1, y, z, TILE_STAIRS, **stair("east"))
                    self.set(a2, y, z, TILE_STAIRS, **stair("west"))
                self.set(a1, y, b1, TILE_STAIRS, **stair("south", shape="outer_left"))
                self.set(a2, y, b1, TILE_STAIRS, **stair("south", shape="outer_right"))
                self.set(a1, y, b2, TILE_STAIRS, **stair("north", shape="outer_right"))
                self.set(a2, y, b2, TILE_STAIRS, **stair("north", shape="outer_left"))
            self.set(cx, 12, cz, TILES)
            self.set(cx, 13, cz, "lantern", hanging=False, waterlogged=False)

    # --- the rooms ------------------------------------------------------------------------------------------------

    def build_sas(self):
        """Where the group gathers: benches along the way in, lanterns, a few crates."""
        self.path(X_MIN, 10, 13, 15)
        self.bench(4, 7, 11, "north")
        self.bench(4, 7, 17, "south")
        for x, z in ((2, 11), (2, 17), (10, 11), (10, 17)):
            self.lantern_post(x, z)
        self.barrels([(2, 1, 1), (3, 1, 1), (2, 1, 2), (2, 2, 1)])
        self.crates([(10, 1, 27), (9, 1, 27), (10, 1, 26)])
        self.hay(2, 27, 2)
        self.hay(3, 27)
        self.sacks([(10, 1, "west"), (9, 1, "south")])

    def build_room_1(self):
        """La Cour de la tonte: an orange lean-to against the middle wall, bins and tubs of wool, sacks, a cart."""
        self.path(14, 22, 13, 15)
        self.path(20, 22, 1, 12)
        self.lean_to(26, 36, 1, 4)
        self.hay(27, 1, 2, "x")
        self.hay(28, 1, 1, "x")
        self.hay(27, 2)
        self.tub(30, 1)
        self.tub(31, 1)
        self.barrels([(33, 1, 1), (34, 1, 1), (33, 2, 1)])
        self.sacks([(35, 1, "south"), (35, 2, "south")])
        self.bench(29, 32, 3, "north")
        self.wool_bin(30, 35, 23, 26)
        self.cart(16, 4)
        self.boulder(37, 10)
        for x, z, facing in ((20, 22, "north"), (27, 19, "north"), (36, 17, "west"), (27, 8, "south")):
            self.statue(x, z, facing)
        self.barrels([(40, 1, 27), (40, 1, 26), (39, 1, 27), (40, 2, 27)])
        self.sacks([(14, 27, "east"), (15, 27, "north"), (14, 26, "east")])
        self.bush(38, 27, 2)
        self.bush(37, 27)
        self.lantern_post(14, 1)
        self.lantern_post(40, 6)
        self.lantern_post(25, 27)

    def build_room_2(self):
        """L'Abreuvoir: a long drinking trough, benches, a cart of wool, bins against the houses."""
        self.path(20, 22, -14, -3)
        self.path(20, 28, -17, -15)
        for x in range(6, 13):
            self.set(x, 1, -10, "water_cauldron", level=3)
        for x in (5, 13):
            self.set(x, 1, -10, LOG, axis="y")
        self.bench(7, 11, -8, "south")
        self.wool_bin(3, 7, -29, -27)
        self.wool_bin(11, 14, -29, -27)
        self.cart(8, -22)
        self.hay(26, -4, 2)
        self.hay(27, -4)
        self.hay(27, -5)
        self.barrels([(2, 1, -3), (3, 1, -3), (2, 1, -4)])
        self.sacks([(25, -29, "south"), (26, -29, "south"), (27, -28, "west")])
        for x, z, facing in ((11, -16, "east"), (16, -24, "north"), (26, -9, "west")):
            self.statue(x, z, facing)
        self.bush(2, -16, 2)
        self.bush(2, -17)
        self.lantern_post(18, -3)
        self.lantern_post(28, -27)
        self.lantern_post(2, -22)

    def build_room_3(self):
        """La Cour des hamacs: hammocks under a striped awning against the houses, a cart, bushes."""
        self.path(32, 58, -17, -15)
        x1, x2, back, front = 36, 54, -29, -26
        for x in range(x1, x2 + 1):
            for z in range(back, front + 1):
                self.set(x, WALL_TOP, z, "orange_wool" if (x - x1) // 2 % 2 == 0 else "white_wool")
        for x in range(x1, x2 + 1, 6):
            for y in range(1, WALL_TOP):
                self.set(x, y, front, FENCE)
        for a in (38, 44, 50):
            for x in (a - 1, a + 3):
                for y in (1, 2):
                    self.set(x, y, back + 1, FENCE)
            for x in range(a, a + 3):
                self.set(x, 1, back + 1, TRAPDOOR, facing="north", half="top", open=False, powered=False,
                         waterlogged=False)
                self.set(x, 2, back + 1, "orange_carpet" if (x - a) % 2 else "white_carpet")
        self.cart(40, -9)
        self.wool_bin(52, 56, -9, -6)
        for x, z, facing in ((44, -21, "north"), (50, -11, "south"), (37, -12, "east")):
            self.statue(x, z, facing)
        for x, z, height in ((32, -4, 2), (33, -4, 1), (32, -5, 1), (58, -29, 2), (57, -29, 1), (58, -28, 1),
                             (58, -4, 1)):
            self.bush(x, z, height)
        self.sacks([(32, -29, "south"), (33, -29, "south")])
        self.lantern_post(32, -21)
        self.lantern_post(58, -21)
        self.lantern_post(45, -3)

    def build_room_4(self):
        """La Cour du foin: a lean-to of hay against the houses, a heap of crates, sacks and hay."""
        self.path(62, 76, -17, -15)
        self.path(74, 76, -14, -3)
        self.lean_to(64, 72, -29, -26)
        for x in range(65, 72):
            self.hay(x, -29, 2 if x % 3 else 1, "x")
            if x % 2:
                self.hay(x, -28, 1, "z")
        # the heap
        for x, z, height in ((82, -21, 2), (83, -21, 1), (82, -20, 1)):
            self.hay(x, z, height, "x")
        self.barrels([(84, 1, -21), (85, 1, -21), (84, 2, -21), (85, 1, -20)])
        self.crates([(83, 1, -19), (84, 1, -19), (83, 2, -19)])
        self.sacks([(81, -20, "west"), (82, -19, "west"), (86, -21, "east")])
        self.cart(65, -7, "hay_block")
        for x, z, facing in ((70, -12, "east"), (84, -10, "west"), (79, -25, "south")):
            self.statue(x, z, facing)
        self.hay(90, -3, 2)
        self.hay(89, -3)
        self.hay(90, -4)
        self.bush(90, -29, 2)
        self.bush(89, -29)
        self.lantern_post(62, -3)
        self.lantern_post(90, -12)
        self.lantern_post(77, -29)

    def build_room_5(self):
        """The court of the Bouftou Royal: a ring of statues around his place, its middle flat, things along its walls."""
        self.path(74, 76, 1, 4)
        self.path(58, 64, 13, 15)
        bx, _, bz = BOSS
        for x, z in STATUES:
            if abs(x - bx) > abs(z - bz):
                facing = "east" if x < bx else "west"
            else:
                facing = "south" if z < bz else "north"
            self.statue(x, z, facing)
        self.cart(60, 3)
        self.cart(60, 24, "hay_block")
        self.wool_bin(84, 88, 1, 3)
        self.barrels([(58, 1, 27), (59, 1, 27), (58, 1, 26), (58, 2, 27)])
        self.sacks([(66, 27, "north"), (67, 27, "north"), (82, 27, "north")])
        self.tub(70, 27)
        self.tub(78, 27)
        for x, z, height in ((89, 27, 2), (90, 27, 1), (90, 26, 2), (58, 1, 1), (58, 2, 1)):
            self.bush(x, z, height)
        for x, z in ((66, 2), (82, 5), (66, 26), (86, 26)):
            self.lantern_post(x, z)

    def build_yard(self):
        """The yard between room 1 and room 5: the way out, a garden, a bench."""
        self.path(48, 57, 13, 15)
        self.path(48, 50, 16, Z_MAX)
        for x in range(45, 48):
            for z in range(3, 9):
                self.set(x, 0, z, "grass_block", snowy=False)
                self.set(x, 1, z, self.s.pick([(flower, 1) for flower in FLOWERS] + [("short_grass", 2)]))
        self.bush(44, 2, 2)
        self.bush(44, 9)
        self.bench(51, 53, 5, "north")
        self.lantern_post(52, 12)
        self.lantern_post(46, 17)
        self.barrels([(54, 1, 27), (53, 1, 27), (54, 2, 27)])
        self.hay(44, 27, 2)
        self.hay(45, 27)

    # --- around ---------------------------------------------------------------------------------------------------

    def outside(self, x, z):
        return X_MIN <= x <= X_MAX and Z_MIN <= z <= Z_MAX and not inside(COURT, x, z) and (x, z) not in self.built

    def tree(self, tx, tz):
        rng = self.s.random
        height = rng.randint(5, 7)
        log, palette = self.s.pick(TREE_TYPES)
        for y in range(1, height + 1):
            self.set(tx, y, tz, log, axis="y")
        radius = rng.uniform(2.4, 3.2)
        vertical = rng.uniform(2.0, 2.6)
        cy = height + 1
        r = math.ceil(radius)
        for x in range(tx - r, tx + r + 1):
            for z in range(tz - r, tz + r + 1):
                if not self.outside(x, z):
                    continue
                for y in range(cy - math.ceil(vertical), cy + math.ceil(vertical) + 1):
                    if y < 3 or (x, y, z) in self.s.blocks:
                        continue
                    d = ((x - tx) / radius) ** 2 + ((y - cy) / vertical) ** 2 + ((z - tz) / radius) ** 2
                    if d <= 1 + rng.uniform(-0.15, 0.1):
                        self.set(x, y, z, self.s.pick(palette), persistent=True, distance=1, waterlogged=False)
        for x in range(tx - 1, tx + 2):
            for z in range(tz - 1, tz + 2):
                if self.get(x, 0, z) == "grass_block" and self.s.chance(0.4):
                    self.set(x, 0, z, "podzol", snowy=False)

    def build_trees(self):
        """Trees in the meadow around, not in front of the gates."""
        rng = self.s.random
        spots = []
        for x in range(X_MIN + 3, X_MAX - 2, 8):
            spots += [(x + rng.randint(-1, 1), Z_MIN + 3), (x + rng.randint(-1, 1), Z_MAX - 3)]
        for z in range(Z_MIN + 11, Z_MAX - 6, 8):
            spots += [(X_MIN + 3, z + rng.randint(-1, 1)), (X_MAX - 3, z + rng.randint(-1, 1))]
        for tx, tz in spots:
            if not self.outside(tx, tz) or (tx, tz) in self.reserved or self.get(tx, 0, tz) != "grass_block":
                continue
            if any((tx + dx, tz + dz) in self.reserved for dx in range(-3, 4) for dz in range(-3, 4)):
                continue
            self.tree(tx, tz)

    def build_plants(self):
        """Grass and flowers in the courtyards, tall grass, ferns and bushes in the meadow around."""
        for (x, z) in self.floor:
            if (x, z) in self.reserved or self.get(x, 0, z) not in ("grass_block", "podzol") or not self.is_empty(x, 1, z):
                continue
            if self.outside(x, z):
                roll = self.s.random.random()
                if roll < 0.4:
                    self.set(x, 1, z, "short_grass")
                elif roll < 0.48:
                    self.set(x, 1, z, "fern")
                elif roll < 0.51:
                    self.set(x, 1, z, self.s.pick([(flower, 1) for flower in FLOWERS]))
                elif roll < 0.6 and self.is_empty(x, 2, z):
                    plant = self.s.pick([("tall_grass", 3), ("large_fern", 2)])
                    self.set(x, 1, z, plant, half="lower")
                    self.set(x, 2, z, plant, half="upper")
                elif roll < 0.62:
                    self.bush(x, z)
            elif area_of(x, z):
                if self.s.chance(0.14):
                    self.set(x, 1, z, "short_grass")
                elif self.s.chance(0.02):
                    self.set(x, 1, z, self.s.pick([(flower, 1) for flower in FLOWERS]))

    def build_guards(self):
        """
        Invisible walls (barriers) GUARD high over the walls and the roofs: nobody climbs on them from what stands in
        the rooms, nor leaps there or over them with Bond (it doesn't land on barriers, nor sees through them, see
        IopSpells#landing).
        """
        tops = {}
        for (x, y, z), (name, _) in self.s.blocks.items():
            if (x, z) in self.guarded and name != "minecraft:air":
                tops[(x, z)] = max(tops.get((x, z), 0), y)
        for (x, z), top in tops.items():
            if top < WALL_TOP:
                continue  # nothing high there: the ground of a room
            for y in range(top + 1, top + GUARD + 1):
                self.s.set_if_empty(x, y, z, "barrier")

    def connect(self):
        """The fences and the panes joined to their neighbours (the template keeps the sides it is given)."""
        blocks = self.s.blocks
        for (x, y, z), (name, properties) in list(blocks.items()):
            fence = name.endswith("_fence")
            if not fence and not name.endswith("glass_pane"):
                continue
            joined = dict(properties)
            for (dx, dz), side in DIRS.items():
                neighbour = blocks.get((x + dx, y, z + dz))
                joined[side] = "false"
                if neighbour is None:
                    continue
                other, other_properties = neighbour
                if fence and other.endswith("_fence") or not fence and other.endswith("glass_pane"):
                    joined[side] = "true"
                elif fence and other.endswith("_fence_gate"):
                    across_x = other_properties["facing"] in ("north", "south")
                    joined[side] = str(across_x == (dx != 0)).lower()
                elif other.endswith(SOLID):
                    joined[side] = "true"
            joined["waterlogged"] = "false"
            blocks[(x, y, z)] = (name, joined)

    def clear_air(self):
        """Air above the floors, so that the dungeon takes the place of what was there (trees, hills, water)."""
        for (x, z), floor in self.floor.items():
            for y in range(floor + 1, CEILING + 1):
                self.s.set_if_empty(x, y, z, "air")


def tiles(structure):
    """The dungeon cut in six: three along x, two along z (at z = 0)."""
    parts = {}
    for position, block in structure.blocks.items():
        x, _, z = position
        name = ("nord" if z < 0 else "sud") + "_" + ("1" if x < 31 else "2" if x < 69 else "3")
        part = parts.setdefault(name, Structure(SEED))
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
        "# Places the Cour du Bouftou Royal (dungeon of the Bouftou Royal) made by tools/structures/cour_du_bouftou_royal.py.",
        "# Stand where its gate should be and look where it should go: it is built in front of you,",
        f"# {ahead} blocks ahead, {left} on your left, {right} on your right. Its templates are placed by the function of that side.",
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
            f"# The Cour du Bouftou Royal, built toward the {facing} (made by tools/structures/cour_du_bouftou_royal.py).",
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
            f"# The Cour du Bouftou Royal, built toward the {facing}, placed from the marker of {NAME}/{facing}:",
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
            'sont pas chargés en 30 secondes, ou elle dépasse du monde. Relance la fonction au même endroit, en regardant du même côté.",'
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


def clear(court, x, z, high=2):
    """Nothing in the way at x, z: ground to stand on, and only air or plants over it."""
    return court.get(x, 0, z) in GROUND and all(court.get(x, y, z) in (None, "air") + PLANTS for y in range(1, high + 1))


def spawn_points(court, room, count, taken):
    """
    Where the mobs of a room come out of the ground: with room around (nothing in the way next to it), away from the
    way in, each as far as can be from the others (up to 8 blocks) and not too far from the way in.
    """
    x1, x2, z1, z2 = ROOMS[room]
    ex, _, ez = ENTRIES[room]
    candidates = []
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            if not all(clear(court, x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
                continue
            entry = math.hypot(x - ex, z - ez)
            if 7 <= entry <= 22:
                candidates.append((x, z, entry))
    points = []
    for _ in range(count):
        def score(c):
            spread = min([math.hypot(c[0] - tx, c[1] - tz) for tx, tz in taken + [(ex, ez)]])
            return min(spread, 8), -abs(c[2] - 12)
        x, z, _ = max(candidates, key=score)
        taken.append((x, z))
        points.append((x, 1, z))
    return points


def write_plan(court):
    """The plan of the dungeon in local coordinates, for com.dofuscraft.dungeon.DungeonPlan."""
    rooms = []
    for room in range(1, 6):
        x1, x2, z1, z2 = ROOMS[room]
        ex, ey, ez = ENTRIES[room]
        assert room_of(ex, ez) == room and court.get(ex, ey - 1, ez) in GROUND, room
        assert all(court.is_empty(ex, y, ez) for y in (ey, ey + 1)), room
        mobs = ROOM_MOBS[room]
        taken = []
        points = []
        if mobs[0] == "royal_gobball":
            bx, by, bz = BOSS
            assert all(clear(court, bx + dx, bz + dz, 4) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
            taken.append((bx, bz))
            points.append(BOSS)
        points += spawn_points(court, room, len(mobs) - len(points), taken)
        rooms.append({
            "name": f"dungeon.dofuscraft.{NAME}.room.{room}",
            # where the players are in the room: these columns, from under its ground up to above its props
            "y": [-2, 14],
            "columns": [[z, x1, x2] for z in range(z1, z2 + 1)],
            "entry": list(ENTRIES[room]),
            # its doors: open while it waits for players, the entrance closed from the fight on, the exit open once
            # its mobs are dead until its players went through it
            "entrance": [list(cell) for cell in sorted(court.doors[("entrance", room)], key=lambda c: (c[1], c[0], c[2]))],
            "exit": [list(cell) for cell in sorted(court.doors[("exit", room)], key=lambda c: (c[1], c[0], c[2]))],
            "grade": room,
            "base": BASE_MOBS,  # those always there, the others one per player after the fourth, in this order
            "mobs": [{"type": f"dofuscraft:{mob}", "pos": list(pos)} for mob, pos in zip(mobs, points)],
        })
    for key, cells in court.doors.items():
        assert all(court.get(*cell) == "air" for cell in cells), key
    rx, ry, rz = RESPAWN
    assert room_of(rx, rz) is None and inside(SAS, rx, rz) and court.get(rx, ry - 1, rz) in GROUND
    assert all(court.is_empty(rx, y, rz) for y in (ry, ry + 1))
    plan = {
        "_comment": "made by tools/structures/cour_du_bouftou_royal.py: local coordinates of the dungeon (x forward, "
                    "z to the right, y up), the anchor is where the player who placed it stood",
        "name": f"dungeon.dofuscraft.{NAME}",
        "anchor": list(ANCHOR),
        # the courtyards and the meadow around: players there keep the dungeon as it is
        "bounds": [X_MIN, BASE, Z_MIN, X_MAX, CEILING + 3, Z_MAX],
        # the players who die in it come back there, in the sas
        "respawn": list(RESPAWN),
        # its doors are of wool, its mobs come out of the earth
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


def build():
    court = Court()
    court.build_ground()
    court.build_walls()
    court.build_eaves()
    court.build_houses()
    court.build_royal_house()
    court.build_towers()
    court.build_gates()
    court.build_doorways()
    court.build_sas()
    court.build_room_1()
    court.build_room_2()
    court.build_room_3()
    court.build_room_4()
    court.build_room_5()
    court.build_yard()
    court.build_torches()
    court.build_trees()
    court.build_plants()
    court.build_guards()
    court.connect()
    court.clear_air()
    return court


def main():
    court = build()
    placed = {}
    for name, part in sorted(tiles(court.s).items()):
        origin, _ = part.bounds()
        size, palette, count = write(part, STRUCTURES / NAME / f"{name}.nbt")
        assert max(size) <= 48, f"{name} is {size}: a structure block saves up to 48 blocks per side"
        placed[name] = (origin, size)
        print(f"{NAME}/{name}: {size[0]} x {size[1]} x {size[2]} from {origin}, {count} blocks, {palette} states")
    write_functions(placed)
    write_plan(court)


if __name__ == "__main__":
    main()
