"""
Pixel art icons of the drops of the gobball family, after the Dofus 3 icons
(E:/Desktop/dofus-tools/objets/icones/<itemId>.png, see tools/items/dofus_items.py), in the 16x16 style of the piwi
feathers: a darker shade of the color for the outline, a few tones lit from the top left.

Writes, without replacing a texture that exists (unless --force):
- textures/item/drop/: gobball_wool, gobbly_horn, black_gobbly_wool, gobball_war_chief_wool, black_gobball_leather,
  royal_gobball_leather, royal_gobball_wool, gobball_blood (a flask, dropped by all of them).

Run with: python tools/textures/gobball_drops.py [--force] [--preview <file>]. Needs Pillow.
Change the grids or the colors and run it again with --force.
"""
import argparse
from pathlib import Path

from PIL import Image

TEXTURES = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures/item"
DOFUS_ICONS = Path("E:/Desktop/dofus-tools/objets/icones")


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


# o outline, d m l h from the shade to the light
CREAM = {"o": "#6e5636", "d": "#a88f62", "m": "#cdb98a", "l": "#e6d8b0", "h": "#fbf5e2"}
BROWN = {"o": "#1e110a", "d": "#3a2415", "m": "#553621", "l": "#734c30", "h": "#9a6d4a"}
# greyer than the gobball wool, s its dirty streaks
CHIEF = {"o": "#6e5f45", "d": "#a3957a", "m": "#c9bfa3", "l": "#e2dbc5", "h": "#f6f2e7", "s": "#8a7a5c"}
# the horn, t u v the tuft of hair at its root
BLUE = {"o": "#173e7a", "d": "#2563b8", "m": "#3d8be0", "l": "#74b8f2", "h": "#c2e6fd",
        "t": "#8a7450", "u": "#c2ac7e", "v": "#e6d7ae"}
LEATHER = {"o": "#4a2810", "d": "#7a4319", "m": "#a8642b", "l": "#cc8a48", "h": "#e8b377"}
# the crown of the royal gobball: c y gold, r R its red, 1 2 3 the leaves around it
CROWN = {"c": "#8a5a10", "y": "#f6d04a", "r": "#a3241c", "R": "#d04535", "1": "#2f5e1c", "2": "#5e9a2e",
         "3": "#92c84a"}
# a flask: o h a b its glass, c k K its cork, r R s the blood from the shade to the light
FLASK_COLORS = {"o": "#2e5866", "h": "#f2fdff", "a": "#bfe9f0", "b": "#7fbccb", "c": "#6e4a1c", "k": "#b5813c",
                "K": "#e0b26a", "r": "#5e1a12", "R": "#8b2b1d", "s": "#b8513a"}

WOOL = [
    "................",
    "................",
    ".......ooo......",
    "...oooohhlooo...",
    "..ohhldhlldlmo..",
    ".ohhllmlllmllmo.",
    ".ohlmddlmmddmmo.",
    ".ohhlllhhllllmo.",
    "ohhlllmhlllmlmdo",
    "ohllllmlllmmmmdo",
    ".olllmdlllmdmmdo",
    ".ommmdmmmmmdmmo.",
    "..oddddoomddddo.",
    "...oooo..ooooo..",
    "................",
    "................",
]

CHIEF_WOOL = [
    "........o....o..",
    ".......olo..olo.",
    "......olo..olo..",
    "...oooslooosoo..",
    "..ohhldhlldlmo..",
    ".ohhllmlllmllmo.",
    ".ohlmddlmmddmmo.",
    ".ohhlsllhllsllo.",
    "ohhlllshlllslmdo",
    "ohlllllslllmsmdo",
    ".olllmdlslmdmmdo",
    ".ommmdmmmmmdmmo.",
    "..oddddoomddddo.",
    "...oooo..ooooo..",
    "................",
    "................",
]

HORN = [
    "................",
    "......ooooo.....",
    "....oohhlllo....",
    "...ohhllmmmdo...",
    "..ohlmmoooomdo..",
    "..ohmo.....omdo.",
    "...oo......omddo",
    "..........olmmdo",
    "..........olmmdo",
    ".........olmmmdo",
    "........olmmmddo",
    ".......tolmmddot",
    "......tutoooootu",
    ".....tuvvtuvtuvt",
    "......tvvuvvvut.",
    ".......ttttttt..",
]

