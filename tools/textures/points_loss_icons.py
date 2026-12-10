"""
The icons of the effects of DofusEffectRegistry, shown in the inventory and at the top right of the screen: the icon of
the characteristic (textures/gui/characteristic/<name>.png, 32 x 32, the ones of Dofus 3; resistance.png is its icon of
the resistance to spells) at half its size.
- Action and movement points taken off: at the top right of the screen, the HUD writes on it how many points are lost,
  in red like the locked sectors of the bars, and at its right the seconds left (StatesHud).
- The characteristics taken off or given by the spells of the snappers: a small arrow in its corner, red and down for
  a loss, green and up for a gain.
- Savonné, the soap of Mob l'Éponge: soap bubbles drawn by hand (DRAWN).
- Érosion (Pression of the Iop): the heart of Dofus 3 half eroded (erosion.png). Dommages subis (Bond of the Iop): its
  icon of the damage (damage.png) with a red arrow up, more damage taken.
- The plants of the fields: Fuyez ! Pauvres fous ! of the scarecro (-Power) and Goinfrage of the famished sunflower
  (+damage, its icon of the damage with a green arrow up); their poisons drawn by hand: a drop of pollen (Poison
  Sauvage of the wild sunflower) and a dripping petal (Pétale Empoisonné of the demonic rose).
- The Vilinsekts of the Cache de Kankreblath: the range (Nuage of the dustmight) and the dodge (the wax of the gluwax)
  taken off, their icons of Dofus 3 (range.png, dodge.png) with a red arrow down; the burn of Souffle Brûlant (the
  pyrasite), the icon of the Fire element (fire.png).
- The mobs of the forest of Astrub: the heals taken off by Rafale Venteuse of the squirrol (heals.png with a red arrow
  down), the action points given by Flair of the miliboowolf (a green arrow up).

Writes textures/mob_effect/<effect>.png, 18 x 18 like the vanilla ones.

Run with: python tools/textures/points_loss_icons.py [--preview <file>]. Needs Pillow.
"""
import argparse
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
TEXTURES = REPO / "src/client/resources/assets/dofuscraft/textures"
SIZE = 18
LOSS, GAIN, MORE_TAKEN = "loss", "gain", "more_taken"
# effect: (characteristic, its arrow or None)
ICONS = {
    "action_points_loss": ("action_points", None),
    "movement_points_loss": ("movement_points", None),
    "intelligence_loss": ("intelligence", LOSS),
    "chance_loss": ("chance", LOSS),
    "agility_loss": ("agility", LOSS),
    "strength_loss": ("strength", LOSS),
    "mp_parry_loss": ("mp_parry", LOSS),
    "resistance_boost": ("resistance", GAIN),
    "power_boost": ("power", GAIN),
    "movement_points_boost": ("movement_points", GAIN),
    "erosion": ("erosion", None),
    "damage_taken": ("damage", MORE_TAKEN),
    "power_loss": ("power", LOSS),
    "damage_boost": ("damage", GAIN),
    "range_loss": ("range", LOSS),
    "dodge_loss": ("dodge", LOSS),
    "burn": ("fire", None),
    "heals_loss": ("heals", LOSS),
    "action_points_boost": ("action_points", GAIN),
}
# the arrow in the bottom right corner: o its outline, x its color
DOWN_ARROW = [
    "..ooo..",
    "..oxo..",
    "oooxooo",
    "oxxxxxo",
    ".oxxxo.",
    "..oxo..",
    "...o...",
]
ARROWS = {
    LOSS: (DOWN_ARROW, {"o": (58, 10, 6, 255), "x": (226, 59, 46, 255)}),
    GAIN: (DOWN_ARROW[::-1], {"o": (14, 58, 6, 255), "x": (94, 211, 60, 255)}),
    MORE_TAKEN: (DOWN_ARROW[::-1], {"o": (58, 10, 6, 255), "x": (226, 59, 46, 255)}),
}
# the icons drawn by hand, 18 x 18: effect: (grid, colors)
DRAWN = {
    # Savonné (Mob l'Éponge): soap bubbles, o their outline, w b their light and shade, h their shine
    "soaped": ([
        "..................",
        "..........ooo.....",
        ".........ohhwo....",
        "........owhwwbo...",
        "........owwwwbo...",
        "..ooo....obbbo....",
        ".ohhwo....ooo.....",
        "owhwwbo...........",
        "owwwwbo.....oooo..",
        "owwwwbo....ohhwwo.",
        ".obbbo....ohwwwwbo",
        "..ooo.....owwwwwbo",
        "......ooo.owwwwwbo",
        ".....ohwbo.owwwbbo",
        ".....owwbo..obbbo.",
        "......ooo....ooo..",
        "..................",
        "..................",
    ], {"o": (70, 110, 150, 255), "w": (226, 242, 255, 255), "b": (160, 205, 240, 255), "h": (255, 255, 255, 255)}),
    # Poison Sauvage (the wild sunflower): a drop of poisonous pollen, o its outline, x d its color and shade, h its
    # shine, p the pollen around it
    "wild_poison": ([
        "..................",
        "........oo....p...",
        ".......oxxo.......",
        "......oxhxxo..p...",
        "......oxhxxo......",
        ".....oxhxxxxo.....",
        ".....oxxxxxxo.....",
        "....oxxxxxxxxo....",
        "..p.oxxxxxxxdo....",
        "...oxxxxxxxxxdo...",
        "...oxxxxxxxxxdo...",
        "...oxxxxxxxxddo...",
        "...oxxxxxxxxddo.p.",
        "....oxxxxxxddo....",
        "....oodxxxddoo....",
        "......oodddoo.....",
        "........ooo.......",
        "..................",
    ], {"o": (54, 70, 14, 255), "x": (166, 206, 44, 255), "d": (110, 150, 24, 255), "h": (234, 252, 160, 255),
        "p": (246, 214, 60, 255)}),
    # Pétale Empoisonné (the demonic rose): a red petal, o its outline, h r d its light, color and shade, a drop of
    # poison g dripping from it
    "poisoned_petal": ([
        "..................",
        "..............oo..",
        "............oohho.",
        "..........oohhrro.",
        "........oohhrrrro.",
        "......oohhrrrrrdo.",
        ".....ohhrrrrrrdo..",
        "....ohrrrrrrrddo..",
        "...ohrrrrrrrddo...",
        "...orrrrrrrddo....",
        "..orrrrrrrddo.....",
        "..orrrrrdddo......",
        "..ordddddoo.......",
        "..oddddoo.........",
        "...ooooo..........",
        "....ogo...........",
        "....ogo...........",
        ".....o............",
    ], {"o": (60, 10, 12, 255), "h": (240, 112, 92, 255), "r": (204, 46, 40, 255), "d": (138, 24, 26, 255),
        "g": (126, 204, 44, 255)}),
}
# below this opacity a pixel of the halved icon is left out, above it is opaque: no half transparent edge
OPAQUE = 110


