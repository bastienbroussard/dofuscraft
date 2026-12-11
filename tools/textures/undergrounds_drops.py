"""
Pixel art icons of the drops of the mobs of the undergrounds of Astrub (the Animalades of Dofus 3: Tofu Malade, Arakne
Malade, Araknosé, Arakmuté) and of its sewers (Milirat, Ramane and Scélérat Strubiens, Arakne des Égouts), after the
Dofus 3 icons (E:/Desktop/dofus-tools/objets/icones/<itemId>.png, see tools/items/dofus_items.py), in the 16x16 style of
the gobball drops (gobball_drops.py): a darker shade of the color for the outline, a few tones lit from the top left.

Writes, without replacing a texture that exists (unless --force):
- textures/item/drop/: tofu_beak (Tofu Malade), sick_arachnee_hairs (Arakne Malade), arachnausea_intestine (Araknosé),
  arachmutated_eye (Arakmuté), sickly_skin (the four of them);
- rat_fang, strubian_milirat_slices (Milirat), strubian_raeman_wool, strubian_raeman_eye (Ramane),
  strubian_sickrat_leather, strubian_sickrat_mane (Scélérat), acorn, sewer_arachnee_leg (Arakne des Égouts).

Run with: python tools/textures/undergrounds_drops.py [--force] [--preview <file>]. Needs Pillow.
Change the grids or the colors and run it again with --force.
"""
import argparse

from PIL import Image

from gobball_drops import DOFUS_ICONS, TEXTURES, draw

# o outline, d m l h from the shade to the light
# a tofu beak: e its nostrils, b B the inside of its lower half, r R the tongue
BEAK = {"o": "#6a2a06", "d": "#dc7a08", "m": "#f4a612", "l": "#fed42a", "h": "#fff6a4", "e": "#9a3c08",
        "b": "#b24606", "B": "#e8780e", "r": "#6e0808", "R": "#d81c1c"}
# a green skin, t T its teal edge, p P the flesh under it, * w the sparkles on it
SKIN = {"o": "#123c1c", "d": "#1f7a2c", "m": "#34a03a", "l": "#5cc24c", "h": "#a4e07a", "t": "#2ca890", "T": "#74e6c4",
        "p": "#8c4ca4", "P": "#dca6e6", "*": "#ffffff", "w": "#dcf4b4"}
# a tuft of brown hair, y its golden edges
TUFT = {"o": "#45280e", "d": "#7a4c22", "m": "#9c6a30", "l": "#bc803e", "h": "#d49c58", "y": "#d0a040"}
# a green gut, k its hollow ends, g G the leaves growing on it, e s S what drips from it
GUT = {"o": "#26380a", "d": "#5a7a16", "m": "#84a820", "l": "#aacc30", "h": "#daf06a", "k": "#0e2a16",
       "g": "#1e6a20", "G": "#52b834", "e": "#7cae14", "s": "#b4e42c", "S": "#e4fc88"}
# an eye under its khaki lid: c C W the eyeball, k its pupil, w a glint
LID_EYE = {"o": "#2a2410", "d": "#5c5030", "m": "#7e7044", "l": "#9c8c58", "h": "#b8a874", "c": "#dc9a4c",
           "C": "#f6d28c", "W": "#fff4d0", "k": "#2c1c10", "w": "#ffffff"}
# two ivory fangs, g G P the gum
FANG = {"o": "#4c3c1c", "d": "#b09a5c", "m": "#dccb88", "l": "#f4ecc0", "h": "#fffef2", "g": "#36081f",
        "G": "#7a1c4e", "P": "#a43c72"}
# two slices of sausage, r R the middle of them, D their rind
SLICE = {"o": "#8a3a34", "d": "#e8906c", "m": "#f8a474", "l": "#ffbe88", "h": "#ffe2bc", "r": "#f08458",
         "D": "#cc6c64"}
