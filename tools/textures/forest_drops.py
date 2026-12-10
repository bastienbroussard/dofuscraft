"""
Pixel art icons of the drops of the mobs of the forest of Astrub (the Animaux de la forêt of Dofus 3: Prespic,
Sanglier, Milimulou, Écurouille), after the Dofus 3 icons (E:/Desktop/dofus-tools/objets/icones/<itemId>.png, see
tools/items/dofus_items.py), in the 16x16 style of the gobball drops (gobball_drops.py): a darker shade of the color for
the outline, a few tones lit from the top left.

Writes, without replacing a texture that exists (unless --force):
- textures/item/drop/: prespic_spike, darit_hair (Prespic), boar_tusk, boar_fabric (Sanglier), miliboowolf_hair,
  miliboowolf_scalp (Milimulou), hazelnut, squirrol_fabric (Écurouille).

Run with: python tools/textures/forest_drops.py [--force] [--preview <file>]. Needs Pillow.
Change the grids or the colors and run it again with --force.
"""
import argparse

from PIL import Image

from gobball_drops import DOFUS_ICONS, TEXTURES, draw

# o outline, d m l h from the shade to the light
# three quills, each browner than the one before: d m l h, then 1 2 3 4, then a b c
QUILL = {"o": "#5a2c0c", "d": "#d07a1c", "m": "#f09426", "l": "#fcb244", "h": "#ffd68a",
         "1": "#8e4816", "2": "#b4602a", "3": "#e08a2c", "4": "#fbb04a",
         "a": "#84400f", "b": "#a8561c", "c": "#c47030"}
# blades of golden hair, r their dark roots, * w the sparkles on them
GOLD_HAIR = {"o": "#6a4208", "d": "#b87412", "m": "#e8961c", "l": "#fabf38", "h": "#fde07a", "r": "#4a2c08",
             "*": "#ffffff", "w": "#e8e2d4"}
# an ivory tusk, b B the tuft of skin at its root
IVORY = {"o": "#4c4a1e", "d": "#8e8844", "m": "#c2b670", "l": "#e4d9a6", "h": "#fdf5cc", "b": "#2e1c0e",
         "B": "#6a4222"}
# a dark pelt, P its thickness along the bottom edge
PELT = {"o": "#1f100b", "d": "#43271d", "m": "#5d3427", "l": "#783a2a", "h": "#964c38", "P": "#926a68"}
# a tuft of dark hair, b g G two long ones, golden at their end
DARK_HAIR = {"o": "#17100a", "d": "#2e2319", "m": "#463728", "l": "#64523e", "h": "#86705a", "b": "#4e3d28",
             "g": "#8a6410", "G": "#c89c1c"}
# a scalp with its ears (p P the inside of them), r R s the blood under it
SCALP = {"o": "#453019", "d": "#7c5c3a", "m": "#a07c50", "l": "#c4a274", "h": "#e2c89e", "p": "#b8604a",
         "P": "#ee9478", "r": "#4c0606", "R": "#860c0a", "s": "#a82018"}
# hazelnuts, c C their pale base, g G L the leaf
NUT = {"o": "#4e2a0c", "d": "#a05c22", "m": "#cc8430", "l": "#eeaa3e", "h": "#fcd274", "c": "#c48e6e",
       "C": "#e4c0a0", "g": "#46560c", "G": "#93a81c", "L": "#d2dc48"}
# an orange pelt, f the hairs sticking out of it
ORANGE_PELT = {"o": "#5c2608", "d": "#b04c0a", "m": "#d86c12", "l": "#f0901e", "h": "#fcb646", "f": "#c85a10"}

SPIKE = [
    "........oo......",
    "......oomo......",
    "....oohmo.......",
    "...ohhlmo.......",
    ".oohhlmo......oo",
    "ohhhlmmo....oo3o",
    "olhlmmo...oo32o.",
    "ollmmdo.oo432o..",
    ".ooddo.o4432o...",
    "...oo..o4321o...",
    "........oooo....",
    "................",
    ".......ooooo....",
    ".......occbbooo.",
    ".......obbbbbaao",
    "........ooooooo.",
]

DARIT_HAIR = [
    "oo...........o..",
    "olo.........olo.",
    "ollo.w.....ollo.",
    ".ollo*.....olmo.",
    "..ow***w..ollmo.",
    "..olm*mo..olmdo.",
    "o..oowlmo.olmo.o",
    "olo..olmoolmoolo",
    "ollo.olmdolmwlmo",
    ".olloolmmoll*mo.",
    "..olmolmmow***wo",
    "oo.olmolmmol*mo.",
    "olloomlolmmowmo.",
    ".oollmmllmmldo..",
    "...oodlmrmldo...",
    ".....ro.ro.ro...",
]

