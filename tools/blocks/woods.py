"""
The woods of Dofus that take the place of those of Minecraft: the 17 trees of the Bûcheron of Dofus, from the ash
(Bois de Frêne, level 1) to the aspen and the mahaquany (Tremble and Aquajou, level 200); the list and the look of their
trees are in dofus-tools/ressources/bois. Each is a whole family like the oak's: log, wood, stripped log and wood,
planks, stairs, slab, fence, fence gate, door, trapdoor, pressure plate, button, sign, hanging sign, shelf, leaves,
sapling (and potted), boat and chest boat. The bamboos are made by tools/blocks/bamboos.py.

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
  tree of Minecraft replaced by one of them in its place (species, RESKINNED, CUSTOM), the fallen trees made of their
  logs, the huge fungi of the Nether no longer growing; the giant elms of the swamps fewer than its trees were
  (data/minecraft/worldgen/placed_feature/trees_swamp.json).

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
    "walnut": {"fr": "noyer", "en": "Walnut", "leaves": 0x5E9E34},
    "oak": {"fr": "chêne", "en": "Oak", "leaves": 0x8FA040},
    "bombu": {"fr": "bombu", "en": "Bombu", "leaves": 0x5C9A32},
    "maple": {"fr": "érable", "en": "Maple", "leaves": 0xFFFFFF},
    "oliviolet": {"fr": "oliviolet", "en": "Oliviolet", "leaves": 0xFFFFFF},
    "pine": {"fr": "pin", "en": "Pine", "leaves": 0x3E6A5E},
    "yew": {"fr": "if", "en": "Yew", "leaves": 0x4E8C2C},
    "cherry": {"fr": "merisier", "en": "Cherry", "leaves": 0xFFFFFF},
    "hazel": {"fr": "noisetier", "en": "Hazel", "leaves": 0xFFFFFF},
    "ebony": {"fr": "ébène", "en": "Ebony", "leaves": 0x9CC444},
    "kaliptus": {"fr": "kaliptus", "en": "Kaliptus", "leaves": 0xFFFFFF},
    "hornbeam": {"fr": "charme", "en": "Hornbeam", "leaves": 0xA4B83C},
    "elm": {"fr": "orme", "en": "Elm", "leaves": 0x5FA036},
    "aspen": {"fr": "tremble", "en": "Aspen", "leaves": 0xB85AAA},
    "mahaquany": {"fr": "aquajou", "en": "Mahaquany", "leaves": 0xFFFFFF},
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

# every tree of Minecraft becomes a tree of the woods in the same places: one of TREES (by species), keeping the
# decorators of the tree that need neither Minecraft's woods nor its mobs (leaf litter, podzol, vines, moss, shelf
# mushrooms); or, RESKINNED, its own shape and decorators in the blocks of a wood
DECORATORS_KEPT = {"minecraft:place_on_ground", "minecraft:alter_ground", "minecraft:shelf_mushroom",
                   "minecraft:leave_vine", "minecraft:trunk_vine", "minecraft:pale_moss"}
RESKINNED = {
    "spruce": "pine", "mega_spruce": "pine", "mega_pine": "pine",  # taigas
    "dark_oak": "oak", "dark_oak_leaf_litter": "oak",  # dark forest: big oaks (Chêne) of 2x2
    "pale_oak": "ebony", "pale_oak_bonemeal": "ebony", "pale_oak_creaking": "ebony",  # pale garden
    "acacia": "oliviolet",  # savanna
    "mega_jungle_tree": "kaliptus", "jungle_bush": "hazel",  # jungle: giant kaliptus, hazel bushes
    "cherry": "cherry", "cherry_bees_005": "cherry",  # cherry grove
    "mangrove": "mahaquany", "tall_mangrove": "mahaquany",  # mangrove swamp: the sea coral
}
# the trees of Minecraft that become a tree of a wood drawn in Java: the figure of the hornbeam over the lush caves
CUSTOM = {"azalea_tree": {"type": f"{MOD}:hornbeam"}}


def species(tree):
    """The tree of the woods (in TREES) a tree of Minecraft becomes, when it is not RESKINNED."""
    if tree == "oak":
        return "walnut"  # savannas, windswept hills, the banks of the rivers
    if tree.startswith("fancy_oak"):
        return "fancy_ash"
    if tree.startswith("oak"):
        return "ash"  # plains, forests, flower forests
    if tree.startswith("super_birch"):
        return "aspen"  # old growth birch forest, meadow
    if tree.startswith("birch"):
        return "chestnut"  # forests, birch forests
    if tree == "pine":
        return "yew"  # taigas
    if tree.startswith("jungle_tree"):
        return "bombu"
    if tree == "swamp_oak":
        return "giant_elm"  # see SWAMP_TREES
    if "poplar" in tree:
        return "maple"  # dappled forest
    raise ValueError(f"no wood for the tree {tree}")


# logs of the fallen trees, by the wood of the tree
FALLEN = {"fallen_oak_tree": "ash", "fallen_birch_tree": "chestnut", "fallen_super_birch_tree": "aspen",
          "fallen_jungle_tree": "bombu", "fallen_poplar_tree": "maple", "fallen_spruce_tree": "pine"}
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


def reskin(feature, wood):
    """A tree of Minecraft in the logs and leaves of a wood, without the decorators that need Minecraft's woods or
    mobs (the propagules of the mangrove, the cocoa of the jungle, the creaking heart, the beehives)."""
    text = re.sub(r'"minecraft:[a-z_]+_log"', f'"{MOD}:{wood}_log"', json.dumps(feature))
    text = re.sub(r'"minecraft:[a-z_]+_leaves"', f'"{MOD}:{wood}_leaves"', text)
    new = json.loads(text)
    new["decorators"] = [decorator for decorator in new.get("decorators", []) if decorator["type"] in DECORATORS_KEPT]
    if wood == "mahaquany":
        # the coral of the sea: no vines hang from it, its roots (the mangrove's) are of its own wood, in mud
        new["decorators"] = [decorator for decorator in new["decorators"] if decorator["type"] != "minecraft:leave_vine"]
        roots = new["root_placer"]
        roots["root_provider"] = {"id": f"{MOD}:mahaquany_wood", "properties": {"axis": "y"}}
        roots["mangrove_root_placement"]["muddy_roots_provider"] = {"id": "minecraft:mud"}
    return new


def straight(base, a, b=0):
    return {"type": "minecraft:straight_trunk_placer", "base_height": base, "height_rand_a": a, "height_rand_b": b}


def fancy(base, a):
    return {"type": "minecraft:fancy_trunk_placer", "base_height": base, "height_rand_a": a, "height_rand_b": 0}


def bending(base, a, bend_min, bend_max, leaves_from):
    return {"type": "minecraft:bending_trunk_placer", "base_height": base, "height_rand_a": a, "height_rand_b": 0,
            "bend_length": {"type": "minecraft:uniform", "min_inclusive": bend_min, "max_inclusive": bend_max},
            "min_height_for_leaves": leaves_from}


def blob(radius, height, offset=0):
    return {"type": "minecraft:blob_foliage_placer", "height": height, "offset": offset, "radius": radius}


TWO_LAYERS = {"type": "minecraft:two_layers_feature_size"}
FANCY_SIZE = {"type": "minecraft:two_layers_feature_size", "limit": 0, "min_clipped_height": 4, "upper_size": 0}
FANCY_FOLIAGE = {"type": "minecraft:fancy_foliage_placer", "height": 4, "offset": 4, "radius": 2}

# the trees of the woods, grown from their saplings (and in the world, by species): their shapes after those of the
# trees of Dofus 3 (dofus-tools/ressources/bois/planche_arbres.png), of the usual sizes of Minecraft
TREES = {
    # Frêne: tall and straight with a round crown, sometimes branching
    "ash": lambda decorators=(): tree("ash", straight(5, 3), blob(2, 4), TWO_LAYERS, decorators),
    "fancy_ash": lambda decorators=(): tree("ash", fancy(5, 3), FANCY_FOLIAGE, FANCY_SIZE, decorators),
    # Châtaignier: short with a wide crown
    "chestnut": lambda decorators=(): tree(
        "chestnut", straight(4, 2), blob(3, 3),
        {"type": "minecraft:two_layers_feature_size", "limit": 1, "lower_size": 0, "upper_size": 2}, decorators),
    # Noyer: slender, taller than the ash, a small crown
    "walnut": lambda decorators=(): tree("walnut", straight(6, 2), blob(2, 3), TWO_LAYERS, decorators),
    # Chêne: big branches
    "oak": lambda decorators=(): tree("oak", fancy(6, 3), FANCY_FOLIAGE, FANCY_SIZE, decorators),
    # Bombu: a thin bending trunk hung with vines
    "bombu": lambda decorators=(): tree(
        "bombu", bending(6, 2, 1, 2, 4), blob(2, 3), TWO_LAYERS,
        list(decorators) or [{"type": "minecraft:leave_vine", "probability": 0.3}]),
    # Érable: a broad round crown
    "maple": lambda decorators=(): tree("maple", straight(5, 2), blob(3, 4), TWO_LAYERS, decorators),
    # If: a dense dark bush, broad at the foot
    "yew": lambda decorators=(): tree(
        "yew", straight(3, 1, 1),
        {"type": "minecraft:spruce_foliage_placer",
         "offset": {"type": "minecraft:uniform", "min_inclusive": 0, "max_inclusive": 1},
         "radius": {"type": "minecraft:uniform", "min_inclusive": 2, "max_inclusive": 3},
         "trunk_height": {"type": "minecraft:uniform", "min_inclusive": 0, "max_inclusive": 1}},
        {"type": "minecraft:two_layers_feature_size", "limit": 2, "lower_size": 0, "upper_size": 2}, decorators),
    # Noisetier: a low round bush-tree
    "hazel": lambda decorators=(): tree("hazel", straight(3, 1), blob(2, 3), TWO_LAYERS, decorators),
    # Ébène: a twisted trunk, few leaves
    "ebony": lambda decorators=(): tree(
        "ebony", bending(6, 2, 2, 3, 4),
        {"type": "minecraft:random_spread_foliage_placer", "foliage_height": 2, "leaf_placement_attempts": 18,
         "offset": 0, "radius": 2}, TWO_LAYERS, decorators),
    # Kaliptus: a tall bare trunk, a crown at its top
    "kaliptus": lambda decorators=(): tree("kaliptus", straight(9, 3), blob(2, 3), TWO_LAYERS, decorators),
    # Orme: the biggest, only a giant, from 4 saplings: a 2x2 trunk branching into round clumps
    "giant_elm": lambda decorators=(): tree(
        "elm", {"type": "minecraft:mega_jungle_trunk_placer", "base_height": 12, "height_rand_a": 2,
                "height_rand_b": 8}, blob(3, 3),
        {"type": "minecraft:two_layers_feature_size", "limit": 1, "lower_size": 1, "upper_size": 2}, decorators),
    # Tremble: tall and narrow like a birch
    "aspen": lambda decorators=(): tree("aspen", straight(6, 2, 4), blob(2, 3), TWO_LAYERS, decorators),
}
# the trees of the woods that keep the shape of a tree of Minecraft: the tree, its wood
RESKINNED_TREES = {
    "pine": ("spruce", "pine"),
    "oliviolet": ("acacia", "oliviolet"),
    "cherry": ("cherry", "cherry"),
    "mahaquany": ("mangrove", "mahaquany"),
}
# the hornbeam: a figure bent over (HornbeamFeature)
CUSTOM_TREES = {"hornbeam": {"type": f"{MOD}:hornbeam"}}
# the swamps: a giant elm in one chunk out of two, where 2 or 3 swamp oaks grew in each
SWAMP_TREES = {"type": "minecraft:weighted_list", "distribution": [{"data": 0, "weight": 1}, {"data": 1, "weight": 1}]}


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


def ours(entry):
    """An id of the woods (dofuscraft:ash_log, #dofuscraft:ash_logs), not of the bamboos (tools/blocks/bamboos.py)."""
    return re.match(rf"#?{MOD}:(stripped_|potted_)?({'|'.join(WOODS)})_", entry) is not None


def tags(common):
    """Every tag of Minecraft with the oak family in it gets the woods too (added, not replaced), the entries of the
    bamboos there kept."""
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
            target = DATA / "minecraft" / path[len("data/minecraft/"):]
            kept = []
            if target.exists():
                kept = [value for value in json.loads(target.read_text("utf-8"))["values"]
                        if not ours(value if isinstance(value, str) else value["id"])]
            write_json(target, {"replace": False, "values": added + kept})


def axe(common):
    """The axe strips the logs and wood of the woods, like those of the oak; the rules of the bamboos kept."""
    transformer = common.json("data/minecraft/block_transformer/axe.json")
    rules = transformer[0]["block_state_provider"]["rules"]
    oak_rules = [rule for rule in rules if OAK_ID.search(json.dumps(rule["if_true"]))]
    assert len(oak_rules) == 2, oak_rules
    for wood in WOODS:
        rules.extend(json.loads(to_wood(json.dumps(rule), wood)) for rule in oak_rules)
    target = DATA / "minecraft/block_transformer/axe.json"
    if target.exists():
        for rule in json.loads(target.read_text("utf-8"))[0]["block_state_provider"]["rules"]:
            ids = re.findall(rf'"({MOD}:[a-z0-9_]+)"', json.dumps(rule))
            if ids and not any(ours(i) for i in ids):
                rules.append(rule)
    write_json(target, transformer)


def worldgen(common):
    features = "data/minecraft/worldgen/feature/"
    for name, make in TREES.items():
        write_json(DATA / MOD / "worldgen/feature" / f"{name}.json", make())
    for name, (vanilla, wood) in RESKINNED_TREES.items():
        write_json(DATA / MOD / "worldgen/feature" / f"{name}.json", reskin(common.json(f"{features}{vanilla}.json"), wood))
    for name, feature in CUSTOM_TREES.items():
        write_json(DATA / MOD / "worldgen/feature" / f"{name}.json", feature)
    swamp = common.json("data/minecraft/worldgen/placed_feature/trees_swamp.json")
    count = next(placement for placement in swamp["placement"] if placement["type"] == "minecraft:count")
    count["count"] = SWAMP_TREES
    write_json(DATA / "minecraft/worldgen/placed_feature/trees_swamp.json", swamp)
    replaced = {}
    for path in common.glob(features):
        name = Path(path).stem
        feature = common.json(path)
        if name in CUSTOM:
            write_json(DATA / "minecraft/worldgen/feature" / f"{name}.json", CUSTOM[name])
            replaced[name] = CUSTOM[name]["type"]
        elif feature.get("type") == "minecraft:tree":
            if name in RESKINNED:
                new = reskin(feature, RESKINNED[name])
                replaced[name] = RESKINNED[name] + " (its shape)"
            else:
                kept = [decorator for decorator in feature.get("decorators", [])
                        if decorator["type"] in DECORATORS_KEPT]
                new = TREES[species(name)](kept)
                replaced[name] = species(name)
            write_json(DATA / "minecraft/worldgen/feature" / f"{name}.json", new)
        elif name in FALLEN:
            text = re.sub(r'"minecraft:[a-z_]+_log"', f'"{MOD}:{FALLEN[name]}_log"', json.dumps(feature))
            write_json(DATA / "minecraft/worldgen/feature" / f"{name}.json", json.loads(text))
            replaced[name] = "fallen " + FALLEN[name]
        elif name in FUNGI:
            write_json(DATA / "minecraft/worldgen/feature" / f"{name}.json", {"type": "minecraft:no_op"})
            replaced[name] = "nothing"
    missing = set(FALLEN) | set(FUNGI) | set(RESKINNED) | set(CUSTOM)
    assert missing <= set(replaced), missing - set(replaced)
    return replaced


def french(name, wood):
    """A French name of the oak family for a wood: "Planches de chêne" -> "Planches d'érable", "Porte en érable"."""
    elided = wood[0] in "aeéèêiouyh"
    name = name.replace("de chêne", ("d'" if elided else "de ") + wood)
    return name.replace("chêne", wood)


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
                    names["fr"][ours] = french(fr[key], info["fr"])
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
