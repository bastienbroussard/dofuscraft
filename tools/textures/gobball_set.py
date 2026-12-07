"""
Pixel art icons of the gobball set (Panoplie du Bouftou), of the crafting materials made of the gobball drops, and of
the plants of the gobball zone, in the 16x16 style of gobball_drops.py: a darker shade of the color for the outline, a
few tones lit from the top left. The set pieces and the nettle are drawn after their Dofus 3 icons
(E:/Desktop/dofus-tools/objets/icones/<itemId>.png, see tools/items/dofus_items.py), the rest after nothing.

Writes, without replacing a texture that exists (unless --force):
- textures/item/equipment/: gobball_hat, gobball_cape, gobball_ring, gobball_boots, gobball_amulet, gobball_belt,
  gobball_hammer (drawn diagonally, like the Minecraft tools), gobball_shield;
- textures/item/fusion/: gobball_cloth (cream wool woven with nettle fibre), gobball_felt (cream and brown wool
  fulled together), molded_gobbly_horn (the blue horn pressed into a flat plaque);
- textures/item/resource/nettle: a sprig of nettle;
- textures/block/: nettle (a cross-model plant), ash_sapling, chestnut_sapling.

Run with: python tools/textures/gobball_set.py [--force] [--preview <file>]. Needs Pillow.
Change the grids or the colors and run it again with --force.
"""
import argparse
from pathlib import Path

from PIL import Image

TEXTURES = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures"
DOFUS_ICONS = Path("E:/Desktop/dofus-tools/objets/icones")


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


# o outline, d m l h from the shade to the light
# the wool and the horn of gobball_drops.py (copied: that script is not importable when run with python -I)
CREAM = {"o": "#6e5636", "d": "#a88f62", "m": "#cdb98a", "l": "#e6d8b0", "h": "#fbf5e2"}
BLUE = {"o": "#173e7a", "d": "#2563b8", "m": "#3d8be0", "l": "#74b8f2", "h": "#c2e6fd"}
# the horns of the set, O D M L H: the steel blue of the set's icons, greyer than the raw horn
STEEL = {"O": "#233a4f", "D": "#395c78", "M": "#53809f", "L": "#7eaac4", "H": "#bbdbe6"}
# x the stitched eyes of the hat, K the inside of the boots, S their soles
STITCH = {"x": "#4b3b28"}
HOLE = {"K": "#161c22", "S": "#30373d"}
# the cord of the amulet: c its shade, C its light
CORD = {"c": "#5e4318", "C": "#a5772c"}
# the belt: wool (CREAM) on its gold band G y, s S w its silver horns, its inside of horn (STEEL), b B its buckle
BELT_COLORS = dict(CREAM, **STEEL, G="#b39a62", y="#d6c48f", s="#9d9b92", S="#d0cfc8", w="#f8f7f2", b="#8a4a0c",
                   B="#e3961e")
# the hammer: a stone head (o d m l h, greenish grey-beige) with a blue gem and blue swirls (STEEL), a stone shaft
# (u l t), its grip wrapped in wool (CREAM, as p q r) and blue bands
STONE = {"o": "#3a382c", "d": "#625e49", "m": "#87826f", "l": "#aca78f", "h": "#dddac3"}
HAMMER_COLORS = dict(STONE, **STEEL, p="#6e5636", q="#cdb98a", r="#fbf5e2", t="#4a4a3a", u="#6e6f57")
# t threads of nettle fibre in the cloth, T their shade
CLOTH_COLORS = dict(CREAM, t="#7f8c6c", T="#5f6b50")
# the felt, an oatmeal grey-beige
FELT = {"o": "#554c3f", "d": "#857b69", "m": "#a59b87", "l": "#bfb6a2", "h": "#d6cfbd"}
# the nettle of the Dofus icon, w W its small flowers
NETTLE_ITEM = {"o": "#2a4514", "d": "#457022", "m": "#5f912b", "l": "#86bd3c", "h": "#b5e06a", "w": "#eef8c0",
               "W": "#bfd68a"}
# the nettle block, darker and bluer than the grass
NETTLE_BLOCK = {"o": "#18301f", "d": "#264b31", "m": "#356440", "l": "#4b8257", "h": "#6ea377"}
ASH = {"o": "#4f7a2a", "m": "#6f9c3a", "l": "#93bf55", "h": "#b8d97a", "a": "#5a5145", "b": "#7d7466",
       "c": "#a39a88"}
