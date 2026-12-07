"""
No structure of Minecraft is generated: villages, mineshafts, temples, strongholds, ruined portals, Nether fortresses
and bastions, End cities… Those of Dofus (dungeons, zones) will take their place.

Every structure set of Minecraft 26.3 (data/minecraft/worldgen/structure_set, read in its jar) is replaced by the same
set with no structure: Minecraft leaves out a set whose structures have no biome when it creates a world
(ChunkGeneratorStructureState.hasBiomesForStructureSet), so nothing is placed and nothing is looked for. The structures
themselves and their templates stay, for /place template and for the mod.

Writes src/main/resources/data/minecraft/worldgen/structure_set/<set>.json, replacing them.
Run with: python tools/worldgen/vanilla_structures.py. Only the standard library is needed.
"""
import json
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TARGET = REPO / "src/main/resources/data/minecraft/worldgen/structure_set"
COMMON_JAR = (Path.home() / ".gradle/caches/fabric-loom/minecraftMaven/net/minecraft/minecraft-common-deobf/26.3"
              / "minecraft-common-deobf-26.3.jar")
PREFIX = "data/minecraft/worldgen/structure_set/"


def main():
    jar = zipfile.ZipFile(COMMON_JAR)
    names = sorted(name for name in jar.namelist() if name.startswith(PREFIX) and name.endswith(".json"))
    TARGET.mkdir(parents=True, exist_ok=True)
    for name in names:
        structure_set = json.loads(jar.read(name).decode("utf-8"))
        # its placement is kept as it is, it no longer places anything
        structure_set["structures"] = []
        (TARGET / name[len(PREFIX):]).write_text(json.dumps(structure_set, indent=2) + "\n", "utf-8")
    print(len(names), "structure sets emptied:", ", ".join(Path(name).stem for name in names))


if __name__ == "__main__":
    main()
