package com.dofuscraft.render.screen;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.network.chat.Component;
import org.joml.Matrix3x2fStack;

/**
 * Text smaller than the one of Minecraft, for what isn't a title (the lines of the tooltips under the name of the item,
 * the characteristics panel): a pixel of the font on screen is a pixel less than the scale of the GUI, so that the
 * letters stay sharp (2 instead of 3, 3 instead of 4). Not smaller below a scale of 3: it couldn't be read.
 */
public final class SmallText {
    // the height of the capitals of the font, centered on the ones of the normal text
    private static final float CAPITALS = 7;

    private SmallText() {
    }

    private static int guiScale() {
        return Minecraft.getInstance().getWindow().getGuiScale();
    }

    public static float scale() {
        int guiScale = guiScale();
        return guiScale >= 3 ? (guiScale - 1f) / guiScale : 1;
    }

    public static float width(Font font, Component text) {
        return font.width(text) * scale();
    }

    /** Where the normal text would be drawn from (x, y), smaller, on the same line. */
    public static void draw(GuiGraphicsExtractor graphics, Font font, Component text, float x, float y, int color, boolean shadow) {
        float scale = scale();
        int guiScale = guiScale();
        // on whole pixels of the screen, so that the letters stay sharp
        float left = Math.round(x * guiScale) / (float) guiScale;
        float top = Math.round((y + (1 - scale) * CAPITALS / 2) * guiScale) / (float) guiScale;
        Matrix3x2fStack pose = graphics.pose();
        pose.pushMatrix();
        pose.translate(left, top);
        pose.scale(scale, scale);
        graphics.text(font, text, 0, 0, color, shadow);
        pose.popMatrix();
    }

    public static void draw(GuiGraphicsExtractor graphics, Font font, String text, float x, float y, int color) {
        draw(graphics, font, Component.literal(text), x, y, color, false);
    }

    /** Ending at {@code right}. */
    public static void drawRight(GuiGraphicsExtractor graphics, Font font, String text, float right, float y, int color) {
        Component component = Component.literal(text);
        draw(graphics, font, component, right - width(font, component), y, color, false);
    }

    /** Centered on {@code x}. */
    public static void drawCentered(GuiGraphicsExtractor graphics, Font font, String text, float x, float y, int color) {
        Component component = Component.literal(text);
        draw(graphics, font, component, x - width(font, component) / 2, y, color, false);
    }
}
