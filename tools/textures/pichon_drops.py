"""
Pixel art icons of the drops of the snappers (the Pichons of Dofus 3), after the Dofus 3 icons
(E:/Desktop/dofus-tools/objets/icones/<itemId>.png, see tools/items/dofus_items.py), in the 16x16 style of the gobball
drops (gobball_drops.py): a darker shade of the color for the outline, a few tones lit from the top left.

Writes, without replacing a texture that exists (unless --force):
- textures/item/drop/: suntan_lotion (brown snapper), prize_fin (blue), beach_towel (white), marine_conch (green),
  glacial_fluid (kloon), slimy_scale (all of them), sponge_mob_skin (Mob l'Éponge).

Run with: python tools/textures/pichon_drops.py [--force] [--preview <file>]. Needs Pillow.
Change the grids or the colors and run it again with --force.
"""
import argparse

from PIL import Image

from gobball_drops import DOFUS_ICONS, TEXTURES, draw

# a jar of cream: o d m l h its green glass, L its label, y Y the sun on it, w c C the cream from the light
JAR = {"o": "#24504a", "d": "#3f7f70", "m": "#64a894", "l": "#8fcdb9", "h": "#c8efe2", "L": "#e8f6ee",
       "y": "#ffc928", "Y": "#f08a18", "w": "#ffffff", "c": "#e3e6ec", "C": "#c3c8d2"}
# a silver fin, r R its leather strap and g its gold studs
FIN = {"o": "#3e4a56", "d": "#6c7a88", "m": "#9eacb8", "l": "#c8d2da", "h": "#f2f6fa", "r": "#5a3014", "R": "#9a5a26",
       "g": "#f6c63a"}
# a folded towel, S its pale stripe, * a sparkle
TOWEL = {"o": "#2f5e58", "d": "#5f9a90", "m": "#86bcb0", "l": "#a8d6c8", "h": "#d6f2ea", "S": "#e4f8f0",
         "*": "#fff7c0"}
# a shell, x X the inside of its opening
SHELL = {"o": "#6a5432", "d": "#a08454", "m": "#c8ae7a", "l": "#e2cf9e", "h": "#f8efd2", "x": "#7a5a36",
         "X": "#4e3820"}
# a cold puddle, v its vapour
FLUID = {"o": "#6a6a9a", "d": "#9a9ad0", "m": "#bcbce8", "l": "#dcdcf6", "h": "#ffffff", "v": "#cfcfee"}
# a dark scale, t its teal stripes
SCALE = {"o": "#14262c", "s": "#2c4e58", "t": "#3fb2a8", "d": "#1e3a42"}
# a piece of yellow sponge, x its holes
SPONGE = {"o": "#8a6400", "d": "#e0aa18", "m": "#ffd430", "l": "#ffec50", "h": "#fff9a0", "x": "#c89a10"}

LOTION = [
    "................",
    "......CCCC......",
    "....CCwwwwCC....",
    "...Cwwwhwwwwc...",
    "..Cwwwwwwwwwwc..",
    "..oooooooooooo..",
    "..ohllllllmmdo..",
    "..ohlLLLLLLmdo..",
    "..ohLLLyLLLmdo..",
    "..ohLLyYyLLmdo..",
    "..ohLLLyLLLmdo..",
    "..ohlLLLLLLmdo..",
    "..ohllllllmmdo..",
    "..ohlllmmmmddo..",
    "...oddddddddo...",
    "....oooooooo....",
]

PRIZE_FIN = [
    "................",
    "...oo...........",
    "..ohho..........",
    "..ohhlo.........",
    "...ohllo........",
    "...ohllmo.......",
    "...ohlllmo......",
    "...ohllllmo.....",
    "...ohlllmmdo....",
    "..ohllllmmmdo...",
    ".rRRRRRRRRRRRr..",
    ".rRgRRRgRRRgRr..",
    ".rrrrrrrrrrrrr..",
    "...rR......rRr..",
    "....rRr..rRRr...",
    ".....rrrrrrr....",
]

BEACH_TOWEL = [
    "................",
    "...........*....",
    "......ooooooo...",
    "....oolllllllo..",
    "..oollhllllmmdo.",
    ".olllllllmmmmdo.",
    ".ohlllllmmmmddo.",
    ".ollllmmmmmdddo.",
    ".ommmmmmmmdddoo.",
    ".oSSSSSSSSSSSo..",
    ".ohhllllllmmmdo.",
    ".ollllllmmmmddo.",
    ".odddddddddddoo.",
    "..ooooooooooo...",
    "...*............",
    "................",
]

CONCH = [
    "...........oo...",
    "..........ohlo..",
    ".........ohlmo..",
    "........ohllmdo.",
    ".......odhlmmdo.",
    "......ohllodmdo.",
    ".....ohllmmodo..",
    "...oohllodmmdo..",
    "..ohhllmmmodo...",
    ".ohlxxxxmmmdo...",
    ".ohxXXXxmmdo....",
    ".olxXXXxmdo.....",
    ".olxxXxxmdo.....",
    "..olxxxmdo......",
    "...ooooo........",
    "................",
]

GLACIAL_FLUID = [
    "................",
    ".......v..v.....",
    "......v..vv.....",
    ".......vv..v....",
    "........v.v.....",
    "......vv.v......",
    "................",
    "................",
    ".....oooooo.....",
    "..ooohhlllmoo...",
    ".ohhlllllmmmdo..",
    "ohllllhlmmmmmdo.",
    ".odllmmmmmmmddo.",
    "..oodddddddoo.o.",
    "....ooooooo..ooo",
    "................",
]

SLIMY_SCALE = [
    "................",
    ".........oooo...",
    ".......oosttso..",
    ".....oosttsstto.",
    "....osttssttsdo.",
    "...osttssttssdo.",
    "..osttssttssddo.",
    "..otsssttssddo..",
    ".osttssttsdddo..",
    ".otssttssddo....",
    ".osttsstddo.....",
    "otssttsddo......",
    "ottssddo........",
    "otsddoo.........",
    ".ooo............",
    "................",
]

SPONGE_SKIN = [
    "................",
    "................",
    "...oooo.........",
    "..ohhlloooo.....",
    "..ohllllllloo...",
    ".ohllxllmllllo..",
    ".olllllllmxlllo.",
    ".olxlmllllllmlo.",
    "..ollllxllmllldo",
    "..odmllllmllxddo",
    "...odmxmmmmmdddo",
    "...oddmmdddxddo.",
    "....oddddddddo..",
    ".....ooooooooo..",
    "................",
    "................",
]

ICONS = [
    ("suntan_lotion", "drop", LOTION, JAR, 13727),
    ("prize_fin", "drop", PRIZE_FIN, FIN, 13494),
    ("beach_towel", "drop", BEACH_TOWEL, TOWEL, 13487),
    ("marine_conch", "drop", CONCH, SHELL, 13726),
    ("glacial_fluid", "drop", GLACIAL_FLUID, FLUID, 13502),
    ("slimy_scale", "drop", SLIMY_SCALE, SCALE, 8680),
    ("sponge_mob_skin", "drop", SPONGE_SKIN, SPONGE, 8682),
]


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
            if (DOFUS_ICONS / f"{dofus}.png").exists():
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
