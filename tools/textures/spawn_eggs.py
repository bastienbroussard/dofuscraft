"""
The spawn eggs of the mobs of Dofus, in the creative tab of the spawn eggs (see DofusSpawnEggs): an egg of the shape
of the vanilla ones of 26.x, in the colors of its mob (taken from its texture), with what tells it apart, like the
vanilla eggs show their mob: the wool, face and horns of a gobball (the crown of the royal one, the war paint of the
chief), the beak and tuft of a piwi, the eyes and fin of a snapper, the flower of a field plant, the shell, antennae
and weapon of a Vilinsekt (a toothpick, a match, a pencil, fists, a cotton bud; the dust bunny its eyes), the quills of
the Prespic, the crest of leaves, tusks and red snout of the Sanglier, the long ears, glowing eyes and fangs of the
Milimulou, the spiral tail and sly eyes of the Écurouille.

Writes, in src/client/resources/assets/dofuscraft:
- textures/item/spawn_egg/<mob>_spawn_egg.png (16 x 16);
- models/item/<mob>_spawn_egg.json and items/<mob>_spawn_egg.json.

Run from anywhere: python tools/textures/spawn_eggs.py [--preview out.png]. Needs Pillow.
"""
import argparse
import json
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft"
TEXTURES = ASSETS / "textures/item/spawn_egg"

# the egg: its rows from the top, each this wide, centered on x = 8 (like the vanilla eggs: 10 wide, 13 high)
ROWS = {2: 4, 3: 6, 4: 6, 5: 8, 6: 8, 7: 10, 8: 10, 9: 10, 10: 10, 11: 10, 12: 10, 13: 8, 14: 6}
BLACK = (28, 24, 26)
WHITE = (246, 244, 236)
ORANGE = (248, 152, 8)


def rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def scale(color, f):
    return tuple(max(0, min(255, round(c * f))) for c in color)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class Egg:
    def __init__(self):
        self.px = {}

    @staticmethod
    def inside(x, y):
        w = ROWS.get(y)
        return w is not None and 8 - w // 2 <= x <= 8 + w // 2 - 1

    def fill(self, base, light=None, dark=None):
        """The egg in its color, lit from the top left, darker toward the bottom right, outlined."""
        light = light or scale(base, 1.18)
        dark = dark or scale(base, 0.72)
        for y in ROWS:
            for x in range(16):
                if self.inside(x, y):
                    lit = -(x - 7.5) / 5 - (y - 8) / 6.5
                    self.px[x, y] = light if lit > 0.75 else dark if lit < -0.8 else base
        self.outline = scale(dark, 0.7)

    def where(self, predicate, color):
        for (x, y) in list(self.px):
            if self.inside(x, y) and predicate(x, y):
                self.px[x, y] = color

    def put(self, points, color, mirror=False):
        for x, y in points:
            self.px[x, y] = color
            if mirror:
                self.px[15 - x, y] = color

    def stamp(self, rows, colors, top=0):
        """Rows of 16 characters from this height, each one of these colors ("." what is under)."""
        for y, row in enumerate(rows, top):
            for x, char in enumerate(row):
                if char != ".":
                    self.px[x, y] = rgb(colors[char])

    def image(self):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for (x, y), color in self.px.items():
            img.putpixel((x, y), color + (255,))
        # the edge of the egg darker, where it meets the outside (what sticks out keeps its own colors)
        for (x, y) in self.px:
            if self.inside(x, y) and any(not self.inside(x + dx, y + dy) and (x + dx, y + dy) not in self.px
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                img.putpixel((x, y), self.outline + (255,))
        return img


# --- the gobball family: wool, a face, horns -------------------------------------------------------------------------

def gobball(wool, face, horn, *, horns="curl", crown=False, paint=False, eyes=BLACK):
    e = Egg()
    e.fill(rgb(wool))
    w = rgb(wool)
    # curls of wool
    e.where(lambda x, y: (x + 2 * y) % 5 == 0 and y < 12, scale(w, 1.1))
    e.where(lambda x, y: (3 * x + y) % 7 == 0 and y < 12, scale(w, 0.85))
    f = rgb(face)
    e.put([(x, y) for x in range(6, 10) for y in range(9, 13)], f)
    e.put([(6, 13), (7, 13), (8, 13), (9, 13)], scale(f, 0.85))
    e.put([(6, 10)], eyes, mirror=False)
    e.put([(9, 10)], eyes)
    e.put([(7, 12), (8, 12)], scale(f, 0.7))
    h = rgb(horn)
    # the horns from the side of the head, curled down (the egg is 8 wide on rows 5 and 6, 10 below)
    if horns == "curl":
        e.put([(3, 6), (2, 6), (1, 7), (1, 8), (2, 9)], h, mirror=True)
        e.put([(2, 8)], scale(h, 0.7), mirror=True)
    elif horns == "nub":
        e.put([(2, 7), (2, 8)], h, mirror=True)
    elif horns == "big":
        e.put([(3, 5), (2, 4), (1, 5), (0, 6), (0, 7), (0, 8), (1, 9), (2, 9)], h, mirror=True)
        e.put([(1, 8), (1, 6), (3, 6)], scale(h, 0.7), mirror=True)
    if paint:
        e.put([(x, 7) for x in range(4, 12)], rgb("#B8302A"))
    if crown:
        gold, dark = rgb("#F4C430"), rgb("#B88A18")
        e.put([(x, 2) for x in range(5, 11)], gold)
        e.put([(5, 1), (7, 1), (8, 1), (10, 1), (5, 0), (10, 0)], gold)
        e.put([(7, 2), (8, 2)], rgb("#C8302A"))
        e.put([(6, 1), (9, 1)], dark)
    return e


# --- the piwis: a little bird -----------------------------------------------------------------------------------------

def piwi(body):
    e = Egg()
    b = rgb(body)
    e.fill(b)
    e.where(lambda x, y: 6 <= x <= 9 and 10 <= y <= 13, mix(b, WHITE, 0.55))
    e.put([(6, 6)], BLACK)
    e.put([(9, 6)], BLACK)
    e.put([(7, 7), (8, 7)], ORANGE)
    e.put([(7, 8)], scale(ORANGE, 0.8))
    e.put([(7, 1), (8, 0), (9, 1)], scale(b, 0.8))
    e.put([(2, 9), (2, 10)], scale(b, 0.85), mirror=True)
    e.put([(6, 15), (9, 15)], ORANGE)
    return e


# --- the snappers: round fish on two legs -----------------------------------------------------------------------------

def snapper(body, belly, fin, *, spots=None, nose=None):
    e = Egg()
    b = rgb(body)
    e.fill(b)
    e.where(lambda x, y: y >= 10 and 5 <= x <= 10, rgb(belly))
    if spots:
        e.put([(4, 4), (10, 9), (5, 11), (11, 6)], rgb(spots))
    e.put([(5, 5), (6, 5), (5, 6)], WHITE)
    e.put([(6, 6)], BLACK)
    e.put([(9, 5), (10, 5), (10, 6)], WHITE)
    e.put([(9, 6)], BLACK)
    e.put([(6, 9), (7, 9), (8, 9), (9, 9)], scale(b, 0.55))
    if nose:
        e.put([(7, 8), (8, 8)], rgb(nose))
    f = rgb(fin)
    e.put([(7, 1), (8, 1), (8, 0)], f)
    e.put([(2, 8), (1, 9)], f, mirror=True)
    e.put([(6, 15), (9, 15)], scale(b, 0.6))
    return e


def sponge():
    e = Egg()
    y = rgb("#FCE454")
    e.fill(y)
    e.where(lambda x, yy: (x * 3 + yy * 5) % 7 == 0, rgb("#D8A824"))
    e.put([(5, 5), (6, 5), (5, 6), (6, 6)], WHITE)
    e.put([(6, 6)], rgb("#3C6CB4"))
    e.put([(9, 5), (10, 5), (9, 6), (10, 6)], WHITE)
    e.put([(9, 6)], rgb("#3C6CB4"))
    e.put([(5, 9), (6, 10), (7, 10), (8, 10), (9, 10), (10, 9)], rgb("#54240C"))
    e.put([(7, 11), (8, 11)], WHITE)
    e.put([(5, 14), (6, 14), (9, 14), (10, 14)], rgb("#84542C"))
    return e


# --- the field plants: a green stem, a flower on top ------------------------------------------------------------------

STEM = rgb("#3C9C3C")


def flower_egg():
    e = Egg()
    e.fill(STEM)
    return e


def sunflower(*, famished=False):
    e = flower_egg()
    petal, petal_dark = rgb("#F4D23C"), rgb("#D8A020")
    ring = [(x, y) for x in range(2, 14) for y in range(0, 10)
            if 3.2 <= ((x - 7.5) ** 2 + ((y - 4.5) * 1.1) ** 2) ** 0.5 <= 5.2]
    for x, y in ring:
        e.px[x, y] = petal if (x + y) % 3 else petal_dark
    disk = [(x, y) for x in range(4, 12) for y in range(1, 9) if ((x - 7.5) ** 2 + ((y - 4.5) * 1.1) ** 2) ** 0.5 < 3.2]
    e.put(disk, rgb("#543C24"))
    e.put([(x, y) for x, y in disk if (x + y) % 2 == 0], rgb("#3C240C"))
    if famished:
        e.put([(6, 3), (9, 3)], rgb("#E83C24"))
        e.put([(5, 6), (6, 6), (7, 6), (8, 6), (9, 6), (10, 6)], BLACK)
        e.put([(5, 5), (7, 5), (9, 5)], WHITE)
        e.put([(6, 7), (8, 7), (10, 7)], WHITE)
    else:
        e.put([(6, 4), (9, 4)], BLACK)
    e.put([(2, 11), (3, 12), (12, 11), (13, 10)], rgb("#248454"))
    return e


def rose():
    e = flower_egg()
    red, dark, light = rgb("#CC3C24"), rgb("#84240C"), rgb("#E45424")
    bud = [(x, y) for x in range(3, 13) for y in range(0, 9) if ((x - 7.5) ** 2 / 20 + (y - 4.5) ** 2 / 18) <= 1]
    e.put(bud, red)
    e.put([(x, y) for x, y in bud if (x * 2 + y) % 5 == 0], dark)
    e.put([(x, y) for x, y in bud if (x + 3 * y) % 7 == 1], light)
    e.put([(6, 5), (9, 5)], BLACK)
    e.put([(2, 10), (1, 9), (13, 10), (14, 9)], rgb("#248454"))
    return e


def dandelion():
    e = flower_egg()
    puff, seed = rgb("#ECEAC4"), rgb("#B49C6C")
    head = [(x, y) for x in range(2, 14) for y in range(0, 10) if ((x - 7.5) ** 2 + (y - 4.5) ** 2) <= 26]
    e.put(head, puff)
    e.put([(x, y) for x, y in head if (x * 5 + y * 3) % 8 == 0], seed)
    e.put([(x, y) for x, y in head if (x + y) % 6 == 0], WHITE)
    e.put([(6, 5), (9, 5)], BLACK)
    e.put([(7, 7), (8, 7)], rgb("#84542C"))
    return e


def scarecro():
    e = Egg()
    straw = rgb("#E4E4B4")
    e.fill(straw)
    e.where(lambda x, y: x % 3 == 1, rgb("#C8B470"))
    brim, crown_c, band = rgb("#7C5A34"), rgb("#9C7444"), rgb("#FC9C24")
    e.put([(x, 4) for x in range(2, 14)], brim)
    e.put([(x, y) for x in range(5, 11) for y in range(0, 4)], crown_c)
    e.put([(x, 3) for x in range(5, 11)], band)
    e.put([(6, 7), (9, 7)], BLACK)
    e.put([(5, 10), (6, 11), (7, 10), (8, 11), (9, 10), (10, 11)], rgb("#54402C"))
    return e


def guardian():
    e = Egg()
    bark = rgb("#CCB484")
    e.fill(bark)
    e.where(lambda x, y: x % 3 == 0, rgb("#B48454"))
    e.where(lambda x, y: x % 3 == 0 and y % 4 == 1, rgb("#846C3C"))
    leaf, leaf_dark = rgb("#3C9C3C"), rgb("#248454")
    e.put([(5, 1), (6, 0), (7, 1), (8, 0), (9, 1), (10, 2), (4, 2), (6, 2), (8, 2)], leaf)
    e.put([(7, 0), (5, 2), (9, 2)], leaf_dark)
    e.put([(6, 7), (9, 7)], BLACK)
    e.put([(6, 6), (9, 6)], WHITE)
    e.put([(7, 10), (8, 10)], rgb("#846C3C"))
    return e


# --- the Vilinsekts of the Cache de Kankreblath: a shell, antennae, and what they fight with ----------------------------

def insect(shell, body, *, eyes=WHITE):
    e = Egg()
    e.fill(rgb(shell))
    s = rgb(shell)
    # the plates of its shell, and its dark body below
    e.where(lambda x, y: y in (5, 8), scale(s, 0.78))
    e.where(lambda x, y: y >= 11, rgb(body))
    # its antennae, curling out of the top
    e.put([(6, 1), (5, 0), (4, 0)], BLACK)
    e.put([(9, 1), (10, 0), (11, 0)], BLACK)
    e.put([(6, 10), (9, 10)], eyes)
    return e


def roarcher():
    e = insect("#8C2A1C", "#2C2420")
    wood = rgb("#E8D2A0")
    e.put([(12, 3), (11, 4), (10, 5), (9, 6), (8, 7), (7, 8)], wood)
    e.put([(13, 2)], rgb("#B89A64"))
    return e


def pyrasite():
    e = insect("#A8A090", "#4C4440")
    e.where(lambda x, y: y in (3, 6, 9), rgb("#847C70"))
    stick = rgb("#E8C890")
    e.put([(3, 12), (4, 11), (5, 10), (6, 9), (7, 8), (8, 7), (9, 6), (10, 5)], stick)
    e.put([(11, 4), (12, 3), (11, 3)], rgb("#C8302A"))
    return e


def crooket():
    e = insect("#3C4654", "#1C1C24")
    e.put([(9, 3), (10, 4)], rgb("#8CC8B8"))
    pencil = rgb("#F08C28")
    e.put([(13, 1), (13, 2), (13, 3), (13, 4), (13, 5), (13, 6), (13, 7), (13, 8)], pencil)
    e.put([(13, 0)], rgb("#3C3C3C"))
    e.put([(13, 6)], rgb("#3C78C8"))
    button = rgb("#8C5A34")
    e.put([(x, y) for x in range(1, 5) for y in range(8, 12)], button)
    e.put([(2, 9), (3, 10)], rgb("#E8C850"))
    return e


def sacarid():
    e = insect("#6C7C3C", "#2C241C")
    e.where(lambda x, y: (x + y) % 4 == 0 and y < 9, rgb("#8C9C4C"))
    fist = rgb("#3C3428")
    e.put([(0, 10), (1, 10), (0, 11), (1, 11), (2, 11), (1, 12)], fist)
    e.put([(15, 10), (14, 10), (15, 11), (14, 11), (13, 11), (14, 12)], fist)
    return e


def dustmight():
    e = Egg()
    dust = rgb("#9C9C94")
    e.fill(dust)
    e.where(lambda x, y: (x * 3 + y * 5) % 7 == 0, rgb("#BCBCB4"))
    e.where(lambda x, y: (x * 5 + y) % 9 == 0, rgb("#7C7C74"))
    e.put([(4, 1), (11, 1), (2, 4), (13, 4)], rgb("#8C8C84"))
    e.put([(5, 6), (6, 6), (5, 7), (6, 7), (9, 6), (10, 6), (9, 7), (10, 7)], rgb("#F0D040"))
    e.put([(6, 7), (9, 7)], BLACK)
    e.put([(6, 10), (7, 10), (8, 10), (9, 10)], rgb("#3C3434"))
    return e


def gluwax():
    e = insect("#7C5C3C", "#2C2018", eyes=rgb("#E89CA8"))
    e.where(lambda x, y: y in (3, 6, 9), rgb("#9C8064"))
    stick = rgb("#F0E8D4")
    e.put([(13, y) for y in range(2, 13)], stick)
    e.put([(12, 0), (13, 0), (14, 0), (12, 1), (13, 1), (14, 1)], WHITE)
    e.put([(12, 13), (13, 13), (14, 13), (12, 14), (13, 14), (14, 14)], rgb("#E8A040"))
    return e


def kickroach():
    e = insect("#6C2C1C", "#24140C", eyes=rgb("#F0D040"))
    e.where(lambda x, y: y in (3, 6, 9) and 4 <= x <= 11, rgb("#8C4428"))
    # the ring it spins like a hula hoop, around its middle
    gold, dark = rgb("#F4C430"), rgb("#B88A18")
    e.put([(x, 8) for x in range(1, 15)], gold)
    e.put([(1, 7), (14, 7), (0, 8), (15, 8), (1, 9), (14, 9)], dark)
    e.put([(7, 7), (8, 7)], rgb("#8CE0F0"))
    return e


# --- the mobs of the forest of Astrub: a face, and what stands above it ------------------------------------------------

def prespic():
    e = Egg()
    e.fill(rgb("#C8641C"))
    # quills in tufts (L their tip, O, B their root) falling on the snub face f F, its eyes W K and its black nose
    e.stamp([
        ".......O........",
        "....L..LO..O....",
        "....LO.LLO.LO...",
        "..L.LLBLLOBLO.O.",
        "..LLLLBLLOBLOOO.",
        "...LLOBLLOBOOO..",
        ".L.BLBBBLBBBOB.O",
        "..LLBLLBBLLBBOO.",
        "..LLLLLOLLLOLOO.",
        "...LLOLLLLOLOO..",
        "...BLBBLLBBLBB..",
        "...BWWKffKWWB...",
        "...FFWKffKWFF...",
        "....FffKKffF....",
    ], {"L": "#FC9C34", "O": "#E87C20", "B": "#984A10", "f": "#DCC48C", "F": "#A88A54", "W": "#FCF4E4", "K": "#24180F"})
    return e


def boar():
    e = Egg()
    e.fill(rgb("#7C5A30"))
    # the crest of leaves l g G, the brows K over the eyes Y, the tusks W w, the snout R r
    e.stamp([
        ".......g........",
        "......gG.g......",
        ".....gGGgl......",
        "...b.gGlGgg.b...",
        "...bblGGlGlbb...",
        "....b.gGGl.b....",
        "......lGgl......",
        "..W.KK.gl.KK.W..",
        "..WWYKK..KKYWW..",
        ".WWW.Y.bb.Y.WWW.",
        ".WWWw.RRRR.wWWW.",
        ".wWWw.KRRK.wWWw.",
        "..www.rrrr.www..",
    ], {"l": "#2A2818", "g": "#4C4428", "G": "#6C6038", "b": "#4C3218", "K": "#24180F", "Y": "#FCECC4", "W": "#F8F2E6",
        "w": "#CDBE9E", "R": "#D8542C", "r": "#94301A"})
    return e


def miliboowolf():
    e = Egg()
    e.fill(rgb("#8C4620"))
    # the long ears e E in the fur h m d, the pale mask f, the glowing eyes W in their dark rings K, the fangs
    e.stamp([
        "...e........e...",
        "...ee......ee...",
        "...eEe....eEe...",
        "...eEemddmeEe...",
        "..h.eEmmmmEe.h..",
        "..hmeEmffmEemh..",
        ".hdKWKffffKWKdh.",
        "...KWWKffKWWK...",
        "..hmKKfKKfKKmh..",
        "...mfffKKfffm...",
        "...hffffffffh...",
        "..cmKWKKKKWKmc..",
        "..cdKWKWWKWKdc..",
        "....dmKKKKmd....",
    ], {"e": "#E8D094", "E": "#A88450", "h": "#A85A2C", "m": "#8C4620", "d": "#5C2A10", "f": "#DCC48C", "K": "#24140C",
        "W": "#FFFFFF", "c": "#D8C08C"})
    return e


def squirrol():
    e = Egg()
    e.fill(rgb("#EC8828"))
    # the tail t T behind it, rolled in a spiral s S, the ears e i, the sly eyes W under their lids K
    e.stamp([
        "..tttttt........",
        ".tttttttTT....e.",
        "ttttSSStTTT..ee.",
        "tttSSSSStTTTeie.",
        "ttSesssSSTTeiie.",
        "ttSeeSsSSTTeie..",
        "tTSeieSSSTeeie..",
        ".TTeiieTTT.ee...",
        "..TTeieT........",
        "....KK....KK....",
        "....WKK..KKW....",
        ".....WK..KW.....",
        ".......KK.......",
    ], {"t": "#FCA038", "T": "#CC6C18", "s": "#863A0E", "S": "#B45418", "e": "#FCAC50", "i": "#7C340C", "K": "#2C160A",
        "W": "#FFFFFF"})
    return e


# the mobs, in the order of the creative tab: by family
EGGS = {
    "red_piwi": lambda: piwi("#C80808"),
    "blue_piwi": lambda: piwi("#386898"),
    "purple_piwi": lambda: piwi("#8848B8"),
    "pink_piwi": lambda: piwi("#D868A8"),
    "yellow_piwi": lambda: piwi("#E8D828"),
    "green_piwi": lambda: piwi("#88A818"),
    "gobball": lambda: gobball("#F4EED8", "#E4CC9C", "#5A8CA4"),
    "white_gobbly": lambda: gobball("#FCFCFC", "#E4CCB4", "#C8C0A8", horns="nub"),
    "black_gobbly": lambda: gobball("#5C4A36", "#6C3C3C", "#3C3C24", horns="nub", eyes=rgb("#F0E0C0")),
    "black_gobball": lambda: gobball("#4C4C62", "#3C5454", "#5A8CA4", eyes=rgb("#F0E0C0")),
    "gobball_war_chief": lambda: gobball("#ECE6C8", "#E4CC9C", "#84846C", horns="big", paint=True),
    "royal_gobball": lambda: gobball("#FAF4DC", "#F4DCC0", "#5A8CA4", crown=True),
    "brown_snapper": lambda: snapper("#CC3C24", "#FCFCE4", "#84240C"),
    "blue_snapper": lambda: snapper("#2484CC", "#84CCFC", "#245484"),
    "white_snapper": lambda: snapper("#E4E4CC", "#FCFCE4", "#B49C84"),
    "green_snapper": lambda: snapper("#249C54", "#6CCC84", "#0C6C3C"),
    "kloon_snapper": lambda: snapper("#B43C24", "#FCE4B4", "#6C240C", spots="#FCFCE4", nose="#E83C24"),
    "sponge_mob": sponge,
    "wild_sunflower": sunflower,
    "demonic_rose": rose,
    "evil_dandelion": dandelion,
    "scarecro": scarecro,
    "country_guardian": guardian,
    "famished_sunflower": lambda: sunflower(famished=True),
    "roarcher": roarcher,
    "pyrasite": pyrasite,
    "crooket": crooket,
    "sacarid": sacarid,
    "dustmight": dustmight,
    "gluwax": gluwax,
    "kickroach": kickroach,
    "prespic": prespic,
    "boar": boar,
    "miliboowolf": miliboowolf,
    "squirrol": squirrol,
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", type=Path, help="a sheet of all the eggs, 8 times bigger")
    args = parser.parse_args()
    TEXTURES.mkdir(parents=True, exist_ok=True)
    images = {}
    for name, make in EGGS.items():
        egg = f"{name}_spawn_egg"
        img = make().image()
        img.save(TEXTURES / f"{egg}.png")
        images[name] = img
        (ASSETS / "models/item" / f"{egg}.json").write_text(json.dumps(
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"dofuscraft:item/spawn_egg/{egg}"}}, indent=2) + "\n",
            encoding="utf-8", newline="\n")
        (ASSETS / "items" / f"{egg}.json").write_text(json.dumps(
            {"model": {"type": "minecraft:model", "model": f"dofuscraft:item/{egg}"}}, indent=2) + "\n",
            encoding="utf-8", newline="\n")
    print(f"wrote {len(images)} eggs in {TEXTURES}")
    if args.preview:
        cols = 6
        sheet = Image.new("RGBA", (cols * 136, ((len(images) + cols - 1) // cols) * 136), (96, 96, 96, 255))
        for i, img in enumerate(images.values()):
            sheet.alpha_composite(img.resize((128, 128), Image.NEAREST), ((i % cols) * 136 + 4, (i // cols) * 136 + 4))
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
