"""
Pixel art icons of the drops of the mobs of Incarnam, after the Dofus 3 icons
(E:/Desktop/dofus-tools/objets/icones/<itemId>.png, extracted by dofus-tools/d3_extract/item_info.py), in the 16x16
style of the gobball drops (gobball_drops.py): the same object, at the same angle, in the same colors, a darker outline
of the same hue, a few tones lit from the top left.

Writes, in src/client/resources/assets/dofuscraft:
- textures/item/drop/<id>.png, without replacing a texture that exists (unless --force): internal_fire (Feu Intérieur),
  eternal_ashes (Cendres Éternelles), spiritabby_tail (Queue de Chapardam), aminita_volva (Volve d'Aminite), gloot_skin
  (Peau de Gloot), drinking_water (Eau Potable), celestial_wool (Laine Céleste), gobball_slobber (Bave de Bouftou),
  translucent_petal (Pétale Diaphane), magical_cure (Poudre de Perlinpainpain), chimeric_feather (Plume Chimérique),
  chafer_bone (Os de Chafer), incarnam_relic (Relique d'Incarnam), kardorims_skull (Crâne de Kardorim);
- models/item/<id>.json and items/<id>.json.

Run with: python tools/textures/incarnam_drops.py [--force] [--preview build/incarnam/icones.png]. Needs Pillow.
Change the grids or the colors and run it again with --force.
"""
import argparse
import json

from PIL import Image, ImageDraw

from gobball_drops import DOFUS_ICONS, TEXTURES, draw

ASSETS = TEXTURES.parents[1]

# o outline; the others from the shade to the light, unless said

# a green flame: d G its flame, m l the glow around its heart, y w its heart, pale yellow then white
FIRE = {"o": "#2c6a58", "d": "#3f8f76", "G": "#55b394", "m": "#7fdcb8", "l": "#b8f5da", "y": "#f4f3a4", "w": "#ffffff"}
# pale cubes of ash, t c C W, on a crumpled parchment: p its outline, q Q its golden underside, P its top
ASHES = {"o": "#5b9a9a", "t": "#86c6c4", "c": "#aadeda", "C": "#d2f1ee", "W": "#f6ffff", "p": "#5a4f33",
         "q": "#a08c44", "Q": "#cdbc7e", "P": "#f6ecd6"}
# the tail: p P the pink of its cut, k its hollow and its stray hairs
TAIL = {"o": "#56818e", "s": "#9ad4dc", "m": "#bfe3ea", "l": "#d7eff4", "h": "#eefafc", "p": "#b98aa4",
        "P": "#f2cfe0", "k": "#34505c"}
# a cut volva: H B its hollow, g the spiral drawn on it
VOLVA = {"o": "#5f8894", "d": "#8fbfcc", "b": "#acd8e3", "m": "#cdeaf1", "l": "#e6f3f5", "w": "#ffffff",
         "H": "#5fb0c6", "B": "#9bd8e8", "g": "#78b594"}
# a drop of gloot: s the see-through skin around it
GLOOT = {"o": "#2f8f9c", "s": "#d8f5f6", "e": "#45d3da", "d": "#62ecee", "m": "#93fcfc", "l": "#b4ffff", "h": "#e2ffff"}
# a wooden bucket b m l h, its hoop and its handle g G L, its water w W S
BUCKET = {"o": "#24150d", "b": "#4e331f", "m": "#74502e", "l": "#a2733e", "h": "#d09c56", "g": "#48535a",
          "G": "#7f8f98", "L": "#b9c5cb", "w": "#2b8587", "W": "#5ccbd6", "S": "#d6f7f9"}
# a curly wool
WOOL = {"o": "#679d9f", "d": "#a6d3d2", "m": "#c4eae9", "l": "#def6f6", "h": "#f6ffff"}
# a splash of slobber
SLOBBER = {"o": "#6d93a6", "d": "#acccd9", "m": "#c8e3ee", "l": "#def3f9", "h": "#ffffff"}
# a glassy petal: w its thick rim, S its sparkle
PETAL = {"o": "#5f9f9f", "d": "#a5d9d7", "m": "#bde8e6", "l": "#d0f7f6", "w": "#ecfdfd", "S": "#ffffff"}
# a heap of powder v s l w on a piece of brown paper d m h
POWDER = {"o": "#4a331d", "d": "#8d6c44", "m": "#bf9a69", "h": "#dfb782", "v": "#b9a9b8", "s": "#d9cfd9",
          "l": "#f0e8ef", "w": "#ffffff"}
