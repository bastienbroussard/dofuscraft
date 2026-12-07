"""
The woods of Dofus that take the place of those of Minecraft: ash (Bois de Frêne, Bûcheron level 1 in Dofus) and
chestnut (Bois de Châtaignier, level 20). Each is a whole family like the oak's: log, wood, stripped log and wood,
planks, stairs, slab, fence, fence gate, door, trapdoor, pressure plate, button, sign, hanging sign, shelf, leaves,
sapling (and potted), boat and chest boat.

Everything is made from the oak family of Minecraft 26.3, read in its jars: "oak" becomes "<wood>" in the dofuscraft
namespace. Writes:
- assets/dofuscraft: blockstates, block and item models, item model definitions (the leaves tinted with the color of
  the wood, see DofusWoodRendering);
- the lang names, made from those of the oak (French and English);
- data/dofuscraft: block loot tables (no apples from the leaves), recipes and the advancements that unlock them, the
  tags <wood>_logs;
- data/minecraft: the woods added to every tag of Minecraft the oak family is in, the stripping of their logs added to
  the axe (block_transformer/axe.json);
- worldgen: the trees of the woods (data/dofuscraft/worldgen/feature), and in data/minecraft/worldgen/feature every
  tree of Minecraft replaced by one of them in its place (TREES), the fallen trees made of their logs, the huge fungi
  of the Nether no longer growing.

The blocks and items are registered in DofusWoodRegistry; the textures are drawn by tools/textures/woods.py.

Run with: python tools/blocks/woods.py. Only the standard library is needed. Files it writes are replaced; change
this script and run it again.
"""
import json
import re
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ASSETS = REPO / "src/client/resources/assets"
DATA = REPO / "src/main/resources/data"
MOD = "dofuscraft"
GRADLE = Path.home() / ".gradle/caches/fabric-loom"
COMMON_JAR = GRADLE / "minecraftMaven/net/minecraft/minecraft-common-deobf/26.3/minecraft-common-deobf-26.3.jar"
CLIENT_JAR = GRADLE / "minecraftMaven/net/minecraft/minecraft-clientonly-deobf/26.3/minecraft-clientonly-deobf-26.3.jar"
ASSET_INDEX = GRADLE / "assets/indexes/26.3-34.json"

# the leaves are grey and tinted with these colors, like those of the oak (also in DofusWoodRendering)
WOODS = {
    "ash": {"fr": "frêne", "en": "Ash", "leaves": 0x6F9C3A},
    "chestnut": {"fr": "châtaignier", "en": "Chestnut", "leaves": 0x45702E},
}

# the oak family: blocks and items of Minecraft named after the oak
FAMILY_BLOCKS = [
    "oak_planks", "oak_sapling", "oak_log", "stripped_oak_log", "oak_wood", "stripped_oak_wood", "oak_leaves",
    "oak_shelf", "oak_stairs", "oak_sign", "oak_wall_sign", "oak_door", "oak_hanging_sign", "oak_wall_hanging_sign",
    "oak_pressure_plate", "oak_fence", "oak_trapdoor", "oak_fence_gate", "potted_oak_sapling", "oak_button", "oak_slab",
]
FAMILY_ITEMS = [name for name in FAMILY_BLOCKS if "wall_" not in name and not name.startswith("potted_")] + [
    "oak_boat", "oak_chest_boat"]
WALL_BLOCKS = ["oak_wall_sign", "oak_wall_hanging_sign"]

# an id of the oak family (or of one of its models or textures), not of the dark or pale oak
OAK_ID = re.compile(r"minecraft:((?:block/|blocks/|item/)?)(stripped_|potted_)?oak_([a-z0-9_]+)")
FAMILY_NAME = re.compile(r"(stripped_|potted_)?oak_[a-z0-9_]+")

# every tree of Minecraft becomes one of the trees of the woods, in the same places, keeping its decorators that do
# not need Minecraft's woods or mobs (leaf litter, podzol, vines, moss, shelf mushrooms); RESKINNED keep their shape
DECORATORS_KEPT = {"minecraft:place_on_ground", "minecraft:alter_ground", "minecraft:shelf_mushroom",
                   "minecraft:leave_vine", "minecraft:trunk_vine", "minecraft:pale_moss"}
