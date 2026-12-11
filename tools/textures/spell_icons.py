"""
Pixel art icons of the spell items, after the official Dofus 3 icons (Content/Picto/Spells/spell_assets_2x.bundle),
in the style of textures/item/spell/hand.png: the frame and the disc of that icon, the symbol of the spell on it. And
the sword of the Iop, held while casting his spells, and the bomb, the detonator and the blunderbuss of the Rogue, the
clock hand of the Xélor.

Run with: python tools/textures/spell_icons.py (needs Pillow). Change the grids or the colors and run it again.
"""
from pathlib import Path

from PIL import Image

OUTPUT = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures/item/spell"

# frame and disc of hand.png: a border, b c frame, d rim in shadow, e g i disc from the lit side to the pale side,
# h lit rim
FRAME = [
    ".aaaaaaaaaaaaaa.",
    "abbbccddddccbbba",
    "abccddeeeedfccba",
    "abcdeeeeeeeedcba",
    "acdeeeeeeeeeedca",
    "acdeegggeeeeedca",
    "adggggggggeeeeda",
    "adgggggggggeeeda",
    "ahiigggggggeeeha",
    "ahiiiiggggggeeha",
    "achiiiiiggggghca",
    "achiiiiiiiiiihca",
    "abchiiiiiiiihcba",
    "abcchhiiiihhccba",
    "abbbcchhhhccbbba",
    ".aaaaaaaaaaaaaa.",
]

# Flèche de Recul: an arrow hitting a figure, which slides back (S figure, T its shaded side, A arrow, F its feathers,
# M lines of its slide). Centered on the disc like the needle of hand.png, the arrow one pixel longer to its left:
# shorter, its head reads as a cross.
RETREAT_ARROW = [
    "................",
    "................",
    "................",
    "................",
    "..........ST....",
    "..........ST....",
    "......MM........",
    ".....A...SSST...",
    "..F..AA..SSST...",
    "..AAAAAA.SSST...",
    "..F..AA..SSST...",
    ".....A...S..T...",
    "......MM........",
    "................",
    "................",
    "................",
]

# Flèche Cinglante: an arrow hitting a leg at its ankle, sparks flying (S leg, T its shaded side, B the boot, A arrow,
# F its feathers, Z sparks): the leg of the Dofus icon, the movement points it takes away.
LASHING_ARROW = [
    "................",
    "................",
    "................",
    "...F......ST....",
    "...AF.....ST....",
    "..FFA....ST.....",
    ".....A...ST.....",
    "......A..ST.....",
    ".......AAST.....",
    "...Z..AAAST.....",
    "..Z.Z..BBBT.....",
    "...Z.BBBBBB.....",
    "................",
    "................",
    "................",
    "................",
]

# the fire palette of hand.png turned to the green of the Air spells: same values, a frame of one saturated color
# barely darker on its border, a soft gradient on the disc from mint to cream, the symbol in the colors of the frame
GREEN = {
    "a": "#4e8510", "b": "#59990f", "c": "#62a811", "d": "#2a5404", "f": "#2b5704",
    "e": "#bbf5a6", "g": "#d2f7b2", "i": "#f1fac3", "h": "#c1eb83",
    "S": "#62a811", "T": "#59990f", "A": "#2a5404", "F": "#4e8510", "M": "#a0d36a", "B": "#2a5404", "Z": "#4e8510",
}

# Pression: the sword of the Iop, point up, the pressure around it (S blade, T its shaded side, G guard, H grip,
# W the waves)
PRESSURE = [
    "................",
    "................",
    "................",
    ".......ST.......",
    ".......ST.......",
    ".....W.ST.W.....",
    "....W..ST..W....",
    "....W..ST..W....",
    "....W..ST..W....",
    ".....W.ST.W.....",
    ".....GGGGGG.....",
    ".......HH.......",
    ".......HH.......",
    "................",
    "................",
    "................",
]

# Concentration: two fists knuckles to knuckles (S fist, T its shaded side, K the gaps between the fingers)
CONCENTRATION = [
    "................",
    "................",
    "................",
    "................",
    "....SS....SS....",
    "...SSST..TSSS...",
    "...SSKK..KKSS...",
    "...SSST..TSSS...",
    "...SSKK..KKSS...",
    "...SSST..TSSS...",
    "....TT....TT....",
    "....SS....SS....",
    "................",
    "................",
    "................",
    "................",
]

