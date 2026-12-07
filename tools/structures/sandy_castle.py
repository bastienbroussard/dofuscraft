"""
Generates the Château Ensablé, the dungeon of Mob l'Éponge, as vanilla structure templates
(src/main/resources/data/dofuscraft/structure/chateau_ensable/*.nbt), the function that places them all at once
(src/main/resources/data/dofuscraft/function/chateau_ensable.mcfunction) and the plan of the dungeon it makes then
(src/main/resources/data/dofuscraft/dungeon/chateau_ensable.json: its rooms, their mobs, their doors).

In game: stand where its entrance should be, look where the castle should go and run
    /function dofuscraft:chateau_ensable
The castle is built in front of you, its gatehouse just ahead, its sea wall on your right (to put along the ocean,
but nothing checks for it).

A sandcastle as big as a keep, climbed from the beach up to the boss (the renders of the Dofus rooms are in
dofus-tools/cartes/chateau_ensable). Its rooms go around the keep, each one a terrace 8 blocks above the last:
- the gatehouse on the west, where the group gathers (the sas), its big red spade stuck in the sand;
- 1. the courtyard (ground level, north-west), 2. the passage between two giant towers (+8, north-east),
  3. the gorge along the ramparts (+16, south-east), 4. the pool of the pineapple (+24, south-west): the pineapple
  stands on an island, its spiral stairs go up to
- 5. the balcony on top of the keep (+32), the boss room: a round terrace over the sea, four little sandcastles in
  their moats, where the players get into the water when Mob l'Éponge wrings itself out (its Essorage);
- the way out: from the balcony, a well 32 blocks deep down into a pool, then a tunnel to a door onto the beach.
A wall with a doorway closes each room: the dungeon seals it while the fight of the room goes on (see GATE_ROOMS).

Local coordinates: x east (where the player who places it looks), z toward the sea (south), y up, y = 0 the sand
under the feet of that player, the middle of the keep at x = z = 0. The castle is cut in four templates (a structure block saves up to 48
blocks per side): each can be loaded in a structure block, retouched and saved again, the function says where each
one goes. Running this script again overwrites them.

Run with: python tools/structures/sandy_castle.py
Only the standard library is needed (and structure_kit.py next to it).
"""
import json
import math

from structure_kit import STRUCTURES, Structure, write

SEED = 19
NAME = "chateau_ensable"
FUNCTIONS = STRUCTURES.parent / "function"

BASE = -3  # bottom of the foundations: 4 blocks under the feet of the player, still in a superflat world
CEILING = 43  # top of the highest flag: the templates stay 48 high
CORE = 15  # the keep: |x| and |z| up to 15
RING = 30  # the rooms around it, up to 30
OUTER = 32  # the outer walls, 2 thick
TOP = 32  # floor of the balcony, on top of the keep
ARENA = 13.2  # the balcony's floor up to this distance from the middle, its parapet up to PARAPET
PARAPET = 14.4
ANCHOR = (-49, 1, -4)  # the feet of the player who places it: in front of the gatehouse, looking at its gate (east)
RESPAWN = (-36, 1, -4)  # the players who die in the castle come back there (feet), in the middle of the sas
FLOORS = {1: 0, 2: 8, 3: 16, 4: 24}  # floor of each room
BANDS = (8, 16, 24)  # a band of cut sandstone at the height of each terrace

MASS = "tmp:mass"  # the sandstone, chosen once everything is built: smooth or plain outside, plain inside
SAND = "sand"
LEAVES = ("dofuscraft:ash_leaves", {"persistent": "true", "distance": "1", "waterlogged": "false"})
LOG = "dofuscraft:chestnut_log"
FENCE = "dofuscraft:ash_fence"
DOOR = "dofuscraft:ash_door"
POST = {"up": "true", "north": "none", "south": "none", "east": "none", "west": "none", "waterlogged": "false"}
NO_SIDES = {"north": "false", "south": "false", "east": "false", "west": "false", "waterlogged": "false"}

# the pineapple of room 4: its middle, its widest radius, the height of its widest part and its half height
PINE = (-17, 17)
PINE_RADIUS, PINE_MIDDLE, PINE_HALF = 5.2, 29, 9
PINE_DOOR, PINE_EXIT = -103, -45  # angles (degrees, atan2(z, x)) of its door to room 4 and of its door to the balcony
SPIRAL_START = -118  # the stairs start there and go round clockwise (seen from above) for 270 degrees

# The dungeon (written in data/dofuscraft/dungeon/chateau_ensable.json, run by com.dofuscraft.dungeon): each room has
# a door in (its entrance) and a door out (its exit), so that a group can do a room while another one does the room
# before. Room 1 is entered by the doorway from the sas, the gates between the terraces, two blocks thick, are the exit
# of the room before on its side and the entrance of the next one on the other side. Room 4 is left by the door of the
# pineapple, the way up inside it leads to the balcony by its door at the top. Room 5 is left by the lid of the well.
GATE_ROOMS = {FLOORS[2]: 1, FLOORS[3]: 2, FLOORS[4]: 3}  # the room before each gate, by the floor of the next one
# the mobs of each room, of the grade of the room (its number): the first BASE_MOBS from 1 to 4 players, then one each,
# up to 8 (1v4, 2v4, 3v4, 4v4, 5v5...). As in Dofus: the first four are the group of a player alone (dofuspourlesnoobs.com/
# chateau-ensable.html, screenshots of the rooms and of the boss), the eight the whole group (dofus.jeuxonline.info/
# article/13373). In which order the four others come is not known: those of a kind not there yet first.
# Orange: brown_snapper, Bleu: blue, Blanc: white, Vert: green, Kloune: kloon.
BASE_MOBS = 4
ROOM_MOBS = {
    1: ["brown_snapper", "brown_snapper", "white_snapper", "green_snapper",
        "blue_snapper", "brown_snapper", "white_snapper", "green_snapper"],
    2: ["kloon_snapper", "green_snapper", "blue_snapper", "blue_snapper",
        "brown_snapper", "blue_snapper", "kloon_snapper", "green_snapper"],
    3: ["kloon_snapper", "kloon_snapper", "green_snapper", "white_snapper",
        "brown_snapper", "kloon_snapper", "white_snapper", "green_snapper"],
    4: ["green_snapper", "green_snapper", "white_snapper", "blue_snapper",
        "brown_snapper", "green_snapper", "blue_snapper", "white_snapper"],
    5: ["sponge_mob", "white_snapper", "kloon_snapper", "brown_snapper",
        "green_snapper", "blue_snapper", "kloon_snapper", "green_snapper"],
}
# where the players caught in the doorway of a room are put as it closes: just past it (feet)
ENTRIES = {1: (-30, 1, -4), 2: (6, 9, -23), 3: (23, 17, 6), 4: (-6, 25, 23), 5: (-12, TOP + 1, 12)}
WELL = range(12, 15)  # x and z of the well, from the balcony down to the pool
PLANTS = ("short_dry_grass", "tall_dry_grass", "dead_bush")

