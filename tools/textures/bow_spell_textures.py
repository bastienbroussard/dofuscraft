"""
The drawn bow of the spells shot with a bow (BowSpellItem): the vanilla bow_pulling_0/1/2 textures with the arrow
nocked on them recolored as the arrow of the spell. Only opaque pixels: half transparent ones look like glass in game.

The vanilla textures are read from the Minecraft jar Loom put in .gradle/loom-cache (run a Gradle build first). In them
the arrow lies on the diagonal from the top left (its head, grey) to the string (its shaft, two browns), so its pixels
are the ones of those colors on that diagonal (x - y = 0 or 1).

Run with: python tools/textures/bow_spell_textures.py (needs Pillow). Change the colors and run it again.
"""
import io
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "src/client/resources/assets/dofuscraft/textures/item/spell"

# vanilla colors of the nocked arrow: its head, then the dark and the lit side of its shaft
HEAD = {(255, 255, 255): "tip", (216, 216, 216): "head_lit", (177, 177, 177): "head"}
SHAFT = {(40, 30, 11): "shaft", (137, 103, 39): "shaft_lit"}

# Flèche de Recul: white and green, like its projectile (textures/entity/spell/retreat_arrow.png)
RETREAT_ARROW = {
    "tip": (255, 255, 255, 255),
    "head_lit": (236, 255, 214, 255),
    "head": (180, 240, 124, 255),
    "shaft": (92, 200, 56, 255),
    "shaft_lit": (226, 255, 200, 255),
}
# Flèche Cinglante: white and lime, like its projectile (textures/entity/spell/lashing_arrow.png)
LASHING_ARROW = {
    "tip": (255, 255, 255, 255),
    "head_lit": (246, 255, 212, 255),
    "head": (206, 240, 90, 255),
    "shaft": (150, 204, 16, 255),
    "shaft_lit": (232, 252, 170, 255),
}


def vanilla_textures():
    jars = [jar for jar in (ROOT / ".gradle/loom-cache/minecraftMaven").rglob("minecraft-clientOnly-*.jar")
            if not jar.name.endswith("-sources.jar")]
    if not jars:
        raise SystemExit("no Minecraft client jar in .gradle/loom-cache: run a Gradle build first")
    with zipfile.ZipFile(jars[0]) as jar:
        return [Image.open(io.BytesIO(jar.read(f"assets/minecraft/textures/item/bow_pulling_{i}.png"))).convert("RGBA")
                for i in range(3)]


def drawn_bow(vanilla, colors):
    image = vanilla.copy()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = image.getpixel((x, y))
            part = HEAD.get((r, g, b)) or SHAFT.get((r, g, b))
            if a and part and x - y in (0, 1):
                image.putpixel((x, y), colors[part])
    return image


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for spell, colors in {"retreat_arrow": RETREAT_ARROW, "lashing_arrow": LASHING_ARROW}.items():
        for i, vanilla in enumerate(vanilla_textures()):
            path = OUTPUT / f"{spell}_pulling_{i}.png"
            drawn_bow(vanilla, colors).save(path)
            print("wrote", path.relative_to(ROOT))
