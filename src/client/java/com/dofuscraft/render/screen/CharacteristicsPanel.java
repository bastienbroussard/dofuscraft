package com.dofuscraft.render.screen;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.network.BuyCharacteristicPayload;
import com.dofuscraft.network.ResetCharacteristicsPayload;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import org.jetbrains.annotations.Nullable;

import java.util.List;

import static com.dofuscraft.Characteristic.*;

/**
 * The characteristics of the player, at the left of its inventory, laid out like the window of Dofus 3: its level and
 * its experience on top, the main characteristics in a column of blocks (its health points with its vitality, the four
 * elements, wisdom) with a "+" to spend its capital on each, and below them its capital and a button to get it all
 * back; the others beside them, with in their last row the reduction and the parry of the action and movement points
 * (their icons and values only, a point per 10 wisdom included); and below a table of the damage and the resistances
 * of each element. With the colors and the icons of Dofus 3 (Standard theme), in the small text of the tooltips but for
 * the title, the characteristics at 0 darker. Hovering one gives its name.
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
    private static final int BUTTON_HOVER = 0xFF6A6E99;
    private static final int SEPARATOR = 0x26FFFFFF;
    private static final int TITLE = 0xFFFFFFFF;
    private static final int LABEL = 0xFFB6B3E5;
    private static final int VALUE = 0xFFFFFFFF;
    private static final int ZERO = 0xFF77759A;
    // the color of the experience gauge, and of the capital to spend (highlight_primary100)
    private static final int HIGHLIGHT = 0xFFF0FF4F;

    // the title and the level, then the experience, in a gauge of 10 sections like in Dofus 3
    private static final int HEADER_Y = 6;
    private static final int EXPERIENCE_Y = 17;
    private static final int EXPERIENCE_HEIGHT = 2;
    private static final int EXPERIENCE_SECTIONS = 10;
    // the main characteristics in their column of blocks, a button to buy each at their right, the others beside them,
    // the last rows of the others shared by the summons and the heals, then by the reductions and the parries, in cells
    // of an icon and a value
    private static final Characteristic[] MAIN = {VITALITY, STRENGTH, INTELLIGENCE, CHANCE, AGILITY, WISDOM};
    private static final Characteristic[] OTHERS = {ACTION_POINTS, MOVEMENT_POINTS, CRITICAL, POWER};
    private static final Characteristic[] SHARED = {SUMMON, HEALS};
    private static final Characteristic[] REMOVAL = {AP_REDUCTION, MP_REDUCTION, AP_PARRY, MP_PARRY};
    private static final int BLOCKS_Y = 21;
    private static final int BLOCKS_WIDTH = 40;
    private static final int ROW = 11;
    private static final int BUTTON = 7;
    private static final int BUTTON_X = PADDING + BLOCKS_WIDTH + 1;
    private static final int OTHERS_X = BUTTON_X + BUTTON + 2;
    private static final int SHARED_CELL = 40;
    private static final int REMOVAL_CELL = 20;
    // under the blocks, the capital, and under the "+" a button to take back all the points bought and give back
    // their capital, with the icon of the one of Dofus 3
    public static final int RESET_Y = BLOCKS_Y + MAIN.length * ROW + 2;
    private static final Identifier RESET_ICON = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/gui/reset.png");
    private static final int RESET_TEXTURE = 28;
    // a row per element (and the critical hits, and the pushes), with like in Dofus a column for its fixed damage, one for its fixed
    // resistance, one for its resistance in percent: none for the critical
    // hits and the pushes
    private static final Characteristic[][] TABLE = {
            {NEUTRAL_DAMAGE, NEUTRAL_FIXED_RESISTANCE, NEUTRAL_RESISTANCE},
            {EARTH_DAMAGE, EARTH_FIXED_RESISTANCE, EARTH_RESISTANCE},
            {FIRE_DAMAGE, FIRE_FIXED_RESISTANCE, FIRE_RESISTANCE},
            {WATER_DAMAGE, WATER_FIXED_RESISTANCE, WATER_RESISTANCE},
            {AIR_DAMAGE, AIR_FIXED_RESISTANCE, AIR_RESISTANCE},
            {CRITICAL_DAMAGE, CRITICAL_RESISTANCE, null},
            {PUSH_DAMAGE, PUSH_RESISTANCE, null},
    };
    private static final String[] COLUMNS = {"damage", "resistance", "percent_resistance"};
    // the middle of each column from the left of the window, their names and values centered on it
    private static final int[] COLUMN_X = {69, 95, 121};
    private static final int COLUMN_WIDTH = 26;
    private static final int TABLE_HEADER_Y = BLOCKS_Y + 6 * ROW + 3;
    private static final int TABLE_LINE_Y = TABLE_HEADER_Y + 8;
    private static final int TABLE_Y = TABLE_LINE_Y + 2;
    private static final int TABLE_ROW = 9;
    // points bought by a click with shift
    private static final int SHIFT_POINTS = 10;

    private CharacteristicsPanel() {
    }

    /** Its left, at the left of a screen starting there: negative when there is no room for it. */
    private static int left(int screenLeft) {
        return screenLeft - GAP - WIDTH;
    }

    /**
     * Draws it at the left of a screen that starts at (screenLeft, top) and is this high, if there is room, and gives
     * the tooltip of what the mouse is on.
     */
    public static void draw(GuiGraphicsExtractor graphics, Player player, int screenLeft, int top, int height, int mouseX, int mouseY) {
        int left = left(screenLeft);
        if (left < 0) {
            return;
        }
        Font font = Minecraft.getInstance().font;
        // a dark window with corners rounded by a pixel
        graphics.fill(left + 1, top, left + WIDTH - 1, top + height, BORDER);
        graphics.fill(left, top + 1, left + WIDTH, top + height - 1, BORDER);
        graphics.fill(left + 1, top + 1, left + WIDTH - 1, top + height - 1, BACKGROUND);

        graphics.text(font, Component.translatable("dofuscraft.characteristics.title"), left + PADDING, top + HEADER_Y, TITLE, false);
        Component level = Component.translatable("dofuscraft.characteristics.level", PlayerLevel.getLevel(player));
        graphics.text(font, level, left + WIDTH - PADDING - font.width(level), top + HEADER_Y, LABEL, false);
        @Nullable List<FormattedCharSequence> tooltip = experience(graphics, player, left, top, mouseX, mouseY);

        int capital = PlayerLevel.capital(player);
        graphics.fill(left + PADDING, top + BLOCKS_Y, left + PADDING + BLOCKS_WIDTH, top + BLOCKS_Y + MAIN.length * ROW, BLOCK);
        for (int row = 0; row < MAIN.length; row++) {
            Characteristic characteristic = MAIN[row];
            int y = top + BLOCKS_Y + row * ROW + 1;
            icon(graphics, characteristic, left + PADDING + 2, y);
            // like in Dofus, the heart shows the health points, the vitality included
            int value = characteristic == VITALITY ? Mth.ceil(player.getMaxHealth()) : characteristic.getValue(player);
            SmallText.draw(graphics, font, String.valueOf(value), left + PADDING + ICON + 5, y + 1, valueColor(value));
            if (inside(mouseX, mouseY, left + PADDING, y - 1, BLOCKS_WIDTH, ROW)) {
                tooltip = tooltip(characteristic, player);
            }
            if (canBuy(player, characteristic, capital)) {
                int x = left + BUTTON_X;
                boolean hovered = inside(mouseX, mouseY, x, y + 1, BUTTON, BUTTON);
                graphics.fill(x, y + 1, x + BUTTON, y + 1 + BUTTON, hovered ? BUTTON_HOVER : BLOCK);
                graphics.fill(x + 1, y + 4, x + BUTTON - 1, y + 5, VALUE);
                graphics.fill(x + 3, y + 2, x + 4, y + BUTTON, VALUE);
                if (hovered) {
                    tooltip = buyTooltip(player, characteristic);
                }
            }
        }
        int spent = PlayerLevel.spentCapital(player);
        if (spent > 0) {
            int x = left + BUTTON_X;
            int y = top + RESET_Y;
            boolean hovered = inside(mouseX, mouseY, x, y, BUTTON, BUTTON);
            graphics.fill(x, y, x + BUTTON, y + BUTTON, hovered ? BUTTON_HOVER : BLOCK);
            graphics.blit(RenderPipelines.GUI_TEXTURED, RESET_ICON, x, y, 0, 0, BUTTON, BUTTON, RESET_TEXTURE, RESET_TEXTURE,
                    RESET_TEXTURE, RESET_TEXTURE);
            if (hovered) {
                tooltip = List.of(Component.translatable("dofuscraft.characteristics.reset").getVisualOrderText(),
                        Component.translatable("dofuscraft.characteristics.reset.capital", spent).withStyle(ChatFormatting.GRAY).getVisualOrderText());
            }
        }
        for (int row = 0; row < OTHERS.length; row++) {
            int y = top + BLOCKS_Y + row * ROW + 1;
            if (row(graphics, font, player, OTHERS[row], left + OTHERS_X, left + WIDTH - PADDING, y, ROW, mouseX, mouseY)) {
                tooltip = tooltip(OTHERS[row], player);
            }
        }
        int sharedY = top + BLOCKS_Y + OTHERS.length * ROW + 1;
        for (int cell = 0; cell < SHARED.length; cell++) {
            int x = left + OTHERS_X + cell * SHARED_CELL;
            icon(graphics, SHARED[cell], x, sharedY);
            int value = SHARED[cell].getValue(player);
            SmallText.drawRight(graphics, font, String.valueOf(value), Math.min(x + SHARED_CELL - 4, left + WIDTH - PADDING), sharedY + 1,
                    valueColor(value));
            if (inside(mouseX, mouseY, x, sharedY - 1, SHARED_CELL, ROW)) {
                tooltip = tooltip(SHARED[cell], player);
            }
        }
        int removalY = sharedY + ROW;
        for (int cell = 0; cell < REMOVAL.length; cell++) {
            int x = left + OTHERS_X + cell * REMOVAL_CELL;
            icon(graphics, REMOVAL[cell], x, removalY);
            int value = PointsRemoval.value(player, REMOVAL[cell]);
            SmallText.drawRight(graphics, font, String.valueOf(value), x + REMOVAL_CELL - 2, removalY + 1, valueColor(value));
            if (inside(mouseX, mouseY, x, removalY - 1, REMOVAL_CELL, ROW)) {
                tooltip = List.of(Component.translatable(REMOVAL[cell].getTranslationKey()).withStyle(REMOVAL[cell].getColor()).getVisualOrderText(),
                        Component.translatable("dofuscraft.characteristics.from_wisdom", PointsRemoval.fromWisdom(player))
                                .withStyle(ChatFormatting.GRAY).getVisualOrderText());
            }
        }
        // under the blocks, level with the head of the table of the elements
        int capitalY = top + RESET_Y;
        SmallText.draw(graphics, font, Component.translatable("dofuscraft.characteristics.capital"), left + PADDING + 2,
                capitalY + 1, LABEL, false);
        SmallText.drawRight(graphics, font, String.valueOf(capital), left + PADDING + BLOCKS_WIDTH - 2, capitalY + 1,
                capital > 0 ? HIGHLIGHT : ZERO);
        if (inside(mouseX, mouseY, left + PADDING, capitalY - 1, BLOCKS_WIDTH, ROW)) {
            tooltip = List.of(Component.translatable("dofuscraft.characteristics.capital.tooltip").getVisualOrderText(),
                    Component.translatable("dofuscraft.characteristics.capital.per_level").withStyle(ChatFormatting.GRAY).getVisualOrderText());
        }

        for (int column = 0; column < COLUMNS.length; column++) {
            SmallText.drawCentered(graphics, font, Component.translatable("dofuscraft.characteristics.column." + COLUMNS[column]).getString(),
                    left + COLUMN_X[column], top + TABLE_HEADER_Y, LABEL);
        }
        line(graphics, left, top + TABLE_LINE_Y);
        for (int row = 0; row < TABLE.length; row++) {
            int y = top + TABLE_Y + row * TABLE_ROW;
            Characteristic damage = TABLE[row][0];
            icon(graphics, damage, left + PADDING, y);
            SmallText.draw(graphics, font, shortName(damage), left + PADDING + ICON + 3, y + 1, LABEL, false);
            for (int column = 0; column < COLUMNS.length; column++) {
                @Nullable Characteristic characteristic = TABLE[row][column];
                int x = left + COLUMN_X[column];
                if (characteristic == null) {
                    SmallText.drawCentered(graphics, font, "-", x, y + 1, ZERO);
                    continue;
                }
                int value = characteristic.getValue(player);
                SmallText.drawCentered(graphics, font, String.valueOf(value), x, y + 1, valueColor(value));
                if (inside(mouseX, mouseY, x - COLUMN_WIDTH / 2, y - 1, COLUMN_WIDTH, TABLE_ROW)) {
                    tooltip = tooltip(characteristic, player);
                }
            }
        }

        if (tooltip != null) {
            graphics.setTooltipForNextFrame(tooltip, mouseX, mouseY);
        }
    }

    /**
     * A click on it: on a "+", buys a point of its characteristic with the capital of the player (10 with shift); on
     * the reset, gives back all the capital spent. Whether it was on the panel, so that the screen doesn't take it as a
     * click outside (dropping what is held).
     */
    public static boolean mouseClicked(Player player, int screenLeft, int top, int height, MouseButtonEvent event) {
        int left = left(screenLeft);
        if (left < 0 || !inside(event.x(), event.y(), left, top, WIDTH, height)) {
            return false;
        }
        // the left button is 1 since Minecraft uses SDL (0 with GLFW)
        if (event.button() != InputConstants.MOUSE_BUTTON_LEFT) {
            return true;
        }
        int capital = PlayerLevel.capital(player);
        for (int row = 0; row < MAIN.length; row++) {
            int y = top + BLOCKS_Y + row * ROW + 1;
            if (canBuy(player, MAIN[row], capital) && inside(event.x(), event.y(), left + BUTTON_X, y + 1, BUTTON, BUTTON)) {
                ClientPlayNetworking.send(new BuyCharacteristicPayload(MAIN[row].getName(), event.hasShiftDown() ? SHIFT_POINTS : 1));
                Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1));
            }
        }
        if (PlayerLevel.spentCapital(player) > 0 && inside(event.x(), event.y(), left + BUTTON_X, top + RESET_Y, BUTTON, BUTTON)) {
            ClientPlayNetworking.send(ResetCharacteristicsPayload.INSTANCE);
            Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1));
        }
        return true;
    }

    /** The gauge of its experience: its tooltip, if the mouse is on it. */
    private static @Nullable List<FormattedCharSequence> experience(GuiGraphicsExtractor graphics, Player player, int left, int top,
                                                                   int mouseX, int mouseY) {
        int x = left + PADDING;
        int width = WIDTH - 2 * PADDING;
        int y = top + EXPERIENCE_Y;
        int level = PlayerLevel.getLevel(player);
        float progress = level >= PlayerLevel.MAX_LEVEL ? 1 : PlayerLevel.progress(player);
        graphics.fill(x, y, x + width, y + EXPERIENCE_HEIGHT, SEPARATOR);
        graphics.fill(x, y, x + Math.round(width * progress), y + EXPERIENCE_HEIGHT, HIGHLIGHT);
        for (int section = 1; section < EXPERIENCE_SECTIONS; section++) {
            int cut = x + Math.round(width * section / (float) EXPERIENCE_SECTIONS);
            graphics.fill(cut, y, cut + 1, y + EXPERIENCE_HEIGHT, BACKGROUND);
        }
        if (!inside(mouseX, mouseY, x, y - 2, width, EXPERIENCE_HEIGHT + 4)) {
            return null;
        }
        String experience = PlayerLevel.format(PlayerLevel.getExperience(player));
        Component text = level >= PlayerLevel.MAX_LEVEL
                ? Component.translatable("dofuscraft.characteristics.experience.max", experience)
                : Component.translatable("dofuscraft.characteristics.experience", experience,
                PlayerLevel.format(PlayerLevel.experienceFor(level + 1)));
        return List.of(text.getVisualOrderText());
    }

    /** Whether its "+" is there: the capital pays a point of it. */
    private static boolean canBuy(Player player, Characteristic characteristic, int capital) {
        return capital >= PlayerLevel.cost(characteristic, PlayerLevel.getBase(player, characteristic));
    }

    /** An icon, a name and a value at the right: whether the mouse is on it. */
    private static boolean row(GuiGraphicsExtractor graphics, Font font, Player player, Characteristic characteristic,
                               int x, int right, int y, int height, int mouseX, int mouseY) {
        icon(graphics, characteristic, x, y);
        SmallText.draw(graphics, font, shortName(characteristic), x + ICON + 3, y + 1, LABEL, false);
        int value = characteristic.getValue(player);
        SmallText.drawRight(graphics, font, String.valueOf(value), right, y + 1, valueColor(value));
        return inside(mouseX, mouseY, x, y - 1, right - x, height);
    }

    /** Like in Dofus, darker when the player has none of it. */
    private static int valueColor(int value) {
        return value == 0 ? ZERO : VALUE;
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

    /** The name in the window: the element alone for its damage, "PA" and "PM" for the action and movement points. */
    private static Component shortName(Characteristic characteristic) {
        return switch (characteristic) {
            case NEUTRAL_DAMAGE -> Component.translatable("dofuscraft.element.neutral");
            case EARTH_DAMAGE -> Component.translatable("dofuscraft.element.earth");
            case FIRE_DAMAGE -> Component.translatable("dofuscraft.element.fire");
            case WATER_DAMAGE -> Component.translatable("dofuscraft.element.water");
            case AIR_DAMAGE -> Component.translatable("dofuscraft.element.air");
            case ACTION_POINTS, MOVEMENT_POINTS, CRITICAL_DAMAGE, PUSH_DAMAGE -> Component.translatable("dofuscraft.characteristics.short." + characteristic.getName());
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

    /** The name of the "+" of a characteristic, what it costs, and with shift. */
    private static List<FormattedCharSequence> buyTooltip(Player player, Characteristic characteristic) {
        int cost = PlayerLevel.cost(characteristic, PlayerLevel.getBase(player, characteristic));
        return List.of(
                Component.translatable("dofuscraft.characteristics.buy", Component.translatable(characteristic.getTranslationKey()))
                        .withStyle(characteristic.getColor()).getVisualOrderText(),
                Component.translatable("dofuscraft.characteristics.buy.cost", cost).withStyle(ChatFormatting.GRAY).getVisualOrderText(),
                Component.translatable("dofuscraft.characteristics.buy.more").withStyle(ChatFormatting.DARK_GRAY).getVisualOrderText());
    }

    private static void line(GuiGraphicsExtractor graphics, int left, int y) {
        graphics.fill(left + PADDING - 1, y, left + WIDTH - PADDING + 1, y + 1, SEPARATOR);
    }

    private static boolean inside(double mouseX, double mouseY, int x, int y, int width, int height) {
        return mouseX >= x && mouseX < x + width && mouseY >= y && mouseY < y + height;
    }
}