def icon(characteristic, arrow=None):
    source = Image.open(TEXTURES / "gui/characteristic" / f"{characteristic}.png").convert("RGBA")
    half = source.resize((source.width // 2, source.height // 2), Image.BOX)
    alpha = half.getchannel("A").point(lambda a: 255 if a >= OPAQUE else 0)
    half.putalpha(alpha)
    result = Image.new("RGBA", (SIZE, SIZE))
    result.alpha_composite(half, ((SIZE - half.width) // 2, (SIZE - half.height) // 2))
    if arrow is not None:
        grid, colors = ARROWS[arrow]
        left, top = SIZE - len(grid[0]), SIZE - len(grid)
        for y, row in enumerate(grid):
            for x, cell in enumerate(row):
                if cell in colors:
                    result.putpixel((left + x, top + y), colors[cell])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    args = parser.parse_args()
    icons = {name: icon(characteristic, arrow) for name, (characteristic, arrow) in ICONS.items()}
    for name, (grid, colors) in DRAWN.items():
        image = Image.new("RGBA", (SIZE, SIZE))
        for y, row in enumerate(grid):
            for x, cell in enumerate(row):
                if cell in colors:
                    image.putpixel((x, y), colors[cell])
        icons[name] = image
    for name, image in icons.items():
        path = TEXTURES / "mob_effect" / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path)
        print("wrote", path.relative_to(REPO))
    if args.preview:
        # on the dark background of the effects in the inventory, 8 times bigger
        board = Image.new("RGBA", ((SIZE + 4) * len(icons) - 4, SIZE), (32, 32, 32, 255))
        for i, image in enumerate(icons.values()):
            board.alpha_composite(image, (i * (SIZE + 4), 0))
        board.resize((board.width * 8, board.height * 8), Image.NEAREST).save(args.preview)


if __name__ == "__main__":
    main()
