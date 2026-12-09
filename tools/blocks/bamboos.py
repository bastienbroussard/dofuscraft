"""
The dark and holy bamboos of Dofus (Bambou Sombre, Bûcheron level 170; Bambou Sacré, level 190), besides Minecraft's
bamboo which is the Bambou of Dofus. Each is a whole family like the bamboo's (DofusBamboo): stalk (its item plants a
shoot), shoot, potted stalk, block, stripped block, planks, mosaic, their stairs and slabs, fence, fence gate, door,
trapdoor, pressure plate, button, sign, hanging sign, shelf, raft and chest raft.

Everything is made from the bamboo family of Minecraft 26.3, read in its jars as tools/blocks/woods.py does from the
oak's: "bamboo" becomes "<bamboo>" in the dofuscraft namespace. Writes:
- assets/dofuscraft: blockstates, block and item models, item model definitions;
- the lang names, made from those of the bamboo (French and English);
- data/dofuscraft: block loot tables, recipes (the sticks from the stalks too) and the advancements that unlock them,
  the tags <bamboo>_blocks;
- data/minecraft: the bamboos added to every tag of Minecraft the bamboo family is in (to the entries of the woods,
  kept), the stripping of their blocks added to the axe;
- worldgen: their clumps, columns of stalks topped with leaves as Minecraft's bamboo grows (feature
  dofuscraft:<bamboo>), placed by dofuscraft:<bamboo>_patch in the biomes of the tag dofuscraft:has_<bamboo>
  (DofusWoodRegistry adds them).

The textures are drawn by tools/textures/bamboos.py. Run with: python tools/blocks/bamboos.py, after
tools/blocks/woods.py when both run (each keeps the entries of the other in the files they share).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import woods  # noqa: E402  tools/blocks/woods.py: the jars, the paths, the writing

MOD = woods.MOD
ASSETS, DATA = woods.ASSETS, woods.DATA

BAMBOOS = {
    # its names; the biomes of its clumps, one chunk in "rarity" has one of "count" stalks
    "dark_bamboo": {"fr": "bambou sombre", "en": "Dark Bamboo", "rarity": 2, "count": 12,
                    "biomes": ["minecraft:bamboo_jungle", "minecraft:jungle"]},
    "holy_bamboo": {"fr": "bambou sacré", "en": "Holy Bamboo", "rarity": 3, "count": 10,
                    "biomes": ["minecraft:bamboo_jungle", "minecraft:cherry_grove"]},
}

# an id of the bamboo family (or of one of its models, textures, loot tables), not of the bamboo jungle; some models
# of the stalk name their textures without "minecraft:"
BAMBOO_ID = re.compile(r"minecraft:((?:block/|blocks/|item/)?)([a-z_]*?)bamboo(?!_jungle)([a-z0-9_]*)")
BARE_TEXTURE = re.compile(r'"((?:block|item)/)([a-z_]*?)bamboo([a-z0-9_]*)"')
FAMILY_NAME = re.compile(r"([a-z_]*_)?bamboo(?!_jungle)[a-z0-9_]*")
OURS = re.compile(rf"#?{MOD}:[a-z_/]*?({'|'.join(BAMBOOS)})")


def to_bamboo(text, bamboo):
    """The bamboo family's ids in a text become those of the bamboo: minecraft:bamboo_x -> dofuscraft:<bamboo>_x."""
    text = BARE_TEXTURE.sub(lambda m: f'"{MOD}:{m.group(1)}{m.group(2)}{bamboo}{m.group(3)}"', text)
    return BAMBOO_ID.sub(lambda m: f"{MOD}:{m.group(1)}{m.group(2)}{bamboo}{m.group(3)}", text)


def bamboo_name(name, bamboo):
    """bamboo_planks -> dark_bamboo_planks, stripped_bamboo_block -> stripped_dark_bamboo_block, bamboo1_age0 ->
    dark_bamboo1_age0."""
    return name.replace("bamboo", bamboo, 1)


def is_family(name):
    return FAMILY_NAME.fullmatch(name) is not None


