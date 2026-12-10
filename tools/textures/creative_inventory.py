"""
The background of the inventory tab of the creative inventory, with the slots of the Dofus equipment above the inventory
in place of the armor and the offhand of Minecraft: the vanilla texture, its old slots wiped, its character moved to the
right and a copy of its first slot under each of the new ones.

The places must match the constants of CreativeInventoryScreenMixin (EQUIPMENT_X/Y, CHARACTER_SHIFT).

The vanilla texture is read from the Minecraft jar Loom put in .gradle/loom-cache (run a Gradle build first). Writes
src/client/resources/assets/minecraft/textures/gui/container/creative_inventory/tab_inventory.png. Run with:
python tools/textures/creative_inventory.py. Needs Pillow.
"""
import io
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TEXTURE = "assets/minecraft/textures/gui/container/creative_inventory/tab_inventory.png"
OUTPUT = ROOT / "src/client/resources" / TEXTURE

PANEL = (198, 198, 198, 255)
# the first slot of the inventory, its frame included
SLOT = (8, 53, 26, 71)
# the old slots and the character, and the window of the character alone
EQUIPMENT = (34, 5, 126, 51)
CHARACTER = (72, 5, 106, 50)
CHARACTER_SHIFT = 10
# the slots (inside their frame), left to right: the row of the hat and the first Dofus, the one of the amulet, the
# weapon, the shield and the last Dofus
ROWS = {10: (9, 27, 45, 63, 119, 137, 155), 28: (9, 27, 45, 63, 119, 137, 155, 173)}


def vanilla():
    jars = [jar for jar in (ROOT / ".gradle/loom-cache/minecraftMaven").rglob("minecraft-clientOnly-*.jar")
            if not jar.name.endswith("-sources.jar")]
    if not jars:
        raise SystemExit("no Minecraft client jar in .gradle/loom-cache: run a Gradle build first")
    with zipfile.ZipFile(jars[0]) as jar:
        return Image.open(io.BytesIO(jar.read(TEXTURE))).convert("RGBA")


if __name__ == "__main__":
    image = vanilla()
    slot, character = image.crop(SLOT), image.crop(CHARACTER)
    image.paste(PANEL, EQUIPMENT)
    image.paste(character, (CHARACTER[0] + CHARACTER_SHIFT, CHARACTER[1]))
    for y, row in ROWS.items():
        for x in row:
            image.paste(slot, (x - 1, y - 1))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUTPUT)
    print("wrote", OUTPUT.relative_to(ROOT))