CHESTNUT = {"o": "#2f5222", "m": "#45702e", "l": "#5f8f3c", "h": "#80ad55", "a": "#3e2a1c", "b": "#5c3f29",
            "c": "#7d5a3c"}

# a fluffy wool cap, the left horn curled down, the right one up, the two stitched eyes of a gobball
HAT = [
    "...........OO...",
    "..........OHLO..",
    "......oooo.OLMO.",
    "....oohhhhooOLDO",
    "..OOohhlhhlhoMDO",
    ".OLLOhlhhhhlhoDO",
    "OLMDohhhhhhhlhlo",
    "OLMDhxhxhhxhxlmo",
    "OMDDhhxhhhhxhlmo",
    ".OMDhxhxhlxhxlmo",
    ".OMDohhhllhllmmo",
    "..OMDolhlllmlmdo",
    "...OOommdlmmmddo",
    "....odmmddmdddo.",
    ".....oddoodddo..",
    "......oo..ooo...",
]

# a fluffy wool mantle, clasped by two horn tips
CAPE = [
    ".oo.oo..........",
    "ohhohho.........",
    "ohhhhhho........",
    ".ohhlhhho.......",
    ".ohhhhlhho......",
    "..ohlhhhhlo.....",
    "..ohhhhlllo.....",
    "..ohllhllllo....",
    "...ohlllmllmo...",
    "...ollmllmmmoOO.",
    "...olmmlmmmdoLDO",
    "....olmdmmmddOO.",
    "....ommdmmdmddo.",
    ".....oddmdddddo.",
    "......ooOLDOooo.",
    ".........OO.....",
]

# a ring of horn, a horn crescent curled up at both ends on top of it
RING = [
    ".OO.........OOO.",
    "OHLO.......OHLMO",
    "OLMO......OLLMDO",
    ".OLMO....OLLMDO.",
    ".OLMMOOOOLLMMDO.",
    "..OLLLLLLLMMDO..",
    "..OOMMMMMMDDO...",
    ".OLODDDDDDOO....",
    "OLHO....OLDO....",
    "OLHO.....OMDO...",
    "OHLO.....OMDO...",
    "OLLO.....OMDO...",
    "OLMO.....OMDO...",
    ".OLMO...OMDO....",
    "..OLMMMMMDO.....",
    "...OOOOOOO......",
]

# two boots of horn, a band of wool striped with blue around them
BOOTS = [
    "................",
    "...OOOO..OOOO...",
    "..OLKKDOOLKKDO..",
    "..OMLLDOOMLLDO..",
    ".ohhlhmoohhlhmo.",
    ".olhlmdoolhlmdo.",
    "..ODMMDOODMMDO..",
    ".ohhlhmoohhlhmo.",
    ".odmmmdoodmmmdo.",
    "..OLMMDOOLMMDO..",
    ".OLMMMDOOLMMMDO.",
    "OLLMMMDOOLMMMMDO",
    "OLMMMDDOODMMMMDO",
    "OSSSSSSOOSSSSSSO",
    ".OOOOOO..OOOOOO.",
    "................",
]

# a cord knotted at the top, a horn tooth hung from it
AMULET = [
    "..c......c......",
    "...c....c.......",
    "....cCCc........",
    "...C....c.......",
    "..C......c......",
    "..C.......c.....",
    "...C......c.....",
    "....C....c......",
    ".....cOOOOc.....",
    ".....OLMMDO.....",
    ".....OLMMDO.....",
    ".....OHLMDO...O.",
    "......OHLMDO.OLO",
    ".......OLMMMDLDO",
    "........OODDDDO.",
    "..........OOOO..",
]

# a belt seen from above at an angle: wool on its gold band, its inside of horn, silver horns on its front, its buckle
BELT = [
    "................",
    "..o.oo..........",
    ".ohohhoo........",
    "ohhyyyhhoo......",
    "ohyGGGyyhhoo....",
    "oyGDDDDGGyyhho..",
    "OwGDMMMDDGGyyho.",
    "OwwSDwwDDDDDGyho",
    ".OSSswSSDwwDDGyo",
    "..OssSSswSSSDGyo",
    "...OOssSswSSsGyo",
    ".....OOssSSsBbBo",
    ".......OOOssBBBo",
    "..........OOBbbo",
    "............ooo.",
    "................",
]