STAR = ["..O..", "OOYOO", ".OOO.", ".O.O.", "O...O"]
SMALL_STAR = [".O.", "OYO", "O.O"]


def disk(cx, cz, r):
    limit = r * r + r * 0.6
    reach = int(math.ceil(r)) + 1
    for x in range(int(math.floor(cx)) - reach, int(math.ceil(cx)) + reach + 1):
        for z in range(int(math.floor(cz)) - reach, int(math.ceil(cz)) + reach + 1):
            if (x - cx) ** 2 + (z - cz) ** 2 <= limit:
                yield x, z


def angle_between(a, b):
    """The difference of two angles in degrees, in [-180, 180)."""
    return (a - b + 180) % 360 - 180


def hash01(i, j, k):
    h = (i * 374761393 + j * 668265263 + k * 2246822519 + SEED * 3266489917) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 0xFFFFFFFF


def noise(x, y, z, cell=4.0):
    """Smooth value noise in [0, 1]."""
    fx, fy, fz = x / cell, y / cell, z / cell
    i, j, k = math.floor(fx), math.floor(fy), math.floor(fz)
    tx, ty, tz = fx - i, fy - j, fz - k
    tx, ty, tz = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty), tz * tz * (3 - 2 * tz)
    value = 0.0
    for di in (0, 1):
        for dj in (0, 1):
            for dk in (0, 1):
                weight = (tx if di else 1 - tx) * (ty if dj else 1 - ty) * (tz if dk else 1 - tz)
                value += weight * hash01(i + di, j + dj, k + dk)
    return value


def room_cell(x, z):
    """
    What a cell of the ring around the keep is: (kind, floor, extra). The kind is the room (1 to 4), "stairs" (extra:
    the way they go up), "gate" (the wall closing the room, extra: the axis along it and the cells of its doorway) or
    "parapet" (the edge of room 4 above room 1). The floor is the height of the block one walks on.
    """
    if z <= -CORE - 1:  # north side, with its corners
        if x <= -5:
            return 1, FLOORS[1], None
        if x <= 3:
            return "stairs", x + 5, "east"
        if x <= 5:
            return "gate", FLOORS[2], ("z", range(-24, -21))
        return 2, FLOORS[2], None
    if z >= CORE + 1:  # south side, with its corners
        if x >= 5:
            return 3, FLOORS[3], None
        if x >= -3:
            return "stairs", FLOORS[3] + 5 - x, "west"
        if x >= -5:
            return "gate", FLOORS[4], ("z", range(22, 25))
        return 4, FLOORS[4], None
    if x >= CORE + 1:  # east side
        if z <= -5:
            return 2, FLOORS[2], None
        if z <= 3:
            return "stairs", z + 13, "south"
        if z <= 5:
            return "gate", FLOORS[3], ("x", range(22, 25))
        return 3, FLOORS[3], None
    # west side
    if z <= 0:
        return 1, FLOORS[1], None
    if z <= 2:
        return "parapet", FLOORS[4], None
    return 4, FLOORS[4], None


def pine_radius(y):
    """The radius of the pineapple at the height y (0 above and under it)."""
    t = (y - PINE_MIDDLE) / PINE_HALF
    return PINE_RADIUS * math.sqrt(1 - t * t) if abs(t) < 1 else 0.0


