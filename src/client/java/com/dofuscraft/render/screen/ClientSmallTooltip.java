package com.dofuscraft.render.screen;

import com.dofuscraft.Characteristic;
import com.dofuscraft.SmallTooltip;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.tooltip.ClientTooltipComponent;

/**
 * The lines of a {@link SmallTooltip}, in the small text of {@link SmallText}, after the icon of their characteristic for
 * the ones which have one ({@link PixelIcon}).
 */
public class ClientSmallTooltip implements ClientTooltipComponent {
    private static final int LINE_HEIGHT = 10;
    // the height of the capitals of the font, centered on the icons
    private static final int CAPITALS = 7;
    // between two icons, one over the other, and between an icon and its line
    private static final int ICON_SPACING = 1;
    private static final int ICON_GAP = 3;

    private final SmallTooltip tooltip;

    public ClientSmallTooltip(SmallTooltip tooltip) {
        this.tooltip = tooltip;
    }

    private float lineHeight(int line) {
        float height = LINE_HEIGHT * SmallText.scale();
        return this.tooltip.icons().containsKey(line) ? Math.max(height, PixelIcon.smallSize() + ICON_SPACING) : height;
    }

    @Override
    public int getWidth(Font font) {
        float width = 0;
        for (int i = 0; i < this.tooltip.lines().size(); i++) {
            float icon = this.tooltip.icons().containsKey(i) ? PixelIcon.smallSize() + ICON_GAP : 0;
            width = Math.max(width, icon + SmallText.width(font, this.tooltip.lines().get(i)));
        }
        return (int) Math.ceil(width);
    }

    @Override
    public int getHeight(Font font) {
        float height = 0;
        for (int i = 0; i < this.tooltip.lines().size(); i++) {
            height += this.lineHeight(i);
        }
        return (int) Math.ceil(height);
    }

    @Override
    public void extractText(GuiGraphicsExtractor graphics, Font font, int x, int y) {
        float top = y;
        for (int i = 0; i < this.tooltip.lines().size(); i++) {
            Characteristic icon = this.tooltip.icons().get(i);
            float left = x;
            // where SmallText writes the capitals of a line at 0, in the middle of the ones of the normal text
            float text = top - (1 - SmallText.scale()) * CAPITALS / 2;
            if (icon != null) {
                float size = PixelIcon.smallSize();
                PixelIcon.drawSmall(graphics, PixelIcon.of(icon), x, top);
                left += size + ICON_GAP;
                text = top + (size - CAPITALS) / 2;
            }
            SmallText.draw(graphics, font, this.tooltip.lines().get(i), left, text, 0xFFFFFFFF, true);
            top += this.lineHeight(i);
        }
    }
}
