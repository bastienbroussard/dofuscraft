"""
The background of the screen of the workshops (WorkshopScreen), drawn like the containers of Minecraft (the colors and
bevels of its stonecutter): the well of the recipes and its scroller track at the left, the 8 slots of the ingredients
of the selected recipe at the right, an arrow down to the slot of what it makes, and the inventory below. The buttons,
the recipes and the scroller are drawn over it by the screen, with the sprites of the stonecutter.

The places must match the constants of WorkshopScreen and WorkshopMenu (INVENTORY_X/Y).

Writes src/client/resources/assets/dofuscraft/textures/gui/container/workshop.png. Run with:
python tools/textures/workshop_gui.py. Needs Pillow.
"""
from pathlib import Path

from PIL import Image

OUTPUT = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures/gui/container/workshop.png"
WIDTH, HEIGHT = 176, 188

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
PANEL = (198, 198, 198, 255)
SHADOW = (85, 85, 85, 255)
SLOT_DARK = (55, 55, 55, 255)
SLOT = (139, 139, 139, 255)
WELL = (81, 81, 81, 255)
WELL_LIGHT = (107, 107, 107, 255)


def panel(image):
    """The panel: black outline with cut corners, white bevel at the top left, gray one at the bottom right."""
    w, h = WIDTH, HEIGHT
    px = image.load()
    for y in range(h):
        for x in range(w):
            color = None
            if y == 0:
                color = BLACK if 2 <= x <= w - 4 else None
            elif y == 1:
                color = BLACK if x in (1, w - 3) else WHITE if 2 <= x <= w - 4 else None
            elif y == 2:
                color = BLACK if x in (0, w - 2) else PANEL if x == w - 3 else WHITE if 1 <= x <= w - 4 else None
            elif y <= h - 4:
                if x in (0, w - 1):
                    color = BLACK
                elif x in (1, 2):
                    color = WHITE
                elif x >= w - 3 or (y == h - 4 and x == w - 4):
                    color = SHADOW
                else:
                    color = PANEL
            elif y == h - 3:
                color = None if x == 0 else BLACK if x in (1, w - 1) else PANEL if x == 2 else SHADOW
            elif y == h - 2:
                color = None if x < 2 or x == w - 1 else BLACK if x in (2, w - 2) else SHADOW
            else:
                color = BLACK if 3 <= x <= w - 4 else None
            if color:
                px[x, y] = color


def inset(image, x, y, w, h, inside, light=WHITE, corner=None):
    """A sunken rectangle (outer size w x h): dark at the top left, light at the bottom right."""
    corner = corner or inside
    px = image.load()
    for j in range(h):
        for i in range(w):
            if (i, j) in ((w - 1, 0), (0, h - 1)):
                color = corner
            elif i == 0 or j == 0:
                color = SLOT_DARK
            elif i == w - 1 or j == h - 1:
                color = light
            else:
                color = inside
            px[x + i, y + j] = color


def slot(image, x, y):
    inset(image, x, y, 18, 18, SLOT)


def arrow_down(image, x, y):
    """A small arrow (9 x 9) pointing down, in the gray of the slots."""
    px = image.load()
    for j in range(5):
        for i in range(3, 6):
            px[x + i, y + j] = SLOT
    for j in range(4):
        for i in range(j, 9 - j):
            px[x + i, y + 5 + j] = SLOT


def main():
    image = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    panel(image)
    # the recipes, 4 x 4 buttons of 16 x 18 at (8, 18), and the track of the scroller (12 x 72) at (76, 18)
    inset(image, 7, 17, 66, 74, WELL, light=WELL_LIGHT, corner=WELL)
    inset(image, 75, 17, 14, 74, SLOT, corner=SLOT)
    # the ingredients, 4 x 2 slots at (96, 18), an arrow, and what the recipe makes at (96, 66)
    for row in range(2):
        for column in range(4):
            slot(image, 96 + column * 18, 18 + row * 18)
    arrow_down(image, 100, 56)
    slot(image, 96, 66)
    # the inventory at (8, 106) and the hotbar 58 below, their slots one pixel around the items
    for row in range(3):
        for column in range(9):
            slot(image, 7 + column * 18, 105 + row * 18)
    for column in range(9):
        slot(image, 7 + column * 18, 163)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUTPUT)
    print("wrote", OUTPUT)


if __name__ == "__main__":
    main()