class Castle:
    def __init__(self):
        self.s = Structure(SEED)
        self.floor = {}  # (x, z) -> height of the block one walks on there: the air above it is cleared
        self.doors = {}  # ("entrance" or "exit", room) -> the cells of the doorway that the dungeon seals

    def door(self, kind, room, x, y, z):
        self.doors.setdefault((kind, room), []).append((x, y, z))

    # --- blocks ---------------------------------------------------------------------------------------------------

    def set(self, x, y, z, name, **properties):
        self.s.set(x, y, z, name, **properties)

    def mass(self, x, y1, z, y2=None):
        for y in range(y1, (y1 if y2 is None else y2) + 1):
            self.s.set(x, y, z, MASS)

    def air(self, x, y1, z, y2=None):
        for y in range(y1, (y1 if y2 is None else y2) + 1):
            self.s.set(x, y, z, "air")

    def is_empty(self, x, y, z):
        return self.s.get(x, y, z) in (None, "air")

    def walk(self, x, z, y):
        """The floor of the column is at y: the air above it is cleared."""
        self.floor[(x, z)] = y

    # --- the keep and the rooms around it ------------------------------------------------------------------------

    def build_body(self):
        for x in range(-OUTER, OUTER + 1):
            for z in range(-OUTER, OUTER + 1):
                ring = max(abs(x), abs(z))
                if ring <= CORE:
                    self.keep_column(x, z)
                elif ring <= RING:
                    self.room_column(x, z)
                else:
                    self.outer_wall_column(x, z)

    def keep_column(self, x, z):
        d = math.hypot(x, z)
        self.mass(x, BASE, z, TOP - 1)
        edge = max(abs(x), abs(z)) == CORE
        if d <= ARENA:
            self.set(x, TOP, z, SAND)
            self.walk(x, z, TOP)
        elif z <= 0:
            # the crown of the keep on the land side, crenellated on both edges
            self.mass(x, TOP, z, TOP + 3)
            if d <= PARAPET:
                along = round(math.atan2(z, x) * PARAPET)
            else:
                along = x if abs(z) == CORE else z
            if (d <= PARAPET or edge) and along % 2 == 0:
                self.mass(x, TOP + 4, z)
            self.walk(x, z, TOP + 4)
        elif d <= PARAPET or edge:
            # on the sea side, a low wall: a block high to the eye, one sees the sea over it, but a block and a half
            # high to jump over, one doesn't fall from the balcony
            gap = d <= PARAPET and ((x < 0 and abs(x + z) <= 1) or (x > 0 and abs(x - z) <= 1))
            if gap:
                self.set(x, TOP, z, SAND)
                self.air(x, TOP + 1, z, TOP + 4)
                self.walk(x, z, TOP)
            else:
                self.mass(x, TOP, z)
                self.set(x, TOP + 1, z, "sandstone_wall", **POST)
                self.walk(x, z, TOP + 1)
        else:
            # the landings behind the balustrade: to the pineapple (south-west), to the well (south-east)
            self.set(x, TOP, z, SAND)
            self.walk(x, z, TOP)

    def room_column(self, x, z):
        kind, floor, extra = room_cell(x, z)
        if kind == "stairs":
            self.mass(x, BASE, z, floor - 1)
            self.set(x, floor, z, "sandstone_stairs", facing=extra, half="bottom", shape="straight", waterlogged="false")
            self.walk(x, z, floor)
        elif kind == "gate":
            axis, doorway = extra
            along = z if axis == "z" else x
            self.mass(x, BASE, z, floor - 1)
            self.set(x, floor, z, SAND)
            if along in doorway:
                self.air(x, floor + 1, z, floor + 4)
                for y in range(floor + 1, floor + 5):
                    # the half on the side of the stairs is the exit of the room before, the other half the entrance
                    # of the next one
                    across = ((x - 1, z), (x + 1, z)) if axis == "z" else ((x, z - 1), (x, z + 1))
                    before = GATE_ROOMS[floor]
                    if any(room_cell(u, v)[0] == "stairs" for u, v in across):
                        self.door("exit", before, x, y, z)
                    else:
                        self.door("entrance", before + 1, x, y, z)
                self.set(x, floor + 5, z, "chiseled_sandstone" if along == doorway[1] else "cut_sandstone")
                self.mass(x, floor + 6, z)
            else:
                self.mass(x, floor + 1, z, floor + 6)
            if along % 2 == 0:
                self.mass(x, floor + 7, z)
            self.walk(x, z, floor + 7)
        elif kind == "parapet":
            self.mass(x, BASE, z, floor + 3)
            if x % 2 == 0:
                self.mass(x, floor + 4, z)
            self.walk(x, z, floor + 4)
        else:
            self.mass(x, BASE, z, floor - 1)
            self.set(x, floor, z, SAND)
            self.walk(x, z, floor)

    def outer_wall_column(self, x, z):
        clamp = lambda v: max(-RING, min(RING, v))
        _, floor, _ = room_cell(clamp(x), clamp(z))
        self.mass(x, BASE, z, floor)
        if z > RING:
            # on the sea side, arcades: little openings at the height of the eyes, too small to go through
            self.mass(x, floor + 1, z)
            if x % 3:
                self.air(x, floor + 2, z)
            else:
                self.mass(x, floor + 2, z)
            self.set(x, floor + 3, z, "cut_sandstone")
            if x % 2 == 0:
                self.mass(x, floor + 4, z)
            self.walk(x, z, floor + 4)
        else:
            along = x if abs(z) > RING else z
            self.mass(x, floor + 1, z, floor + 5)
            if along % 2 == 0:
                self.mass(x, floor + 6, z)
            self.walk(x, z, floor + 6)

    # --- towers ---------------------------------------------------------------------------------------------------

    def tower(self, cx, cz, radius, bottom, top, banner, niches=True):
        cells = list(disk(cx, cz, radius))
        for x, z in cells:
            self.mass(x, bottom, z, top)
        if niches:
            # dark windows, sunk into the tower on the sides away from the keep
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if dx * cx + dz * cz <= 0:
                    continue
                reach = max(k for k in range(0, int(radius) + 2) if (cx + dx * k, cz + dz * k) in cells)
                for y in (top - 4, top - 3):
                    self.air(cx + dx * reach, y, cz + dz * reach)
        # a pointed roof, wider than the tower at its base, then a flag
        height = max(3, round(radius * 1.5))
        for k in range(height):
            r = (radius + 0.6) * (1 - k / (height + 1))
            for x, z in disk(cx, cz, r) if r >= 0.9 else [(cx, cz)]:
                self.mass(x, top + 1 + k, z)
        tip = top + 1 + height
        self.mass(cx, tip, cz)
        self.flag(cx, tip, cz, banner)

    def flag(self, x, y, z, banner):
        """A flag on a pole standing on the block at y."""
        self.set(x, y + 1, z, FENCE, **NO_SIDES)
        self.set(x, y + 2, z, banner + "_banner", rotation=str(int(hash01(x, y, z) * 16)))

    def build_towers(self):
        # the corners of the outer walls, each one higher, as the rooms
        for (cx, cz), room, banner in (((-OUTER, -OUTER), 1, "red"), ((OUTER, -OUTER), 2, "yellow"),
                                       ((OUTER, OUTER), 3, "blue"), ((-OUTER, OUTER), 4, "red")):
            self.tower(cx, cz, 4.5, BASE, FLOORS[room] + 9, banner)
        # room 2: the passage between two giant towers
        for cz in (-28, -18):
            self.tower(14, cz, 3, BASE, FLOORS[2] + 14, "orange")
        # on top of the keep, behind the balcony
        for cx in (-12, 12):
            self.tower(cx, -12, 3, TOP, TOP + 4, "yellow" if cx < 0 else "blue")

    # --- the way in ---------------------------------------------------------------------------------------------

    def build_gatehouse(self):
        # the sas: a little yard closed by walls, between the beach and the courtyard
        for x in range(-40, -OUTER):
            for z in range(-10, 3):
                wall = x <= -39 or z <= -9 or z >= 1
                self.mass(x, BASE, z, -1)
                self.set(x, 0, z, SAND)
                if wall:
                    along = z if x <= -39 else x
                    if x <= -39 and -5 <= z <= -3:
                        self.air(x, 1, z, 4)
                        self.set(x, 5, z, "chiseled_sandstone" if z == -4 else "cut_sandstone")
                        self.mass(x, 6, z)
                    else:
                        self.mass(x, 1, z, 6)
                    if along % 2 == 0:
                        self.mass(x, 7, z)
                    self.walk(x, z, 7)
                else:
                    self.walk(x, z, 0)
        # its doorway into the courtyard, through the outer wall
        for x in (-OUTER, -OUTER + 1):
            for z in (-5, -4, -3):
                self.air(x, 1, z, 4)
                self.set(x, 5, z, "chiseled_sandstone" if z == -4 else "cut_sandstone")
                for y in range(1, 5):
                    self.door("entrance", 1, x, y, z)
        for cz, banner in ((-11, "red"), (3, "yellow")):
            self.tower(-41, cz, 3, BASE, 10, banner)
        self.star(-OUTER - 7, 3, -7, "x", SMALL_STAR)
        self.set(-35, 1, -1, "lantern", hanging="false", waterlogged="false")

        # the beach in front of it
        for x in range(-47, -40):
            for z in range(-20, 15):
                if self.s.get(x, 0, z) is None:
                    self.mass(x, -2, z, -1)
                    self.set(x, 0, z, SAND)
                    self.walk(x, z, 0)
        self.spade(-44, -16)
        self.palm(-44, 0, 9, 8, (0, 1))
        self.palm(-44, 0, -19, 7, (0, -1))
        self.shell(-46, 0, 6, "z", 2, ("pink_terracotta", "pink_concrete"))
        self.shell(-43, 0, 12, "x", 1, ("red_terracotta", "orange_terracotta"))
        self.bamboo(-45, 0, -6, 3)
        self.bamboo(-46, 0, 1, 2)
        for x, z in ((-46, -8), (-46, 0), (-43, -7), (-43, -1)):
            self.set(x, 1, z, FENCE, **NO_SIDES)  # posts along the way to the gate

    def spade(self, x, cz):
        """The big red spade stuck in the sand by the gate."""
        for z in range(cz - 2, cz + 3):
            for y in range(0, 6):
                if y == 0 and abs(z - cz) == 2:
                    continue
                self.set(x, y, z, "red_concrete")
        self.set(x, 1, cz, "red_terracotta")  # the notch of the blade
        for y in range(6, 13):
            if y in (6, 7):
                self.set(x, y, cz, "stripped_bamboo_block", axis="y")  # the cord around the handle
            else:
                self.set(x, y, cz, "red_concrete")
        for z in range(cz - 1, cz + 2):
            self.set(x, 13, z, "red_concrete")

    # --- the balcony ------------------------------------------------------------------------------------------------

    def build_balcony(self):
        # four little sandcastles in their moats, so that from anywhere the water is a few steps away
        for cx, cz, banner in ((0, -8, "yellow"), (-8, 0, "red"), (8, 0, "blue"), (0, 8, "orange")):
            self.moat(cx, cz, TOP, 1.6, 3.7, lambda x, z: math.hypot(x, z) <= ARENA)
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    corner = dx and dz
                    self.mass(cx + dx, TOP, cz + dz, TOP + 2)
                    if corner:
                        self.mass(cx + dx, TOP + 3, cz + dz)
                        self.set(cx + dx, TOP + 4, cz + dz, "sandstone_wall", **POST)
                    elif (dx + dz) % 2:
                        self.mass(cx + dx, TOP + 3, cz + dz)
            self.mass(cx, TOP + 3, cz, TOP + 4)
            self.flag(cx, TOP + 4, cz, banner)
        self.star(0, TOP + 2, -14, "z", SMALL_STAR)

        # the way out: a well down to a pool at the foot of the keep, a tunnel to a door onto the beach
        for x in range(12, 15):
            for z in range(12, 15):
                self.set(x, -2, z, SAND)
                self.set(x, -1, z, "water", level="0")
                self.set(x, 0, z, "water", level="0")
                self.air(x, 1, z, TOP)
                self.floor.pop((x, z), None)
                self.door("exit", 5, x, TOP, z)  # its lid, until the boss is dead
        for y in (8, 16, 24):
            self.set(11, y, 13, "sea_lantern")
        for z in range(15, OUTER + 1):
            for x in (12, 13):
                self.set(x, 0, z, "smooth_sandstone")
                if z < OUTER:
                    self.air(x, 1, z, 3)
                    self.mass(x, 4, z)
            if z % 4 == 2:
                self.set(12, 4, z, "sea_lantern")
        for x, hinge in ((12, "right"), (13, "left")):
            self.set(x, 1, OUTER, DOOR, facing="south", half="lower", hinge=hinge, open="false", powered="false")
            self.set(x, 2, OUTER, DOOR, facing="south", half="upper", hinge=hinge, open="false", powered="false")
            self.mass(x, 3, OUTER)

    def moat(self, cx, cz, floor, inner, outer, allowed, bridge=None):
        """A ring of water two blocks deep around cx, cz, its surface level with the floor, where allowed."""
        for x, z in disk(cx, cz, outer):
            d = math.hypot(x - cx, z - cz)
            if not inner < d <= outer or not allowed(x, z) or (bridge and bridge(x, z)):
                continue
            roll = hash01(x, floor, z)
            self.set(x, floor - 2, z, "sea_lantern" if roll < 0.08 else SAND)
            if roll > 0.85:
                self.set(x, floor - 1, z, "sea_pickle", pickles=str(1 + int(roll * 31) % 4), waterlogged="true")
            elif roll > 0.62:
                self.set(x, floor - 1, z, "seagrass")
            elif roll > 0.56:
                coral = ("tube_coral", "brain_coral", "horn_coral", "fire_coral")[int(roll * 97) % 4]
                self.set(x, floor - 1, z, coral, waterlogged="true")
            else:
                self.set(x, floor - 1, z, "water", level="0")
            self.set(x, floor, z, "water", level="0")

    # --- the pineapple of room 4 --------------------------------------------------------------------------------

    def build_pineapple(self):
        px, pz = PINE
        floor = FLOORS[4]
        reach = int(PINE_RADIUS) + 2
        for x in range(px - reach, px + reach + 1):
            for z in range(pz - reach, pz + reach + 1):
                d = math.hypot(x - px, z - pz)
                phi = math.degrees(math.atan2(z - pz, x - px))
                if d <= pine_radius(floor + 1):
                    self.set(x, floor, z, SAND)
                for y in range(floor + 1, PINE_MIDDLE + PINE_HALF):
                    r = pine_radius(y)
                    if d > r:
                        continue
                    if d > r - 1.2:
                        door = y <= floor + 2 and abs(angle_between(phi, PINE_DOOR)) <= 14
                        exit_ = TOP + 1 <= y <= TOP + 2 and abs(angle_between(phi, PINE_EXIT)) <= 16
                        window = y in (floor + 5, floor + 6) and min(abs(angle_between(phi, a)) for a in (90, 180)) <= 6
                        if door or exit_ or window:
                            self.air(x, y, z)
                            if door:
                                self.door("exit", 4, x, y, z)
                            elif exit_:
                                self.door("entrance", 5, x, y, z)
                        else:
                            # the skin: diamonds of smooth sandstone between lines of plain sandstone
                            u = math.radians(phi) * PINE_RADIUS
                            line = (u + y) % 4 < 1 or (u - y) % 4 < 1
                            self.set(x, y, z, "sandstone" if line else "smooth_sandstone")
                    elif d <= 1.5:
                        self.set(x, y, z, "sea_lantern" if y in (floor + 4, TOP + 1) else "smooth_sandstone")
                    else:
                        self.air(x, y, z)

        # the spiral stairs: half a block higher every few degrees, from the door up to the landing under the exit
        for x in range(px - 4, px + 5):
            for z in range(pz - 4, pz + 5):
                d = math.hypot(x - px, z - pz)
                if not 1.5 < d <= pine_radius(floor + 1) - 1.2:
                    continue
                phi = math.degrees(math.atan2(z - pz, x - px))
                along = (SPIRAL_START - phi) % 360
                if along < 270:
                    feet = floor + 1 + round(along / 270 * 16) / 2
                    whole = int(feet)
                    for y in range(floor + 1, whole):
                        self.set(x, y, z, "smooth_sandstone")
                    if feet > whole:
                        self.set(x, whole, z, "smooth_sandstone_slab", type="bottom", waterlogged="false")
                elif along < 352:
                    # the landing under the exit, above the way in
                    self.set(x, TOP, z, "smooth_sandstone")
                    if along >= 345:
                        self.set(x, TOP + 1, z, "sandstone_wall", **POST)  # its edge, over the first steps
        # its crown: leaves rising outward, each block against the one before it so that none floats
        top = PINE_MIDDLE + PINE_HALF
        for y in range(top, top + 3):
            self.set(px, y, pz, "smooth_sandstone")
        self.set(px, top + 3, pz, "sandstone_wall", **POST)
        for ux, uz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for i, y in ((1, top), (1, top + 1), (2, top + 1), (2, top + 2)):
                self.set(px + ux * i, y, pz + uz * i, "smooth_sandstone")
            self.set(px + ux * 3, top + 2, pz + uz * 3, "smooth_sandstone_slab", type="bottom", waterlogged="false")
        for ux, uz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            self.set(px + ux, top, pz + uz, "smooth_sandstone")
            self.set(px + ux, top + 1, pz + uz, "smooth_sandstone_slab", type="bottom", waterlogged="false")

        # the island: a moat around it, a bridge to its door
        def in_room_4(x, z):
            return CORE < max(abs(x), abs(z)) <= RING and room_cell(x, z)[0] == 4

        def bridge(x, z):
            return abs(angle_between(math.degrees(math.atan2(z - pz, x - px)), PINE_DOOR)) <= 17

        self.moat(px, pz, floor, 5.6, 7.8, in_room_4, bridge)

    # --- decorations ----------------------------------------------------------------------------------------------

    def little_castle(self, cx, floor, cz, banner):
        """A sandcastle as tall as a man, to hide behind."""
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                x, z = cx + dx, cz + dz
                if abs(dx) == 2 and abs(dz) == 2:
                    self.mass(x, floor + 1, z, floor + 3)
                    self.set(x, floor + 4, z, "sandstone_wall", **POST)
                elif max(abs(dx), abs(dz)) == 2:
                    self.mass(x, floor + 1, z, floor + 2)
                    if (dx + dz) % 2 == 0:
                        self.mass(x, floor + 3, z)
                else:
                    self.mass(x, floor + 1, z, floor + 4)
        self.mass(cx, floor + 5, cz, floor + 6)
        self.flag(cx, floor + 6, cz, banner)

    def turret(self, cx, floor, cz, height=4):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                tall = abs(dx) + abs(dz) <= 1
                self.mass(cx + dx, floor + 1, cz + dz, floor + (height if tall else height - 2))
        self.mass(cx, floor + height + 1, cz)
        self.set(cx, floor + height + 2, cz, "sandstone_wall", **POST)

    def rampart(self, x1, z1, x2, z2, floor):
        """A crenellated wall from x1, z1 to x2, z2 (along x or along z)."""
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                end = (x, z) in ((x1, z1), (x2, z2))
                self.mass(x, floor + 1, z, floor + (3 if end else 2))
                if end:
                    self.set(x, floor + 4, z, "sandstone_wall", **POST)
                elif (x + z) % 2 == 0:
                    self.mass(x, floor + 3, z)

    def rock(self, cx, floor, cz, size):
        for dx in range(-size, size + 1):
            for dz in range(-size, size + 1):
                for dy in range(0, size + 1):
                    wobble = hash01(cx + dx, dy, cz + dz) * 0.8
                    if (dx * dx + dz * dz) / (size + 0.5) ** 2 + (dy / (size + 0.2)) ** 2 <= 1 - wobble * 0.3:
                        self.mass(cx + dx, floor + 1 + dy, cz + dz)

    def palm(self, cx, floor, cz, height, lean):
        x, z = cx, cz
        for k in range(height):
            if k in (3, 6):
                x, z = x + lean[0], z + lean[1]
            self.set(x, floor + 1 + k, z, LOG, axis="y")
        top = floor + height
        name, properties = LEAVES
        self.set(x, top + 1, z, name, **properties)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for i, dy in ((1, 1), (2, 0), (3, -1)):
                self.set(x + dx * i, top + dy, z + dz * i, name, **properties)
        for dx, dz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            for i, dy in ((1, 1), (2, 0)):
                self.set(x + dx * i, top + dy, z + dz * i, name, **properties)

    def shell(self, cx, floor, cz, plane, r, colors):
        """A scallop shell standing up, its ribs of two colors (plane: the axis it spreads along)."""
        for u in range(-r - 1, r + 2):
            for v in range(0, r + 2):
                if u * u + v * v > (r + 0.5) ** 2:
                    continue
                rib = int(math.atan2(v, u) / math.pi * (2 * r + 3))
                x, z = (cx + u, cz) if plane == "x" else (cx, cz + u)
                self.set(x, floor + 1 + v, z, colors[rib % 2])

    def star(self, x, y, z, plane, pattern=STAR):
        """A starfish on a wall: plane is the axis the wall faces (the star spreads along the other one)."""
        half = len(pattern) // 2
        for row, line in enumerate(pattern):
            for col, mark in enumerate(line):
                if mark == ".":
                    continue
                u, h = col - half, half - row
                block = "yellow_concrete" if mark == "Y" else "orange_concrete"
                if plane == "x":
                    self.set(x, y + h, z + u, block)
                else:
                    self.set(x + u, y + h, z, block)

    def bamboo(self, cx, floor, cz, count):
        for k in range(count):
            x = cx + round(math.cos(k * 2.4) * 1.2)
            z = cz + round(math.sin(k * 2.4) * 1.2)
            height = 2 + int(hash01(x, k, z) * 3)
            for i in range(height):
                leaves = "large" if i == height - 1 else ("small" if i == height - 2 else "none")
                self.set(x, floor + 1 + i, z, "bamboo", age="0", leaves=leaves, stage="0")

    def build_decorations(self):
        f1, f2, f3, f4 = FLOORS[1], FLOORS[2], FLOORS[3], FLOORS[4]
        # 1. the courtyard
        self.little_castle(-23, f1, -8, "red")
        self.turret(-21, f1, -21)
        self.little_castle(-10, f1, -23, "yellow")
        self.palm(-27, f1, -19, 8, (1, 0))
        self.rock(-18, f1, -2, 1)
        self.shell(-30, f1, -13, "z", 2, ("pink_terracotta", "pink_concrete"))
        self.star(-CORE, f1 + 5, -6, "x")
        self.star(-9, f1 + 5, -CORE, "z")
        # 2. the passage between the giant towers
        self.little_castle(23, f2, -23, "blue")
        self.turret(21, f2, -10)
        self.palm(26, f2, -9, 7, (0, -1))
        self.rock(8, f2, -27, 1)
        self.star(9, f2 + 5, -CORE, "z")
        # 3. the gorge along the ramparts
        self.rampart(20, 10, 24, 10, f3)
        self.rampart(11, 21, 11, 25, f3)
        self.little_castle(24, f3, 24, "yellow")
        self.palm(27, f3, 13, 8, (0, -1))
        self.rock(18, f3, 27, 1)
        self.shell(8, f3, 28, "x", 2, ("cyan_terracotta", "light_blue_terracotta"))
        self.star(CORE, f3 + 5, 9, "x")
        self.star(8, f3 + 5, CORE, "z")
        # 4. the pool of the pineapple
        self.little_castle(-10, f4, 25, "red")
        self.turret(-23, f4, 27)
        self.palm(-27, f4, 6, 7, (0, 1))
        self.shell(-29, f4, 20, "z", 2, ("red_terracotta", "orange_terracotta"))
        self.star(-CORE, f4 + 4, 7, "x", SMALL_STAR)
        # outside: on the masses of the terraces, seen from the beach
        self.star(-20, 13, OUTER, "z")
        self.star(20, 8, OUTER, "z")
        self.star(-OUTER, 15, 18, "x")
        self.star(OUTER, 5, -20, "x", SMALL_STAR)
        self.star(-20, 3, -OUTER, "z", SMALL_STAR)
        # windows on the outer faces of the terraces
        for t in range(-26, 27, 6):
            for x, z in ((t, OUTER), (OUTER, t), (-OUTER, t), (t, -OUTER)):
                _, floor, _ = room_cell(max(-RING, min(RING, x)), max(-RING, min(RING, z)))
                for y in range(4, floor - 2, 8):
                    if self.s.get(x, y, z) == MASS and self.s.get(x, y + 1, z) == MASS:
                        self.air(x, y, z, y + 1)

    def build_plants(self):
        for (x, z), floor in list(self.floor.items()):
            if self.s.get(x, floor, z) != "sand" or not self.is_empty(x, floor + 1, z):
                continue
            roll = hash01(x, 77, z)
            if roll < 0.025:
                self.set(x, floor + 1, z, "short_dry_grass")
            elif roll < 0.035:
                self.set(x, floor + 1, z, "tall_dry_grass")
            elif roll < 0.042:
                self.set(x, floor + 1, z, "dead_bush")

    # --- finishing ------------------------------------------------------------------------------------------------

    def clear_air(self):
        """Air above the floors, so that the castle takes the place of what was there (sand, water, plants)."""
        for (x, z), floor in self.floor.items():
            for y in range(floor + 1, min(CEILING, floor + 14) + 1):
                self.s.set_if_empty(x, y, z, "air")

    def choose_sandstone(self):
        """The mass becomes sandstone: smooth outside with patches of plain sandstone and bands at the terraces."""
        blocks = self.s.blocks
        for (x, y, z), (name, _) in list(blocks.items()):
            if name != MASS:
                continue
            exposed = False
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                neighbour = blocks.get((x + dx, y + dy, z + dz))
                if neighbour is None or neighbour[0] != MASS and not neighbour[0].endswith(("sandstone", "sand")):
                    exposed = True
                    break
            if not exposed:
                block = "sandstone"
            elif y in BANDS:
                block = "cut_sandstone"
            else:
                block = "sandstone" if noise(x, y, z) > 0.64 else "smooth_sandstone"
            blocks[(x, y, z)] = ("minecraft:" + block, {})