# a ball of white wool
WHITE_WOOL = {"o": "#787062", "d": "#a89f8c", "m": "#ccc5b4", "l": "#e8e4da", "h": "#ffffff"}
# an eye under its tuft of white hair: y Y E the eyeball, k its slit and its lashes, w a glint
HAIRY_EYE = {"o": "#4a4434", "d": "#8a8068", "m": "#bcb092", "l": "#dad0b6", "h": "#f2ecda", "y": "#a4945a",
             "Y": "#d4c886", "E": "#f6f0c0", "k": "#0e0a08", "w": "#ffffff"}
# a white pelt, p P the skin along its edge
WHITE_PELT = {"o": "#1e0a16", "p": "#4a1438", "P": "#7c2a60", "d": "#a0957c", "m": "#beb49a", "l": "#d8d0b8",
              "h": "#f0ebd8"}
# an orange mane
MANE = {"o": "#542406", "d": "#8e4410", "m": "#bc620e", "l": "#e68412", "h": "#fcac3a"}
# an acorn: d m l its scaly cup, n N L H the nut
ACORN_COLORS = {"o": "#2c1a0e", "d": "#5a3a22", "m": "#845a38", "l": "#aa7e52", "n": "#a05e34", "N": "#c8864c",
                "L": "#e6ae72", "H": "#f8d4a0"}
# a black leg, g G its green spots
LEG = {"o": "#0c120e", "d": "#1e2a22", "m": "#34473a", "l": "#4e6a56", "h": "#7c9c84", "g": "#5c8a34", "G": "#a4d666"}

TOFU_BEAK = [
    "......oooo......",
    ".....ohllmo.....",
    "....ohlelemo....",
    "...ohhllllmmo...",
    "..ohhlllllmmdo..",
    "..ohhllllllmmdo.",
    ".ohhlllllllmmdoo",
    ".ohllllllmmmmddo",
    "ohlllllmmmmmddBo",
    "ollmmmmmmmddooBo",
    "ommmmmmdddoobBo.",
    ".odddddoorrbBBo.",
    "..oooooRrrbBBo..",
    "...oRRRroBBBo...",
    "...oRRooBBBo....",
    "....oo..ooo.....",
]

SICKLY_SKIN = [
    "..ooooooo.......",
    "oolllllllooo....",
    "otTlmmmmllhwo...",
    ".oTtlwmmmmlwmo..",
    "..oTw*wmmww*wwo.",
    ".opotwlmmmlwmmo.",
    ".oPpotlmmmhwlmdo",
    "..oPpottlmmmlmdo",
    "..oPPpotlmmmlmdo",
    "...oPPpotlmmmmdo",
    "....oPPotwlmmmdo",
    ".....oPow*wmmddo",
    "......oootwmmddo",
    "........otlmddo.",
    ".........otddo..",
    "..........ooo...",
]

SICK_HAIRS = [
    "......oo........",
    ".....odo....oo..",
    "....oddo...odo..",
    "o...odddo.oddo..",
    "oo..oddyooddyo..",
    "odo.odyloddylo..",
    "oddooyllodylo.oo",
    ".oddyllhoyllooyo",
    ".odylmllyllooymo",
    ".oylmllhhllyymo.",
    "..olllhhhhllmo..",
    "..omlhhhhlllyooo",
    "...omllhlllllmmo",
    "....odmllllmmdo.",
    ".....oodmmmdoo..",
    ".......oooo.....",
]

INTESTINE = [
    "...........oGo..",
    ".........gooGGo.",
    ".....ooooogGGgo.",
    "..ooolhhhllgoo..",
    ".olhhhllllmmmo..",
    "olhllmmmmdmmlmo.",
    "okgmdddoooodmlmo",
    "okkgoo.....odmlo",
    ".ooo........omlo",
    "...........odmlo",
    ".......oooodmlo.",
    "......okkglmmdo.",
    ".es...okgsmddo..",
    "...eSSsSsooo....",
    "..esSSSSssSe....",
    "...eeeeeeee.....",
]

