"""
Generates the gobball dungeon arena, a vanilla structure template:
src/main/resources/data/dofuscraft/structures/gobball_arena.nbt

In game, standing on flat ground (you end up in the middle, the floor replaces the ground block under your feet):
    /place template dofuscraft:gobball_arena ~-21 ~-1 ~-21

Run with: python tools/structures/gobball_arena.py
Only the standard library is needed. Change the layout below and run it again.

The arena fits in a vanilla structure block (48 blocks max per side): placed at x y z, it can be edited in game and
saved again with a structure block at x-1 y z-1, offset 1 0 1, size 43 18 43. Running this script again would
overwrite those edits.
"""
import gzip
import math
import random
import struct
from pathlib import Path

DATA_VERSION = 3700  # Minecraft 1.20.4
SEED = 7
OUTPUT = Path(__file__).resolve().parents[2] / "src/main/resources/data/dofuscraft/structures/gobball_arena.nbt"

# --- layout -------------------------------------------------------------------------------------------------------
# x goes east, z goes south, y up. y = 0 is the ground layer.
SIZE_X, SIZE_Y, SIZE_Z = 43, 18, 43
WALL_MIN, WALL_MAX = 7, 35  # the wall ring
IN_MIN, IN_MAX = 8, 34  # the arena floor inside the walls
MIDDLE = (IN_MIN + IN_MAX) // 2
GATE_XS = range(MIDDLE - 1, MIDDLE + 2)  # opening in the south wall
WALL_TOP = 4  # wall blocks from y = 1 to WALL_TOP, tiles above

# blocks of the mod
TILES = "dofuscraft:blue_slate_tiles"
TILE_STAIRS = "dofuscraft:blue_slate_tile_stairs"
TILE_SLAB = "dofuscraft:blue_slate_tile_slab"
PLASTER = "dofuscraft:plaster"
STATUE = "dofuscraft:gobball_statue"

# trees around the arena: (log, leaves with their weights), weight of the tree type
TREE_TYPES = [
    (("oak_log", [("oak_leaves", 5), ("azalea_leaves", 1)]), 4),
    (("birch_log", [("birch_leaves", 1)]), 2),
    (("dark_oak_log", [("dark_oak_leaves", 1)]), 2),
    (("oak_log", [("oak_leaves", 3), ("flowering_azalea_leaves", 2)]), 1),
]

DIRECTIONS = ["north", "east", "south", "west"]
NON_FULL_KEYWORDS = ("torch", "button", "banner", "carpet", "lantern", "door", "trapdoor", "fence", "stairs", "slab",
                     "pot", "grass", "fern", "daisy", "dandelion", "bluet", "petals", "rose_bush", "peony", "lilac",
                     "pressure_plate", "cauldron", "composter", "dirt_path", "wall")


class Structure:
    def __init__(self):
        self.blocks = {}  # (x, y, z) -> (name, {property: value})
        self.random = random.Random(SEED)

    def inside(self, x, y, z):
        return 0 <= x < SIZE_X and 0 <= y < SIZE_Y and 0 <= z < SIZE_Z

    def set(self, x, y, z, name, **properties):
        """Without a namespace, the block is a vanilla one."""
        if self.inside(x, y, z):
            full_name = name if ":" in name else "minecraft:" + name
            self.blocks[(x, y, z)] = (full_name, {k: str(v).lower() for k, v in properties.items()})

    def set_if_empty(self, x, y, z, name, **properties):
        if (x, y, z) not in self.blocks:
            self.set(x, y, z, name, **properties)

    def get(self, x, y, z):
        block = self.blocks.get((x, y, z))
        return block[0].removeprefix("minecraft:") if block else None

    def fill(self, x1, y1, z1, x2, y2, z2, name, **properties):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.set(x, y, z, name, **properties)

    def chance(self, probability):
        return self.random.random() < probability

    def pick(self, weighted):
        total = sum(weight for _, weight in weighted)
        roll = self.random.random() * total
        for value, weight in weighted:
            roll -= weight
            if roll <= 0:
                return value
        return weighted[-1][0]


# --- the arena ----------------------------------------------------------------------------------------------------