def tiles(structure):
    """The castle cut in four, along x = 0 and z = 0."""
    parts = {}
    for position, block in structure.blocks.items():
        x, _, z = position
        name = ("nord" if z < 0 else "sud") + "_" + ("ouest" if x < 0 else "est")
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
    main = [
        "# Places the Château Ensablé (dungeon of Mob l'Éponge) made by tools/structures/sandy_castle.py.",
        "# Stand where its entrance should be and look where it should go: it is built in front of you, its",
        "# gatehouse just ahead, its sea wall on your right. Its templates are placed by the function of that side.",
    ]
    for facing, yaws in YAWS.items():
        for yaw in yaws:
            main.append(f"execute if entity @s[y_rotation={yaw}] run function dofuscraft:{NAME}/{facing}")
    (FUNCTIONS / f"{NAME}.mcfunction").write_text("\n".join(main) + "\n", encoding="utf-8", newline="\n")

    storage = f"dofuscraft:{NAME}"
    tag = f"dofuscraft.{NAME}"
    all_placed = "data.placed{" + ",".join(f"{name}:1b" for name in placed) + "}"
    place = [
        f"# Every second after {NAME}: the castle is placed from each marker it left where the player stood.",
    ]
    for facing, (rotation, turn) in FACINGS.items():
        place.append(f"execute as @e[type=minecraft:marker,tag={tag}.{facing}] at @s run "
                     f"function dofuscraft:{NAME}/placer_{facing}")
        x1, z1, x2, z2 = chunks_to_load(placed, turn)
        area = f"~{x1} ~{z1} ~{x2} ~{z2}"
        chunks = ((x2 - x1) // 16 + 2) * ((z2 - z1) // 16 + 2)  # wherever the player stands
        assert chunks <= 256, f"forceload loads up to 256 chunks, not {chunks}"
        lines = [
            f"# The Château Ensablé, built toward the {facing} (made by tools/structures/sandy_castle.py).",
            "# place template only places a template if all its chunks are loaded (counted as if it were not turned),",
            "# so they are loaded here, and the castle is placed from a marker where the player is, once they are.",
            f"data remove storage {storage} placed",
            f"forceload add {area}",
            f"summon minecraft:marker ~ ~ ~ {{Tags:[\"{tag}\",\"{tag}.{facing}\"]}}",
            'tellraw @s {"text":"Le Château Ensablé se construit...","color":"gold"}',
            f"schedule function dofuscraft:{NAME}/placer 20t append",
        ]
        (root / f"{facing}.mcfunction").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

        lines = [
            f"# The Château Ensablé, built toward the {facing}, placed from the marker of {NAME}/{facing}: every second,",
            "# the templates not placed yet (their chunks may still be generated), for up to 30 seconds. Which ones are",
            f"# placed is kept on the marker, and copied in the storage {storage}.",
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
            'tellraw @a[distance=..150] {"text":"Le Château Ensablé est posé.","color":"gold"}',
            "# its rooms and its doors work from then on (com.dofuscraft.dungeon, plan in data/dofuscraft/dungeon)",
            f"execute if data entity @s {all_placed} run dofuscraft dungeon add {NAME} ~ ~ ~ {rotation}",
            f"execute unless data entity @s {all_placed} if data entity @s data.tries[29] run "
            'tellraw @a[distance=..150] {"text":"Le Château Ensablé n\'a pas pu être posé en entier : des chunks ne se '
            'sont pas chargés en 30 secondes, ou il dépasse du monde. Relance la fonction au même endroit, en regardant du même côté.",'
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
    """The area, from the player, of the castle's blocks and of the chunks place template wants loaded to place them:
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


def room_of(x, z):
    """
    The room a column belongs to (1 to 5), the stairs to the room under them, None for the walls, the well and the
    inside of the pineapple (between rooms 4 and 5).
    """
    px, pz = PINE
    if math.hypot(x - px, z - pz) <= PINE_RADIUS - 1.2:
        return None
    ring = max(abs(x), abs(z))
    if ring <= CORE:
        return None if x in WELL and z in WELL else 5
    if ring > RING:
        return None
    kind, _, extra = room_cell(x, z)
    if kind == "stairs":
        return {"east": 1, "south": 2, "west": 3}[extra]
    return kind if kind in FLOORS else None


def room_floor(room):
    return FLOORS[room] if room in FLOORS else TOP


def spawn_points(castle, room, count, taken):
    """
    Where the mobs of a room come out of the sand: on sand with room around (no wall, water nor decoration next to
    it), away from the way in, each as far as can be from the others (up to 8 blocks) and not too far from the way in.
    """
    floor = room_floor(room)
    ex, _, ez = ENTRIES[room]
    clear = lambda name: name in (None, "air") + PLANTS
    candidates = []
    for x in range(-RING, RING + 1):
        for z in range(-RING, RING + 1):
            if room_of(x, z) != room or (room == 5 and math.hypot(x, z) > ARENA - 1.5):
                continue
            if room == 4 and math.hypot(x - PINE[0], z - PINE[1]) <= 8.5:
                continue  # not on the island of the pineapple
            around = [(x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)]
            if any(castle.s.get(u, floor, v) != SAND or not clear(castle.s.get(u, floor + 1, v))
                   or not clear(castle.s.get(u, floor + 2, v)) for u, v in around):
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
        points.append((x, floor + 1, z))
    return points


def write_plan(castle):
    """The plan of the dungeon in local coordinates, for com.dofuscraft.dungeon.DungeonPlan."""
    rooms = []
    for room in range(1, 6):
        floor = room_floor(room)
        columns = []
        for z in range(-RING, RING + 1):
            run = None
            for x in range(-RING, RING + 2):
                if x <= RING and room_of(x, z) == room:
                    run = [z, x, x] if run is None else [z, run[1], x]
                elif run is not None:
                    columns.append(run)
                    run = None
        ex, ey, ez = ENTRIES[room]
        assert room_of(ex, ez) == room and castle.s.get(ex, ey - 1, ez) not in (None, "air", "water"), room
        assert all(castle.s.get(ex, y, ez) in (None, "air") for y in (ey, ey + 1)), room
        mobs = ROOM_MOBS[room]
        taken = []
        points = []
        if mobs[0] == "sponge_mob":
            assert castle.s.get(0, TOP, 0) == SAND
            taken.append((0, 0))
            points.append((0, TOP + 1, 0))  # the boss in the middle of its balcony
        points += spawn_points(castle, room, len(mobs) - len(points), taken)
        rooms.append({
            "name": f"dungeon.dofuscraft.{NAME}.room.{room}",
            # where the players are in the room: these columns, from the bottom of its water up to above its towers
            "y": [floor - 2, floor + 14],
            "columns": columns,
            "entry": list(ENTRIES[room]),
            # its doors: open while it waits for players, the entrance closed from the fight on, the exit open once
            # its mobs are dead until its players went through it
            "entrance": [list(cell) for cell in sorted(castle.doors[("entrance", room)], key=lambda c: (c[1], c[0], c[2]))],
            "exit": [list(cell) for cell in sorted(castle.doors[("exit", room)], key=lambda c: (c[1], c[0], c[2]))],
            "grade": room,
            "base": BASE_MOBS,  # those always there, the others one per player after the fourth, in this order
            "mobs": [{"type": f"dofuscraft:{mob}", "pos": list(pos)} for mob, pos in zip(mobs, points)],
        })
    for key, cells in castle.doors.items():
        assert all(castle.s.get(*cell) == "air" for cell in cells), key
    rx, ry, rz = RESPAWN
    assert room_of(rx, rz) is None and castle.s.get(rx, ry - 1, rz) not in (None, "air", "water")
    assert all(castle.s.get(rx, y, rz) in (None, "air") for y in (ry, ry + 1))
    plan = {
        "_comment": "made by tools/structures/sandy_castle.py: local coordinates of the castle (x east, z south, "
                    "y up), the anchor is where the player who placed it stood",
        "name": f"dungeon.dofuscraft.{NAME}",
        "anchor": list(ANCHOR),
        # the castle and its sas: players there keep the dungeon as it is
        "bounds": [-40, BASE, -OUTER, OUTER, CEILING + 3, OUTER],
        # the players who die in it come back there, looking at the first room
        "respawn": list(RESPAWN),
        "rooms": rooms,
    }
    path = STRUCTURES.parent / "dungeon" / f"{NAME}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8", newline="\n")
    for room in rooms:
        print(f"{room['name']}: {len(room['columns'])} rows, mobs at " + ", ".join(str(m["pos"]) for m in room["mobs"]))
    print("doors (entrance/exit): " + ", ".join(f"{len(r['entrance'])}/{len(r['exit'])}" for r in rooms) + " cells")


def main():
    castle = Castle()
    castle.build_body()
    castle.build_towers()
    castle.build_gatehouse()
    castle.build_balcony()
    castle.build_pineapple()
    castle.build_decorations()
    castle.build_plants()
    castle.clear_air()
    castle.choose_sandstone()

    placed = {}
    for name, part in sorted(tiles(castle.s).items()):
        origin, _ = part.bounds()
        size, palette, count = write(part, STRUCTURES / NAME / f"{name}.nbt")
        assert max(size) <= 48, f"{name} is {size}: a structure block saves up to 48 blocks per side"
        placed[name] = (origin, size)
        print(f"{NAME}/{name}: {size[0]} x {size[1]} x {size[2]} from {origin}, {count} blocks, {palette} states")
    write_functions(placed)
    write_plan(castle)


if __name__ == "__main__":
    main()