# a stone hammer, drawn like the Minecraft tools: its head with a blue gem and swirls, its handle wrapped in wool
HAMMER = [
    "................",
    ".......oo.......",
    "......ohho......",
    ".....ohhhlo.....",
    ".....ohDmllo....",
    "......odmHllo...",
    ".......odMmllo..",
    ".......uodmmmmo.",
    "......ultodmDmo.",
    ".....ult..oddo..",
    "....MLD....oo...",
    "...qrp..........",
    "..MLD...........",
    ".qrp............",
    "qrp.............",
    "pp..............",
]

# a shield of wool, two horns on its sides
SHIELD = [
    ".OO.............",
    "OLMO.oooo.ooo...",
    "OLDOohhhhohhho..",
    "OMDohhhhhhhhhOO.",
    ".ODohhlhhhhhOLMO",
    ".OOhhhhhhhhhlLDO",
    "..ohhlhhhhhhlMDO",
    "..ohhhhhhhhllMDO",
    "..ohhhlhhhlllODO",
    "..ohlllhllllmOO.",
    "...olllllllmmo..",
    "...ollllmllmdo..",
    "....olmmlmmmdo..",
    ".....ommmmddo...",
    "......oddddo....",
    ".......oooo.....",
]

# a folded bolt of wool cloth, two threads of nettle fibre woven along it
CLOTH = [
    "................",
    "................",
    "................",
    "......oooooooooo",
    ".....ohlhtlhhtlo",
    "....ohlhtlhhtlmo",
    "...ohlhtlhhtllmo",
    "..ohlhtlhhtlllmo",
    ".ohlhtlhhtlllmdo",
    "ohhlhtlhhtllomdo",
    "odmmmTmmmTmdodo.",
    "ohllltllltllodo.",
    "odmmmTmmmTmdoo..",
    ".oooooooooooo...",
    "................",
    "................",
]

# a thick roll of felt, its rolled end turned to the left
FELT_ROLL = [
    "................",
    "................",
    "................",
    "..oooooooooooo..",
    ".ohhllohhhhhhho.",
    "ohdddlmolllllllo",
    "odlllddolllllllo",
    "odldmldolllllllo",
    "odlmddmommmmmmmo",
    "omdmmdmommmmmmmo",
    ".omddmodddddddo.",
    "..oooooooooooo..",
    "................",
    "................",
    "................",
    "................",
]

# the gobbly horn heated and pressed into a flat plaque, polished
MOLDED_HORN = [
    "................",
    "................",
    "................",
    "................",
    "......ooooooooo.",
    ".....omllmmmhmdo",
    "....omlmmmmhlmdo",
    "...omlmmmmhlmmdo",
    "..omlmmmmhlmmmdo",
    ".omlmmmmhlmmmdo.",
    "omlmmmmhlmmmmdo.",
    "oddddddddddddo..",
    ".oooooooooooo...",
    "................",
    "................",
    "................",
]

# a sprig of nettle: serrated leaves, a few small flowers
NETTLE_SPRIG = [
    ".............oo.",
    "..........o.ohho",
    ".........ohohldo",
    "........ohhllddo",
    ".o.....ohhlldmoo",
    "oho...ohllldmmo.",
    "ohlo.ohhlldmdo..",
    "ohllohlllmmdoo..",
    ".ohlmhldmmdoho..",
    "..odlmdmmdhlllo.",
    "...owWmdmllllmoo",
    "..owWwWddmmmddo.",
    "...oWdoddomddo..",
    "..oddo.ooodoo...",
    ".oddo.....o.....",
    "..oo............",
]

# the nettle as a plant: upright stems, serrated leaves in pairs
NETTLE_PLANT = [
    "........l.......",
    ".......lhl......",
    "......hlmll.....",
    "......lmdmml....",
    "...h...ddd......",
    "..hl....m....l..",
    "..hll...m..lhl..",
    ".hlmmd..m.mmlml.",
    "h..ddmmdmdmmd...",
    ".hl.m.d.m.d.ml..",
    "hlmlm...m...lhl.",
    ".dmmdm..d..mlmml",
    "...ldmm.d.mmmld.",
    "....dmmdddmmdd..",
    "....dd.dod.d....",
    "....o...o.......",
]