RESKINNED = {"jungle_bush": "ash"}


def species(tree):
    if tree.startswith(("dark_oak", "pale_oak", "mega_")) or tree in ("spruce", "pine"):
        return "chestnut"
    if tree.startswith("fancy_oak") or "poplar" in tree or tree in (
            "jungle_tree", "jungle_tree_no_vine", "mangrove", "tall_mangrove"):
        return "fancy_ash"
    return "ash"


# logs of the fallen trees, by the wood of the tree
FALLEN = {"fallen_oak_tree": "ash", "fallen_birch_tree": "ash", "fallen_super_birch_tree": "ash",
          "fallen_jungle_tree": "ash", "fallen_poplar_tree": "ash", "fallen_spruce_tree": "chestnut"}
# the huge fungi of the Nether, made of stems: nothing grows instead, neither in its forests nor from a fungus
FUNGI = ["crimson_fungus", "crimson_fungus_planted", "warped_fungus", "warped_fungus_planted"]


def leaves(wood):
    return {"id": f"{MOD}:{wood}_leaves", "properties": {"distance": "7", "persistent": "false", "waterlogged": "false"}}


def log(wood):
    return {"id": f"{MOD}:{wood}_log", "properties": {"axis": "y"}}


def tree(trunk_wood, trunk_placer, foliage_placer, minimum_size, decorators=()):
    return {
        "type": "minecraft:tree",
        "below_trunk_provider": "minecraft:soil_beneath_tree",
        "decorators": list(decorators),
        "foliage_placer": foliage_placer,
        "foliage_provider": leaves(trunk_wood),
        "ignore_vines": True,
        "minimum_size": minimum_size,
        "trunk_placer": trunk_placer,
        "trunk_provider": log(trunk_wood),
    }


# the trees of the woods, of the usual sizes of Minecraft: an ash is tall and straight with a round crown, sometimes
# branching; a chestnut is short with a wide crown. No tree of 2x2 (grown from 4 saplings): the elm (Orme), the biggest
# tree of Dofus, will be the only one
TREES = {
    "ash": lambda decorators=(): tree(
        "ash",
        {"type": "minecraft:straight_trunk_placer", "base_height": 5, "height_rand_a": 3, "height_rand_b": 0},
        {"type": "minecraft:blob_foliage_placer", "height": 4, "offset": 0, "radius": 2},
        {"type": "minecraft:two_layers_feature_size"}, decorators),
    "fancy_ash": lambda decorators=(): tree(
        "ash",
        {"type": "minecraft:fancy_trunk_placer", "base_height": 5, "height_rand_a": 3, "height_rand_b": 0},
        {"type": "minecraft:fancy_foliage_placer", "height": 4, "offset": 4, "radius": 2},
        {"type": "minecraft:two_layers_feature_size", "limit": 0, "min_clipped_height": 4, "upper_size": 0},
        decorators),
    "chestnut": lambda decorators=(): tree(
        "chestnut",
        {"type": "minecraft:straight_trunk_placer", "base_height": 4, "height_rand_a": 2, "height_rand_b": 0},
        {"type": "minecraft:blob_foliage_placer", "height": 3, "offset": 0, "radius": 3},
        {"type": "minecraft:two_layers_feature_size", "limit": 1, "lower_size": 0, "upper_size": 2}, decorators),
}


class Jar:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        self.names = set(self.zip.namelist())

    def json(self, name):
        return json.loads(self.zip.read(name).decode("utf-8"))

    def text(self, name):
        return self.zip.read(name).decode("utf-8")

    def glob(self, prefix, suffix=".json"):
        return sorted(n for n in self.names if n.startswith(prefix) and n.endswith(suffix))


