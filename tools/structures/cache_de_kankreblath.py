"""
Generates the house of Kerubim in Astrub and, in its attic, the Cache de Kankreblath, the dungeon of the tiny ones
(Dofus 3 dungeon 88, done with the Baguette Rikiki: see Miniature), as a vanilla structure template
(src/main/resources/data/dofuscraft/structure/cache_de_kankreblath/maison_de_kerubim.nbt), the function that places it
(src/main/resources/data/dofuscraft/function/cache_de_kankreblath.mcfunction) and the plan of the dungeon
(src/main/resources/data/dofuscraft/dungeon/cache_de_kankreblath.json, "miniature": true).

In game: stand where the porch of the house should be, look where the house should go and run
    /function dofuscraft:cache_de_kankreblath

The house, after its maps in Dofus 3 (dofus-tools/cartes/astrub: 3,-17 and its interiors): plaster and golden
timber below, chestnut planks above, a barrel roof of blue slate tiles, a porch with stalls, the white cat head of the
shop hanging from its post. On the ground floor, the shop of Kerubim (the golden cat, shelves of potions, the counter)
and behind an arch his reading room (bookcases, the armchair and its lamp, a fish skeleton hanging); stairs go up to
the attic. Its floors are of oak planks, the walls and the roof of its attic inside of chestnut planks.

The attic: the stairs come up at the front, among junk (x 4 to 9); the rest of it (x 10 to 24) is the Cache, walled off
by heaps of junk that no player of normal size gets past (invisible walls over them). The tiny ones get in through a
mouse hole at the bottom of that heap. In the Cache, pens of 3 x 3 blocks between the junk: an eighth of a block being
one cell of Dofus to a tiny one, who walks at an eighth of the speed, a pen is 24 cells wide to him, a map of Dofus.
The attic seen from above (S the sas, 1 to 5 the rooms, o the mouse holes, = the doorways, # junk, s the stairwell, R
where the dead come back), the room names of Dofus 3:

      x  3      10   15   20   25
    z -5 -----------------------      the house: x 3 to 25, z -5 to 5
      -4 |......##SSS##111==222|
      -3 |....R.o=SSS##111##222|      walls of junk 2 thick between the rooms, 3 between the rows
      -2 |......##SSS==111##222|
      -1 |......##############=|
       0 |......##############=|
       1 |......##############=|
       2 |......##555==444##333|
       3 |.sss..o=555##444##333|
       4 |.sss..##555##444==333|
       5 -----------------------

- the sas (Entrée de la cache), where the group gathers: no fight;
- 1. to 4.: letter blocks, matches, the book of Kerubim, the ladder of pencils, puzzles... (CacheDecor);
- 5. Cinquième salle, the boss: the hoard of Kankreblath (kamas) under a skylight of the roof. The sunlight falling
  through it will be his mechanic: shelters to hide under (a card tent, cards on dice) are in the room.
The players who die come back in the attic, in front of the mouse hole. Every room is 1 block high under invisible
walls (barriers): nobody grows back in it with the wand off (see Miniature#fitsAtNormalSize). From a room to the next
one, a doorway of one block through the junk: its cell on the side of the room before is the exit of that room, on
the side of the room after the entrance of that one; the dungeon seals them with cobweb (dofuscraft:web_seal). The mobs
of a room come out of its floor several to a block, on the cells of the tiny ones (an offset from the middle of their
block in the plan, see DungeonPlan.Mob).

Local coordinates: x forward (where the player who places it looks), z to their right, y up, y = 0 the ground under
the feet of that player. Running this script again overwrites the template.

Run with: python tools/structures/cache_de_kankreblath.py (only the standard library is needed, and structure_kit.py
next to it).
"""
import json
import math

from structure_kit import STRUCTURES, Structure, write

SEED = 88
NAME = "cache_de_kankreblath"
PART = "maison_de_kerubim"
TITLE = "La maison de Kerubim"
FUNCTIONS = STRUCTURES.parent / "function"

ANCHOR = (-4, 1, 0)  # the feet of the player who places it: in front of the porch, looking at the house
X_MIN, X_MAX, Z_MIN, Z_MAX = -7, 27, -7, 8  # the plot, cleared and flattened
BASE, CEILING = -2, 16
FRONT, BACK, LEFT, RIGHT = 3, 25, -5, 5  # the walls of the house
FLOOR = 6  # the attic floor (its players stand at FLOOR + 1)
F = FLOOR + 1
KNEE = 8  # the top of the walls of the attic, the roof springs from above it
RESPAWN = (8, F, -3)  # in the attic, in front of the mouse hole

# blocks: the woods of Dofus (golden oak floors, warm chestnut boards in the attic)
PLASTER = "dofuscraft:plaster"
POST = "dofuscraft:stripped_ash_log"
RIB = "dofuscraft:stripped_ash_wood"
RAFTER = "dofuscraft:stripped_chestnut_wood"
BEAM = "dofuscraft:stripped_chestnut_log"
FLOOR_PLANKS = "dofuscraft:oak_planks"
WALL_PLANKS = "dofuscraft:chestnut_planks"
TILES = "dofuscraft:blue_slate_tiles"
TILE_SLAB = "dofuscraft:blue_slate_tile_slab"
PLANKS = "dofuscraft:chestnut_planks"
ASH_PLANKS = "dofuscraft:ash_planks"
STAIRS = "dofuscraft:chestnut_stairs"
ASH_STAIRS = "dofuscraft:ash_stairs"
ASH_SLAB = "dofuscraft:ash_slab"
FENCE = "dofuscraft:ash_fence"
DOOR = "dofuscraft:ash_door"
STONE = [("stone_bricks", 5), ("mossy_stone_bricks", 1), ("cracked_stone_bricks", 1)]
SEAL = "dofuscraft:web_seal"
DUST = 0xCDBF9F


