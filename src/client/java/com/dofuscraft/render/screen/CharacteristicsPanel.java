package com.dofuscraft.render.screen;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import org.jetbrains.annotations.Nullable;

import java.util.List;

import static com.dofuscraft.Characteristic.*;

/**
 * The characteristics of the player, at the left of its inventory, laid out like the window of Dofus 3: the main ones
 * in a column of blocks (its health points with its vitality, the four elements, wisdom), the others beside it, and the
 * fixed damage below. With the colors and the icons of Dofus 3 (Standard theme). Hovering one gives its name.
 */
public final class CharacteristicsPanel {
    public static final int WIDTH = 140;
    // between it and the inventory
    private static final int GAP = 4;
    private static final int PADDING = 6;
    private static final int ICON = 9;
    private static final int ICON_TEXTURE = 32;

    private static final int BACKGROUND = 0xF71B1D32;
    private static final int BORDER = 0xFF0C0D18;
    private static final int BLOCK = 0xE53D405C;
    private static final int SEPARATOR = 0x26FFFFFF;
    private static final int TITLE = 0xFFFFFFFF;
    private static final int LABEL = 0xFFB6B3E5;
    private static final int VALUE = 0xFFFFFFFF;

    // the title and the level, then a line
    private static final int HEADER_Y = 6;
    private static final int HEADER_LINE_Y = 18;
    // the main characteristics in their column of blocks, the others beside them
    private static final Characteristic[] MAIN = {VITALITY, STRENGTH, INTELLIGENCE, CHANCE, AGILITY, WISDOM};
    private static final Characteristic[] OTHERS = {ACTION_POINTS, CRITICAL, POWER, SUMMON};
    private static final int BLOCKS_Y = 21;
    private static final int BLOCKS_WIDTH = 40;
    private static final int ROW = 11;
    private static final int OTHERS_X = PADDING + BLOCKS_WIDTH + 6;
    // the fixed damage, one row each
    private static final Characteristic[] DAMAGE = {NEUTRAL_DAMAGE, EARTH_DAMAGE, FIRE_DAMAGE, WATER_DAMAGE, AIR_DAMAGE, CRITICAL_DAMAGE};
    private static final int DAMAGE_TITLE_Y = BLOCKS_Y + 6 * ROW + 4;
    private static final int DAMAGE_LINE_Y = DAMAGE_TITLE_Y + 10;
    private static final int DAMAGE_Y = DAMAGE_LINE_Y + 3;
    private static final int DAMAGE_ROW = 10;

    private CharacteristicsPanel() {
    }

    /**
     * Draws it at the left of a screen that starts at (screenLeft, top) and is this high, if there is room, and gives
     * the tooltip of what the mouse is on.
     */
    public static void draw(GuiGraphicsExtractor graphics, Player player, int screenLeft, int top, int height, int mouseX, int mouseY) {
        int left = screenLeft - GAP - WIDTH;
        if (left < 0) {
            return;
        }
        Font font = Minecraft.getInstance().font;
        // a dark window with corners rounded by a pixel
        graphics.fill(left + 1, top, left + WIDTH - 1, top + height, BORDER);
        graphics.fill(left, top + 1, left + WIDTH, top + height - 1, BORDER);
        graphics.fill(left + 1, top + 1, left + WIDTH - 1, top + height - 1, BACKGROUND);

        graphics.text(font, Component.translatable("dofuscraft.characteristics.title"), left + PADDING, top + HEADER_Y, TITLE, false);
        Component level = Component.translatable("dofuscraft.characteristics.level", player.experienceLevel);
        graphics.text(font, level, left + WIDTH - PADDING - font.width(level), top + HEADER_Y, LABEL, false);
        line(graphics, left, top + HEADER_LINE_Y);

        @Nullable Characteristic hovered = null;
        graphics.fill(left + PADDING, top + BLOCKS_Y, left + PADDING + BLOCKS_WIDTH, top + BLOCKS_Y + MAIN.length * ROW, BLOCK);
        for (int row = 0; row < MAIN.length; row++) {
            int y = top + BLOCKS_Y + row * ROW + 1;
            icon(graphics, MAIN[row], left + PADDING + 2, y);
            // like in Dofus, the heart shows the health points, the vitality included
            int value = MAIN[row] == VITALITY ? Mth.ceil(player.getMaxHealth()) : MAIN[row].getValue(player);
            graphics.text(font, String.valueOf(value), left + PADDING + ICON + 5, y + 1, VALUE, false);
            if (inside(mouseX, mouseY, left + PADDING, y - 1, BLOCKS_WIDTH, ROW)) {
                hovered = MAIN[row];
            }
        }
        for (int row = 0; row < OTHERS.length; row++) {
            int y = top + BLOCKS_Y + row * ROW + 1;
            hovered = row(graphics, font, player, OTHERS[row], left + OTHERS_X, left + WIDTH - PADDING, y, ROW, mouseX, mouseY, hovered);
        }

        graphics.text(font, Component.translatable("dofuscraft.characteristics.damage").withStyle(ChatFormatting.BOLD),
                left + PADDING, top + DAMAGE_TITLE_Y, LABEL, false);
        line(graphics, left, top + DAMAGE_LINE_Y);
        for (int row = 0; row < DAMAGE.length; row++) {
            int y = top + DAMAGE_Y + row * DAMAGE_ROW;
            hovered = row(graphics, font, player, DAMAGE[row], left + PADDING, left + WIDTH - PADDING, y, DAMAGE_ROW, mouseX, mouseY, hovered);
        }

        if (hovered != null) {
            graphics.setTooltipForNextFrame(tooltip(hovered, player), mouseX, mouseY);
        }
    }

