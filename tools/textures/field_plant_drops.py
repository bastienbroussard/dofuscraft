"""
Pixel art icons of the drops of the field plants (the Plantes des champs of Dofus 3: Tournesol Sauvage, Rose
Démoniaque, Pissenlit Diabolique, Épouvanteur, Gardienne Champêtre and their boss the Tournesol Affamé), after the
Dofus 3 icons (E:/Desktop/dofus-tools/objets/icones/<itemId>.png, see tools/items/dofus_items.py), in the 16x16 style
of the gobball drops (gobball_drops.py): a darker shade of the color for the outline, a few tones lit from the top
left.

Writes, without replacing a texture that exists (unless --force):
- textures/item/drop/: wild_sunflower_petal, wild_sunflower_leaf (Tournesol Sauvage), demonic_rose_petal,
  demonic_rose_saliva (Rose Démoniaque), evil_dandelion_flower, fertiliser (Pissenlit Diabolique), scarecro_tongue,
  ancestral_cotton (Épouvanteur), sunflower_seed, wild_grass (Gardienne Champêtre), magic_famished_sunflower_petal
  (Tournesol Affamé).
The petal of the rose and the flower of the dandelion are also drawn in flight, thrown by them: kept bold, readable
small.

Run with: python tools/textures/field_plant_drops.py [--force] [--preview <file>]. Needs Pillow.
Change the grids or the colors and run it again with --force.
"""
import argparse

from PIL import Image

from gobball_drops import DOFUS_ICONS, TEXTURES, draw

# o outline, d m l h from the shade to the light; r the vein of a petal or a leaf
GOLD = {"o": "#6e3e08", "d": "#b86a10", "m": "#e0961e", "l": "#f4bc44", "h": "#fde29a", "r": "#c87c16"}
LEAF = {"o": "#3c4406", "d": "#7a8a0c", "m": "#a8b618", "l": "#d0d834", "h": "#eef07a", "r": "#8e9c10"}
ROSE = {"o": "#4e0808", "d": "#9a140e", "m": "#cc2618", "l": "#ec4628", "h": "#ff8656"}
# a puddle of slobber, * its shine
SALIVA = {"o": "#1a5e5a", "d": "#36a098", "m": "#58c4b8", "l": "#88e0d4", "h": "#d0fcf4", "*": "#ffffff"}
# a white puff on its green stem g G
PUFF = {"o": "#7e7c6c", "d": "#bebcac", "m": "#dcdccc", "l": "#f0f0e6", "h": "#ffffff", "g": "#2e6214", "G": "#5e9a24"}
# a square of soil (s S its earth) under a pale heap (d m l h)
DUNG = {"o": "#26160a", "s": "#4e3216", "S": "#6e4822", "d": "#9a8458", "m": "#c4b286", "l": "#e2d6b0", "h": "#f8f0d8"}
# a green tongue, r R its red tip, p P the puddle it lies in
TONGUE = {"o": "#1a4210", "d": "#2a701a", "m": "#429a26", "l": "#66bc38", "h": "#a4e46c", "r": "#b42014",
          "R": "#f05a30", "p": "#7890a2", "P": "#b4c6d4"}
# white cotton balls on a twig b
COTTON = {"o": "#8e897c", "d": "#c8c4b6", "l": "#eeece4", "h": "#ffffff", "b": "#5e4a22"}
# striped grey seeds, s their dark stripes
SEED = {"o": "#18160f", "d": "#46443a", "m": "#747262", "l": "#a4a28c", "h": "#d8d6c0", "s": "#2c2a22"}
# a tuft of grass with an eye: w W its white, p its pupil
GRASS = {"o": "#1a4208", "d": "#347212", "m": "#56981c", "l": "#82c430", "h": "#bce866", "w": "#ffffff",
         "W": "#c4ccbc", "p": "#161616"}