def assets(client, bamboo, textures):
    a = "assets/minecraft/"
    for path in client.glob(f"{a}blockstates/"):
        name = Path(path).stem
        if is_family(name):
            woods.write_text(ASSETS / MOD / "blockstates" / f"{bamboo_name(name, bamboo)}.json",
                             to_bamboo(client.text(path), bamboo))
    for kind in ("block", "item"):
        for path in client.glob(f"{a}models/{kind}/"):
            name = Path(path).stem
            if is_family(name):
                text = to_bamboo(client.text(path), bamboo)
                textures.update(re.findall(rf'"{MOD}:((?:block|item)/[a-z0-9_/]+)"', text))
                woods.write_text(ASSETS / MOD / "models" / kind / f"{bamboo_name(name, bamboo)}.json", text)
    for path in client.glob(f"{a}items/"):
        name = Path(path).stem
        if is_family(name):
            woods.write_text(ASSETS / MOD / "items" / f"{bamboo_name(name, bamboo)}.json",
                             to_bamboo(client.text(path), bamboo))


def data(common, bamboo, recipes):
    d = "data/minecraft/"
    for path in common.glob(f"{d}loot_table/blocks/"):
        name = Path(path).stem
        if is_family(name):
            woods.write_text(DATA / MOD / "loot_table/blocks" / f"{bamboo_name(name, bamboo)}.json",
                             to_bamboo(common.text(path), bamboo))
    for path in common.glob(f"{d}recipe/"):
        name = Path(path).stem
        if "bamboo" in name and name != "scaffolding":
            woods.write_text(DATA / MOD / "recipe" / f"{bamboo_name(name, bamboo)}.json",
                             to_bamboo(common.text(path), bamboo))
            recipes.append(f"{MOD}:{bamboo_name(name, bamboo)}")
    for path in common.glob(f"{d}advancement/recipes/"):
        name = Path(path).stem
        if "bamboo" in name and name != "scaffolding":
            category = Path(path).parent.name
            woods.write_text(DATA / MOD / "advancement/recipes" / category / f"{bamboo_name(name, bamboo)}.json",
                             to_bamboo(common.text(path), bamboo))
    for registry in ("block", "item"):
        woods.write_text(DATA / MOD / f"tags/{registry}/{bamboo}_blocks.json",
                         to_bamboo(common.text(f"{d}tags/{registry}/bamboo_blocks.json"), bamboo))


def merged(path, added):
    """A tag of Minecraft written by the mod, with the entries of the bamboos (added) and those of the woods kept."""
    kept = []
    if path.exists():
        kept = [value for value in json.loads(path.read_text("utf-8"))["values"]
                if not OURS.match(value if isinstance(value, str) else value["id"])]
    return {"replace": False, "values": kept + added}


def tags(common):
    """Every tag of Minecraft with the bamboo family in it (blocks, items, entities) gets the bamboos too."""
    for registry in ("block", "item", "entity_type"):
        prefix = f"data/minecraft/tags/{registry}/"
        for path in common.glob(prefix):
            added = []
            for value in common.json(path).get("values", []):
                entry = value if isinstance(value, str) else value["id"]
                if BAMBOO_ID.search(entry) and "bamboo_blocks" not in Path(path).stem:
                    added.extend(to_bamboo(entry, bamboo) for bamboo in BAMBOOS)
            if added:
                target = DATA / "minecraft" / path[len("data/minecraft/"):]
                woods.write_json(target, merged(target, added))


def axe(common):
    """The axe strips the blocks of the bamboos, like the bamboo's; the rules there (the woods') are kept."""
    vanilla = common.json("data/minecraft/block_transformer/axe.json")
    rules = vanilla[0]["block_state_provider"]["rules"]
    bamboo_rules = [rule for rule in rules if BAMBOO_ID.search(json.dumps(rule["if_true"]))]
    assert len(bamboo_rules) == 1, bamboo_rules
    target = DATA / "minecraft/block_transformer/axe.json"
    transformer = json.loads(target.read_text("utf-8")) if target.exists() else vanilla
    ours = transformer[0]["block_state_provider"]["rules"]
    ours[:] = [rule for rule in ours if not OURS.search(json.dumps(rule))]
    for bamboo in BAMBOOS:
        ours.extend(json.loads(to_bamboo(json.dumps(rule), bamboo)) for rule in bamboo_rules)
    woods.write_json(target, transformer)


