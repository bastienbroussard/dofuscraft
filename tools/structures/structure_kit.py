"""
What the structure generators share: a sparse block grid and its writing as a vanilla structure template (.nbt).

Only the standard library is needed. The template's size is the bounding box of the blocks set, its origin their
lowest corner: positions are free (even negative) while building.
"""
import gzip
import random
import struct
from pathlib import Path

DATA_VERSION = 5023  # Minecraft 26.3
STRUCTURES = Path(__file__).resolve().parents[2] / "src/main/resources/data/dofuscraft/structure"

NON_FULL_KEYWORDS = ("torch", "button", "banner", "carpet", "lantern", "door", "trapdoor", "fence", "stairs", "slab",
                     "pot", "grass", "fern", "daisy", "dandelion", "bluet", "petals", "rose_bush", "peony", "lilac",
                     "pressure_plate", "cauldron", "composter", "dirt_path", "wall", "pane", "bed", "ladder", "campfire",
                     "light", "flower", "tulip", "poppy", "allium", "orchid", "cornflower", "leaves", "chest")


class Structure:
    def __init__(self, seed):
        self.blocks = {}  # (x, y, z) -> (name, {property: value})
        self.nbt = {}  # (x, y, z) -> data of the block entity there (banner patterns...)
        self.random = random.Random(seed)

    def set(self, x, y, z, name, **properties):
        """Without a namespace, the block is a vanilla one."""
        full_name = name if ":" in name else "minecraft:" + name
        self.blocks[(x, y, z)] = (full_name, {k: str(v).lower() for k, v in properties.items()})
        self.nbt.pop((x, y, z), None)

    def set_nbt(self, x, y, z, data):
        """The block entity data of the block at x, y, z (set the block first)."""
        self.nbt[(x, y, z)] = data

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

    def bounds(self):
        xs = [p[0] for p in self.blocks]
        ys = [p[1] for p in self.blocks]
        zs = [p[2] for p in self.blocks]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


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


def is_full(name):
    return not any(keyword in name for keyword in NON_FULL_KEYWORDS) and name != "minecraft:air"


def write(structure, path):
    """Writes the template, its origin at the lowest corner of the blocks. Returns (size, block states, blocks)."""
    (ox, oy, oz), (mx, my, mz) = structure.bounds()
    size = [mx - ox + 1, my - oy + 1, mz - oz + 1]
    palette, palette_index, blocks = [], {}, []
    # like vanilla: full blocks first, then the rest (attached blocks after what holds them)
    ordered = sorted(structure.blocks.items(), key=lambda item: (not is_full(item[1][0]), item[0][1], item[0][0], item[0][2]))
    for (x, y, z), (name, properties) in ordered:
        key = (name, tuple(sorted(properties.items())))
        if key not in palette_index:
            palette_index[key] = len(palette)
            # since 26.3 (data version 5023 included) a block state is written id / properties, no more Name /
            # Properties: a template of this version written the old way would load as air
            entry = {"id": name}
            if properties:
                entry["properties"] = dict(sorted(properties.items()))
            palette.append(entry)
        block = {"pos": [x - ox, y - oy, z - oz], "state": palette_index[key]}
        if (x, y, z) in structure.nbt:
            block["nbt"] = structure.nbt[(x, y, z)]
        blocks.append(block)
    root = {"DataVersion": DATA_VERSION, "size": size, "palette": palette, "blocks": blocks, "entities": []}
    tag, payload = _encode(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(bytes([tag]) + _string("") + payload))
    return size, len(palette), len(blocks)
