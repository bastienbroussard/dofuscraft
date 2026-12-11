"""
Generates the Grange du Tournesol Affamé, the dungeon of the Tournesol Affamé, as vanilla structure templates
(src/main/resources/data/dofuscraft/structure/grange_tournesol_affame/*.nbt), the function that places them all at
once (src/main/resources/data/dofuscraft/function/grange_tournesol_affame.mcfunction) and the plan of the dungeon it
makes then (src/main/resources/data/dofuscraft/dungeon/grange_tournesol_affame.json: its rooms, their mobs, their
doors).

In game: stand where its gate should be, look where the farm should go and run
    /function dofuscraft:grange_tournesol_affame
The farm is built in front of you, its gate just ahead: 98 blocks ahead, 47 on your left, 15 on your right.

A farm at the surface, closed by a palisade of chestnut stakes, in a field of sunflowers. Its rooms are paddocks
between hedges (invisible walls over them), the barn in the middle of the far row; one goes through them in a U:

    z -31 +----------------------+=============================+------------------------------+
          | 2. Potager           #  3. Grange (the barn, roofed) #  4. Champ de blé            |
          | (vegetable beds)     >  (stalls under the hay loft)  >  (wheat, well, cart)        |
          |                      #                               #                             |
    z 0   +--------v-------------+===============================+------------v-----------------+
          | sas  |  1. Enclos des épouvantails  |  yard (farmhouse)  |  5. the Tournesol Affamé    |
   gate > |      >  (wheat, scarecrows)          |  <                    (giant sunflowers)       |
          |      |                               |        v           |                          |
    z 31  +-----------------------------------------------south gate-------------------------------+
          x 0    11                             41       59                                      97

- the sas (x 1-10), where the group gathers: the gate of the palisade opens on it, always open;
- 1. the paddock of the scarecrows, 2. the vegetable garden, 3. the barn, 4. the wheat field, 5. the boss: a meadow
  with giant sunflowers in its corners, patches of loose earth and stacks of hay;
- the yard of the farmhouse, between room 5 and the south gate: the way out.
From a room to the next one, a doorway 3 wide and 3 high through a wall 3 thick: its layer on the side of the room
before is the exit of that room, its layer on the side of the room after the entrance of that one (see DOORWAYS); the
dungeon seals them with brambles while the fights go on.

Local coordinates: x forward (where the player who places it looks), z to their right, y up, y = 0 the ground under
the feet of that player (a grass block). The farm is cut in six templates (a structure block saves up to 48 blocks per
side): each can be loaded in a structure block, retouched and saved again, the function says where each one goes.
Running this script again overwrites them.

Run with: python tools/structures/grange_tournesol_affame.py
Only the standard library is needed (and structure_kit.py next to it).
"""
import json
import math

from structure_kit import STRUCTURES, Structure, write

SEED = 23
NAME = "grange_tournesol_affame"
FUNCTIONS = STRUCTURES.parent / "function"

BASE = -3  # bottom of the ground: 4 blocks under the feet of the player, still in a superflat world
CEILING = 18  # over the ridge of the barn and the heads of the giant sunflowers: the templates stay 48 high
WEST, EAST, NORTH, SOUTH = 0, 97, -31, 31  # the palisade
MEADOW = 6  # the field of sunflowers around it
PALISADE_TOP = 5
HEDGE_TOP = 5
BARN_TOP = 7  # top of the walls of the barn
# the invisible walls (barriers) this high over the hedges and the palisade: higher than one jumps from what stands in
# the rooms (a stack of hay), and Bond doesn't land on them
GUARD = 7
ANCHOR = (-3, 1, 16)  # the feet of the player who places it: in front of the gate, looking at it
RESPAWN = (5, 1, 16)  # the players who die in the farm come back there (feet), in the sas

# the rooms (x from, x to, z from, z to), the sas and the yard: what is between the walls
ROOMS = {1: (14, 40, 2, 30), 2: (1, 26, -30, -2), 3: (30, 58, -30, -2), 4: (62, 96, -30, -2), 5: (62, 96, 2, 30)}
SAS = (1, 10, 2, 30)
YARD = (44, 58, 2, 30)
# the hedges between them (x from, x to, z from, z to), and the barn: its walls 3 thick around room 3, its roof
HEDGES = [(11, 13, 2, 30), (41, 43, 2, 30), (59, 61, 2, 30), (1, 26, -1, 1), (62, 96, -1, 1)]
BARN = (27, 61, -33, 1)
LOFT = range(-30, -25)  # z of the hay loft along the north wall of the barn, over the stalls
BEAMS = (37, 44, 51)  # x of the tie beams of the barn, its lanterns under them
# The doorways, 3 wide and 3 high, through the walls 3 thick: the axis across the wall, its 3 layers from the side one
# comes from, the 3 cells along it, the room before it and the room after it. The layer next to the room before is
# its exit, the layer next to the room after its entrance (sealed by the dungeon), the middle one between rooms.
DOORWAYS = [
    ("x", (11, 12, 13), range(15, 18), None, 1),  # from the sas
    ("z", (1, 0, -1), range(19, 22), 1, 2),
    ("x", (27, 28, 29), range(-17, -14), 2, 3),  # into the barn
    ("x", (59, 60, 61), range(-17, -14), 3, 4),  # out of the barn
    ("z", (-1, 0, 1), range(84, 87), 4, 5),
    ("x", (61, 60, 59), range(15, 18), 5, None),  # to the yard
]
# the gates of the palisade, always open: the way in (west) and the way out (south, from the yard)
GATES = [("x", WEST, range(15, 18)), ("z", SOUTH, range(50, 53))]
# where the players caught in the doorway of a room are put as it closes: just past it (feet)
ENTRIES = {1: (15, 1, 16), 2: (20, 1, -3), 3: (31, 1, -16), 4: (63, 1, -16), 5: (85, 1, 3)}
BOSS = (79, 1, 16)  # the Tournesol Affamé, in the middle of its meadow
# the giant sunflowers of room 5: their stem (x, z), its height, where their head looks along x
GIANT_SUNFLOWERS = [(65, 6, 8, 1), (65, 26, 9, 1), (93, 6, 9, -1), (93, 26, 8, -1)]