# Bond: a figure leaping up to the right (S), the lines of its leap behind it (M)
JUMP = [
    "................",
    "................",
    "................",
    "...........SS...",
    "...........SS...",
    "..........S..S..",
    "..MMMM..SSSSS...",
    "........SS......",
    "..MMM..SS.......",
    "......SSS.......",
    ".....S...S......",
    "...SS.....S.....",
    "..........SS....",
    "................",
    "................",
    "................",
]

# the same turned to the brown of the Earth spells, the frame of the Dofus icons of Pression and Concentration
EARTH = {
    "a": "#6b3f1c", "b": "#7b4a22", "c": "#895428", "d": "#40230b", "f": "#41240c",
    "e": "#e9c494", "g": "#f0d5ad", "i": "#f7e9cc", "h": "#deb173",
    "S": "#895428", "T": "#6b3f1c", "K": "#40230b", "W": "#a06c3a", "G": "#40230b", "H": "#6b3f1c",
}
# and to the gold of the spells of no element, like the icon of Bond
GOLD = {
    "a": "#8f6a0c", "b": "#a07812", "c": "#b08716", "d": "#5c4205", "f": "#5d4306",
    "e": "#fae29a", "g": "#fcebbb", "i": "#fdf6da", "h": "#f3d372",
    "S": "#7a5a08", "M": "#d0a43a",
}

# the Rogue, after the Dofus icons of his spells: on the red frame of the Fire spells, the pink disc of hand.png
FIRE = {
    "a": "#912501", "b": "#a32c00", "c": "#af2e00", "d": "#571500", "f": "#581600",
    "e": "#fc878f", "g": "#fba89f", "i": "#f9d0b4", "h": "#f69e7b",
    "S": "#8f2200", "T": "#5c1400", "H": "#c8482a", "F": "#5c1400", "Y": "#ffd23a", "Z": "#fff0a0",
}
# Explobombe: a bomb, its fuse sparkling (S bomb, T its shaded side, H its shine, F fuse, Y spark)
EXPLOBOMB = [
    "................",
    "................",
    "................",
    "..........Y.....",
    ".........Y.Y....",
    "..........F.....",
    ".........F......",
    "......SSF.......",
    ".....SSSST......",
    "....SHSSSST.....",
    "....HSSSSST.....",
    "....SSSSSST.....",
    ".....SSSST......",
    "......TTT.......",
    "................",
    "................",
]
# Pulsar: a shell flying right, sparks around it (S shell, T its shaded side, H its shine, Z sparks)
PULSAR = [
    "................",
    "................",
    "................",
    "................",
    "...........Z....",
    "...SSSSSS...Z...",
    "...HSSSSSSS.....",
    "...HSSSSSSSS....",
    "...SSSSSSST.....",
    "...TTTTTT...Z...",
    "...........Z....",
    "....T..T........",
    "................",
    "................",
    "................",
    "................",
]
# Détonateur, on the gold of the spells of no element: a box, its handle on top, a skull on it (S box, M its top, K the
# skull)
DETONATOR = [
    "................",
    "................",
    "................",
    "....SSSSSSSS....",
    ".......SS.......",
    ".......SS.......",
    "....MMMMMMMM....",
    "....SSSSSSSS....",
    "....SSKKKSSS....",
    "....SSKSKSSS....",
    "....SSSKSSSS....",
    "....SSSSSSSS....",
    "................",
    "................",
    "................",
    "................",
]
# Botte: a boot kicking, a star where it hits (S boot, M star)
KICK = [
    "................",
    "................",
    "................",
    "............M...",
    "......SS...MMM..",
    "......SS....M...",
    "......SS........",
    "......SS........",
    "......SSS.......",
    "......SSSSSS....",
    ".....SSSSSSSS...",
    ".....SSSSSSSS...",
    "................",
    "................",
    "................",
    "................",
]
GOLD_SKULL = dict(GOLD, K="#5c4205")

