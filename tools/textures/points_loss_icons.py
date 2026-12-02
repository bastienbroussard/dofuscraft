"""
The icons of the effects taking points off (DofusEffectRegistry), shown in the inventory and at the top right of the
screen: the icon of the characteristic (textures/gui/characteristic/action_points.png and movement_points.png, 32 x 32)
at half its size. At the top right of the screen, the HUD writes on it how many points are lost, in red like the locked
sectors of the bars, and at its right the seconds left (PointsLossHud).

Writes textures/mob_effect/action_points_loss.png and movement_points_loss.png, 18 x 18 like the vanilla ones.

Run with: python tools/textures/points_loss_icons.py [--preview <file>]. Needs Pillow.
"""
import argparse
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
TEXTURES = REPO / "src/client/resources/assets/dofuscraft/textures"
SIZE = 18
ICONS = {
    "action_points_loss": "action_points",
    "movement_points_loss": "movement_points",
}
# below this opacity a pixel of the halved icon is left out, above it is opaque: no half transparent edge
OPAQUE = 110


def icon(characteristic):
    source = Image.open(TEXTURES / "gui/characteristic" / f"{characteristic}.png").convert("RGBA")
    half = source.resize((source.width // 2, source.height // 2), Image.BOX)
    alpha = half.getchannel("A").point(lambda a: 255 if a >= OPAQUE else 0)
    half.putalpha(alpha)
    result = Image.new("RGBA", (SIZE, SIZE))
    result.alpha_composite(half, ((SIZE - half.width) // 2, (SIZE - half.height) // 2))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    args = parser.parse_args()
    icons = {name: icon(characteristic) for name, characteristic in ICONS.items()}
    for name, image in icons.items():
        path = TEXTURES / "mob_effect" / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path)
        print("wrote", path.relative_to(REPO))
    if args.preview:
        # on the dark background of the effects in the inventory, 8 times bigger
        board = Image.new("RGBA", (SIZE * len(icons) + 4, SIZE), (32, 32, 32, 255))
        for i, image in enumerate(icons.values()):
            board.alpha_composite(image, (i * (SIZE + 4), 0))
        board.resize((board.width * 8, board.height * 8), Image.NEAREST).save(args.preview)


if __name__ == "__main__":
    main()