    /** An icon, a name and a value at the right: the one hovered if the mouse is on it. */
    private static @Nullable Characteristic row(GuiGraphicsExtractor graphics, Font font, Player player, Characteristic characteristic,
                                                int x, int right, int y, int height, int mouseX, int mouseY,
                                                @Nullable Characteristic hovered) {
        icon(graphics, characteristic, x, y);
        graphics.text(font, shortName(characteristic), x + ICON + 3, y + 1, LABEL, false);
        String value = String.valueOf(characteristic.getValue(player));
        graphics.text(font, value, right - font.width(value), y + 1, VALUE, false);
        return inside(mouseX, mouseY, x, y - 1, right - x, height) ? characteristic : hovered;
    }

    private static void icon(GuiGraphicsExtractor graphics, Characteristic characteristic, int x, int y) {
        Identifier texture = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/gui/characteristic/" + icon(characteristic) + ".png");
        graphics.blit(RenderPipelines.GUI_TEXTURED, texture, x, y, 0, 0, ICON, ICON, ICON_TEXTURE, ICON_TEXTURE, ICON_TEXTURE, ICON_TEXTURE);
    }

    /** Like in Dofus, the damage of an element has the icon of its characteristic. */
    private static String icon(Characteristic characteristic) {
        return switch (characteristic) {
            case NEUTRAL_DAMAGE -> "neutral";
            case EARTH_DAMAGE -> "strength";
            case FIRE_DAMAGE -> "intelligence";
            case WATER_DAMAGE -> "chance";
            case AIR_DAMAGE -> "agility";
            default -> characteristic.getName();
        };
    }

    /** The name in the window: the element alone for its damage, "PA" for the action points. */
    private static Component shortName(Characteristic characteristic) {
        return switch (characteristic) {
            case NEUTRAL_DAMAGE -> Component.translatable("dofuscraft.element.neutral");
            case EARTH_DAMAGE -> Component.translatable("dofuscraft.element.earth");
            case FIRE_DAMAGE -> Component.translatable("dofuscraft.element.fire");
            case WATER_DAMAGE -> Component.translatable("dofuscraft.element.water");
            case AIR_DAMAGE -> Component.translatable("dofuscraft.element.air");
            case ACTION_POINTS, CRITICAL_DAMAGE -> Component.translatable("dofuscraft.characteristics.short." + characteristic.getName());
            default -> Component.translatable(characteristic.getTranslationKey());
        };
    }

    /** Its full name, and for the heart the health points of the player and the vitality among them. */
    private static List<FormattedCharSequence> tooltip(Characteristic characteristic, Player player) {
        if (characteristic != VITALITY) {
            return List.of(Component.translatable(characteristic.getTranslationKey()).withStyle(characteristic.getColor()).getVisualOrderText());
        }
        Component health = Component.translatable("dofuscraft.characteristics.health", Mth.ceil(player.getHealth()), Mth.ceil(player.getMaxHealth()))
                .withStyle(ChatFormatting.RED);
        Component vitality = Component.translatable("dofuscraft.characteristics.vitality", VITALITY.getValue(player))
                .withStyle(ChatFormatting.GRAY);
        return List.of(health.getVisualOrderText(), vitality.getVisualOrderText());
    }

    private static void line(GuiGraphicsExtractor graphics, int left, int y) {
        graphics.fill(left + PADDING - 1, y, left + WIDTH - PADDING + 1, y + 1, SEPARATOR);
    }

    private static boolean inside(int mouseX, int mouseY, int x, int y, int width, int height) {
        return mouseX >= x && mouseX < x + width && mouseY >= y && mouseY < y + height;
    }
}