def decor(name):
    return "dofuscraft:" + name


# --- the Cache: its pens, their doors -------------------------------------------------------------------------------

CACHE = (10, 24, -4, 4)  # x from, x to, z from, z to: within the walls of the house
SAS = (12, 14, -4, -2)
ROOMS = {1: (17, 19, -4, -2), 2: (22, 24, -4, -2), 3: (22, 24, 2, 4), 4: (17, 19, 2, 4), 5: (12, 14, 2, 4)}
ENTRIES = {1: (17, F, -2), 2: (22, F, -4), 3: (24, F, 2), 4: (19, F, 4), 5: (14, F, 2)}
# the doors: (entrance of room k, exit of room k), the cells between rooms that belong to none, the mouse holes
ENTRANCES = {1: (16, F, -2), 2: (21, F, -4), 3: (24, F, 1), 4: (20, F, 4), 5: (15, F, 2)}
EXITS = {1: (20, F, -4), 2: (24, F, -1), 3: (21, F, 4), 4: (16, F, 2), 5: (11, F, 3)}
BETWEEN = [(15, F, -2), (24, F, 0), (11, F, -3)]  # out of the sas, across the middle wall, in from the mouse hole
HOLES = [(10, F, -3), (10, F, 3)]  # the way in to the sas, the way out from room 5
SKYLIGHT = (12, 14, 2, 4)  # x from, x to, z from, z to: in the roof over room 5
BASE_MOBS = 4
# the Poupoussière (dustmight) is no mob of a room: the sacarids summon it
ROOM_MOBS = {
    1: ["roarcher", "pyrasite", "crooket", "sacarid", "roarcher", "pyrasite", "crooket", "gluwax"],
    2: ["sacarid", "roarcher", "gluwax", "crooket", "sacarid", "roarcher", "gluwax", "pyrasite"],
    3: ["gluwax", "pyrasite", "sacarid", "crooket", "gluwax", "pyrasite", "sacarid", "roarcher"],
    4: ["crooket", "sacarid", "roarcher", "gluwax", "crooket", "sacarid", "pyrasite", "roarcher"],
    5: ["kickroach", "gluwax", "sacarid", "roarcher", "pyrasite", "crooket", "gluwax", "sacarid"],
}
BOSS = (13, F, 3)  # Kankreblath, in the middle of his hoard
# how far apart the mobs of a room come out (blocks), at least as far as they can be; and from the junk (cells)
SPREAD = 1.0
MARGIN = 2

# the objects in the rooms: (piece, x, z, facing): the facing is the side the back of the object is to (see
# CacheDecorBlock), e.g. the wall a card leans against; small ones are sprinkled once the mobs found their places
DECOR = {
    "sas": [
        ("card_standing", 12, -4, "north"), ("wanted_poster", 13, -4, "north"), ("corner_cobweb", 14, -4, "east"),
        ("melted_candle", 14, -3, "east"), ("red_die", 12, -2, "south"),
    ],
    1: [
        ("corner_cobweb", 17, -4, "north"), ("wanted_poster", 18, -4, "north"), ("melted_candle", 19, -3, "east"),
        ("chestnut_burr", 18, -2, "south"), ("pencil_green", 19, -2, "south"),
    ],
    2: [
        ("matchbox", 23, -4, "north"), ("letter_block_a", 24, -4, "east"), ("melted_candle", 24, -3, "east"),
        ("ruler", 22, -3, "west"), ("letter_block_b", 22, -2, "south"),
    ],
    3: [
        ("letter_block_k", 22, 2, "north"), ("sewing_button", 22, 3, "north"), ("melted_candle", 24, 3, "east"),
        ("kerubim_book", 23, 4, "south"), ("pencil_ladder", 24, 4, "south"),
    ],
    4: [
        ("puzzle_standing", 18, 2, "north"), ("letter_block_p", 19, 2, "north"), ("die", 19, 3, "east"),
        ("melted_candle", 17, 4, "south"),
    ],
    # the hoard of Kankreblath, and the shelters from the sun that falls through the skylight over the whole room
    5: [
        ("card_shelter", 12, 2, "west"), ("card_tent", 12, 4, "west"), ("kama_stack", 13, 4, "south"),
        ("card_shelter", 14, 4, "south"),
    ],
}
# sprinkled in the cells left, walked over (they hardly stop a tiny one), kamas too around the hoard
SPRINKLE = ["nail_head", "nail_head", "matches", "stamps", "puzzle", "playing_card", "sprig"]
HOARD_SPRINKLE = SPRINKLE + ["kama", "kama"]
# the heaps of junk, from the floor up: full blocks only, a tiny one would slip between others
JUNK = [("barrel", 4), ("bookshelf", 3), (PLANKS, 2), (ASH_PLANKS, 1), ("dofuscraft:walnut_planks", 1),
        ("dofuscraft:pine_planks", 1), ("dofuscraft:walnut_log", 1), ("hay_block", 1), ("red_wool", 1),
        ("purple_wool", 1), ("yellow_wool", 1)]


def inside(area, x, z):
    x1, x2, z1, z2 = area
    return x1 <= x <= x2 and z1 <= z <= z2


def room_of(x, z):
    for room, area in ROOMS.items():
        if inside(area, x, z):
            return room
    return None


def stair(facing, half="bottom", shape="straight"):
    return {"facing": facing, "half": half, "shape": shape, "waterlogged": "false"}


def roof_height(z):
    """The top of the barrel roof over z: from the eaves at z = +-6 (y 10) to the ridge (y 14)."""
    t = max(0.0, 1 - (abs(z) / 6.3) ** 2)
    return 9 + 5 * t ** 0.6