# a white feather
FEATHER = {"o": "#5f8f8e", "d": "#9cc7c1", "m": "#c9ebe6", "l": "#e6f8f7", "h": "#ffffff"}
# an old bone
BONE = {"o": "#5d4e43", "d": "#b29d8d", "m": "#d6c5b2", "l": "#f0e6d4", "h": "#fffdf2"}
# a piece of grey stone e d m l, a face carved in it k K, two bones n B b behind it
RELIC = {"o": "#23262d", "e": "#414a56", "d": "#5f6a77", "m": "#8b97a3", "l": "#bac5cc", "K": "#767d58",
         "k": "#cdd3ad", "n": "#7d7350", "B": "#b3a985", "b": "#dbd4b6"}
# a green skull: k its hollows, w the star in its eye, t its teeth
SKULL = {"o": "#2c3728", "e": "#566a50", "d": "#748a66", "m": "#97a984", "l": "#b3c3a2", "h": "#cad7b7",
         "k": "#3c4a39", "w": "#ffffff", "t": "#e9ede6"}

INTERNAL_FIRE = [
    "...........d....",
    "..........dG....",
    "..........d..o..",
    "......o.....oGo.",
    ".....oGo...oGGo.",
    "....oGGGoooGGGo.",
    "...oGGGGGGGGGdo.",
    "..oGGmmmmmmGGdo.",
    ".oGGmmllllmmGdo.",
    ".oGmmlwwwwlmGdo.",
    ".oGmlyywwwwlmdo.",
    ".oGmlyywwwwlmdo.",
    ".oGmmlyywwlmGdo.",
    "..oGmmllllmGdo..",
    "...odGmmmmGdo...",
    "....oooooooo....",
]

ETERNAL_ASHES = [
    "................",
    ".........ooo....",
    "........oWWCo...",
    ".....ooooWCtoo..",
    "....oWWCoCcoWWo.",
    "...ooWCtoWWCCto.",
    "p.oWWCoWWCtoWWop",
    "pPoCWtoWCtWWCtQp",
    ".pPotWWCoWWCtoQp",
    ".pPPoCctoCctoPqp",
    "..pPPooPPooPPqp.",
    "..pPPPPPPPPPQqp.",
    "...pPPPQppQQpp..",
    "....pPp..ppp....",
    ".....p..........",
    "................",
]

SPIRITABBY_TAIL = [
    "......ooooo..k..",
    "....oohhhhhook..",
    "...ohhhhhllllo..",
    "..ohhhlmmmmllmo.",
    "..ohhlmooosmlhok",
    ".ohhlmo...osmlho",
    "kosllmo...osmlho",
    ".osllmo..ooslhlo",
    ".osllmo.ossmllo.",
    ".osllmo.osssmo..",
    ".osmllo..oooo...",
    "..osmllo........",
    ".kosmllmo.......",
    "...ossmlPPp.....",
    "....osmPkkPp....",
    ".....oopPPp.....",
]

AMINITA_VOLVA = [
    ".....ooooo......",
    "....owwwwwwoo...",
    "...olwHHBBBwwoo.",
    "...olwHHHBBBBwwo",
    "..ollwwHHBBBBwwo",
    "..olllwwwBBBwwbo",
    ".olggglmwwwwwbo.",
    ".oglllgmmmwwbdo.",
    "oglgglgbmmmdbdo.",
    "oglglllbmmwdbdo.",
    "oglgggglbmwbddo.",
    "olgllllmlbbbddo.",
    ".olggglmmmbbdo..",
    "..olllmmmmbddo..",
    "...oombmmbddo...",
    ".....ooooooo....",
]

GLOOT_SKIN = [
    "................",
    ".....oooooo.....",
    "...oossssssoo...",
    "..osslllllmsso..",
    "..oslhhhllmmso..",
    ".osslhhhllmmsso.",
    ".osmllllllmmdso.",
    ".osmmllllmmddooo",
    ".osmmmmmmmmdohdo",
    "osddmmmmmmddodeo",
    "osddddddddddesoo",
    ".osssssssssssso.",
    "..oooooooooooo..",
    ".ohdo..oohdo....",
    "..oo..ohmmdo....",
    ".......oooo.....",
]