TUSK = [
    "...........oo...",
    "...........olo..",
    "...ooo.....ohlo.",
    "..ohhho....ohlo.",
    ".omhhhlo...ohhlo",
    ".omlhhhlo..ohhlo",
    "omdlhhhhlo.ohhlo",
    "omdlhhhhhlohhhlo",
    "omdllhhhhhhhhllo",
    "omddlhhhhhhhllmo",
    "bomdmllhhhllmmdo",
    "bBodmmllllllmdo.",
    "bBBodmmmmmmmddo.",
    ".bBbodddmmdddo..",
    ".bBbboodddddo...",
    "..bb...ooooo....",
]

BOAR_PELT = [
    ".....oo.....oo..",
    "....ommo..oomlo.",
    ".oo.omlmoomllmo.",
    ".odooomllomlmmo.",
    "..oddmllhlllmmo.",
    "..oodmmlhlldmmo.",
    "..odmmllhllmmmmo",
    ".oddmdllhlmmddmo",
    "oodmmmllhllmmmmo",
    ".oddmmllhlmmmPPo",
    "odmmmmllmomPPoo.",
    "oddmddmmmoPoo...",
    ".odmmmmPPoo.....",
    ".oddmPPoo.......",
    ".odPPoo.........",
    "..ooo...........",
]

WOLF_HAIR = [
    "....GGG.........",
    "...G...G........",
    "..g....gG.......",
    "..g..GGGg.......",
    "..b.............",
    "..b.............",
    "..b.............",
    "..bb......o.....",
    ".gbbb.o..oo.....",
    "g...boo.omo.o...",
    "g..G.omomlooo...",
    ".gG..odmllmmmooo",
    "...ooddmlmmddmo.",
    "..odmmmlmddoooo.",
    ".oodddmmdoo.....",
    "..ooooddo.......",
]

WOLF_SCALP = [
    "................",
    "................",
    "....oo.......oo.",
    "....olo.....olo.",
    "..o.oPlo...olPo.",
    "..oooPPlo.olhPo.",
    "oooomPPPloohhPo.",
    "olldmpPPmlhhlpdo",
    ".olldmpPmllhhldo",
    "..omdmmmmllrrlRr",
    "..rodmmdrrrRRRr.",
    ".rRRrddrRRsRRr..",
    "..rrRRrRRRRrr...",
    "....rr..rrr..rr.",
    "............rRRr",
    ".............rr.",
]

HAZELNUT = [
    "......oooo......",
    ".....oCcddo..gg.",
    "....oCmmddo.gG..",
    "....oommddoogG..",
    "..oooodddggGGgg.",
    ".ohlmogGLLLGGGGg",
    "ohllmmogggGLGGLg",
    "ollmmmohllmgLGGg",
    "olmmmohhllmmgGgo",
    "odmmdohllmmmmgdo",
    "oCCcdollmmmmmddo",
    ".oCccolmmmmmdddo",
    "..oooommmmddddo.",
    "......oCcddddo..",
    ".......oCcccdo..",
    "........oooo....",
]

SQUIRREL_PELT = [
    ".......oo....o..",
    ".....foldo.oolof",
    "....foolhooolho.",
    "..foodllhlolhlo.",
    "...oddlhllllhmo.",
    "...odddlhhllmmof",
    ".fodmmlhhllddo..",
    "..odmmllhhlldmo.",
    "foddmmlhhlllmmo.",
    "..oodmlhllmmmmof",
    ".oodmmlhlolmmmo.",
    "odmmmlllmoommdo.",
    ".odmlhlmmo.oooo.",
    "odmmlmmoo..f.f..",
    ".odmmoof........",
    "..ooof..........",
]

ICONS = [
    ("prespic_spike", "drop", SPIKE, QUILL, 407),
    ("darit_hair", "drop", DARIT_HAIR, GOLD_HAIR, 1672),
    ("boar_tusk", "drop", TUSK, IVORY, 387),
    ("boar_fabric", "drop", BOAR_PELT, PELT, 652),
    ("miliboowolf_hair", "drop", WOLF_HAIR, DARK_HAIR, 1690),
    ("miliboowolf_scalp", "drop", WOLF_SCALP, SCALP, 2576),
    ("hazelnut", "drop", HAZELNUT, NUT, 394),
    ("squirrol_fabric", "drop", SQUIRREL_PELT, ORANGE_PELT, 653),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="replace the textures, even those retouched by hand")
    parser.add_argument("--preview", help="a picture of each Dofus icon next to its texture, 10 times bigger, and "
                                          "the texture at its size in game")
    args = parser.parse_args()
    cell = 160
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
            # small, as in a slot (twice its size)
            sheet.alpha_composite(texture.resize((32, 32), Image.NEAREST), (cell * 2 + 8, row * cell + cell // 2 - 16))
    if args.preview:
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