class House:
    def __init__(self):
        self.s = Structure(SEED)
        self.decor = {}  # (x, z) -> piece, in the cache
        self.doors = {}

    def set(self, x, y, z, name, **properties):
        self.s.set(x, y, z, name, **properties)

    def get(self, x, y, z):
        return self.s.get(x, y, z)

    # --- the plot and the shell -------------------------------------------------------------------------------------

    def build_ground(self):
        for x in range(X_MIN, X_MAX + 1):
            for z in range(Z_MIN, Z_MAX + 1):
                self.set(x, BASE, z, "dirt")
                self.set(x, BASE + 1, z, "dirt")
                self.set(x, 0, z, "grass_block", snowy="false")
        # a path of cobbles to the porch
        for x in range(X_MIN, 0):
            for z in range(-2, 3):
                if self.s.chance(0.75):
                    self.set(x, 0, z, self.s.pick([("cobblestone", 2), ("stone", 2), ("andesite", 2), ("dirt_path", 1)]))

    def build_walls(self):
        posts_x = {FRONT, 8, 14, 19, BACK}
        posts_z = {LEFT, -1, 1, RIGHT}
        for x in range(FRONT, BACK + 1):
            for z in range(LEFT, RIGHT + 1):
                edge = x in (FRONT, BACK) or z in (LEFT, RIGHT)
                self.set(x, 0, z, self.s.pick(STONE) if edge else FLOOR_PLANKS)
                if not edge:
                    self.set(x, FLOOR, z, FLOOR_PLANKS)
                    continue
                post = (z in (LEFT, RIGHT) and x in posts_x) or (x in (FRONT, BACK) and z in posts_z)
                for y in range(1, KNEE + 1):
                    if post:
                        self.set(x, y, z, POST, axis="y")
                    elif y == 1:
                        self.set(x, y, z, self.s.pick(STONE))
                    elif y < FLOOR:
                        self.set(x, y, z, PLASTER)
                    elif y == FLOOR:
                        self.set(x, y, z, BEAM, axis="x" if z in (LEFT, RIGHT) else "z")
                    else:
                        self.set(x, y, z, WALL_PLANKS)
        # ceiling beams of the shop, across it in its ceiling (the attic floor)
        for x in (8, 14, 19):
            for z in range(LEFT + 1, RIGHT):
                self.set(x, FLOOR, z, BEAM, axis="z")
        # round windows of the ground floor on the long walls, and in front
        for x in (6, 11, 17, 22):
            for z in (LEFT, RIGHT):
                if (x, z) != (6, RIGHT):  # the stairs are there
                    self.round_window(x, 3, z, "x")
        for z in (-3, 3):
            self.round_window(FRONT, 3, z, "z")
        # the door of the shop
        self.set(FRONT, 1, 0, DOOR, facing="west", half="lower", hinge="left", open="false", powered="false")
        self.set(FRONT, 2, 0, DOOR, facing="west", half="upper", hinge="left", open="false", powered="false")
        self.set(FRONT, 3, 0, POST, axis="z")
        # the back door, to the yard
        self.set(BACK, 1, 0, DOOR, facing="east", half="lower", hinge="right", open="false", powered="false")
        self.set(BACK, 2, 0, DOOR, facing="east", half="upper", hinge="right", open="false", powered="false")

    def round_window(self, x, y, z, along):
        """A round window of glass panes: a plus of panes in the wall, along x or z."""
        for dy, d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            cx, cz = (x + d, z) if along == "x" else (x, z + d)
            if along == "x":
                self.set(cx, y + dy, cz, "glass_pane", east="true", west="true", north="false", south="false", waterlogged="false")
            else:
                self.set(cx, y + dy, cz, "glass_pane", north="true", south="true", east="false", west="false", waterlogged="false")
        for d in (-1, 1):
            for dy in (-1, 1):
                cx, cz = (x + d, z) if along == "x" else (x, z + d)
                self.set(cx, y + dy, cz, POST, axis="x" if along == "z" else "z")

    def build_roof(self):
        """The barrel roof along x: blue slate tiles over boards, curved rafters inside, ribs of wood at its ends."""
        tops = {}
        for z in range(LEFT - 1, RIGHT + 2):
            top = round(roof_height(z) * 2) / 2
            tops[z] = top
        full = {z: int(top) - 1 for z, top in tops.items()}
        self.roof_cells = set()
        for x in range(FRONT - 1, BACK + 2):
            for z in range(LEFT - 1, RIGHT + 2):
                top = tops[z]
                low = min(full.get(z - 1, full[z]), full[z], full.get(z + 1, full[z])) - 1
                low = max(low, KNEE + 1 if abs(z) <= RIGHT else KNEE)
                for y in range(low, full[z] + 1):
                    self.roof_cells.add((x, y, z))
                if top % 1:
                    self.roof_cells.add((x, int(top), z, "slab"))
        # inside: what is under the roof, within the walls
        under = set()
        for x in range(FRONT + 1, BACK):
            for z in range(LEFT + 1, RIGHT):
                for y in range(F, CEILING):
                    if (x, y, z) in self.roof_cells:
                        break
                    under.add((x, y, z))
        self.under = under
        for cell in self.roof_cells:
            if len(cell) == 4:
                x, y, z, _ = cell
                self.set(x, y, z, ASH_SLAB if x in (FRONT - 1, BACK + 1) else TILE_SLAB, type="bottom",
                         waterlogged="false")
                continue
            x, y, z = cell
            if x in (FRONT - 1, BACK + 1):
                self.set(x, y, z, RIB, axis="y")
                continue
            exposed = any((x + dx, y + dy, z + dz) in under for dx, dy, dz in
                          ((0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0)))
            if exposed:
                self.set(x, y, z, RAFTER if x % 4 == 2 else WALL_PLANKS)
            else:
                self.set(x, y, z, TILES)
        # the gables: boards under the roof, a round window in each, a beam along the knee
        for x in (FRONT, BACK):
            for z in range(LEFT, RIGHT + 1):
                for y in range(KNEE + 1, CEILING):
                    if (x, y, z) in self.roof_cells or (x, y, z, "slab") in self.roof_cells:
                        break
                    if (x + (1 if x == FRONT else -1), y, z) in under or abs(z) < RIGHT:
                        self.set(x, y, z, WALL_PLANKS)
            for z in range(LEFT, RIGHT + 1):
                self.set(x, KNEE + 1, z, BEAM, axis="z") if (x, KNEE + 1, z) not in self.roof_cells else None
            for y in range(KNEE, KNEE + 5):
                for z in range(-2, 3):
                    if (x, y, z) in self.roof_cells:
                        continue
                    d = math.hypot(z, y - 10)
                    if d < 1.2:
                        self.set(x, y, z, "glass_pane", north="true", south="true", east="false", west="false", waterlogged="false")
                    elif d < 2.3:
                        self.set(x, y, z, RIB, axis="x")
        # the skylight over room 5
        x1, x2, z1, z2 = SKYLIGHT
        for x in range(x1 - 1, x2 + 2):
            for z in range(z1 - 1, z2 + 2):
                cells = sorted(c for c in self.roof_cells if len(c) == 3 and c[0] == x and c[2] == z)
                slab = (x, int(tops[z]), z, "slab") in self.roof_cells
                if not cells:
                    continue
                frame = not (x1 <= x <= x2 and z1 <= z <= z2)
                for _, y, _ in cells:
                    if frame:
                        self.set(x, y, z, RIB, axis="y")
                    else:
                        self.set(x, y, z, "air")
                top_y = cells[-1][1]
                if not frame:
                    self.set(x, top_y, z, "glass")
                    if slab:
                        self.set(x, int(tops[z]), z, "air")

    # --- outside: the porch and the sign ----------------------------------------------------------------------------

    def build_porch(self):
        """A deck of ash in front of the shop under an awning of blue slate on posts, stalls on it."""
        for x in range(-1, FRONT):
            for z in range(LEFT, RIGHT + 1):
                self.set(x, 0, z, ASH_PLANKS)
                self.set(x, 5, z, TILE_SLAB, type="top" if x >= 1 else "bottom", waterlogged="false")
        for z in (LEFT, -2, 2, RIGHT):
            for y in range(1, 5):
                self.set(-1, y, z, FENCE)
        # the stalls: barrels and a counter with pots on the left, crates of flowers on the right
        for x, z in ((0, -5), (1, -5), (0, -4)):
            self.set(x, 1, z, "barrel", facing="up", open="false")
        self.set(1, 2, -5, "barrel", facing="up", open="false")
        for x in (0, 1):
            self.set(x, 1, -3, ASH_SLAB, type="top", waterlogged="false")
        self.set(0, 2, -3, "decorated_pot", facing="west", cracked="false", waterlogged="false")
        self.set(1, 2, -3, "brewing_stand", has_bottle_0="true", has_bottle_1="false", has_bottle_2="true")
        for x, z, flower in ((0, 3, "potted_red_tulip"), (0, 4, "potted_oxeye_daisy"), (1, 5, "potted_blue_orchid")):
            self.set(x, 1, z, "barrel", facing="west", open="false")
            self.set(x, 2, z, flower)
        self.set(1, 1, 3, "composter", level="7")
        for z in (-2, 2):
            self.set(0, 4, z, "lantern", hanging="true", waterlogged="false")
        # tufts of grass on the sides of the path
        for z in range(LEFT, RIGHT + 1):
            if abs(z) > 2:
                self.set(-2, 1, z, "short_grass") if self.s.chance(0.3) else None

    def build_sign(self):
        """The white cat head of the shop, its tongue out, hanging from a green post bent over it (the right of the
        porch, facing the street)."""
        x = -2
        for y in range(1, 8):
            self.set(x, y, 7, "waxed_oxidized_lightning_rod", facing="up", powered="false", waterlogged="false")
        for z in range(4, 8):
            self.set(x, 8, z, "waxed_oxidized_lightning_rod", facing="north", powered="false", waterlogged="false")
        self.set(x, 7, 4, "waxed_oxidized_copper_chain", axis="y", waterlogged="false")
        for y in range(4, 7):
            for z in range(3, 6):
                self.set(x, y, z, "white_concrete")
        for z in (3, 5):
            self.set(x, 7, z, "white_concrete")  # the ears
            self.set(x, 5, z, "black_concrete")  # the eyes
        self.set(x, 4, 4, "pink_concrete")  # the tongue
        self.set(x, 3, 4, "pink_concrete")

    # --- the ground floor: the shop, the reading room, the stairs ---------------------------------------------------

    def shelf(self, x, y, z, facing, items):
        self.set(x, y, z, "dofuscraft:chestnut_shelf", facing=facing, powered="false", side_chain="unconnected",
                 waterlogged="false")
        stacks = []
        for slot, item in enumerate(items):
            if item:
                stack = {"Slot": slot, "id": item[0], "count": 1}
                if item[1]:
                    stack["components"] = {"minecraft:potion_contents": {"potion": item[1]}}
                stacks.append(stack)
        self.s.set_nbt(x, y, z, {"Items": stacks})

    def potions(self):
        pick = [("minecraft:healing", 3), ("minecraft:swiftness", 2), ("minecraft:fire_resistance", 2),
                ("minecraft:regeneration", 2), ("minecraft:night_vision", 1), ("minecraft:leaping", 1)]
        return [(self.s.pick([("minecraft:potion", 4), ("minecraft:splash_potion", 1)]), self.s.pick(pick))
                if self.s.chance(0.8) else None for _ in range(3)]

    def books(self):
        return [(self.s.pick([("minecraft:book", 5), ("minecraft:writable_book", 2), ("minecraft:enchanted_book", 1)]), None)
                if self.s.chance(0.85) else None for _ in range(3)]

    def build_shop(self):
        # a red runner from the door to the arch
        for x in range(4, 14):
            for z in (-1, 0, 1):
                self.set(x, 1, z, "red_carpet")
        # the counter, potions on it, shelves of potions behind it on the wall
        for z in range(-4, -1):
            self.set(10, 1, z, PLANKS)
        self.set(10, 2, -4, "brewing_stand", has_bottle_0="true", has_bottle_1="true", has_bottle_2="false")
        self.set(10, 2, -3, "decorated_pot", facing="west", cracked="false", waterlogged="false")
        self.set(10, 2, -2, "lantern", hanging="false", waterlogged="false")
        for x in range(11, 14):
            for y in (2, 3):
                self.shelf(x, y, -4, "south", self.potions())
        for x in range(4, 9):
            self.shelf(x, 3, -4, "south", self.potions())
        # the golden cat of Kerubim, on its pedestal by the door
        self.set(5, 1, -3, "chiseled_stone_bricks")
        self.set(5, 2, -3, "gold_block")
        self.set(5, 3, -3, "gold_block")
        # the stairs up to the attic, along the right wall: up toward the front, the attic floor open over them
        for step in range(6):
            x, y = 9 - step, 1 + step
            for z in (3, 4):
                self.set(x, y, z, STAIRS, facing="west", half="bottom", shape="straight", waterlogged="false")
                for below in range(1, y):
                    self.set(x, below, z, PLANKS)
        for x in range(5, 8):
            for z in (3, 4):
                self.set(x, FLOOR, z, "air")
        for x in range(11, 14):
            self.shelf(x, 2, 4, "north", self.potions())
        # lanterns from the ceiling
        for x, z in ((7, -2), (12, 2), (12, -2)):
            self.set(x, 5, z, "lantern", hanging="true", waterlogged="false")

    def build_arch(self):
        """The wall between the shop and the reading room, an arch in it."""
        x = 14
        for z in range(LEFT + 1, RIGHT):
            for y in range(1, FLOOR):
                if abs(z) <= 2 and y <= 2 or abs(z) <= 1 and y == 3:
                    continue
                self.set(x, y, z, POST if abs(z) == 3 else BEAM if y == 5 else PLASTER,
                         axis="y" if abs(z) == 3 else "z")
        self.set(x, 3, -2, ASH_STAIRS, **stair("north", "top"))
        self.set(x, 3, 2, ASH_STAIRS, **stair("south", "top"))

    def build_reading_room(self):
        # bookcases along the walls
        for x in range(16, 24):
            for y in (2, 3, 4):
                self.shelf(x, y, 4, "north", self.books())
        for x in range(20, 24):
            for y in (2, 3, 4):
                self.shelf(x, y, -4, "south", self.books())
        for z in (-3, -2, 2, 3):
            for y in (2, 3, 4):
                self.shelf(24, y, z, "west", self.books())
        # the armchair of Kerubim on its rug, his lamp, a small table
        for x in range(16, 20):
            for z in range(-3, 0):
                self.set(x, 1, z, "purple_carpet")
        self.set(17, 1, -2, "smooth_sandstone_stairs", **stair("west"))
        self.set(17, 1, -3, "dofuscraft:ash_trapdoor", facing="north", half="bottom", open="true", powered="false", waterlogged="false")
        self.set(17, 1, -1, "dofuscraft:ash_trapdoor", facing="south", half="bottom", open="true", powered="false", waterlogged="false")
        self.set(16, 1, -3, FENCE)
        self.set(16, 2, -3, "lantern", hanging="false", waterlogged="false")
        self.set(19, 1, -2, FENCE)
        self.set(19, 2, -2, "dofuscraft:ash_pressure_plate", powered="false")
        # hanging from the ceiling
        for x, z in ((18, 0), (22, 0), (21, -2)):
            self.set(x, 5, z, "lantern", hanging="true", waterlogged="false")
        self.set(21, 4, 2, "waxed_oxidized_copper_chain", axis="y", waterlogged="false")
        self.set(21, 5, 2, "waxed_oxidized_copper_chain", axis="y", waterlogged="false")
        self.set(21, 3, 2, "bone_block", axis="x")

    # --- the attic ----------------------------------------------------------------------------------------------------

    def build_attic(self):
        """Its front, where the stairs come up: junk along the walls, a fence around the stairwell, the heap of the
        Cache across it."""
        for x in range(5, 8):
            self.set(x, F, 2, FENCE)
        for z in (3, 4):
            self.set(8, F, z, FENCE)
        # (the way from the top of the stairs goes along the front wall, by z 1 and 2)
        props = [((4, -4), "barrel"), ((5, -4), "barrel"), ((4, -3), "chest"), ((4, 0), "barrel"),
                 ((4, -1), "dofuscraft:chestnut_shelf"), ((9, -4), "hay_block"), ((7, -4), "decorated_pot")]
        for (x, z), name in props:
            if name == "barrel":
                self.set(x, F, z, name, facing=self.s.pick([("up", 2), ("east", 1)]), open="false")
            elif name == "chest":
                self.set(x, F, z, name, facing="east", type="single", waterlogged="false")
            elif name.endswith("shelf"):
                self.shelf(x, F + 1, z, "east", self.books())
            elif name == "hay_block":
                self.set(x, F, z, name, axis="x")
            else:
                self.set(x, F, z, name, facing="south", cracked="true", waterlogged="false")
        self.set(5, F + 1, -4, "barrel", facing="up", open="false")
        for x, z in ((4, -4), (9, -4), (4, 4), (9, 4)):
            top = max(y for (cx, y, cz) in self.under if (cx, cz) == (x, z))
            self.set(x, top, z, "cobweb")
        self.set(6, F, -4, "candle", candles="3", lit="true", waterlogged="false")

    def hang_lantern(self, x, z):
        top = max(y for (cx, y, cz) in self.under if (cx, cz) == (x, z))
        self.set(x, top, z, "waxed_oxidized_copper_lantern", hanging="true", waterlogged="false")

    def junk(self, x, y, z):
        name = self.s.pick(JUNK)
        if name == "barrel":
            self.set(x, y, z, name, facing=self.s.pick([("up", 2), ("north", 1), ("east", 1)]), open="false")
        elif name.endswith("_log") or name == "hay_block":
            self.set(x, y, z, name, axis=self.s.pick([("x", 1), ("z", 1), ("y", 1)]))
        else:
            self.set(x, y, z, name)

    def build_cache(self):
        """The heaps of junk 2 to 3 high, the pens between them under invisible walls, their doors, the mouse holes."""
        pens = [SAS] + list(ROOMS.values())
        doors = set(ENTRANCES.values()) | set(EXITS.values()) | set(BETWEEN)
        x1, x2, z1, z2 = CACHE
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if any(inside(area, x, z) for area in pens):
                    self.set(x, F + 1, z, "barrier")
                    continue
                if (x, F, z) in HOLES:
                    self.set(x, F, z, decor("mouse_hole"), facing="east")
                elif (x, F, z) in doors:
                    self.set(x, F, z, "air")
                else:
                    self.junk(x, F, z)
                self.junk(x, F + 1, z)
                if self.s.chance(0.45 if x > 11 else 0.7):
                    self.junk(x, F + 2, z)
        # over the front heap, invisible walls up to the roof: nobody of normal size gets past it
        for x in (10, 11):
            for z in range(z1, z2 + 1):
                for (cx, y, cz) in self.under:
                    if (cx, cz) == (x, z) and y > F + 1 and self.get(x, y, z) is None:
                        self.set(x, y, z, "barrier")
        # over the front of the attic and each room (over a shelter of room 5, under the glass of the skylight)
        for x, z in ((6, 0), (13, -3), (18, -3), (23, -3), (23, 3), (18, 3), (14, 4)):
            self.hang_lantern(x, z)

    def build_decor(self):
        for area, pieces in DECOR.items():
            for name, x, z, facing in pieces:
                assert inside(SAS if area == "sas" else ROOMS[area], x, z), (area, name, x, z)
                assert (x, z) not in self.decor, (name, x, z)
                self.decor[(x, z)] = name
                self.set(x, F, z, decor(name), facing=facing)

    def sprinkle(self, kept):
        """Small flat things in some cells left empty, walked over (also where mobs come out): not in the cells the
        players are put in, nor under the boss."""
        for area in [SAS] + list(ROOMS.values()):
            x1, x2, z1, z2 = area
            pieces = HOARD_SPRINKLE if area == ROOMS[5] else SPRINKLE
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1):
                    if (x, z) in self.decor or (x, z) in kept or not self.s.chance(0.3):
                        continue
                    name = self.s.pick([(n, 1) for n in pieces])
                    assert walked_over(name), name
                    self.decor[(x, z)] = name
                    self.set(x, F, z, decor(name), facing=self.s.pick([(f, 1) for f in ("north", "east", "south", "west")]))

    def connect(self):
        """The fences and the panes joined to their neighbours."""
        dirs = {(0, -1): "north", (0, 1): "south", (-1, 0): "west", (1, 0): "east"}
        blocks = self.s.blocks
        for (x, y, z), (name, properties) in list(blocks.items()):
            fence = name.endswith("_fence")
            if not fence and not name.endswith("glass_pane"):
                continue
            joined = dict(properties)
            for (dx, dz), side in dirs.items():
                neighbour = blocks.get((x + dx, y, z + dz))
                joined[side] = "false"
                if neighbour is None:
                    continue
                other = neighbour[0]
                if fence and other.endswith("_fence") or not fence and other.endswith("glass_pane"):
                    joined[side] = "true"
                elif other.endswith(("_log", "_planks", "_wood", "plaster", "stone_bricks", "concrete")):
                    joined[side] = "true"
            joined["waterlogged"] = "false"
            blocks[(x, y, z)] = (name, joined)

    def clear_air(self):
        """Air everywhere else in the plot up to the ceiling, so that the house takes the place of what was there."""
        for x in range(X_MIN, X_MAX + 1):
            for z in range(Z_MIN, Z_MAX + 1):
                for y in range(1, CEILING + 1):
                    self.s.set_if_empty(x, y, z, "air")