# golden petals (d m l h) around a brown heart c C, on its stem g, * sparkles
MAGIC = {"o": "#6e3e08", "d": "#c07012", "m": "#e49a22", "l": "#f6c04c", "h": "#fff0b0", "c": "#4a2c12",
         "C": "#8a5e34", "g": "#3a6a1a", "*": "#fffbe0"}

SUNFLOWER_PETAL = [
    "................",
    "...........oo...",
    ".........oohho..",
    ".......oohhlllo.",
    ".....oohllllllo.",
    "....ohhlllrllmo.",
    "...ohllllrlllmo.",
    "..ohllllrllmmmo.",
    "..ollllrlllmmdo.",
    ".ohlllrlllmmmdo.",
    ".olllrllmmmmdo..",
    ".ollrllmmmmddo..",
    ".olrlmmmmmddo...",
    ".ormmmmmdddo....",
    "..oddddddoo.....",
    "...ooooo........",
]

SUNFLOWER_LEAF = [
    "................",
    "....o.....o.....",
    "...ohoo..ohoo...",
    "..ohhlloohllo...",
    "..ohllllllllloo.",
    ".ohllrllllllllo.",
    ".ollllrrllllmmo.",
    ".olllllrrrmmmdo.",
    ".odmmmmmmmrrddo.",
    "..oddmmmdmmddo..",
    "..odoodddoodo...",
    "..odo.odo.odo...",
    "...o...o...o....",
    "...o...o...o....",
    "................",
    "................",
]

ROSE_PETAL = [
    "................",
    "........oo.ooo..",
    "......oohhohhlo.",
    ".....ohhlllhlmo.",
    "....ohllllllmdo.",
    "...ohllllllmmdo.",
    "...ohlllllmmddo.",
    "..ohllllmmmddo..",
    "..ohllllmmmdo...",
    "..olllmmmddo....",
    "..ollmmmddo.....",
    "..olmmmddo......",
    "..olmmddo.......",
    "..odmddo........",
    "...oddo.........",
    "....oo..........",
]

ROSE_SALIVA = [
    "................",
    "................",
    "..oooo.....oo...",
    ".oh*hloo..ohlo..",
    ".ohllllloolmo...",
    "..olllllllmo....",
    "...olllmmmmoo...",
    "..ollmmmmmmmdo..",
    ".ohllmmoommmddo.",
    ".olmmdo..ommdo..",
    "..odo.....odo.oo",
    "...o.......o.olo",
    "..........oo.oo.",
    ".........oldo...",
    "..........oo....",
    "................",
]

DANDELION = [
    "................",
    "......o.o.o.....",
    "....o.ohohlo.o..",
    "...oohhlhllloo..",
    "..ohhhlhllllmo..",
    "..ohhllllllmmo.o",
    ".ohhlllllllmmdo.",
    "..ohllllllmmmdo.",
    ".ohllllllmmmmdo.",
    "..ollllmmmmmddo.",
    "..odllmmmmmddo..",
    "...odmGmmdddo...",
    "....ooGooddoo...",
    "....gG..oo......",
    "...gG...........",
    "..gg............",
]

FERTILISER = [
    "................",
    "................",
    "................",
    ".......oo.......",
    "......ohho......",
    ".....ohhllo.....",
    "....ohhllmdo....",
    "...oohllmmmdoo..",
    "..oSShlmmmmdSSo.",
    ".oSSSSSddddSSSso",
    "..oSSSSSSSSSSso.",
    "...oSSSSSSSsso..",
    "....oSSSSSsso...",
    ".....oSSssso....",
    "......ossso.....",
    ".......ooo......",
]

SCARECRO_TONGUE = [
    "................",
    "................",
    "................",
    "............rR..",
    "......oooooorro.",
    "....oohhhllllmo.",
    "...ohhllllllmmo.",
    "..ohlllllllmmdo.",
    ".ohllllllmmmddo.",
    ".olllmmmmmdddo..",
    ".odmmmmdddddo...",
    "..odddddoooo....",
    "PPoooooo..PPP...",
    ".PPPPppPPPPp....",
    "...pppp.pp......",
    "................",
]