def to_wood(text, wood):
    """The oak family's ids in a text become those of the wood: minecraft:oak_x -> dofuscraft:<wood>_x."""
    return OAK_ID.sub(lambda m: f"{MOD}:{m.group(1)}{m.group(2) or ''}{wood}_{m.group(3)}", text)


def wood_name(name, wood):
    """oak_planks -> ash_planks, stripped_oak_log -> stripped_ash_log."""
    return re.sub(r"(^|_)oak_", lambda m: f"{m.group(1)}{wood}_", name, count=1)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", "utf-8")


def is_family(name):
    """A file name of the oak family (oak_x, stripped_oak_x, potted_oak_x), not of the dark or pale oak."""
    return FAMILY_NAME.fullmatch(name) is not None


def assets(client, wood, textures):
    a = "assets/minecraft/"
    for name in FAMILY_BLOCKS:
        write_text(ASSETS / MOD / "blockstates" / f"{wood_name(name, wood)}.json",
                   to_wood(client.text(f"{a}blockstates/{name}.json"), wood))
    for kind in ("block", "item"):
        for path in client.glob(f"{a}models/{kind}/"):
            name = Path(path).stem
            if is_family(name):
                text = to_wood(client.text(path), wood)
                textures.update(re.findall(rf'"{MOD}:((?:block|item)/[a-z0-9_/]+)"', text))
                write_text(ASSETS / MOD / "models" / kind / f"{wood_name(name, wood)}.json", text)
    for name in FAMILY_ITEMS:
        definition = client.json(f"{a}items/{name}.json")
        if name == "oak_leaves":
            # grey leaves tinted with the color of the wood
            definition["model"]["tints"] = [{"type": "minecraft:constant", "value": WOODS[wood]["leaves"] - 0x1000000}]
        write_text(ASSETS / MOD / "items" / f"{wood_name(name, wood)}.json",
                   to_wood(json.dumps(definition, indent=2), wood))


def without_apples(table):
    """The loot table of the oak leaves, without the apples it drops."""
    table["pools"] = [pool for pool in table["pools"] if "minecraft:apple" not in json.dumps(pool)]
    return table


def data(common, wood, recipes):
    d = "data/minecraft/"
    for name in FAMILY_BLOCKS:
        path = f"{d}loot_table/blocks/{name}.json"
        if path in common.names:
            table = common.json(path)
            if name == "oak_leaves":
                table = without_apples(table)
            # its random sequence too: minecraft:blocks/oak_log -> dofuscraft:blocks/ash_log
            text = to_wood(json.dumps(table, indent=2), wood)
            write_text(DATA / MOD / "loot_table/blocks" / f"{wood_name(name, wood)}.json", text)
    for path in common.glob(f"{d}recipe/"):
        name = Path(path).stem
        if is_family(name):
            write_text(DATA / MOD / "recipe" / f"{wood_name(name, wood)}.json", to_wood(common.text(path), wood))
            recipes.append(f"{MOD}:{wood_name(name, wood)}")
    for path in common.glob(f"{d}advancement/recipes/"):
        name = Path(path).stem
        if is_family(name):
            category = Path(path).parent.name
            write_text(DATA / MOD / "advancement/recipes" / category / f"{wood_name(name, wood)}.json",
                       to_wood(common.text(path), wood))
    # the logs of the wood, like the oak_logs
    for registry in ("block", "item"):
        write_text(DATA / MOD / f"tags/{registry}/{wood}_logs.json",
                   to_wood(common.text(f"{d}tags/{registry}/oak_logs.json"), wood))


def tags(common):
    """Every tag of Minecraft with the oak family in it gets the woods too (added, not replaced)."""
    prefix = "data/minecraft/tags/"
    for path in common.glob(prefix):
        tag = common.json(path)
        added = []
        for value in tag.get("values", []):
            entry = value if isinstance(value, str) else value["id"]
            if OAK_ID.search(entry):
                for wood in WOODS:
                    added.append(to_wood(entry, wood))
        if added and not path.endswith(("/oak_logs.json",)):
            write_json(DATA / "minecraft" / path[len("data/minecraft/"):], {"replace": False, "values": added})