# --- the dungeon: walkability, mobs, plan -----------------------------------------------------------------------------

# the objects a tiny one walks through (cobwebs, a poster, things lying flat) or steps over (lower than his step, 1.2
# pixels: a nail head, a coin, a button, the ruler); the others stop him
WALKED_OVER = {"matches", "stamps", "playing_card", "puzzle", "sprig", "corner_cobweb", "wanted_poster", "nail_head",
               "kama", "sewing_button", "ruler"}


def walked_over(name):
    return name in WALKED_OVER


def walkable(house, x, z):
    """A tiny one walks on that cell: in a pen or a door, nothing in the way."""
    name = house.decor.get((x, z))
    return name is None or walked_over(name)


def reachable(house, area, start, goal):
    """The cells of the area (and the door cells) a tiny one walks from start to goal through."""
    doors = {(c[0], c[2]) for c in list(ENTRANCES.values()) + list(EXITS.values()) + BETWEEN + HOLES}
    seen, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        if (x, z) == goal:
            return True
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, z + dz)
            if n in seen:
                continue
            if (inside(area, *n) and walkable(house, *n)) or n in doors:
                seen.add(n)
                todo.append(n)
    return False


def middle(cell):
    """The middle of a block, (x, z)."""
    return cell[0] + 0.5, cell[-1] + 0.5