ANCESTRAL_COTTON = [
    "................",
    "..oooo....oooo..",
    ".ohhllo..ohhllo.",
    "ohhllllo.ohllldo",
    "ohlllldobolllldo",
    "olllldob.oldddo.",
    ".oddoo.b.ooooo..",
    "..oo..b.........",
    "....oob.........",
    "...oohloo.......",
    "..ohhllllo......",
    ".ohhlllldo......",
    ".ohllllddo......",
    ".olllddoo.......",
    "..oddoo.........",
    "...oo...........",
]

SUNFLOWER_SEED = [
    "................",
    "...ooooo........",
    "..odhdhdo.......",
    ".ohdhdhdho......",
    ".ohdhdhdho......",
    ".oldldldlo......",
    ".oldldldlooooo..",
    "..odldldoohdhdho",
    "...oldloodhdhdho",
    "....odo.odhdhdho",
    ".....o..odldldlo",
    "........odldldlo",
    ".........oldldo.",
    "..........odlo..",
    "...........oo...",
    "................",
]

WILD_GRASS = [
    "................",
    "...........oo...",
    "..........o..o..",
    "...........o.o..",
    "..o.........oo..",
    "...oo.......o...",
    "....olo....oo...",
    ".o...ollo.olo...",
    "..ooo.ollllo....",
    "....oollllmwwo..",
    "..oolllllmwWpwo.",
    ".ohhlllllmwwpwo.",
    "oolllllmmmowwo..",
    "..oodmmmmddoo...",
    "....ooooooo.....",
    "................",
]

MAGIC_PETAL = [
    "..............*.",
    "...ooo...ooo....",
    "..ohhlo.ohhlo...",
    "..ohllmoohllmo..",
    "..olllmoolllmo..",
    "..odllmdolllmdo.",
    "...odmmcCCmmdo..",
    "....ooccCCco....",
    "...ooocccccooo..",
    "..ohhlocccohhlo.",
    "..ohllmooohllmo.",
    "*.olllmdgolllmo.",
    "..odllmdgodllmo.",
    "...odddog.oddo..",
    "....ooog..ooo...",
    "......g.........",
]

ICONS = [
    ("wild_sunflower_petal", "drop", SUNFLOWER_PETAL, GOLD, 2659),
    ("wild_sunflower_leaf", "drop", SUNFLOWER_LEAF, LEAF, 2661),
    ("demonic_rose_petal", "drop", ROSE_PETAL, ROSE, 309),
    ("demonic_rose_saliva", "drop", ROSE_SALIVA, SALIVA, 2662),
    ("evil_dandelion_flower", "drop", DANDELION, PUFF, 306),
    ("fertiliser", "drop", FERTILISER, DUNG, 2663),
    ("scarecro_tongue", "drop", SCARECRO_TONGUE, TONGUE, 374),
    ("ancestral_cotton", "drop", ANCESTRAL_COTTON, COTTON, 641),
    ("sunflower_seed", "drop", SUNFLOWER_SEED, SEED, 288),
    ("wild_grass", "drop", WILD_GRASS, GRASS, 2665),
    ("magic_famished_sunflower_petal", "drop", MAGIC_PETAL, MAGIC, 8157),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="replace the textures, even those retouched by hand")
    parser.add_argument("--preview", help="a picture of each Dofus icon next to its texture, 8 times bigger, and "
                                          "the texture at its size in game")
    args = parser.parse_args()
    cell = 128
    sheet = Image.new("RGBA", (cell * 2 + 48, cell * len(ICONS)), (60, 60, 60, 255))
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
            # small, as in a slot (twice its size) or flying
            sheet.alpha_composite(texture.resize((32, 32), Image.NEAREST), (cell * 2 + 8, row * cell + cell // 2 - 16))
    if args.preview:
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