def axe(common):
    """The axe strips the logs and wood of the woods, like those of the oak."""
    transformer = common.json("data/minecraft/block_transformer/axe.json")
    rules = transformer[0]["block_state_provider"]["rules"]
    oak_rules = [rule for rule in rules if OAK_ID.search(json.dumps(rule["if_true"]))]
    assert len(oak_rules) == 2, oak_rules
    for wood in WOODS:
        rules.extend(json.loads(to_wood(json.dumps(rule), wood)) for rule in oak_rules)
    write_json(DATA / "minecraft/block_transformer/axe.json", transformer)


def worldgen(common):
    features = "data/minecraft/worldgen/feature/"
    for name, make in TREES.items():
        write_json(DATA / MOD / "worldgen/feature" / f"{name}.json", make())
    replaced = {}
    for path in common.glob(features):
        name = Path(path).stem
        feature = common.json(path)
        if feature.get("type") == "minecraft:tree":
            if name in RESKINNED:
                text = re.sub(r'"minecraft:[a-z_]+_log"', f'"{MOD}:{RESKINNED[name]}_log"', json.dumps(feature))
                text = re.sub(r'"minecraft:[a-z_]+_leaves"', f'"{MOD}:{RESKINNED[name]}_leaves"', text)
                new = json.loads(text)
            else:
                kept = [decorator for decorator in feature.get("decorators", [])
                        if decorator["type"] in DECORATORS_KEPT]
                new = TREES[species(name)](kept)
            replaced[name] = species(name) if name not in RESKINNED else "reskinned"
            write_json(DATA / "minecraft/worldgen/feature" / f"{name}.json", new)
        elif name in FALLEN:
            text = re.sub(r'"minecraft:[a-z_]+_log"', f'"{MOD}:{FALLEN[name]}_log"', json.dumps(feature))
            write_json(DATA / "minecraft/worldgen/feature" / f"{name}.json", json.loads(text))
            replaced[name] = "fallen " + FALLEN[name]
        elif name in FUNGI:
            write_json(DATA / "minecraft/worldgen/feature" / f"{name}.json", {"type": "minecraft:no_op"})
            replaced[name] = "nothing"
    missing = set(FALLEN) | set(FUNGI) | set(RESKINNED)
    assert missing <= set(replaced), missing - set(replaced)
    return replaced


def lang(client):
    index = json.loads(ASSET_INDEX.read_text("utf-8"))
    digest = index["objects"]["minecraft/lang/fr_fr.json"]["hash"]
    fr = json.loads((GRADLE / "assets/objects" / digest[:2] / digest).read_text("utf-8"))
    en = client.json("assets/minecraft/lang/en_us.json")
    names = {"fr": {}, "en": {}}
    for wood, info in WOODS.items():
        for name in FAMILY_BLOCKS + ["oak_boat", "oak_chest_boat"]:
            for kind in ("block", "item", "entity"):
                key = f"{kind}.minecraft.{name}"
                if key in en:
                    ours = f"{kind}.{MOD}.{wood_name(name, wood)}"
                    names["en"][ours] = en[key].replace("Oak", info["en"])
                    names["fr"][ours] = fr[key].replace("chêne", info["fr"])
    return names


def main():
    common, client = Jar(COMMON_JAR), Jar(CLIENT_JAR)
    textures, recipes = set(), []
    for wood in WOODS:
        assets(client, wood, textures)
        data(common, wood, recipes)
    tags(common)
    axe(common)
    replaced = worldgen(common)
    import sys
    sys.path.insert(0, str(REPO / "tools/items"))
    from dofus_items import set_names
    names = lang(client)
    set_names(ASSETS / MOD / "lang/fr_fr.json", names["fr"])
    set_names(ASSETS / MOD / "lang/en_us.json", names["en"])
    print(len(recipes), "recipes;", len(names["en"]), "names")
    print("trees of Minecraft replaced:", json.dumps(replaced, sort_keys=True))
    print("textures the models need:", " ".join(sorted(textures)))


if __name__ == "__main__":
    main()