def clear(house, room, x, z):
    """Whether a tiny one standing at (x, z) is MARGIN cells away from the junk and from the objects that stop him."""
    margin = MARGIN / 8
    for cx in (x - margin, x + margin):
        for cz in (z - margin, z + margin):
            block = (math.floor(cx), math.floor(cz))
            if not inside(ROOMS[room], *block) or not walkable(house, *block):
                return False
    return True


def spawn_points(house, room, count, taken):
    """Where the mobs of a room come out: on the cells of a tiny one (eighths of a block), clear of what stops him,
    not in the block the players are put in, away from it and apart from each other. Returns (x, z) points; taken:
    the points already taken, those found added."""
    x1, x2, z1, z2 = ROOMS[room]
    entry = ENTRIES[room]
    candidates = []
    for i in range(8 * x1, 8 * (x2 + 1)):
        for k in range(8 * z1, 8 * (z2 + 1)):
            x, z = (i + 0.5) / 8, (k + 0.5) / 8
            block = (math.floor(x), math.floor(z))
            if block != (entry[0], entry[2]) and clear(house, room, x, z):
                candidates.append((x, z))
    points = []
    away = middle(entry)
    for _ in range(count):
        def score(c):
            spread = min(math.hypot(c[0] - tx, c[1] - tz) for tx, tz in taken + [away])
            return min(spread, SPREAD), math.hypot(c[0] - away[0], c[1] - away[1])
        best = max(candidates, key=score)
        candidates.remove(best)
        taken.append(best)
        points.append(best)
    return points