DRINKING_WATER = [
    "....ooooooooo...",
    "...ohlhhlhhlho..",
    "..ohwwwwwwwwwlo.",
    "..olwWWSSSWWwmo.",
    "..olwWSWWWSWwmo.",
    "..ohlwWSSWWwlmo.",
    "..oLhlllllllmGo.",
    "..oLLGhllmmGGGo.",
    "..oGoLLGGGGGogo.",
    ".oGoohlGGGGmboo.",
    ".oG.ohlmlmmbbo..",
    "oho.ohlmlmbmbo..",
    "olmoohlmlmbmbo..",
    ".olo.olmlmbbo...",
    "..o..oolmbboo...",
    ".......oooo.....",
]

CELESTIAL_WOOL = [
    ".....ooo....oo..",
    "...oohhhooo.o.o.",
    "..ohhhhllhhoo...",
    "..ohhhlmhhhhlo..",
    ".oohhlmhhhhhlmo.",
    "ohhlmmhhhhhllmo.",
    "ohhhlmmhhhllmooo",
    "ohhhhlmmllmmlhho",
    "olhhhhlmmmmlhhlo",
    ".olhhhlmhhmlhhlo",
    ".oollllmhhhmlllo",
    "ohhlmmmhhhhlmmo.",
    "ollhhlmhhhllmoo.",
    ".omlllmlhllmo...",
    "..oommoommmo....",
    "....oo..ooo.....",
]

GOBBALL_SLOBBER = [
    "................",
    ".ooo............",
    "ohhlo.ooooooo...",
    "ohlllohhhllllo..",
    ".omllhhhhllmdo..",
    "..ommlhhlmdoo...",
    "....olhllmo.....",
    "..ooohllllmo.oo.",
    ".ohhhhllllmoohlo",
    "ohhhlllllmdo.omo",
    "olhlllmmddo...o.",
    ".ommmddooo......",
    "..ooooo.ohlo....",
    "........olmmo...",
    ".........omdo...",
    "..........oo....",
]

TRANSLUCENT_PETAL = [
    "...........oooo.",
    "........ooowwwwo",
    "......oowwwSwwmo",
    ".....owwwwSSSmwo",
    "....owwwwllSllwo",
    "...owwwlllllmmwo",
    "..owwwllllllmmwo",
    "..owwllllllmmdwo",
    ".owwlllllllmmwo.",
    ".owwllllllmmdwo.",
    ".owllllllmmdwo..",
    ".owlllllmmddwo..",
    ".owllmmmmddwo...",
    ".owwoommddwo....",
    ".owo.owwwwo.....",
    "..o...oooo......",
]

MAGICAL_CURE = [
    "................",
    "................",
    "................",
    ".......ooo......",
    "......owwlo.....",
    "..ooo.owwlso....",
    ".ohhmoowwllso...",
    "ohhhmowwwllssoo.",
    "omhhowwwwlllssho",
    "odmmowwwwlllssmo",
    ".ohhwwwwllllssdo",
    ".omhhhwwlmmmhhmo",
    "..odmmhhmdddmdo.",
    "...oodmmdddooo..",
    ".....oooooo.....",
    "................",
]

CHIMERIC_FEATHER = [
    "........oooooo..",
    "......oohhhhhhoo",
    ".....ohhmmmlhhho",
    "....ohhmmllhhho.",
    "...ohhmlhhhhhhho",
    "...ohmhhhhhhhoo.",
    "..ohhmhhhhhoo...",
    "..ohmhhhooo.....",
    "..ohmlooo.......",
    "..olmo..........",
    "oo.omo.oo.......",
    "omoomoomo.......",
    ".omdlddo........",
    "ommdhdmmo.......",
    ".ooohoodo.......",
    "..oho..o........",
]

CHAFER_BONE = [
    "..........ooo...",
    ".........ohhlo..",
    ".........ohlmooo",
    ".........ohlhhlo",
    ".........ollllmo",
    "........ohllmmdo",
    ".......ohllmooo.",
    "......ohllmo....",
    ".....ohllmo.....",
    "..ooohllmo......",
    ".ohhhhlmo.......",
    "ohhhhllmo.......",
    "ohhlmllo........",
    ".olmolldo.......",
    "..oo.omdo.......",
    "......oo........",
]