# the Xélor, after the Dofus icons of his spells: on the teal frame of the Water spells, a disc from sky blue to mint
WATER = {
    "a": "#2c6474", "b": "#3a7888", "c": "#478a9a", "d": "#23384a", "f": "#24394b",
    "e": "#86ccff", "g": "#a4e0f4", "i": "#bcf6de", "h": "#d2e9f4",
    "S": "#2b5c6c", "T": "#1b4050", "M": "#4f93a6",
}
# Gelure: a figure caught between two shards of ice on the ground (S figure, T the ice and the ground)
FROSTBITE = [
    "................",
    "................",
    "................",
    ".......SS.......",
    ".......SS.......",
    "................",
    "....SSSSSSSS....",
    ".......SS.......",
    ".....T.SS.T.....",
    "....TT.SS.TT....",
    "...TTT.SS.TTT...",
    "...TTT.SS.TTT...",
    "....TTTTTTTT....",
    "................",
    "................",
    "................",
]
# Ralentissement: a foot over a wave (S the leg and the foot, T its shaded side, W the wave)
SLOW_DOWN = [
    "................",
    "................",
    "................",
    "........SST.....",
    "........SST.....",
    "........SST.....",
    ".......SSST.....",
    ".....SSSSSST....",
    "...SSSSSSSST....",
    "...TTTTT.TTT....",
    "...........T....",
    "....TT...TTT....",
    "....TTTTTTT.....",
    ".......TT.......",
    "................",
    "................",
]
# Pétrification: a figure caught in an hourglass (S the hourglass, T the figure)
PETRIFICATION = [
    "................",
    "................",
    "................",
    "....SSSSSSSS....",
    ".....S....S.....",
    ".....S.TT.S.....",
    "......STTS......",
    ".....TTTTTT.....",
    ".......TT.......",
    "......STTS......",
    ".....S.TT.S.....",
    ".....S.TT.S.....",
    "....SSSSSSSS....",
    "................",
    "................",
    "................",
]
# Téléportation, on the gold of the spells of no element: a figure half here, half there: dark on the light side, light
# on the dark one (S dark, D the dark side, L light)
TELEPORTATION = [
    "................",
    "................",
    "......DD........",
    "....DDDLS.......",
    "...DDDLLSS......",
    "...DDDDLS.......",
    "..DDDDDD........",
    "..DLLLLLSSSSS...",
    "..DDDDLLSS......",
    "..DDDDLLSS......",
    "...DDDLLSS......",
    "...DDDLD.S......",
    "....DDLD.S......",
    "......DD........",
    "................",
    "................",
]
GOLD_SPLIT = dict(GOLD, S="#5c4205", D="#7a5a08", L="#f3d372")

# what the Xélor holds while casting his spells: a hand of a clock, its point up, held like a sword: h s d its steel, lit,
# plain and shaded, an openwork lozenge at its point like the one of the hourglass of Ralentissement (FX 8105), g G the
# gold of its eye (where the clock holds it) and of its collar
CLOCK_HAND = [
    "..............hs",
    ".............hsd",
    "..........hhhsd.",
    ".........hh..sd.",
    "........hh...sd.",
    "........h...ssd.",
    "........hh.ssd..",
    ".........gssd...",
    "........gGdd....",
    ".......hsG......",
    "......hsd.......",
    "..ggghsd........",
    ".gG.Gs..........",
    ".g..Gg..........",
    ".gGGg...........",
    "gG..............",
]
CLOCK_HAND_COLORS = {"h": "#f4f8ff", "s": "#b9c6d8", "d": "#6b7a92", "g": "#f2c14a", "G": "#a8761a"}

# what the Rogue holds while casting his spells, after his animations in Dofus 3 (AnimAttaque1300, 1305, 1311, 1302),
# drawn like items held in the hand: his bomb (rogue_bomb.png: O orange, Y yellow, K its dark spots and bottom, C cap,
# F fuse, x spark), his detonator (detonator.png: H handle, P its rod, B top, W box, D its shaded side, Y the skull, K
# its eyes), his blunderbuss (blunderbuss.png, held like a tool, its mouth up: G gold, D its shade, R its red mouth, K
# inside it, W wooden grip, T trigger)
ROGUE_BOMB = [
    "................",
    "..........Y.....",
    ".........YxY....",
    "..........F.....",
    ".........F......",
    "........F.......",
    ".......CC.......",
    ".....OOOOOO.....",
    "....OOOOOOOO....",
    "...OOKKYYKKOO...",
    "...YYKKYYKKYY...",
    "...YYYYKKYYYY...",
    "...KYYYYYYYYK...",
    "....KKYYYYKK....",
    ".....KKKKKK.....",
    "................",
]
ROGUE_BOMB_COLORS = {"O": "#ff9a00", "Y": "#ffcc00", "K": "#2e2e31", "C": "#4a4a4e", "F": "#9a6630", "x": "#fffbe0"}
DETONATOR_HELD = [
    "................",
    "................",
    "................",
    "...HHHHHHHH.....",
    ".......P........",
    ".......P........",
    "..BBBBBBBBBB....",
    "..WWWWWWWWWD....",
    "..WWWYYYWWWD....",
    "..WWYKYKYWWD....",
    "..WWWYYYWWWD....",
    "..WWWYWYWWWD....",
    "..WWWWWWWWWD....",
    "...DDDDDDDDD....",
    "................",
    "................",
]
DETONATOR_HELD_COLORS = {"H": "#5a5a5e", "P": "#8a6a40", "B": "#8a6a48", "W": "#6e5238", "D": "#4a3624",
                         "Y": "#ffb000", "K": "#3a2a10"}