def mob(kind, point):
    """A mob of the plan: the block it comes out in, and how far from the middle of that block (x, z)."""
    bx, bz = math.floor(point[0]), math.floor(point[1])
    return {"type": f"dofuscraft:{kind}", "pos": [bx, F, bz],
            "offset": [round(point[0] - bx - 0.5, 4), round(point[1] - bz - 0.5, 4)]}


def write_plan(house):
    rooms = []
    for room in range(1, 6):
        x1, x2, z1, z2 = ROOMS[room]
        ex, ey, ez = ENTRIES[room]
        assert room_of(ex, ez) == room and walkable(house, ex, ez), room
        inner = EXITS[room]
        mobs = ROOM_MOBS[room]
        taken, points = [], []
        if mobs[0] == "kickroach":
            assert walkable(house, BOSS[0], BOSS[2])
            taken.append(middle(BOSS))
            points.append(middle(BOSS))
        points += spawn_points(house, room, len(mobs) - len(points), taken)
        rooms.append({
            "name": f"dungeon.dofuscraft.{NAME}.room.{room}",
            # where the players are in the room: these columns, from the shop under it to the roof
            "y": [F - 1, F + 1],
            "columns": [[z, x1, x2] for z in range(z1, z2 + 1)],
            "entry": list(ENTRIES[room]),
            "entrance": [list(ENTRANCES[room])],
            "exit": [list(inner)],
            "grade": room,
            "base": BASE_MOBS,
            "mobs": [mob(kind, point) for kind, point in zip(mobs, points)],
        })
    for cell in list(ENTRANCES.values()) + list(EXITS.values()) + BETWEEN:
        assert house.get(*cell) == "air" and house.get(cell[0], cell[1] + 1, cell[2]) not in (None, "air"), cell
    rx, ry, rz = RESPAWN
    assert all(house.get(rx, y, rz) in (None, "air") for y in (ry, ry + 1)) and house.get(rx, ry - 1, rz) not in (None, "air")
    plan = {
        "_comment": "made by tools/structures/cache_de_kankreblath.py: local coordinates of the dungeon (x forward, "
                    "z to the right, y up), the anchor is where the player who placed it stood; the offset of a mob "
                    "is from the middle of its block (x, z), several tiny ones to a block",
        "name": f"dungeon.dofuscraft.{NAME}",
        "anchor": list(ANCHOR),
        "bounds": [X_MIN, BASE, Z_MIN, X_MAX, CEILING + 3, Z_MAX],
        # the players who die in it come back in the attic, in front of the mouse hole
        "respawn": list(RESPAWN),
        # the dungeon of the tiny ones (the Baguette Rikiki): its doors of cobweb, its mobs come out of the floor
        "miniature": True,
        "seal": SEAL,
        "ground": FLOOR_PLANKS,
        "dust": DUST,
        "rooms": rooms,
    }
    path = STRUCTURES.parent / "dungeon" / f"{NAME}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8", newline="\n")
    for room in rooms:
        print(f"{room['name']}: mobs at " + ", ".join(
            f"{m['pos'][0] + 0.5 + m['offset'][0]:g},{m['pos'][2] + 0.5 + m['offset'][1]:g}" for m in room["mobs"]))


