"""
The 16x16 icon of the Rikiki Wand (Baguette Rikiki, Dofus item 15990, a wand that shrinks whoever carries it), drawn
after its Dofus 3 icon (E:/Desktop/dofus-tools/objets/icones/15990.png, see dofus_items.py) in the style of
tools/textures/gobball_set.py: a darker shade of the color for the outline, a few tones lit from the top left, and
drawn diagonally like the Minecraft tools. A stick of golden wood, its light blue cap flaring at its top, its red cap
flaring at its foot.

Writes textures/item/rikiki_wand.png, without replacing it if it exists (unless --force).

Run with: python tools/items/rikiki_wand.py [--force] [--preview <file>]. Needs Pillow.
Change the grid or the colors and run it again with --force.
"""
import argparse
from pathlib import Path

from PIL import Image

TEXTURE = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures/item/rikiki_wand.png"
DOFUS_ICON = Path("E:/Desktop/dofus-tools/objets/icones/15990.png")

# O D M L H its blue cap, o d m l h its red cap, from the outline to the light; w v u its stick, light, mid, shade
COLORS = {"O": "#0e4f7c", "D": "#0a8ad2", "M": "#3cb6f4", "L": "#80d3fb", "H": "#d4f1ff",
          "o": "#7a0d09", "d": "#b5140d", "m": "#e2241a", "l": "#fa5a4c", "h": "#ffaa9e",
          "w": "#e4ac1d", "v": "#cb8d03", "u": "#a87204"}

WAND = [
    "...........OO...",
    "..........OHMO..",
    "..........OLMMO.",
    "...........OMDDO",
    "..........wvODO.",
    ".........wvuO...",
    "........wvu.....",
    ".......wvu......",
    "......wvu.......",
    ".....wvu........",
    "...owvu.........",
    ".olovu..........",
    "ohlmo...........",
    ".ommdo..........",
    "..oddo..........",
    "...oo...........",
]


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def draw(grid, colors):
    assert len(grid) == 16 and all(len(row) == 16 for row in grid), grid
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(grid):
        for x, char in enumerate(row):
            if char != ".":
                image.putpixel((x, y), rgb(colors[char]) + (255,))
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="replace the texture, even if retouched by hand")
    parser.add_argument("--preview", help="a picture of the Dofus icon next to the texture, 8 times bigger, and of the "
                                          "texture at its size and twice it on an inventory slot")
    args = parser.parse_args()
    if args.force or not TEXTURE.exists():
        TEXTURE.parent.mkdir(parents=True, exist_ok=True)
        draw(WAND, COLORS).save(TEXTURE)
        print("drew", TEXTURE)
    if args.preview:
        cell = 128
        sheet = Image.new("RGBA", (cell * 2 + 48, cell), (60, 60, 60, 255))
        if DOFUS_ICON.exists():
            icon = Image.open(DOFUS_ICON).convert("RGBA")
            icon = icon.crop(icon.getbbox())
            scale = cell / max(icon.size)
            sheet.alpha_composite(icon.resize((round(icon.width * scale), round(icon.height * scale)), Image.LANCZOS))
        texture = Image.open(TEXTURE).convert("RGBA")
        sheet.alpha_composite(texture.resize((cell, cell), Image.NEAREST), (cell, 0))
        slot = Image.new("RGBA", (36, 54), (139, 139, 139, 255))
        slot.alpha_composite(texture, (10, 2))
        slot.alpha_composite(texture.resize((32, 32), Image.NEAREST), (2, 20))
        sheet.alpha_composite(slot, (cell * 2 + 6, 4))
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