def value_noise(seed, cell):
    rng = random.Random(seed)
    grid = {}

    def corner(i, j):
        if (i, j) not in grid:
            grid[(i, j)] = rng.random()
        return grid[(i, j)]

    def noise(x, z):
        i, fx = divmod(x / cell, 1)
        j, fz = divmod(z / cell, 1)
        fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
        i, j = int(i), int(j)
        top = corner(i, j) * (1 - fx) + corner(i + 1, j) * fx
        bottom = corner(i, j + 1) * (1 - fx) + corner(i + 1, j + 1) * fx
        return top * (1 - fz) + bottom * fz

    # fill the grid in a fixed order so the result only depends on the seed
    for i in range(-1, SIZE_X // cell + 3):
        for j in range(-1, SIZE_Z // cell + 3):
            corner(i, j)
    return noise


def in_arena(x, z):
    return IN_MIN <= x <= IN_MAX and IN_MIN <= z <= IN_MAX


def on_wall(x, z):
    inside_ring = WALL_MIN <= x <= WALL_MAX and WALL_MIN <= z <= WALL_MAX
    return inside_ring and (x in (WALL_MIN, WALL_MAX) or z in (WALL_MIN, WALL_MAX))


def on_gate_path(x, z):
    return min(GATE_XS) - 1 <= x <= max(GATE_XS) + 1 and z > WALL_MAX


def build_ground(s):
    grass_noise = value_noise(130, 6)  # seed picked for a middle of beaten earth, grass along the walls
    dirt_noise = value_noise(SEED + 2, 4)
    for x in range(SIZE_X):
        for z in range(SIZE_Z):
            if on_wall(x, z):
                s.set(x, 0, z, "cobblestone")
            elif on_gate_path(x, z) and min(GATE_XS) <= x <= max(GATE_XS):
                s.set(x, 0, z, "dirt_path")
            elif in_arena(x, z):
                # grass along the walls, beaten earth with sandy patches in the middle
                edge = min(x - IN_MIN, IN_MAX - x, z - IN_MIN, IN_MAX - z)
                from_middle = max(abs(x - MIDDLE), abs(z - MIDDLE)) / (MIDDLE - IN_MIN)
                grassiness = grass_noise(x, z) + max(0, 3 - edge) * 0.12 + (from_middle - 0.6) * 0.6
                if grassiness > 0.5:
                    s.set(x, 0, z, "grass_block")
                else:
                    s.set(x, 0, z, "dirt_path" if dirt_noise(x, z) < 0.4 else "packed_mud")
            else:
                s.set(x, 0, z, "grass_block")


def build_walls(s):
    for x in range(WALL_MIN, WALL_MAX + 1):
        for z in range(WALL_MIN, WALL_MAX + 1):
            if not on_wall(x, z):
                continue
            along_x = z in (WALL_MIN, WALL_MAX) and x not in (WALL_MIN, WALL_MAX)
            corner = x in (WALL_MIN, WALL_MAX) and z in (WALL_MIN, WALL_MAX)
            gate = z == WALL_MAX and x in GATE_XS
            post = corner or (along_x and (x - WALL_MIN) % 4 == 0) or (not along_x and (z - WALL_MIN) % 4 == 0) \
                or (z == WALL_MAX and x in (min(GATE_XS) - 1, max(GATE_XS) + 1))
            if not gate:
                s.set(x, 1, z, s.pick([("stone_bricks", 7), ("mossy_stone_bricks", 2), ("cracked_stone_bricks", 1)]))
                for y in range(2, WALL_TOP):
                    if post:
                        s.set(x, y, z, "stripped_dark_oak_log", axis="y")
                    else:
                        s.set(x, y, z, PLASTER)
            if corner:
                s.set(x, WALL_TOP, z, "stripped_dark_oak_log", axis="y")
            else:
                s.set(x, WALL_TOP, z, "stripped_spruce_log", axis="x" if along_x else "z")
            s.set(x, WALL_TOP + 1, z, TILE_SLAB, type="bottom")

    # tiled eaves on both sides of the wall
    tiles = TILE_STAIRS
    y = WALL_TOP
    for x in range(IN_MIN, IN_MAX + 1):
        s.set(x, y, IN_MIN, tiles, facing="north")
        s.set(x, y, IN_MAX, tiles, facing="south")
    for z in range(IN_MIN, IN_MAX + 1):
        s.set(IN_MIN, y, z, tiles, facing="west")
        s.set(IN_MAX, y, z, tiles, facing="east")
    for x in range(WALL_MIN, WALL_MAX + 1):
        s.set(x, y, WALL_MIN - 1, tiles, facing="south")
        s.set(x, y, WALL_MAX + 1, tiles, facing="north")
    for z in range(WALL_MIN, WALL_MAX + 1):
        s.set(WALL_MIN - 1, y, z, tiles, facing="east")
        s.set(WALL_MAX + 1, y, z, tiles, facing="west")
    # corners: "left" is counterclockwise from facing
    s.set(IN_MIN, y, IN_MIN, tiles, facing="north", shape="inner_left")
    s.set(IN_MAX, y, IN_MIN, tiles, facing="north", shape="inner_right")
    s.set(IN_MIN, y, IN_MAX, tiles, facing="south", shape="inner_right")
    s.set(IN_MAX, y, IN_MAX, tiles, facing="south", shape="inner_left")
    s.set(WALL_MIN - 1, y, WALL_MIN - 1, tiles, facing="south", shape="outer_left")
    s.set(WALL_MAX + 1, y, WALL_MIN - 1, tiles, facing="south", shape="outer_right")
    s.set(WALL_MIN - 1, y, WALL_MAX + 1, tiles, facing="north", shape="outer_right")
    s.set(WALL_MAX + 1, y, WALL_MAX + 1, tiles, facing="north", shape="outer_left")

    # wooden gate
    for x in GATE_XS:
        s.set(x, 1, WALL_MAX, "spruce_fence_gate", facing="south", open="false", in_wall="false")

    # torches on the inner side of every other post
    for x in range(WALL_MIN + 4, WALL_MAX, 8):
        s.set(x, 3, IN_MIN, "wall_torch", facing="south")
    for z in range(WALL_MIN + 4, WALL_MAX, 8):
        s.set(IN_MIN, 3, z, "wall_torch", facing="east")
        s.set(IN_MAX, 3, z, "wall_torch", facing="west")


def build_tree(s, tx, tz):
    rng = s.random
    height = rng.randint(5, 7)
    log, palette = s.pick(TREE_TYPES)
    for y in range(1, height + 1):
        s.set(tx, y, tz, log, axis="y")
    radius = rng.uniform(2.6, 3.4)
    vertical = rng.uniform(2.2, 2.8)
    cy = height + 1
    r = math.ceil(radius)
    for x in range(tx - r, tx + r + 1):
        for z in range(tz - r, tz + r + 1):
            for y in range(cy - math.ceil(vertical), cy + math.ceil(vertical) + 1):
                if y < 2 or not s.inside(x, y, z) or (x, y, z) in s.blocks:
                    continue
                d = ((x - tx) / radius) ** 2 + ((y - cy) / vertical) ** 2 + ((z - tz) / radius) ** 2
                if d > 1 + rng.uniform(-0.15, 0.1):
                    continue
                # canopies may hang over the wall, not over the arena
                if in_arena(x, z) and (y <= WALL_TOP + 1 or min(x - IN_MIN, IN_MAX - x, z - IN_MIN, IN_MAX - z) > 1):
                    continue
                s.set(x, y, z, s.pick(palette), persistent="true", distance=1)
    for x in range(tx - 1, tx + 2):
        for z in range(tz - 1, tz + 2):
            if s.get(x, 0, z) == "grass_block" and s.chance(0.5):
                s.set(x, 0, z, "podzol")


def build_trees(s):
    rng = s.random
    spots = []
    for position in range(2, SIZE_X - 1, 6):
        spots += [(position + rng.randint(-1, 1), rng.randint(2, 4)),
                  (position + rng.randint(-1, 1), SIZE_Z - 1 - rng.randint(2, 4)),
                  (rng.randint(2, 4), position + rng.randint(-1, 1)),
                  (SIZE_X - 1 - rng.randint(2, 4), position + rng.randint(-1, 1))]
    for tx, tz in spots:
        tx, tz = max(1, min(SIZE_X - 2, tx)), max(1, min(SIZE_Z - 2, tz))
        if on_gate_path(tx, tz) or (tx, 1, tz) in s.blocks:
            continue
        build_tree(s, tx, tz)


def build_canopy(s):
    """Wooden lean-to with orange drapes against the north wall, sheltering hay and supplies."""
    x1, x2, front = 9, 17, IN_MIN + 2
    for x in (x1, (x1 + x2) // 2, x2):
        for y in range(1, WALL_TOP):
            s.set(x, y, front, "spruce_log", axis="y")
    for x in range(x1, x2 + 1):
        s.set(x, WALL_TOP, front, "stripped_spruce_log", axis="x")
        s.set(x, WALL_TOP + 1, front, "orange_carpet")
        for z in range(IN_MIN, front):
            if x in (x1, x2):
                s.set(x, WALL_TOP, z, "stripped_spruce_log", axis="z")
            else:
                s.set(x, WALL_TOP, z, "spruce_planks")
            s.set(x, WALL_TOP + 1, z, "orange_carpet")
    for x in range(x1 + 1, x2, 2):
        s.set(x, WALL_TOP, front + 1, "orange_wall_banner", facing="south")
    s.set(13, WALL_TOP - 1, IN_MIN + 1, "lantern", hanging="true")
    # under the roof
    s.set(10, 1, IN_MIN, "hay_block", axis="x")
    s.set(11, 1, IN_MIN, "hay_block", axis="x")
    s.set(10, 2, IN_MIN, "hay_block", axis="x")
    s.set(10, 1, IN_MIN + 1, "hay_block", axis="y")
    s.set(12, 1, IN_MIN, "barrel", facing="up")
    s.set(13, 1, IN_MIN + 1, "spruce_stairs", facing="north")
    s.set(14, 1, IN_MIN + 1, "spruce_stairs", facing="north")
    s.set(15, 1, IN_MIN, "composter")
    s.set(16, 1, IN_MIN, "composter")
    s.set(16, 2, IN_MIN, "composter")
    s.set(16, 1, IN_MIN + 1, "spruce_fence")
    s.set(16, 2, IN_MIN + 1, "spruce_pressure_plate")


def build_tower(s, cx, cz):
    """Watchtower over the corner of the wall at cx, cz."""
    x1, x2, z1, z2 = cx - 2, cx + 2, cz - 2, cz + 2
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            corner = x in (x1, x2) and z in (z1, z2)
            for y in range(1, 6):
                s.set(x, y, z, s.pick([("stone_bricks", 6), ("mossy_stone_bricks", 2), ("cobblestone", 1)]))
            for y in range(6, 9):
                if corner:
                    s.set(x, y, z, "stripped_dark_oak_log", axis="y")
                elif edge:
                    middle = x == (x1 + x2) // 2 or z == (z1 + z2) // 2
                    s.set(x, y, z, "air" if middle and y == 7 else "spruce_planks")
                else:
                    s.set(x, y, z, "air")
            s.set(x, 9, z, "spruce_planks")
    s.set((x1 + x2) // 2, 8, (z1 + z2) // 2, "lantern", hanging="true")
    # pyramid roof, the stairs climbing towards the middle
    for level, inset in enumerate(range(-1, 2)):
        y = 9 + level
        a1, a2, b1, b2 = x1 + inset, x2 - inset, z1 + inset, z2 - inset
        for x in range(a1, a2 + 1):
            s.set(x, y, b1, TILE_STAIRS, facing="south")
            s.set(x, y, b2, TILE_STAIRS, facing="north")
        for z in range(b1, b2 + 1):
            s.set(a1, y, z, TILE_STAIRS, facing="east")
            s.set(a2, y, z, TILE_STAIRS, facing="west")
        s.set(a1, y, b1, TILE_STAIRS, facing="south", shape="outer_left")
        s.set(a2, y, b1, TILE_STAIRS, facing="south", shape="outer_right")
        s.set(a1, y, b2, TILE_STAIRS, facing="north", shape="outer_right")
        s.set(a2, y, b2, TILE_STAIRS, facing="north", shape="outer_left")
    top_x, top_z = (x1 + x2) // 2, (z1 + z2) // 2
    s.set(top_x, 12, top_z, TILES)
    s.set(top_x, 13, top_z, "lantern", hanging="false")


def build_props(s):
    # gobball statues on smooth stone pedestals, in a ring around the middle of the arena: cover to hide behind when
    # the royal gobball charges. Mirrored on both axes like a placement made by hand, each one looking at the middle
    for dx, dz in ((-4, -7), (4, -7), (-8, 0), (8, 0), (-4, 7), (4, 7)):
        if abs(dx) > abs(dz):
            facing = "east" if dx < 0 else "west"
        else:
            facing = "south" if dz < 0 else "north"
        s.set(MIDDLE + dx, 1, MIDDLE + dz, "smooth_stone")
        s.set(MIDDLE + dx, 2, MIDDLE + dz, STATUE, facing=facing)
    # cart full of wool, in the north-east corner
    for x in (29, 30):
        for z in range(11, 14):
            s.set(x, 1, z, "spruce_slab", type="top")
        s.set(x, 2, 11, "white_wool")
        s.set(x, 2, 12, "white_wool")
        s.set(x, 2, 13, "white_carpet")
        s.set(x, 1, 14, "spruce_fence")
    s.set(28, 1, 12, "stripped_spruce_log", axis="x")
    s.set(31, 1, 12, "stripped_spruce_log", axis="x")
    # tubs of wool
    for x, z in ((22, IN_MIN + 1), (24, IN_MIN + 1)):
        s.set(x, 1, z, "cauldron")
        s.set(x, 2, z, "white_wool")
    # wool heap, in the south-west corner
    s.fill(10, 1, 27, 11, 1, 28, "white_wool")
    s.set(10, 2, 27, "white_carpet")
    for x, z in ((9, 27), (9, 28), (12, 28), (10, 29), (12, 27)):
        s.set(x, 1, z, "white_carpet")
    # hay along the east wall
    s.set(IN_MAX, 1, 15, "hay_block", axis="z")
    s.set(IN_MAX, 1, 16, "hay_block", axis="z")
    s.set(IN_MAX, 2, 15, "hay_block", axis="z")
    s.set(IN_MAX - 1, 1, 16, "hay_block", axis="y")
    # barrels and crates
    for x, y, z in ((IN_MAX, 1, 26), (IN_MAX, 1, 27), (IN_MAX - 1, 1, 27), (IN_MAX, 2, 27)):
        s.set(x, y, z, "barrel", facing="up")
    for x, y, z in ((28, 1, IN_MAX), (29, 1, IN_MAX), (29, 2, IN_MAX), (IN_MIN, 1, 14)):
        s.set(x, y, z, "composter")
    # pots and sacks
    for x, z, facing in ((18, IN_MIN + 1, "south"), (26, IN_MIN + 1, "south"), (IN_MIN, 15, "east"),
                         (IN_MIN + 1, 31, "east"), (IN_MAX - 1, 28, "west"), (IN_MAX, 25, "west")):
        s.set(x, 1, z, "decorated_pot", facing=facing)
    # lantern posts on both sides of the gate
    for x in (min(GATE_XS) - 1, max(GATE_XS) + 1):
        s.set(x, 1, IN_MAX - 1, "spruce_fence")
        s.set(x, 2, IN_MAX - 1, "lantern", hanging="false")


def double_plant(s, x, z, name):
    if (x, 1, z) not in s.blocks and (x, 2, z) not in s.blocks and s.get(x, 0, z) in ("grass_block", "podzol"):
        s.set(x, 1, z, name, half="lower")
        s.set(x, 2, z, name, half="upper")


def bush(s, x, z, height=1):
    for y in range(1, height + 1):
        s.set_if_empty(x, y, z, s.pick([("azalea_leaves", 2), ("flowering_azalea_leaves", 1)]), persistent="true", distance=1)


def build_plants(s):
    # bushes and tall flowers along the walls
    for x, z, height in ((IN_MIN, 22, 2), (IN_MIN, 23, 1), (IN_MIN + 1, 22, 1), (IN_MAX, 12, 2), (IN_MAX, 13, 1),
                         (13, IN_MAX, 1), (14, IN_MAX, 2), (IN_MAX, 21, 1)):
        bush(s, x, z, height)
    double_plant(s, 20, IN_MIN, "rose_bush")
    double_plant(s, IN_MIN, 18, "large_fern")
    double_plant(s, IN_MAX, 30, "peony")
    double_plant(s, IN_MIN, 11, "lilac")
    # grass and flowers on every free grass block
    for x in range(SIZE_X):
        for z in range(SIZE_Z):
            if s.get(x, 0, z) not in ("grass_block", "podzol") or (x, 1, z) in s.blocks:
                continue
            outside = not in_arena(x, z)
            roll = s.random.random()
            if roll < (0.45 if outside else 0.28):
                s.set(x, 1, z, "short_grass")
            elif roll < (0.53 if outside else 0.31):
                s.set(x, 1, z, "fern")
            elif roll < 0.335:
                s.set(x, 1, z, s.pick([("oxeye_daisy", 3), ("dandelion", 3), ("azure_bluet", 1)]))
            elif roll < 0.35:
                s.set(x, 1, z, "pink_petals", facing=s.random.choice(DIRECTIONS), flower_amount=s.random.randint(1, 4))
            elif outside and roll < 0.6:
                double_plant(s, x, z, s.pick([("tall_grass", 3), ("large_fern", 2)]))
            elif outside and roll < 0.62:
                bush(s, x, z, 1)


def build():
    s = Structure()
    build_ground(s)
    build_walls(s)
    build_canopy(s)
    # both sides of the gate
    build_tower(s, WALL_MIN, WALL_MAX)
    build_tower(s, WALL_MAX, WALL_MAX)
    build_props(s)
    build_trees(s)
    build_plants(s)
    # everything else is air, so that placing the arena clears what was there
    for x in range(SIZE_X):
        for y in range(1, SIZE_Y):
            for z in range(SIZE_Z):
                s.set_if_empty(x, y, z, "air")
    return s


# --- NBT ----------------------------------------------------------------------------------------------------------

def _string(value):
    data = value.encode("utf-8")
    return struct.pack(">H", len(data)) + data


def _encode(value):
    """Returns (tag id, payload): ints are TAG_Int, str TAG_String, dict TAG_Compound, list TAG_List."""
    if isinstance(value, int):
        return 3, struct.pack(">i", value)
    if isinstance(value, str):
        return 8, _string(value)
    if isinstance(value, dict):
        payload = b""
        for key, item in value.items():
            tag, data = _encode(item)
            payload += bytes([tag]) + _string(key) + data
        return 10, payload + b"\x00"
    if isinstance(value, list):
        if not value:
            return 9, b"\x00" + struct.pack(">i", 0)
        encoded = [_encode(item) for item in value]
        return 9, bytes([encoded[0][0]]) + struct.pack(">i", len(encoded)) + b"".join(data for _, data in encoded)
    raise TypeError(value)


def write(structure, path):
    palette, palette_index, blocks = [], {}, []

    def is_full(name):
        return not any(keyword in name for keyword in NON_FULL_KEYWORDS) and name != "minecraft:air"

    # like vanilla: full blocks first, then the rest (attached blocks after what holds them)
    ordered = sorted(structure.blocks.items(), key=lambda item: (not is_full(item[1][0]), item[0][1], item[0][0], item[0][2]))
    for (x, y, z), (name, properties) in ordered:
        key = (name, tuple(sorted(properties.items())))
        if key not in palette_index:
            palette_index[key] = len(palette)
            entry = {"Name": name}
            if properties:
                entry["Properties"] = dict(sorted(properties.items()))
            palette.append(entry)
        blocks.append({"pos": [x, y, z], "state": palette_index[key]})

    root = {"DataVersion": DATA_VERSION, "size": [SIZE_X, SIZE_Y, SIZE_Z], "palette": palette, "blocks": blocks, "entities": []}
    tag, payload = _encode(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(bytes([tag]) + _string("") + payload))
    return len(palette), len(blocks)


if __name__ == "__main__":
    arena = build()
    states, count = write(arena, OUTPUT)
    solid = sum(1 for name, _ in arena.blocks.values() if name != "minecraft:air")
    print(f"wrote {OUTPUT} ({SIZE_X}x{SIZE_Y}x{SIZE_Z}, {solid} blocks, {states} block states)")