# a young ash: a thin grey stem, leaves of small paired leaflets
ASH_SAPLING = [
    ".......h........",
    ".......l........",
    ".....hloll......",
    "hl...lmomm...lh.",
    "mo.h...o...h.om.",
    "..ol.hloll.lo...",
    ".lmo.lmomm.oml..",
    "....ol.o.lo.....",
    "...lmo.b.oml....",
    "......obo.......",
    "...h.h.b.h.h....",
    "...l.l.c.l.l....",
    ".l.ooooboooo.l..",
    "hoom.m.bam.mooh.",
    ".m.l.l.cal.l.m..",
    "......bba.......",
]

# a young chestnut: a sturdier dark stem, long saw-toothed leaves
CHESTNUT_SAPLING = [
    ".......h........",
    "......hl......h.",
    ".......lm...hlm.",
    "..h...hlm...lm..",
    ".hlm...lm.hlm...",
    "..lmo..mo.lm....",
    "...lmh.bamo.h.h.",
    "....lm.ba.hllllh",
    ".....omcomlmmmo.",
    "..h.h..bao......",
    "hlllllhba...h.h.",
    ".ommmlmoa.hllllh",
    ".......bomlmmmo.",
    ".......bao......",
    ".......ca.......",
    "......bbaa......",
]

# name, folder, grid, colors, the Dofus item it is drawn after (None: after nothing)
ICONS = [
    ("gobball_hat", "item/equipment", HAT, dict(CREAM, **STEEL, **STITCH), 2411),
    ("gobball_cape", "item/equipment", CAPE, dict(CREAM, **STEEL), 2414),
    ("gobball_ring", "item/equipment", RING, STEEL, 2419),
    ("gobball_boots", "item/equipment", BOOTS, dict(CREAM, **STEEL, **HOLE), 2422),
    ("gobball_amulet", "item/equipment", AMULET, dict(STEEL, **CORD), 2425),
    ("gobball_belt", "item/equipment", BELT, BELT_COLORS, 2428),
    ("gobball_hammer", "item/equipment", HAMMER, HAMMER_COLORS, 2416),
    ("gobball_shield", "item/equipment", SHIELD, dict(CREAM, **STEEL), 18666),
    ("gobball_cloth", "item/fusion", CLOTH, CLOTH_COLORS, None),
    ("gobball_felt", "item/fusion", FELT_ROLL, FELT, None),
    ("molded_gobbly_horn", "item/fusion", MOLDED_HORN, BLUE, None),
    ("nettle", "item/resource", NETTLE_SPRIG, NETTLE_ITEM, 421),
    ("nettle", "block", NETTLE_PLANT, NETTLE_BLOCK, 421),
    ("ash_sapling", "block", ASH_SAPLING, ASH, None),
    ("chestnut_sapling", "block", CHESTNUT_SAPLING, CHESTNUT, None),
]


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
    parser.add_argument("--force", action="store_true", help="replace the textures, even those retouched by hand")
    parser.add_argument("--preview", help="a picture of each Dofus icon next to its texture, 8 times bigger, and of "
                                          "the texture at its size and twice it on an inventory slot")
    args = parser.parse_args()
    cell, columns = 128, 3
    entry = cell * 2 + 48
    rows = (len(ICONS) + columns - 1) // columns
    sheet = Image.new("RGBA", (entry * columns, cell * rows), (60, 60, 60, 255))
    for index, (name, folder, grid, colors, dofus) in enumerate(ICONS):
        path = TEXTURES / folder / f"{name}.png"
        if args.force or not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            draw(grid, colors).save(path)
            print("drew", path)
        if args.preview:
            left, top = (index % columns) * entry, (index // columns) * cell
            if dofus is not None and (DOFUS_ICONS / f"{dofus}.png").exists():
                icon = Image.open(DOFUS_ICONS / f"{dofus}.png").convert("RGBA")
                icon = icon.crop(icon.getbbox())
                scale = cell / max(icon.size)
                sheet.alpha_composite(icon.resize((round(icon.width * scale), round(icon.height * scale)),
                                                  Image.LANCZOS), (left, top))
            texture = Image.open(path).convert("RGBA")
            sheet.alpha_composite(texture.resize((cell, cell), Image.NEAREST), (left + cell, top))
            # the texture as in the inventory: at its size and twice it, on the grey of a slot
            slot = Image.new("RGBA", (36, 54), (139, 139, 139, 255))
            slot.alpha_composite(texture, (10, 2))
            slot.alpha_composite(texture.resize((32, 32), Image.NEAREST), (2, 20))
            sheet.alpha_composite(slot, (left + cell * 2 + 6, top + 4))
    if args.preview:
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
