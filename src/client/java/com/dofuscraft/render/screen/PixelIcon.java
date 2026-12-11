package com.dofuscraft.render.screen;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import org.joml.Matrix3x2fStack;

/**
 * The icons in pixel art of the characteristics, 16 x 16 (tools/textures/characteristic_icons.py), drawn small but sharp:
 * each of their pixels as big as the others, on whole pixels of the screen.
 */
public final class PixelIcon {
    private static final int TEXTURE = 16;

    private PixelIcon() {
    }

    private static int guiScale() {
        return Minecraft.getInstance().getWindow().getGuiScale();
    }

    /** Like in Dofus, the damage of an element has the icon of its characteristic, and both its resistances a shield. */
    public static Identifier of(Characteristic characteristic) {
        String name = switch (characteristic) {
            case NEUTRAL_DAMAGE -> "neutral";
            case EARTH_DAMAGE -> "strength";
            case FIRE_DAMAGE -> "intelligence";
            case WATER_DAMAGE -> "chance";
            case AIR_DAMAGE -> "agility";
            case NEUTRAL_FIXED_RESISTANCE -> "neutral_resistance";
            case EARTH_FIXED_RESISTANCE -> "earth_resistance";
            case FIRE_FIXED_RESISTANCE -> "fire_resistance";
            case WATER_FIXED_RESISTANCE -> "water_resistance";
            case AIR_FIXED_RESISTANCE -> "air_resistance";
            default -> characteristic.getName();
        };
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/gui/characteristic/" + name + ".png");
    }

    /**
     * In the middle of a square this wide, close to its size (2 pixels of the screen for each of its own in one of 9, at
     * a GUI scale of 4). Only as small as the square where it would be too big for it.
     */
    public static void draw(GuiGraphicsExtractor graphics, Identifier texture, int x, int y, int size) {
        int guiScale = guiScale();
        float wanted = size * guiScale / (float) TEXTURE;
        float pixel = wanted < 0.75f ? wanted : Math.round(wanted);
        int margin = Math.round((size * guiScale - TEXTURE * pixel) / 2);
        draw(graphics, texture, x + margin / (float) guiScale, y + margin / (float) guiScale, pixel);
    }

    /** How wide it is beside a {@link SmallText}: a bit higher than its capitals. */
    public static float smallSize() {
        return TEXTURE * smallPixel() / guiScale();
    }

    /** Beside a {@link SmallText}, {@link #smallSize} wide. */
    public static void drawSmall(GuiGraphicsExtractor graphics, Identifier texture, float x, float y) {
        int guiScale = guiScale();
        draw(graphics, texture, Math.round(x * guiScale) / (float) guiScale, Math.round(y * guiScale) / (float) guiScale, smallPixel());
    }

    // in pixels of the screen: 2 at a GUI scale of 4, 1 at 3 and 2, and half of one at 1
    private static float smallPixel() {
        int guiScale = guiScale();
        return guiScale >= 2 ? guiScale / 2 : 0.5f;
    }

    private static void draw(GuiGraphicsExtractor graphics, Identifier texture, float x, float y, float pixel) {
        int guiScale = guiScale();
        Matrix3x2fStack pose = graphics.pose();
        pose.pushMatrix();
        pose.translate(x, y);
        pose.scale(pixel / guiScale, pixel / guiScale);
        graphics.blit(RenderPipelines.GUI_TEXTURED, texture, 0, 0, 0, 0, TEXTURE, TEXTURE, TEXTURE, TEXTURE);
        pose.popMatrix();
    }
}