BLUNDERBUSS = [
    "................",
    ".............RR.",
    "............RKKR",
    "...........GRKR.",
    "..........GGDR..",
    ".........GGD....",
    "........GGD.....",
    ".......GGD......",
    "......GGD.......",
    ".....GGD........",
    "....GGGD........",
    "...WWGD.T.......",
    "..WWW..TT.......",
    ".WWW............",
    ".WW.............",
    "................",
]
BLUNDERBUSS_COLORS = {"G": "#e0a020", "D": "#a87010", "R": "#c02818", "K": "#401008", "W": "#6a4020", "T": "#3a3a3c"}

# the sword of the Iop held while casting his spells (iop_sword.png), after its sprite in Dofus 3, drawn like the
# swords of Minecraft but half as long again, on a canvas twice as wide drawn twice as big (its pixels as big as theirs,
# where the hand holds them in the middle of it): L l M D O its leaf shaped blade from its lit edge to its shaded one,
# G g its guard curled up, h H its grip, P p its pommel
IOP_SWORD = [
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "...........................M....",
    ".........................LM.....",
    "......................LLlMD.....",
    ".....................LllMD......",
    "....................LllMDO......",
    "...................LllMMDO......",
    "..................LllMMDO.......",
    ".................LLlMMDO........",
    "................LLlMMDO.........",
    ".............GG.LlMDDO..........",
    "............Gg.LlMDDO...........",
    ".............GglMDDO............",
    "..............GgDO..............",
    ".............hHGg.G.............",
    "............hHH.GgG.............",
    "...........hHH...G..............",
    "..........hHH...................",
    "........PhHH....................",
    "........PPH.....................",
    ".........pp.....................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
]
IOP_SWORD_COLORS = {
    "L": "#efeedb", "l": "#d6d3b3", "M": "#c2bd96", "D": "#a19b76", "O": "#7b7558",
    "g": "#9a9893", "G": "#3b3a38", "h": "#7a6450", "H": "#5e4b3a", "P": "#8d8b85", "p": "#5f5d58",
}


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def sprite(grid, palette):
    size = len(grid)
    assert all(len(row) == size for row in grid)
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for y in range(size):
        for x in range(size):
            if grid[y][x] != ".":
                image.putpixel((x, y), rgb(palette[grid[y][x]]))
    return image


def icon(symbol, palette):
    assert all(len(row) == 16 for row in FRAME + symbol) and len(FRAME) == len(symbol) == 16
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(16):
        for x in range(16):
            key = symbol[y][x] if symbol[y][x] != "." else FRAME[y][x]
            if key != ".":
                image.putpixel((x, y), rgb(palette[key]))
    return image


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    # retreat_arrow.png, lashing_arrow.png and iop_sword.png were retouched by hand after being drawn from RETREAT_ARROW,
    # LASHING_ARROW and IOP_SWORD: not written again
    for name, symbol, palette in (("pressure", PRESSURE, EARTH),
                                  ("concentration", CONCENTRATION, EARTH), ("jump", JUMP, GOLD),
                                  ("explobomb", EXPLOBOMB, FIRE), ("pulsar", PULSAR, FIRE), ("detonator", DETONATOR, GOLD_SKULL),
                                  ("kick", KICK, GOLD), ("frostbite", FROSTBITE, WATER), ("slow_down", SLOW_DOWN, WATER),
                                  ("petrification", PETRIFICATION, WATER), ("teleportation", TELEPORTATION, GOLD_SPLIT)):
        icon(symbol, palette).save(OUTPUT / f"{name}.png")
        print("wrote", OUTPUT / f"{name}.png")
    for name, grid, palette in (("rogue_bomb", ROGUE_BOMB, ROGUE_BOMB_COLORS),
                                ("detonator_held", DETONATOR_HELD, DETONATOR_HELD_COLORS),
                                ("blunderbuss", BLUNDERBUSS, BLUNDERBUSS_COLORS), ("clock_hand", CLOCK_HAND, CLOCK_HAND_COLORS)):
        sprite(grid, palette).save(OUTPUT / f"{name}.png")
        print("wrote", OUTPUT / f"{name}.png")
