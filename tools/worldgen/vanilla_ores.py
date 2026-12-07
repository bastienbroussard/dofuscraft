"""
The ores of Minecraft that Dofus does not have no longer generate: coal, diamond, emerald, lapis, redstone, nether
quartz and ancient debris. Iron, copper and gold stay, being ores of Dofus too (Fer, Cuivre, Or), with the large veins
of iron and copper of the noise router. The blobs of stone, dirt, gravel, tuff… placed the same way are not ores and
stay. See also VanillaResources (their blocks out of the creative inventory).

Like the decorations (vanilla_decorations.py), each of their placed features (data/minecraft/worldgen/placed_feature,
read in the jar of Minecraft 26.3 to check it exists) is replaced by one placing nothing, the biomes keeping it in their
list. Their features stay, for /place feature. The chunks generated before keep their ores.

Writes src/main/resources/data/minecraft/worldgen/placed_feature/<feature>.json, replacing them; the gametest
VanillaResourcesTest checks that a new world has none of these ores. Run with: python tools/worldgen/vanilla_ores.py.
Only the standard library is needed.
"""
import json
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TARGET = REPO / "src/main/resources/data/minecraft/worldgen/placed_feature"
COMMON_JAR = (Path.home() / ".gradle/caches/fabric-loom/minecraftMaven/net/minecraft/minecraft-common-deobf/26.3"
              / "minecraft-common-deobf-26.3.jar")
PREFIX = "data/minecraft/worldgen/placed_feature/"

ORES = [
    "ore_coal_upper", "ore_coal_lower",
    "ore_diamond", "ore_diamond_medium", "ore_diamond_large", "ore_diamond_buried",
    "ore_emerald",
    "ore_lapis", "ore_lapis_buried",
    "ore_redstone", "ore_redstone_lower",
    "ore_quartz_nether", "ore_quartz_deltas",
    "ore_ancient_debris_large", "ore_debris_small",
]
NOTHING = {"feature": {"type": "minecraft:no_op"}, "placement": []}


def main():
    names = set(zipfile.ZipFile(COMMON_JAR).namelist())
    missing = [name for name in ORES if f"{PREFIX}{name}.json" not in names]
    if missing:
        raise SystemExit(f"not placed features of Minecraft 26.3: {missing}")
    TARGET.mkdir(parents=True, exist_ok=True)
    for name in ORES:
        (TARGET / f"{name}.json").write_text(json.dumps(NOTHING, indent=2) + "\n", "utf-8", newline="\n")
    print(len(ORES), "placed features placing nothing:", ", ".join(ORES))


if __name__ == "__main__":
    main()