# a sheet of leather, its far corner rolled up
LEATHER_SHEET = [
    "................",
    "................",
    "...........ooo..",
    "....ooooooohlmo.",
    "...ohhhhlllomdo.",
    "...ohhlllllldmo.",
    "..ohllllllllmdo.",
    "..olllhllllmmo..",
    ".ohllllhlllmdo..",
    ".olllllmhmmddo..",
    "ollllmmmmmddo...",
    "ommmmmmmmddo....",
    "oddddddddddo....",
    ".oooooooooo.....",
    "................",
    "................",
]

ROYAL_LEATHER = [
    ".c.c.c..........",
    "cycycyc.........",
    "cyyyyyc....ooo..",
    "crRrRrcoooohlmo.",
    "1ccccc1hlllomdo.",
    "123332llllllldmo",
    ".o222lllllllmdo.",
    "..olllhllllmmo..",
    ".ohllllhlllmdo..",
    ".olllllmhmmddo..",
    "ollllmmmmmddo...",
    "ommmmmmmmddo....",
    "oddddddddddo....",
    ".oooooooooo.....",
    "................",
    "................",
]

ROYAL_WOOL = [
    "......c.c.c.....",
    ".....cycycyc....",
    ".....cyyyyyc....",
    "...1.crRrRrc.1..",
    "..1231ccccc1321.",
    "..ohh1233321lmo.",
    ".ohhllmlllmllmo.",
    ".ohlmddlmmddmmo.",
    ".ohhlllhhllllmo.",
    "ohhlllmhlllmlmdo",
    "ohllllmlllmmmmdo",
    ".olllmdlllmdmmdo",
    ".ommmdmmmmmdmmo.",
    "..oddddoomddddo.",
    "...oooo..ooooo..",
    "................",
]

# a flask of blood, corked
BLOOD = [
    "................",
    "......cccc......",
    ".....cKKkkc.....",
    ".....ckkkkc.....",
    "......oooo......",
    "......ohbo......",
    ".....ohaabo.....",
    "...oohaaabboo...",
    "..ohaaaaaaabbo..",
    ".ohssssssssssbo.",
    ".ohRRRRRRRRRrbo.",
    ".ohRRRRRRRRrrbo.",
    ".obRRRRRRRrrrbo.",
    "..obrrrrrrrrbo..",
    "...oooooooooo...",
    "................",
]

# name, folder, grid, colors, the Dofus item it is drawn after
ICONS = [
    ("gobball_wool", "drop", WOOL, CREAM, 384),
    ("gobbly_horn", "drop", HORN, BLUE, 383),
    ("black_gobbly_wool", "drop", WOOL, BROWN, 885),
    ("gobball_war_chief_wool", "drop", CHIEF_WOOL, CHIEF, 882),
    ("black_gobball_leather", "drop", LEATHER_SHEET, LEATHER, 884),
    ("royal_gobball_leather", "drop", ROYAL_LEATHER, dict(LEATHER, **CROWN), 886),
    ("royal_gobball_wool", "drop", ROYAL_WOOL, dict(CREAM, **CROWN), 880),
    ("gobball_blood", "drop", BLOOD, FLASK_COLORS, 2455),
]


def draw(grid, colors):
    assert len(grid) == 16 and all(len(row) == 16 for row in grid)
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(grid):
        for x, char in enumerate(row):
            if char != ".":
                image.putpixel((x, y), rgb(colors[char]) + (255,))
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="replace the textures, even those retouched by hand")
    parser.add_argument("--preview", help="a picture of each Dofus icon next to its texture, 8 times bigger")
    args = parser.parse_args()
    cell = 128
    sheet = Image.new("RGBA", (cell * 2, cell * len(ICONS)), (60, 60, 60, 255))
    for row, (name, folder, grid, colors, dofus) in enumerate(ICONS):
        path = TEXTURES / folder / f"{name}.png"
        if args.force or not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            draw(grid, colors).save(path)
            print("drew", path)
        if args.preview:
            if dofus is not None and (DOFUS_ICONS / f"{dofus}.png").exists():
                icon = Image.open(DOFUS_ICONS / f"{dofus}.png").convert("RGBA")
                icon = icon.crop(icon.getbbox())
                scale = cell / max(icon.size)
                sheet.alpha_composite(icon.resize((round(icon.width * scale), round(icon.height * scale)),
                                                  Image.LANCZOS), (0, row * cell))
            texture = Image.open(path).convert("RGBA")
            sheet.alpha_composite(texture.resize((cell, cell), Image.NEAREST), (cell, row * cell))
    if args.preview:
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
