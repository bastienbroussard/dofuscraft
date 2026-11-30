package com.dofuscraft.render.hud;

import com.dofuscraft.spell.ActionPoints;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;

/**
 * The action points on the HUD, in place of the experience bar: a blue bar cut in as many sectors as the player has
 * points, each one filled a point to spend. Gives way to the bar of the jump of a mount while charging it. Not in
 * creative mode, where spells are free.
 */
public final class ActionPointsHud {
    // the size and place of the experience bar
    private static final int WIDTH = 182;
    private static final int HEIGHT = 5;
    private static final int MARGIN_BOTTOM = 24;

    private static final int BORDER = 0xFF0A1219;
    private static final int EMPTY = 0xFF1D3245;
    // the 3 rows inside the bar, from the top: a point to spend, and the sector filling up
    private static final int[] FULL = {0xFF9AD8FF, 0xFF3FA2F2, 0xFF1F6CC0};
    private static final int[] FILLING = {0xFF5E8CB5, 0xFF336A9C, 0xFF224E78};
    // a spell refused for want of points: the missing ones blink red
    private static final int REFUSED = 0xFFB3261E;
    private static final int REFUSED_TICKS = 10;
    // a sector just filled lights up
    private static final int GLOW_TICKS = 6;

    private static int refusedTicks;
    private static int glowTicks;
    private static int glowSector = -1;
    private static int lastAvailable = -1;

    private ActionPointsHud() {
    }

    public static void register() {
        ActionPoints.refused = player -> refusedTicks = REFUSED_TICKS;
        HudElementRegistry.replaceElement(VanillaHudElements.INFO_BAR, vanilla -> (graphics, deltaTracker) -> {
            if (isShown()) {
                drawBar(graphics, deltaTracker);
            } else {
                vanilla.extractRenderState(graphics, deltaTracker);
            }
        });
        // the experience level is no longer shown
        HudElementRegistry.replaceElement(VanillaHudElements.EXPERIENCE_LEVEL, vanilla -> (graphics, deltaTracker) -> { });
        HudElementRegistry.replaceElement(VanillaHudElements.INFO_BAR_FOREGROUND, vanilla -> (graphics, deltaTracker) -> {
            if (!isShown()) {
                vanilla.extractRenderState(graphics, deltaTracker);
            }
        });
    }

    public static void tick(Minecraft client) {
        if (refusedTicks > 0) {
            refusedTicks--;
        }
        if (glowTicks > 0) {
            glowTicks--;
        }
        LocalPlayer player = client.player;
        if (player == null) {
            lastAvailable = -1;
            return;
        }
        int available = ActionPoints.available(player);
        if (lastAvailable >= 0 && available > lastAvailable) {
            glowSector = available - 1;
            glowTicks = GLOW_TICKS;
        }
        lastAvailable = available;
    }

    /** In survival and adventure, like the experience bar, unless charging the jump of a mount. */
    private static boolean isShown() {
        Minecraft client = Minecraft.getInstance();
        LocalPlayer player = client.player;
        if (player == null || client.gameMode == null || !client.gameMode.hasExperience()) {
            return false;
        }
        return player.jumpableVehicle() == null || player.getJumpRidingScale() <= 0;
    }

    private static void drawBar(GuiGraphicsExtractor graphics, DeltaTracker deltaTracker) {
        LocalPlayer player = Minecraft.getInstance().player;
        int max = ActionPoints.max(player);
        // in sectors: 3.4 is 3 points to spend and the fourth sector 40% full
        float filled = ActionPoints.fill(player, deltaTracker.getGameTimeDeltaPartialTick(false)) * max;
        int left = (graphics.guiWidth() - WIDTH) / 2;
        int top = graphics.guiHeight() - MARGIN_BOTTOM - HEIGHT;
        graphics.fill(left, top, left + WIDTH, top + HEIGHT, BORDER);
        boolean blink = refusedTicks > 0 && refusedTicks / 2 % 2 == 1;
        // the sectors share the inside of the bar, a line of the border between each two
        int inside = WIDTH - 1;
        for (int sector = 0; sector < max; sector++) {
            int x0 = left + 1 + Math.round((float) sector * inside / max);
            int x1 = left + Math.round((float) (sector + 1) * inside / max);
            float part = Mth.clamp(filled - sector, 0, 1);
            graphics.fill(x0, top + 1, x1, top + HEIGHT - 1, blink && part < 1 ? REFUSED : EMPTY);
            if (part >= 1) {
                rows(graphics, x0, x1, top, FULL);
            } else if (part > 0) {
                rows(graphics, x0, x0 + Math.round((x1 - x0) * part), top, FILLING);
            }
            if (glowTicks > 0 && sector == glowSector) {
                graphics.fill(x0, top + 1, x1, top + HEIGHT - 1, ARGB.white(0.7f * glowTicks / GLOW_TICKS));
            }
        }
    }

    private static void rows(GuiGraphicsExtractor graphics, int x0, int x1, int top, int[] colors) {
        for (int row = 0; row < colors.length; row++) {
            graphics.fill(x0, top + 1 + row, x1, top + 2 + row, colors[row]);
        }
    }
}