# The dungeon (written in data/dofuscraft/dungeon/grange_tournesol_affame.json, run by com.dofuscraft.dungeon): the
# mobs of each room, of the grade of the room (its number): the first BASE_MOBS from 1 to 4 players, then one each, up
# to 8. The boss comes with three of the field (the four of a player alone), the others one per player after them.
BASE_MOBS = 4
ROOM_MOBS = {
    1: ["scarecro", "wild_sunflower", "wild_sunflower", "country_guardian",
        "demonic_rose", "evil_dandelion", "wild_sunflower", "scarecro"],
    2: ["demonic_rose", "demonic_rose", "evil_dandelion", "evil_dandelion",
        "wild_sunflower", "country_guardian", "demonic_rose", "evil_dandelion"],
    3: ["country_guardian", "country_guardian", "demonic_rose", "scarecro",
        "evil_dandelion", "wild_sunflower", "demonic_rose", "scarecro"],
    4: ["wild_sunflower", "evil_dandelion", "scarecro", "demonic_rose",
        "country_guardian", "wild_sunflower", "evil_dandelion", "demonic_rose"],
    5: ["famished_sunflower", "country_guardian", "evil_dandelion", "demonic_rose",
        "scarecro", "wild_sunflower", "country_guardian", "demonic_rose"],
}
# the doors of the dungeon are of brambles, the mobs come out of loose earth, its dust brown
SEAL = "dofuscraft:bramble_seal"
GROUND_PARTICLES = "minecraft:rooted_dirt"
DUST = 0x6B4A2B

LEAVES = ("dofuscraft:ash_leaves", {"persistent": "true", "distance": "1", "waterlogged": "false"})
LOG = "dofuscraft:chestnut_log"
STRIPPED = "dofuscraft:stripped_chestnut_log"
PLANKS = "dofuscraft:walnut_planks"  # the red-brown boards of the barn, in its frame of chestnut
SLAB = "dofuscraft:chestnut_slab"
STAIRS = "dofuscraft:chestnut_stairs"
TRAPDOOR = "dofuscraft:chestnut_trapdoor"
DOOR = "dofuscraft:chestnut_door"
FENCE = "dofuscraft:ash_fence"
GATE = "dofuscraft:ash_fence_gate"
WALL = "smooth_sandstone"
# what the mobs come out of, and what stands on the ground without being in the way
GROUND = ("grass_block", "dirt_path", "coarse_dirt", "rooted_dirt", "dirt")
FLOWERS = ("dandelion", "poppy", "cornflower", "oxeye_daisy", "azure_bluet")
PLANTS = ("short_grass",) + FLOWERS
# what a fence (or a pane) leans on
SOLID = ("_log", "_planks", "_wood", "cobblestone", "hay_block", "bricks", "smooth_sandstone", "_wool")
SIDES = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}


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


def roof_at(z):
    """The slab of the roof of the barn over z: its y and its half, half a block higher each block toward the ridge."""
    _, _, z1, z2 = BARN
    k = min(z - (z1 - 1), (z2 + 1) - z)
    return BARN_TOP + (k + 1) // 2, "top" if k % 2 == 0 else "bottom"


