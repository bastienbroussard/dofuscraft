"""
No decoration of Minecraft built like a small structure is placed while a world generates: desert wells, fossils,
monster rooms (spawner and chests), amethyst geodes, icebergs and their blue ice. Like the structures
(vanilla_structures.py), those of Dofus will take their place. The natural terrain stays: lakes, springs, boulders,
dripstone, ice spikes, sculk…

Each of their placed features (data/minecraft/worldgen/placed_feature, read in the jar of Minecraft 26.3 to check it
exists) is replaced by one placing nothing, the biomes keeping it in their list. Their features stay, for
/place feature and for the mod.

Writes src/main/resources/data/minecraft/worldgen/placed_feature/<feature>.json, replacing them; the list is checked by
the gametest VanillaStructuresTest. Run with: python tools/worldgen/vanilla_decorations.py. Only the standard library
is needed.
"""
import json
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TARGET = REPO / "src/main/resources/data/minecraft/worldgen/placed_feature"
COMMON_JAR = (Path.home() / ".gradle/caches/fabric-loom/minecraftMaven/net/minecraft/minecraft-common-deobf/26.3"
              / "minecraft-common-deobf-26.3.jar")
PREFIX = "data/minecraft/worldgen/placed_feature/"

DECORATIONS = [
    "desert_well",
    "fossil_upper", "fossil_lower",
    "monster_room", "monster_room_deep",
    "amethyst_geode",
    "iceberg_packed", "iceberg_blue", "blue_ice",
]
NOTHING = {"feature": {"type": "minecraft:no_op"}, "placement": []}


def main():
    names = set(zipfile.ZipFile(COMMON_JAR).namelist())
    missing = [name for name in DECORATIONS if f"{PREFIX}{name}.json" not in names]
    if missing:
        raise SystemExit(f"not placed features of Minecraft 26.3: {missing}")
    TARGET.mkdir(parents=True, exist_ok=True)
    for name in DECORATIONS:
        (TARGET / f"{name}.json").write_text(json.dumps(NOTHING, indent=2) + "\n", "utf-8")
    print(len(DECORATIONS), "placed features placing nothing:", ", ".join(DECORATIONS))


if __name__ == "__main__":
    main()