def worldgen():
    for bamboo, info in BAMBOOS.items():
        stalk = f"{MOD}:{bamboo}"

        def state(leaves, stage=0):
            return {"id": stalk, "properties": {"age": "1", "leaves": leaves, "stage": str(stage)}}

        # as BambooFeature grows it: 5 to 16 stalks, the top three with leaves, the last one grown
        woods.write_json(DATA / MOD / "worldgen/feature" / f"{bamboo}.json", {
            "type": "minecraft:block_column",
            "allowed_placement": {"type": "minecraft:matching_block_tag", "tag": "minecraft:air"},
            "direction": "up",
            "layers": [
                {"height": {"type": "minecraft:uniform", "min_inclusive": 2, "max_inclusive": 13},
                 "provider": state("none")},
                {"height": 1, "provider": state("small")},
                {"height": 1, "provider": state("large")},
                {"height": 1, "provider": state("large", 1)},
            ],
            "prioritize_tip": True,
        })
        spread = {"type": "minecraft:trapezoid", "max": 4, "min": -4, "plateau": 0}
        woods.write_json(DATA / MOD / "worldgen/placed_feature" / f"{bamboo}_patch.json", {
            "feature": f"{MOD}:{bamboo}",
            "placement": [
                {"type": "minecraft:rarity_filter", "chance": info["rarity"]},
                {"type": "minecraft:in_square"},
                {"type": "minecraft:count", "count": info["count"]},
                {"type": "minecraft:offset", "x": spread, "y": 0, "z": spread},
                {"type": "minecraft:heightmap", "heightmap": "MOTION_BLOCKING_NO_LEAVES"},
                {"type": "minecraft:biome"},
                {"type": "minecraft:block_predicate_filter", "predicate": {
                    "type": "minecraft:all_of", "predicates": [
                        {"type": "minecraft:matching_block_tag", "tag": "minecraft:air"},
                        {"type": "minecraft:would_survive", "state": {"id": stalk}},
                    ]}},
            ],
        })
        woods.write_json(DATA / MOD / "tags/worldgen/biome" / f"has_{bamboo}.json", {"values": info["biomes"]})


def french(name, bamboo):
    """"Planches de bambou" -> "Planches de bambou sombre", "Bambou" -> "Bambou sombre"."""
    return re.sub(r"([Bb])ambou", lambda m: m.group(1) + BAMBOOS[bamboo]["fr"][1:], name)


def lang(client, family):
    index = json.loads(woods.ASSET_INDEX.read_text("utf-8"))
    digest = index["objects"]["minecraft/lang/fr_fr.json"]["hash"]
    fr = json.loads((woods.GRADLE / "assets/objects" / digest[:2] / digest).read_text("utf-8"))
    en = client.json("assets/minecraft/lang/en_us.json")
    names = {"fr": {}, "en": {}}
    for bamboo, info in BAMBOOS.items():
        for name in family:
            for kind in ("block", "item", "entity"):
                key = f"{kind}.minecraft.{name}"
                if key in en:
                    ours = f"{kind}.{MOD}.{bamboo_name(name, bamboo)}"
                    names["en"][ours] = en[key].replace("Bamboo", info["en"])
                    names["fr"][ours] = french(fr[key], bamboo)
    return names


def main():
    common, client = woods.Jar(woods.COMMON_JAR), woods.Jar(woods.CLIENT_JAR)
    textures, recipes = set(), []
    for bamboo in BAMBOOS:
        assets(client, bamboo, textures)
        data(common, bamboo, recipes)
    tags(common)
    axe(common)
    worldgen()
    family = sorted({Path(path).stem for path in client.glob("assets/minecraft/blockstates/") + client.glob(
        "assets/minecraft/items/") if is_family(Path(path).stem)})
    sys.path.insert(0, str(woods.REPO / "tools/items"))
    from dofus_items import set_names
    names = lang(client, family)
    set_names(ASSETS / MOD / "lang/fr_fr.json", names["fr"])
    set_names(ASSETS / MOD / "lang/en_us.json", names["en"])
    print(len(recipes), "recipes;", len(names["en"]), "names")
    print("textures the models need:", " ".join(sorted(textures)))


if __name__ == "__main__":
    main()
