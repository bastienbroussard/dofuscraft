"""
The pale light in which the mobs of the clouds of Incarnam stand in Dofus 3, a white halo around each of them: their
light colors glow a little, in a glowmask part see-through drawn over them (see AutoGlowingGeoLayer), so that their
white stays white on their sides and in the dark. Their eyes, hooves and horns, darker, don't glow.

Called by the scripts of these mobs as they write their textures. Run alone (python tools/models/incarnam_halo.py), it
writes the glowmasks of the mobs with a halo again from their textures. Needs numpy and Pillow.
"""
from pathlib import Path

import numpy as np
from PIL import Image

TEXTURES = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures/entity/mob"
MOBS = ("little_gobball", "young_white_gobbly", "young_black_gobbly", "ethereal_gobbalator", "frightened_dandelion",
        "fragile_rose", "small_sunflower", "aminita", "acrocat", "tigrimas", "purrsnikit")
# how much a white glows, out of 255, and how light a color is when it starts to, then when it glows as much
STRENGTH = 115
DARK, LIGHT = 0.42, 0.72


def halo(texture, strength=STRENGTH):
    """The glowmask of a texture: its light colors, the more see-through the darker they are."""
    pixels = np.asarray(texture.convert("RGBA")).astype(float)
    lightness = pixels[..., :3].max(axis=2) * 0.5 + pixels[..., :3].min(axis=2) * 0.5
    glow = np.clip((lightness / 255 - DARK) / (LIGHT - DARK), 0, 1) * strength
    pixels[..., 3] = np.where(pixels[..., 3] > 0, glow, 0)
    pixels[pixels[..., 3] < 1] = 0
    return Image.fromarray(pixels.round().astype("uint8"))


def write(name):
    """Writes the glowmask of this mob from its texture, if it has a halo; what already glows at full light in it, the
    fires of the chapardams, stays so."""
    if name not in MOBS:
        return
    glow = np.array(halo(Image.open(TEXTURES / f"{name}.png")))
    file = TEXTURES / f"{name}_glowmask.png"
    if file.exists():
        before = np.asarray(Image.open(file).convert("RGBA"))
        lit = before[..., 3] == 255
        if before.shape == glow.shape:
            glow[lit] = before[lit]
    Image.fromarray(glow).save(file)


if __name__ == "__main__":
    for mob in MOBS:
        write(mob)
    print("wrote the glowmasks of", ", ".join(MOBS))
