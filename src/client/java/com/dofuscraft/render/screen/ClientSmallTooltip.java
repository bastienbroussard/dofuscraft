package com.dofuscraft.render.screen;

import com.dofuscraft.SmallTooltip;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.tooltip.ClientTooltipComponent;
import net.minecraft.network.chat.Component;
import org.joml.Matrix3x2fStack;

/** The lines of a {@link SmallTooltip}, in the small text of {@link SmallText}. */
public class ClientSmallTooltip implements ClientTooltipComponent {
    private static final int LINE_HEIGHT = 10;

    private final SmallTooltip tooltip;

    public ClientSmallTooltip(SmallTooltip tooltip) {
        this.tooltip = tooltip;
    }

    @Override
    public int getWidth(Font font) {
        int width = 0;
        for (Component line : this.tooltip.lines()) {
            width = Math.max(width, font.width(line));
        }
        return (int) Math.ceil(width * SmallText.scale());
    }

    @Override
    public int getHeight(Font font) {
        return (int) Math.ceil(this.tooltip.lines().size() * LINE_HEIGHT * SmallText.scale());
    }

    @Override
    public void extractText(GuiGraphicsExtractor graphics, Font font, int x, int y) {
        float scale = SmallText.scale();
        Matrix3x2fStack pose = graphics.pose();
        pose.pushMatrix();
        pose.translate(x, y);
        pose.scale(scale, scale);
        for (int i = 0; i < this.tooltip.lines().size(); i++) {
            graphics.text(font, this.tooltip.lines().get(i), 0, i * LINE_HEIGHT, 0xFFFFFFFF, true);
        }
        pose.popMatrix();
    }
}