MUTANT_EYE = [
    "......oooooo....",
    "....oolhhhlloo..",
    "...olhhhlllllmo.",
    "...olhllllllmmo.",
    "..olllllllmmmmmo",
    "..olllmmmmmmmddo",
    "..olmmmmmmddoooo",
    "oommmmddooowkkco",
    "olodddooWWkwkkco",
    "odloocCWWWWkkkCo",
    ".omocCWWWWWWkCCo",
    "..odocCWWWWWCCco",
    "..odmocCCWWCCco.",
    "...omdoccCCccoo.",
    "...oodmdoooodo..",
    ".....ooooooo....",
]

RAT_FANGS = [
    ".gggggggg.......",
    "gPPGGGGGGg......",
    "gGGGGGGGGGg.....",
    "ohhmggmdggGg....",
    "ohhlllmmogGGgg..",
    "ohhhllmmogGPGGg.",
    "ohhhllmdo.ggGGGg",
    "ohhhlmmdo.ohhgGg",
    "olhhlmdo.ohhlmGg",
    ".ohhlmdo.ohllmdg",
    ".ohhlmo.ohllmmdo",
    ".olhlo..ohllmmdo",
    "..ohlo.ohllmmdo.",
    "..olo..olmmmdo..",
    "...o..olmddoo...",
    "......oooo......",
]

MILIRAT_SLICES = [
    "................",
    "................",
    "................",
    "........oooooo..",
    "......ooolhllmoo",
    "...oooooollllmlo",
    "..olllhlloolmllo",
    ".ollhmllllolhlmo",
    "olmllrrmllholllo",
    "ollmrrhrlmlomlDo",
    "olllmrrmlllodDo.",
    "oDllllmllldDoo..",
    ".oDdlllldDDo....",
    "..ooDDDDDoo.....",
    "....ooooo.......",
    "................",
]

RAEMAN_WOOL = [
    "................",
    "......oooo......",
    "...ooohhhloo....",
    "..ohhlhhhlhhoo..",
    ".ohhhllhllhhhlo.",
    ".ohhllmllmlhhlo.",
    "ohlllhhhlmllllmo",
    "ohhlhhhhhlmhhlmo",
    "ohhhlhhhllhhhlmo",
    "olhhlmllmhhhlmdo",
    "omllhhlmmllllmdo",
    ".omhhhllhhlmmdo.",
    ".odllllmhllmdoo.",
    "..odmmdmllmdo...",
    "...ooooommdo....",
    "........ooo.....",
]

RAEMAN_EYE = [
    "..oo....o.......",
    ".omlooo.olo.....",
    "..omlllohllo....",
    ".ooolhhlhhllo...",
    "omlllhhhhhllloo.",
    ".omllhhhhlhllmlo",
    "..omlhhlllhlmhlo",
    "oolllhlllmlmmlmo",
    "omllmmmmddddddmo",
    ".oooodyEEEwkYYo.",
    "...kyyEEEEYkEYo.",
    ".kkkyyYEEYYkYYo.",
    "kk.kyyyYYYYkYyk.",
    "..kkkyyyyyyyykk.",
    ".kk..kkyyyykk...",
    ".......kkkk.....",
]

SICKRAT_PELT = [
    "......o.oo......",
    "....oohohhoo....",
    "ooooolhhhhhhooo.",
    "opPPohhhlhhhhho.",
    ".oppPolmhhlmhho.",
    "..opPohdlhhdlo..",
    "...opPohhdlhhdo.",
    "...opPohhhhhhho.",
    "...opPolmhhlmho.",
    "...opPohdlhhdo..",
    "...opPohhdlhooo.",
    "...oppPohmhhhloo",
    "....oppPolhhooPo",
    ".....oppPPhooPpo",
    "......ooppPPppo.",
    "........oooooo..",
]

SICKRAT_MANE = [
    ".....o....oo....",
    "....olo..olo....",
    ".ooolloooldooo..",
    "olllhhlddlhllmo.",
    ".oolhhhllhhhlldo",
    "..olhhhhhhllllmo",
    ".olhhlhhhllmllmo",
    "olhlolhhhllmlmmo",
    "oloolhhhllmllmdo",
    ".o.olhhhlmllmmdo",
    "..olhhhldmlmmdo.",
    ".olhhhldmlmmddo.",
    "olhhhldmlmmdddo.",
    "oolllmdmmdooddo.",
    "..ooooolmoo.oo..",
    "......ooo.......",
]