def check_attic(house):
    """A player of normal size gets from the top of the stairs to the mouse holes, by where the dead come back: free
    cells 2 high on the floor of the attic."""
    def free(x, z):
        floor = house.get(x, FLOOR, z)
        return (floor not in (None, "air") and all(house.get(x, y, z) in (None, "air") for y in (F, F + 1)))

    start, goals = (4, 3), {(RESPAWN[0], RESPAWN[2])} | {(h[0] - 1, h[2]) for h in HOLES}
    seen, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n not in seen and FRONT < n[0] < 10 and LEFT < n[1] < RIGHT and free(*n):
                seen.add(n)
                todo.append(n)
    assert goals <= seen, goals - seen


def check_paths(house):
    """A tiny one gets from the mouse hole through every room to the way out."""
    start = (HOLES[0][0], HOLES[0][2])
    assert reachable(house, SAS, start, (BETWEEN[0][0], BETWEEN[0][2])), "sas"
    for room in range(1, 6):
        e, x = ENTRANCES[room], EXITS[room]
        assert reachable(house, ROOMS[room], (e[0], e[2]), (x[0], x[2])), room
    assert reachable(house, ROOMS[5], (EXITS[5][0], EXITS[5][2]), (HOLES[1][0], HOLES[1][2])), "way out"