INCARNAM_RELIC = [
    "...ooo..........",
    "..obbBo.........",
    "..obBBooooooo...",
    ".oobBollllllmoo.",
    "obbnollkkkkklmmo",
    "oBBolkkkkkkkkmdo",
    ".ooolkKKkkKKkmdo",
    "..olkkkKkkKkkddo",
    "..olkkkkkkkkmdeo",
    "..ollkkKKKkkmeo.",
    "...ollkkkkkmdoo.",
    "....ollkkmdoBboo",
    ".....olllmeonBbo",
    "......olmeo.onBo",
    ".......oeo...ooo",
    "........o.......",
]

KARDORIMS_SKULL = [
    "....oooooo......",
    "..oolhhhhlooo...",
    ".olhhhhhhhhhlo..",
    "olhhhhhhhhhhllo.",
    "omlhhhhhhhhlokoo",
    "omlllhhhhhlokkko",
    "odmllmkkkmlokklo",
    "odmmmkkkkkmlllmo",
    "oedmdkkwkkmokllo",
    ".oeddkwwwkmkkmlo",
    "..ooedkwkdllhhlo",
    "....ooedddmhhhlo",
    "......ooedmlhhlo",
    ".......oetltltlo",
    ".......ootototo.",
    ".........o.o.o..",
]

# (id in the mod, id in Dofus, grid, colors)
ICONS = [
    ("internal_fire", 16518, INTERNAL_FIRE, FIRE),
    ("eternal_ashes", 1984, ETERNAL_ASHES, ASHES),
    ("spiritabby_tail", 16515, SPIRITABBY_TAIL, TAIL),
    ("aminita_volva", 16523, AMINITA_VOLVA, VOLVA),
    ("gloot_skin", 16522, GLOOT_SKIN, GLOOT),
    ("drinking_water", 311, DRINKING_WATER, BUCKET),
    ("celestial_wool", 16511, CELESTIAL_WOOL, WOOL),
    ("gobball_slobber", 385, GOBBALL_SLOBBER, SLOBBER),
    ("translucent_petal", 16513, TRANSLUCENT_PETAL, PETAL),
    ("magical_cure", 519, MAGICAL_CURE, POWDER),
    ("chimeric_feather", 16512, CHIMERIC_FEATHER, FEATHER),
    ("chafer_bone", 310, CHAFER_BONE, BONE),
    ("incarnam_relic", 16524, INCARNAM_RELIC, RELIC),
    ("kardorims_skull", 16525, KARDORIMS_SKULL, SKULL),
]


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def preview(textures, path):
    """Each Dofus icon beside its texture, 12 times bigger, and at its size in a slot, on the grey of a slot."""
    size, columns = 192, 4
    width, height = size * 2 + 64, size + 22
    rows = (len(textures) + columns - 1) // columns
    sheet = Image.new("RGBA", (width * columns, height * rows), (139, 139, 139, 255))
    pen = ImageDraw.Draw(sheet)
    for index, (name, item, texture) in enumerate(textures):
        left, top = index % columns * width, index // columns * height + 18
        pen.text((left + 4, top - 15), name, fill=(0, 0, 0))
        icon = Image.open(DOFUS_ICONS / f"{item}.png").convert("RGBA")
        scale = size / max(icon.size)
        icon = icon.resize((round(icon.width * scale), round(icon.height * scale)), Image.LANCZOS)
        sheet.alpha_composite(icon, (left + (size - icon.width) // 2, top + (size - icon.height) // 2))
        sheet.alpha_composite(texture.resize((size, size), Image.NEAREST), (left + size + 4, top))
        sheet.alpha_composite(texture.resize((32, 32), Image.NEAREST), (left + size * 2 + 14, top + size // 2 - 16))
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="replace the textures, even those retouched by hand")
    parser.add_argument("--preview", help="a picture of each Dofus icon beside its texture, 12 times bigger")
    args = parser.parse_args()
    textures = []
    for name, item, grid, colors in ICONS:
        path = TEXTURES / "drop" / f"{name}.png"
        if args.force or not path.exists():
            draw(grid, colors).save(path)
            print("drew", path)
        write_json(ASSETS / "models/item" / f"{name}.json",
                   {"parent": "item/generated", "textures": {"layer0": f"dofuscraft:item/drop/{name}"}})
        write_json(ASSETS / "items" / f"{name}.json",
                   {"model": {"type": "minecraft:model", "model": f"dofuscraft:item/{name}"}})
        textures.append((name, item, Image.open(path).convert("RGBA")))
    if args.preview:
        preview(textures, args.preview)


if __name__ == "__main__":
    main()