class Farm:
    def __init__(self):
        self.s = Structure(SEED)
        self.floor = {}  # (x, z) -> height of the block one walks on there: the air above it is cleared
        self.doors = {}  # ("entrance" or "exit", room) -> the cells of the doorway that the dungeon seals
        self.walls = {}  # (x, z) -> the top of the wall there: guarded
        self.reserved = set()  # (x, z) of the paths and doorways: no plant nor decoration there

    # --- blocks ---------------------------------------------------------------------------------------------------

    def set(self, x, y, z, name, **properties):
        self.s.set(x, y, z, name, **properties)

    def get(self, x, y, z):
        return self.s.get(x, y, z)

    def leaves(self, x, y, z):
        self.s.set(x, y, z, LEAVES[0], **LEAVES[1])

    def is_empty(self, x, y, z):
        return self.get(x, y, z) in (None, "air")

    def path(self, x1, x2, z1, z2):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                self.set(x, 0, z, "dirt_path")
                self.reserved.add((x, z))

    def hay(self, x, z, height=1, axis="y"):
        for y in range(1, height + 1):
            self.set(x, y, z, "hay_block", axis=axis)

    def lantern_post(self, x, z, height=2):
        for y in range(1, height + 1):
            self.set(x, y, z, FENCE)
        self.set(x, height + 1, z, "lantern", hanging=False, waterlogged=False)

    # --- the ground, the palisade, the hedges ---------------------------------------------------------------------

    def build_ground(self):
        for x in range(WEST - MEADOW, EAST + MEADOW + 1):
            for z in range(NORTH - MEADOW, SOUTH + MEADOW + 1):
                for y in range(BASE, 0):
                    self.set(x, y, z, "dirt")
                self.set(x, 0, z, "grass_block", snowy=False)
                self.floor[(x, z)] = 0

    def build_palisade(self):
        for x in range(WEST, EAST + 1):
            for z in range(NORTH, SOUTH + 1):
                if x not in (WEST, EAST) and z not in (NORTH, SOUTH):
                    continue
                if z == NORTH and BARN[0] <= x <= BARN[1]:
                    continue  # the north wall of the barn there
                corner = x in (WEST, EAST) and z in (NORTH, SOUTH)
                top = PALISADE_TOP + 2 if corner else PALISADE_TOP
                for y in range(1, top + 1):
                    self.set(x, y, z, LOG, axis="y")
                if corner:
                    self.set(x, top + 1, z, "lantern", hanging=False, waterlogged=False)
                elif (x + z) % 2 == 0:
                    self.set(x, top + 1, z, FENCE)  # its stakes pointed
                self.wall(x, z, top)
        for axis, line, opening in GATES:
            for o in opening:
                x, z = (line, o) if axis == "x" else (o, line)
                for y in (1, 2, 3):
                    self.set(x, y, z, "air")
                self.set(x, 4, z, STRIPPED, axis="z" if axis == "x" else "x")
                self.set(x, 0, z, "dirt_path")
                self.reserved.add((x, z))
            for o in (opening.start - 1, opening.stop):
                x, z = (line, o) if axis == "x" else (o, line)
                for y in range(1, PALISADE_TOP + 2):
                    self.set(x, y, z, LOG, axis="y")
                self.set(x, PALISADE_TOP + 2, z, "lantern", hanging=False, waterlogged=False)

    def wall(self, x, z, top):
        """The column is a wall, its top at top: invisible walls go over it (see build_guards)."""
        self.walls[(x, z)] = top

    def build_hedges(self):
        for x1, x2, z1, z2 in HEDGES:
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1):
                    for y in range(1, HEDGE_TOP + 1):
                        self.leaves(x, y, z)
                    if self.s.chance(0.15):
                        self.leaves(x, HEDGE_TOP + 1, z)
                    self.wall(x, z, HEDGE_TOP)

    # --- the barn -------------------------------------------------------------------------------------------------

    def build_barn(self):
        x1, x2, z1, z2 = BARN
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                in_x = x1 + 3 <= x <= x2 - 3
                in_z = z1 + 3 <= z <= z2 - 3
                if in_x and in_z:
                    continue
                corner = not in_x and not in_z
                along = "x" if in_x else "z"
                outer = x in (x1, x2) or z in (z1, z2)
                face = outer or x in (x1 + 2, x2 - 2) or z in (z1 + 2, z2 - 2)
                pillar = corner or face and (x if along == "x" else z) % 6 == 0
                for y in range(1, BARN_TOP):
                    if pillar:
                        self.set(x, y, z, LOG, axis="y")
                    elif y == 1 and outer:
                        self.set(x, y, z, "mossy_cobblestone" if self.s.chance(0.3) else "cobblestone")
                    else:
                        self.set(x, y, z, PLANKS)
                if corner:
                    self.set(x, BARN_TOP, z, LOG, axis="y")
                else:
                    self.set(x, BARN_TOP, z, STRIPPED, axis=along)
        # its gables, under the roof
        for x in (x1, x2):
            for z in range(z1, z2 + 1):
                top, _ = roof_at(z)
                for y in range(BARN_TOP + 1, top):
                    if y == BARN_TOP + 1:
                        self.set(x, y, z, STRIPPED, axis="z")
                    else:
                        self.set(x, y, z, PLANKS)
            # the door of the hay loft, high in the gable
            for z in range(-17, -14):
                for y in (10, 11):
                    self.set(x, y, z, TRAPDOOR, facing="west" if x == x1 else "east", half="bottom", open=True,
                             powered=False, waterlogged=False)
        # its roof of brick slabs, invisible walls over it (nothing lands on it)
        for x in range(x1 - 1, x2 + 2):
            for z in range(z1 - 1, z2 + 2):
                y, half = roof_at(z)
                self.set(x, y, z, "brick_slab", type=half, waterlogged=False)
                for dy in (1, 2):
                    self.s.set_if_empty(x, y + dy, z, "barrier")

    def build_barn_inside(self):
        x1, x2, z1, z2 = ROOMS[3]
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                n = noise(x, z, 3.0, 3)
                self.set(x, 0, z, "rooted_dirt" if n > 0.7 else "coarse_dirt" if n > 0.4 else "dirt")
        self.path(x1, x2, -17, -15)
        # the tie beams, lanterns under them
        for bx in BEAMS:
            for z in range(z1, z2 + 1):
                self.set(bx, BARN_TOP, z, STRIPPED, axis="z")
            for z in (-20, -10):
                self.set(bx, BARN_TOP - 1, z, "lantern", hanging=True, waterlogged=False)
        # the hay loft along the north wall, on posts, the stalls under it
        front = LOFT[-1]
        posts = (30, 34, 39, 44, 49, 54, 58)
        for x in range(x1, x2 + 1):
            for z in LOFT:
                self.set(x, 4, z, PLANKS)
            self.set(x, 5, front, FENCE)
        for px in posts:
            for y in (1, 2, 3):
                self.set(px, y, front, LOG, axis="y")
        for a, b in zip(posts, posts[1:]):
            for z in LOFT[:-1]:
                if b != x2:
                    self.set(b, 1, z, FENCE)
            middle = (a + b) // 2
            for x in range(a + 1, b):
                if x == middle:
                    self.set(x, 1, front, GATE, facing="south", in_wall=False, open=False, powered=False)
                else:
                    self.set(x, 1, front, FENCE)
            self.set(middle, 3, LOFT[1], "lantern", hanging=True, waterlogged=False)
            for x in range(a + 1, b):
                for z in LOFT[:-1]:
                    if self.s.chance(0.3) and self.is_empty(x, 1, z):
                        self.hay(x, z, axis=self.s.pick([("x", 1), ("z", 1), ("y", 2)]))
        # hay on the loft, filled with invisible walls up to the roof: one doesn't get up there
        for x in range(x1, x2 + 1):
            for z in LOFT:
                if z != front and self.s.chance(0.6):
                    self.set(x, 5, z, "hay_block", axis="y")
                    if self.s.chance(0.4):
                        self.set(x, 6, z, "hay_block", axis=self.s.pick([("x", 1), ("z", 1)]))
                top, _ = roof_at(z)
                for y in range(5, top):
                    self.s.set_if_empty(x, y, z, "barrier")
        # stacks of hay, a cart, pumpkins along the south wall, lanterns in its corners
        for x, z, height in ((31, -3, 2), (32, -3, 1), (31, -4, 1), (56, -3, 2), (57, -3, 2), (57, -4, 1),
                             (45, -3, 1), (46, -3, 2), (38, -22, 1), (50, -11, 2), (51, -11, 1)):
            self.hay(x, z, height)
        self.cart(40, -6, "hay_block")
        for x, z in ((53, -3), (54, -3), (55, -4)):
            self.set(x, 1, z, "pumpkin")
        self.lantern_post(30, -2)
        self.lantern_post(58, -2)

    def cart(self, x, z, load):
        """A cart 3 long along x and 2 wide from x, z: its bed, its load, its wheels on its sides and its shafts."""
        for dx in range(3):
            for dz in range(2):
                self.set(x + dx, 1, z + dz, SLAB, type="top", waterlogged=False)
                if load and (dx < 2 or self.s.chance(0.5)):
                    self.set(x + dx, 2, z + dz, load, **({"axis": "x"} if load == "hay_block" else {}))
        for wz, facing in ((z - 1, "north"), (z + 2, "south")):
            self.set(x + 1, 1, wz, TRAPDOOR, facing=facing, half="bottom", open=True, powered=False, waterlogged=False)
        for dz in range(2):
            self.set(x + 3, 1, z + dz, FENCE)

    # --- the doorways ---------------------------------------------------------------------------------------------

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
                # a frame of logs on both faces of the wall
                if i in (0, 2):
                    for o in (opening.start - 1, opening.stop):
                        x, z = (layer, o) if axis == "x" else (o, layer)
                        for y in (1, 2, 3, 4):
                            self.set(x, y, z, LOG, axis="y")
                    for o in opening:
                        x, z = (layer, o) if axis == "x" else (o, layer)
                        self.set(x, 4, z, STRIPPED, axis="z" if axis == "x" else "x")

    def door(self, kind, room, cell):
        self.doors.setdefault((kind, room), []).append(cell)

    # --- the rooms ------------------------------------------------------------------------------------------------

    def plot(self, x1, x2, z1, z2, crop, age, gate="north", water=True):
        """A bed of crops fenced in (nobody tramples it), watered along its middle, its gate on one side."""
        mz = (z1 + z2) // 2
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    self.set(x, 1, z, FENCE)
                    self.set(x, 0, z, "coarse_dirt" if self.s.chance(0.3) else "grass_block", snowy=False)
                elif water and z == mz and z2 - z1 >= 4 and x1 + 1 < x < x2 - 1:
                    self.set(x, 0, z, "water", level=0)
                    self.set(x, 1, z, "air")
                else:
                    self.set(x, 0, z, "farmland", moisture=7)
                    self.set(x, 1, z, crop, age=age)
        gx, gz = {"north": ((x1 + x2) // 2, z1), "south": ((x1 + x2) // 2, z2),
                  "west": (x1, mz), "east": (x2, mz)}[gate]
        self.set(gx, 1, gz, GATE, facing=gate, in_wall=False, open=False, powered=False)

    def scarecrow(self, x, z, facing):
        """A pole, a body of hay, a head of carved pumpkin looking at facing, its arms out."""
        for y in (1, 2):
            self.set(x, y, z, FENCE)
        self.set(x, 3, z, "hay_block", axis="y")
        self.set(x, 4, z, "carved_pumpkin", facing=facing)
        ax, az = (0, 1) if facing in ("east", "west") else (1, 0)
        for side in (-1, 1):
            self.set(x + side * ax, 3, z + side * az, FENCE)

    def build_sas(self):
        self.path(WEST - MEADOW, 10, 15, 17)
        for x in range(3, 7):
            self.set(x, 1, 13, STAIRS, facing="north", half="bottom", shape="straight", waterlogged=False)
            self.set(x, 1, 19, STAIRS, facing="south", half="bottom", shape="straight", waterlogged=False)
        for x, z in ((1, 13), (1, 19), (10, 13), (10, 19)):
            self.lantern_post(x, z)
        self.cart(3, 25, "pumpkin")
        for x, z, height in ((2, 4, 2), (3, 4, 1), (2, 5, 1), (9, 29, 2), (8, 29, 1)):
            self.hay(x, z, height)

    def build_room_1(self):
        """L'Enclos des épouvantails: wheat in fenced plots, scarecrows in them and around."""
        self.path(14, 21, 15, 17)
        self.path(19, 21, 2, 14)
        self.plot(23, 29, 5, 10, "wheat", 7, gate="west")
        self.plot(32, 38, 4, 9, "wheat", 7, gate="south")
        self.plot(23, 29, 21, 27, "wheat", 7, gate="north")
        self.plot(32, 38, 19, 25, "wheat", 7, gate="north")
        self.scarecrow(26, 8, "south")
        self.scarecrow(35, 23, "west")
        self.scarecrow(17, 27, "east")
        self.scarecrow(36, 14, "west")
        for x, z, height in ((39, 29, 2), (40, 29, 1), (39, 30, 1), (15, 4, 1), (16, 3, 2), (15, 3, 1)):
            self.hay(x, z, height)
        self.lantern_post(14, 30)
        self.lantern_post(40, 2)

    def build_room_2(self):
        """Le Potager: beds of carrots, potatoes and beetroots, pumpkins and melons."""
        self.path(19, 21, -14, -2)
        self.path(19, 26, -17, -15)
        self.plot(2, 9, -29, -23, "carrots", 7, gate="south")
        self.plot(12, 19, -29, -23, "potatoes", 7, gate="south")
        self.plot(2, 9, -11, -5, "beetroots", 3, gate="east")
        self.plot(22, 26, -29, -23, "carrots", 7, gate="west", water=False)
        for x in range(3, 10):
            for z in range(-20, -14):
                if self.s.chance(0.3):
                    self.set(x, 1, z, "pumpkin" if self.s.chance(0.6) else "melon")
                elif self.s.chance(0.3):
                    self.set(x, 0, z, "coarse_dirt")
        for x, z, height in ((25, -3, 1), (26, -3, 2), (26, -4, 1), (13, -3, 1)):
            self.hay(x, z, height)
        self.lantern_post(1, -2)
        self.lantern_post(26, -30)

    def build_room_4(self):
        """Le Champ de blé: wheat in fenced plots, a well, a cart."""
        self.path(63, 85, -17, -15)
        self.path(84, 86, -14, -2)
        self.plot(66, 74, -29, -23, "wheat", 7, gate="south")
        self.plot(78, 86, -29, -23, "wheat", 7, gate="south")
        self.plot(89, 95, -29, -19, "wheat", 7, gate="west")
        self.plot(66, 74, -9, -3, "wheat", 7, gate="north")
        self.plot(89, 95, -10, -4, "wheat", 7, gate="west")
        self.scarecrow(82, -25, "south")
        self.well(77, -10)
        self.cart(91, -15, "hay_block")
        for x, z, height in ((63, -30, 1), (64, -30, 2), (63, -29, 1), (96, -2, 1)):
            self.hay(x, z, height)
        self.lantern_post(62, -2)
        self.lantern_post(96, -30)

    def well(self, cx, cz):
        """A well of cobblestone, its water three deep, its little roof on two posts."""
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx == dz == 0:
                    for y in (-1, 0, 1):
                        self.set(cx, y, cz, "water", level=0)
                else:
                    self.set(cx + dx, 0, cz + dz, "cobblestone")
                    self.set(cx + dx, 1, cz + dz, "mossy_cobblestone" if self.s.chance(0.4) else "cobblestone")
                self.set(cx + dx, 4, cz + dz, SLAB, type="bottom", waterlogged=False)
        for dx in (-1, 1):
            for y in (2, 3):
                self.set(cx + dx, y, cz, FENCE)

    def build_room_5(self):
        """The meadow of the Tournesol Affamé: giant sunflowers in its corners, loose earth, stacks of hay."""
        bx, _, bz = BOSS
        x1, x2, z1, z2 = ROOMS[5]
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if math.hypot(x - bx, z - bz) <= 12.5:
                    n = noise(x, z, 3.5, 5)
                    if n > 0.68:
                        self.set(x, 0, z, "coarse_dirt")
                    elif n > 0.56:
                        self.set(x, 0, z, "rooted_dirt")
        self.path(85, 85, 2, 3)
        for x, z, height, toward in GIANT_SUNFLOWERS:
            self.giant_sunflower(x, z, height, toward)
            self.lantern_post(x + 2 * toward, z + (2 if z < bz else -2))
        for x, z in ((73, 10), (74, 10), (84, 10), (85, 10), (73, 22), (74, 22), (84, 22), (85, 22)):
            self.hay(x, z, 2 if (x + z) % 2 else 1, axis="x")
        for x, z in ((70, 2), (76, 30), (88, 30), (96, 15), (62, 22), (62, 10)):
            self.set(x, 1, z, "peony", half="lower")
            self.set(x, 2, z, "peony", half="upper")

    def giant_sunflower(self, x, z, height, toward):
        """A sunflower as tall as a house: a stem of moss, two leaves, its head looking along x (toward)."""
        for y in range(1, height + 1):
            self.set(x, y, z, "moss_block")
        for y, side in ((height // 2, 1), (height // 2 + 2, -1)):
            self.set(x, y, z + side, "moss_block")
            self.set(x, y + 1, z + 2 * side, "moss_block")
        cy = height + 3
        for dz in range(-4, 5):
            for dy in range(-4, 5):
                r = math.hypot(dz, dy)
                if r <= 2.6:
                    self.set(x, cy + dy, z + dz, "moss_block")
                if r <= 2.2:
                    self.set(x + toward, cy + dy, z + dz, "packed_mud" if (dz + dy) % 2 else "brown_terracotta")
                elif r <= 3.95 and (r <= 3.1 or math.cos(8 * math.atan2(dy, dz)) > -0.25):
                    self.set(x + toward, cy + dy, z + dz, "yellow_wool")

    def build_yard(self):
        """The yard of the farmhouse: the way out, from room 5 to the south gate."""
        self.path(50, 58, 15, 17)
        self.path(50, 52, 18, SOUTH + MEADOW)
        self.farmhouse(45, 55, 3, 9)
        self.path(50, 50, 10, 14)
        for z in range(20, 23):
            self.set(54, 1, z, STAIRS, facing="east", half="bottom", shape="straight", waterlogged=False)
        self.lantern_post(53, 13)
        self.lantern_post(49, 19)
        for x, z, height in ((57, 29, 2), (56, 29, 1), (57, 28, 1), (45, 29, 1)):
            self.hay(x, z, height)
        for x, z in ((45, 24), (46, 25), (45, 26)):
            self.set(x, 1, z, "pumpkin")

    def farmhouse(self, x1, x2, z1, z2):
        """A little house of smooth sandstone in a frame of chestnut, its roof of bricks, its chimney smoking."""
        mz = (z1 + z2) // 2
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x not in (x1, x2) and z not in (z1, z2):
                    self.set(x, 0, z, PLANKS)
                    for y in range(1, 5):
                        self.set(x, y, z, "air")
                    continue
                corner = x in (x1, x2) and z in (z1, z2)
                frame = corner or z in (z1, z2) and (x - x1) % 5 == 0 or x in (x1, x2) and (z - z1) % 3 == 0
                for y in range(1, 5):
                    if frame:
                        self.set(x, y, z, LOG, axis="y")
                    elif y == 1:
                        self.set(x, y, z, "cobblestone")
                    elif y == 4:
                        self.set(x, y, z, STRIPPED, axis="x" if z in (z1, z2) else "z")
                    else:
                        self.set(x, y, z, WALL)
        for x in (x1 + 2, x1 + 3, x2 - 3, x2 - 2):
            for z in (z1, z2):
                for y in (2, 3):
                    self.set(x, y, z, "glass_pane")
        for z in (mz - 1, mz + 1):
            for x in (x1, x2):
                for y in (2, 3):
                    self.set(x, y, z, "glass_pane")
        dx = (x1 + x2) // 2
        self.set(dx, 1, z2, DOOR, facing="north", half="lower", hinge="left", open=False, powered=False)
        self.set(dx, 2, z2, DOOR, facing="north", half="upper", hinge="left", open=False, powered=False)
        self.set(dx, 1, z1 + 1, "lantern", hanging=False, waterlogged=False)
        # roof
        for x in range(x1 - 1, x2 + 2):
            for z in range(z1 - 1, z2 + 2):
                d = min(z - (z1 - 1), (z2 + 1) - z)
                y = 4 + d
                if z == mz:
                    self.set(x, y, z, "brick_slab", type="bottom", waterlogged=False)
                else:
                    self.set(x, y, z, "brick_stairs", facing="south" if z < mz else "north", half="bottom",
                             shape="straight", waterlogged=False)
                if x in (x1, x2) and z1 <= z <= z2:
                    for gy in range(5, y):
                        self.set(x, gy, z, WALL)
        for y in range(5, 10):
            self.set(x2 - 2, y, z1 + 1, "bricks")
        self.set(x2 - 2, 10, z1 + 1, "campfire", lit=True, signal_fire=False, facing="north", waterlogged=False)

    # --- around ---------------------------------------------------------------------------------------------------

    def build_plants(self):
        """Grass and flowers in the rooms, the sas and the yard, a field of sunflowers around the palisade."""
        for (x, z) in self.floor:
            if (x, z) in self.reserved or self.get(x, 0, z) != "grass_block" or not self.is_empty(x, 1, z):
                continue
            outside = x < WEST or x > EAST or z < NORTH or z > SOUTH
            if outside:
                away = min(WEST - x if x < WEST else 99, x - EAST if x > EAST else 99,
                           NORTH - z if z < NORTH else 99, z - SOUTH if z > SOUTH else 99)
                if away >= 2 and self.s.chance(0.55) and self.is_empty(x, 2, z):
                    self.set(x, 1, z, "sunflower", half="lower")
                    self.set(x, 2, z, "sunflower", half="upper")
                elif self.s.chance(0.4):
                    if self.s.chance(0.25) and self.is_empty(x, 2, z):
                        self.set(x, 1, z, "tall_grass", half="lower")
                        self.set(x, 2, z, "tall_grass", half="upper")
                    else:
                        self.set(x, 1, z, "short_grass")
            elif room_of(x, z) != 3:
                if self.s.chance(0.12):
                    self.set(x, 1, z, "short_grass")
                elif self.s.chance(0.025):
                    self.set(x, 1, z, self.s.pick([(flower, 1) for flower in FLOWERS]))

    def build_guards(self):
        """
        Invisible walls (barriers) GUARD high over the hedges and the palisade: nobody climbs on them from what stands
        in the rooms, nor leaps there or over them with Bond (it doesn't land on barriers, nor sees through them, see
        IopSpells#landing). The roof of the barn has its own (see build_barn).
        """
        for (x, z), top in self.walls.items():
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
            for side, (dx, dz) in SIDES.items():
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
        """Air above the floors, so that the farm takes the place of what was there (trees, hills, water)."""
        for (x, z), floor in self.floor.items():
            for y in range(floor + 1, CEILING + 1):
                self.s.set_if_empty(x, y, z, "air")


def tiles(structure):
    """The farm cut in six: three along x, two along z (at z = 0)."""
    parts = {}
    for position, block in structure.blocks.items():
        x, _, z = position
        name = ("nord" if z < 0 else "sud") + "_" + ("1" if x < 31 else "2" if x < 68 else "3")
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
TITLE = "La Grange du Tournesol Affamé"


def write_functions(placed):
    root = FUNCTIONS / NAME
    root.mkdir(parents=True, exist_ok=True)
    main = [
        "# Places the Grange du Tournesol Affamé (dungeon of the Tournesol Affamé) made by",
        "# tools/structures/grange_tournesol_affame.py. Stand where its gate should be and look where it should go: it",
        "# is built in front of you, 98 blocks ahead, 47 on your left, 15 on your right. Its templates are placed by",
        "# the function of that side.",
    ]
    for facing, yaws in YAWS.items():
        for yaw in yaws:
            main.append(f"execute if entity @s[y_rotation={yaw}] run function dofuscraft:{NAME}/{facing}")
    (FUNCTIONS / f"{NAME}.mcfunction").write_text("\n".join(main) + "\n", encoding="utf-8", newline="\n")

    storage = f"dofuscraft:{NAME}"
    tag = f"dofuscraft.{NAME}"
    all_placed = "data.placed{" + ",".join(f"{name}:1b" for name in placed) + "}"
    place = [
        f"# Every second after {NAME}: the farm is placed from each marker it left where the player stood.",
    ]
    for facing, (rotation, turn) in FACINGS.items():
        place.append(f"execute as @e[type=minecraft:marker,tag={tag}.{facing}] at @s run "
                     f"function dofuscraft:{NAME}/placer_{facing}")
        x1, z1, x2, z2 = chunks_to_load(placed, turn)
        area = f"~{x1} ~{z1} ~{x2} ~{z2}"
        chunks = ((x2 - x1) // 16 + 2) * ((z2 - z1) // 16 + 2)  # wherever the player stands
        assert chunks <= 256, f"forceload loads up to 256 chunks, not {chunks}"
        lines = [
            f"# The Grange du Tournesol Affamé, built toward the {facing} (made by tools/structures/grange_tournesol_affame.py).",
            "# place template only places a template if all its chunks are loaded (counted as if it were not turned),",
            "# so they are loaded here, and the farm is placed from a marker where the player is, once they are.",
            f"data remove storage {storage} placed",
            f"forceload add {area}",
            f"summon minecraft:marker ~ ~ ~ {{Tags:[\"{tag}\",\"{tag}.{facing}\"]}}",
            f'tellraw @s {{"text":"{TITLE} se construit...","color":"gold"}}',
            f"schedule function dofuscraft:{NAME}/placer 20t append",
        ]
        (root / f"{facing}.mcfunction").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

        lines = [
            f"# The Grange du Tournesol Affamé, built toward the {facing}, placed from the marker of {NAME}/{facing}:",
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
    """The area, from the player, of the farm's blocks and of the chunks place template wants loaded to place them:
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


def clear(farm, x, z, high=2):
    """Nothing in the way at x, z: ground to stand on, and only air or plants over it."""
    return farm.get(x, 0, z) in GROUND and all(farm.get(x, y, z) in (None, "air") + PLANTS for y in range(1, high + 1))


def spawn_points(farm, room, count, taken):
    """
    Where the mobs of a room come out of the ground: with room around (nothing in the way next to it), away from the
    way in, each as far as can be from the others (up to 8 blocks) and not too far from the way in.
    """
    x1, x2, z1, z2 = ROOMS[room]
    ex, _, ez = ENTRIES[room]
    candidates = []
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            if room == 3 and z <= LOFT[-1] + 1:
                continue  # not in front of the stalls
            if not all(clear(farm, x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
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


def write_plan(farm):
    """The plan of the dungeon in local coordinates, for com.dofuscraft.dungeon.DungeonPlan."""
    rooms = []
    for room in range(1, 6):
        x1, x2, z1, z2 = ROOMS[room]
        ex, ey, ez = ENTRIES[room]
        assert room_of(ex, ez) == room and farm.get(ex, ey - 1, ez) in GROUND, room
        assert all(farm.is_empty(ex, y, ez) for y in (ey, ey + 1)), room
        mobs = ROOM_MOBS[room]
        taken = []
        points = []
        if mobs[0] == "famished_sunflower":
            bx, by, bz = BOSS
            assert all(clear(farm, bx + dx, bz + dz, 4) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
            taken.append((bx, bz))
            points.append(BOSS)
        points += spawn_points(farm, room, len(mobs) - len(points), taken)
        rooms.append({
            "name": f"dungeon.dofuscraft.{NAME}.room.{room}",
            # where the players are in the room: these columns, from under its ground up to above its hay loft
            "y": [-2, 14],
            "columns": [[z, x1, x2] for z in range(z1, z2 + 1)],
            "entry": list(ENTRIES[room]),
            # its doors: open while it waits for players, the entrance closed from the fight on, the exit open once
            # its mobs are dead until its players went through it
            "entrance": [list(cell) for cell in sorted(farm.doors[("entrance", room)], key=lambda c: (c[1], c[0], c[2]))],
            "exit": [list(cell) for cell in sorted(farm.doors[("exit", room)], key=lambda c: (c[1], c[0], c[2]))],
            "grade": room,
            "base": BASE_MOBS,  # those always there, the others one per player after the fourth, in this order
            "mobs": [{"type": f"dofuscraft:{mob}", "pos": list(pos)} for mob, pos in zip(mobs, points)],
        })
    for key, cells in farm.doors.items():
        assert all(farm.get(*cell) == "air" for cell in cells), key
    rx, ry, rz = RESPAWN
    assert room_of(rx, rz) is None and inside(SAS, rx, rz) and farm.get(rx, ry - 1, rz) in GROUND
    assert all(farm.is_empty(rx, y, rz) for y in (ry, ry + 1))
    plan = {
        "_comment": "made by tools/structures/grange_tournesol_affame.py: local coordinates of the farm (x forward, "
                    "z to the right, y up), the anchor is where the player who placed it stood",
        "name": f"dungeon.dofuscraft.{NAME}",
        "anchor": list(ANCHOR),
        # the farm and the field around it: players there keep the dungeon as it is
        "bounds": [WEST - MEADOW, BASE, NORTH - MEADOW, EAST + MEADOW, CEILING + 3, SOUTH + MEADOW],
        # the players who die in it come back there, in the sas
        "respawn": list(RESPAWN),
        # its doors are brambles, its mobs come out of loose earth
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


def main():
    farm = Farm()
    farm.build_ground()
    farm.build_palisade()
    farm.build_hedges()
    farm.build_barn()
    farm.build_barn_inside()
    farm.build_sas()
    farm.build_room_1()
    farm.build_room_2()
    farm.build_room_4()
    farm.build_room_5()
    farm.build_yard()
    farm.build_doorways()
    farm.build_plants()
    farm.build_guards()
    farm.connect()
    farm.clear_air()

    placed = {}
    for name, part in sorted(tiles(farm.s).items()):
        origin, _ = part.bounds()
        size, palette, count = write(part, STRUCTURES / NAME / f"{name}.nbt")
        assert max(size) <= 48, f"{name} is {size}: a structure block saves up to 48 blocks per side"
        placed[name] = (origin, size)
        print(f"{NAME}/{name}: {size[0]} x {size[1]} x {size[2]} from {origin}, {count} blocks, {palette} states")
    write_functions(placed)
    write_plan(farm)


if __name__ == "__main__":
    main()