# --- placing it -------------------------------------------------------------------------------------------------------

FACINGS = {
    "sud": ("clockwise_90", lambda x, z: (-z, x)),
    "ouest": ("180", lambda x, z: (-x, -z)),
    "nord": ("counterclockwise_90", lambda x, z: (z, -x)),
    "est": ("none", lambda x, z: (x, z)),
}
YAWS = {"sud": ["-45..45"], "ouest": ["45.01..135"], "nord": ["135.01..180", "-180..-135.01"], "est": ["-135..-45.01"]}


def chunks_to_load(placed, turn):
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


def write_functions(placed):
    root = FUNCTIONS / NAME
    root.mkdir(parents=True, exist_ok=True)
    ahead, left, right = X_MAX - ANCHOR[0], ANCHOR[2] - Z_MIN, Z_MAX - ANCHOR[2]
    main = [
        f"# Places the house of Kerubim and the Cache de Kankreblath in its attic, made by tools/structures/{NAME}.py.",
        "# Stand where its porch should be and look where it should go: it is built in front of you,",
        f"# {ahead} blocks ahead, {left} on your left, {right} on your right.",
    ]
    for facing, yaws in YAWS.items():
        for yaw in yaws:
            main.append(f"execute if entity @s[y_rotation={yaw}] run function dofuscraft:{NAME}/{facing}")
    (FUNCTIONS / f"{NAME}.mcfunction").write_text("\n".join(main) + "\n", encoding="utf-8", newline="\n")
    storage, tag = f"dofuscraft:{NAME}", f"dofuscraft.{NAME}"
    all_placed = "data.placed{" + ",".join(f"{name}:1b" for name in placed) + "}"
    place = [f"# Every second after {NAME}: the house is placed from each marker left where the player stood."]
    for facing, (rotation, turn) in FACINGS.items():
        place.append(f"execute as @e[type=minecraft:marker,tag={tag}.{facing}] at @s run "
                     f"function dofuscraft:{NAME}/placer_{facing}")
        x1, z1, x2, z2 = chunks_to_load(placed, turn)
        area = f"~{x1} ~{z1} ~{x2} ~{z2}"
        lines = [
            f"# The house of Kerubim, built toward the {facing} (made by tools/structures/{NAME}.py).",
            "# place template only places a template if all its chunks are loaded: they are loaded here, and the",
            "# house is placed from a marker where the player is, once they are.",
            f"data remove storage {storage} placed",
            f"forceload add {area}",
            f"summon minecraft:marker ~ ~ ~ {{Tags:[\"{tag}\",\"{tag}.{facing}\"]}}",
            f'tellraw @s {{"text":"{TITLE} se construit...","color":"gold"}}',
            f"schedule function dofuscraft:{NAME}/placer 20t append",
        ]
        (root / f"{facing}.mcfunction").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        lines = [
            f"# The house of Kerubim, built toward the {facing}, placed from the marker of {NAME}/{facing}:",
            "# every second, the templates not placed yet, for up to 30 seconds.",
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
            "# the Cache in its attic works from then on (com.dofuscraft.dungeon, plan in data/dofuscraft/dungeon)",
            f"execute if data entity @s {all_placed} run dofuscraft dungeon add {NAME} ~ ~ ~ {rotation}",
            f"execute unless data entity @s {all_placed} if data entity @s data.tries[29] run "
            f'tellraw @a[distance=..150] {{"text":"{TITLE} n\'a pas pu être posée en entier : des chunks ne se '
            'sont pas chargés en 30 secondes, ou elle dépasse du monde. Relance la fonction au même endroit, en regardant du même côté.",'
            '"color":"red"}',
            f"execute if data entity @s {all_placed} run data modify entity @s data.done set value 1b",
            "execute if data entity @s data.tries[29] run data modify entity @s data.done set value 1b",
            f"execute unless data entity @s data.done run schedule function dofuscraft:{NAME}/placer 20t append",
            f"execute if data entity @s data.done run forceload remove {area}",
            "execute if data entity @s data.done run kill @s",
        ]
        (root / f"placer_{facing}.mcfunction").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (root / "placer.mcfunction").write_text("\n".join(place) + "\n", encoding="utf-8", newline="\n")


def build():
    house = House()
    house.build_ground()
    house.build_walls()
    house.build_roof()
    house.build_porch()
    house.build_sign()
    house.build_shop()
    house.build_arch()
    house.build_reading_room()
    house.build_attic()
    house.build_cache()
    house.build_decor()
    check_paths(house)
    check_attic(house)
    return house


def main():
    house = build()
    write_plan(house)
    house.sprinkle([(BOSS[0], BOSS[2])] + [(c[0], c[2]) for c in ENTRIES.values()])
    house.connect()
    house.clear_air()
    size, palette, count = write(house.s, STRUCTURES / NAME / f"{PART}.nbt")
    origin, _ = house.s.bounds()
    assert max(size) <= 48, f"{PART} is {size}: a structure block saves up to 48 blocks per side"
    print(f"{NAME}/{PART}: {size[0]} x {size[1]} x {size[2]} from {origin}, {count} blocks, {palette} states")
    write_functions({PART: (origin, size)})


if __name__ == "__main__":
    main()
