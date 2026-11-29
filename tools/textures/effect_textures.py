"""
Draws the textures of the effects of the mod that are not made by hand:
- entity/effect/ground_shockwave: a band of dust, opaque at the bottom and fading to nothing at the top, with streaks,
  wrapped around the ground shockwave (GroundShockwaveEntityRenderer)

Run with: python tools/textures/effect_textures.py (needs Pillow). Change the colors and run it again.
"""
import random
from pathlib import Path

from PIL import Image

OUTPUT = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures/entity/effect"

EARTH = (150, 122, 84)
DUST = (214, 196, 158)
CREST = (246, 238, 214)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def ground_shockwave(width=32, height=16, seed=5):
    rng = random.Random(seed)
    image = Image.new("RGBA", (width, height))
    streaks = [rng.uniform(0.7, 1.0) for _ in range(width)]
    for x in range(width):
        # taller streaks here and there, like dust thrown up
        top = rng.choice([0.15, 0.25, 0.25, 0.35, 0.45])
        for y in range(height):
            t = y / (height - 1)  # 0 at the top, 1 on the ground
            if t < top:
                alpha = 0.0
            else:
                alpha = ((t - top) / (1 - top)) ** 1.2 * streaks[x]
            color = mix(CREST, DUST, min(1, t * 1.6)) if t < 0.75 else mix(DUST, EARTH, (t - 0.75) / 0.25)
            image.putpixel((x, y), color + (round(230 * alpha),))
    return image


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    ground_shockwave().save(OUTPUT / "ground_shockwave.png")
    print("wrote", ", ".join(p.name for p in sorted(OUTPUT.glob("*.png"))))