ACORN = [
    ".............oo.",
    "......oooo..odmo",
    "....oolmlmooomo.",
    "...olmldmldmoo..",
    "..olmdmlmdmldo..",
    "..omdlmdmlmdmmo.",
    "..oddmldmdmlmdmo",
    ".oNNoddmlmdmlmdo",
    "oNLLNNodmdmldmdo",
    "oNHLLLNNoddmdmdo",
    "oLHLLLNNNnoddddo",
    "oLHHLLNNNNnooo..",
    "oNLLLNNNNnno....",
    ".oNLLNNNnno.....",
    ".onNNNnnno......",
    "..oooooo........",
]

ARACHNEE_LEG = [
    "......o.oo......",
    "...o.oooldoo....",
    "...oooldmdoGo...",
    "...oldmdodGgo...",
    "...olmddoodmdo..",
    "..olhmdo..odGo..",
    "..olhmo...oGgdo.",
    ".olhmdo....odmo.",
    ".olhmo.....oGgo.",
    ".olhmo.....odGdo",
    "olhmdo......omgo",
    "olhmo.......oGGo",
    "olmo........oGGo",
    "olmo.........oo.",
    "olo.............",
    "oo..............",
]

ICONS = [
    ("tofu_beak", "drop", TOFU_BEAK, BEAK, 366),
    ("sickly_skin", "drop", SICKLY_SKIN, SKIN, 1681),
    ("sick_arachnee_hairs", "drop", SICK_HAIRS, TUFT, 388),
    ("arachnausea_intestine", "drop", INTESTINE, GUT, 373),
    ("arachmutated_eye", "drop", MUTANT_EYE, LID_EYE, 2491),
    ("rat_fang", "drop", RAT_FANGS, FANG, 2322),
    ("strubian_milirat_slices", "drop", MILIRAT_SLICES, SLICE, 2467),
    ("strubian_raeman_wool", "drop", RAEMAN_WOOL, WHITE_WOOL, 881),
    ("strubian_raeman_eye", "drop", RAEMAN_EYE, HAIRY_EYE, 2453),
    ("strubian_sickrat_leather", "drop", SICKRAT_PELT, WHITE_PELT, 304),
    ("strubian_sickrat_mane", "drop", SICKRAT_MANE, MANE, 2574),
    ("acorn", "drop", ACORN, ACORN_COLORS, 393),
    ("sewer_arachnee_leg", "drop", ARACHNEE_LEG, LEG, 2451),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="replace the textures, even those retouched by hand")
    parser.add_argument("--preview", help="a picture of each Dofus icon next to its texture, 10 times bigger, and "
                                          "the texture at its size in game")
    args = parser.parse_args()
    cell, rows = 160, 5
    sheet = Image.new("RGBA", ((cell * 2 + 48) * ((len(ICONS) + rows - 1) // rows), cell * rows), (60, 60, 60, 255))
    for index, (name, folder, grid, colors, dofus) in enumerate(ICONS):
        path = TEXTURES / folder / f"{name}.png"
        if args.force or not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            draw(grid, colors).save(path)
            print("drew", path)
        if args.preview:
            left, top = index // rows * (cell * 2 + 48), index % rows * cell
            if (DOFUS_ICONS / f"{dofus}.png").exists():
                icon = Image.open(DOFUS_ICONS / f"{dofus}.png").convert("RGBA")
                icon = icon.crop(icon.getbbox())
                scale = cell / max(icon.size)
                sheet.alpha_composite(icon.resize((round(icon.width * scale), round(icon.height * scale)),
                                                  Image.LANCZOS), (left, top))
            texture = Image.open(path).convert("RGBA")
            sheet.alpha_composite(texture.resize((cell, cell), Image.NEAREST), (left + cell, top))
            # small, as in a slot (twice its size)
            sheet.alpha_composite(texture.resize((32, 32), Image.NEAREST), (left + cell * 2 + 8, top + cell // 2 - 16))
    if args.preview:
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
