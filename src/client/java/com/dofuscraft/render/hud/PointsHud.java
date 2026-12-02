package com.dofuscraft.render.hud;

import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.spell.ActionPoints;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;

import java.util.function.BiFunction;
import java.util.function.ToIntFunction;

/**
 * The action points and the movement points on the HUD, in place of the experience bar: a blue bar for the action
 * points at the left, a green one for the movement points at the right, each cut in as many sectors as the player has
 * points, each one filled a point to spend. The points taken off by a spell for a while are its last sectors, locked
 * (see ActionPoints#locked). Gives way to the bar of the jump of a mount while charging it. Not in creative mode,
 * where spells are free.
 */
public final class PointsHud {
    // the size and place of the experience bar, shared by the two bars
    private static final int WIDTH = 182;
    private static final int HEIGHT = 5;
    private static final int MARGIN_BOTTOM = 24;
    private static final int GAP = 2;
    private static final int BAR_WIDTH = (WIDTH - GAP) / 2;

    private static final int BORDER = 0xFF0A1219;
    // a point refused for want of it: the missing ones blink red
    private static final int REFUSED = 0xFFB3261E;
    private static final int REFUSED_TICKS = 10;
    // a sector just filled lights up
    private static final int GLOW_TICKS = 6;
    // a sector locked by a spell: dark red, crossed by light stripes
    private static final int LOCKED = 0xFF4A1714;
    private static final int LOCKED_STRIPE = 0xFF9A3A2E;

    // the 3 rows inside a bar, from the top: a point to spend, and the sector filling up (or being spent)
    private static final Bar ACTION_POINTS = new Bar(0xFF1D3245,
            new int[]{0xFF9AD8FF, 0xFF3FA2F2, 0xFF1F6CC0}, new int[]{0xFF5E8CB5, 0xFF336A9C, 0xFF224E78},
            ActionPoints::max, ActionPoints::fill, ActionPoints::available, ActionPoints::locked);
    // green like the ones of Dofus
    private static final Bar MOVEMENT_POINTS = new Bar(0xFF1C3A22,
            new int[]{0xFFB4F08C, 0xFF5EC23C, 0xFF3A8A24}, new int[]{0xFF7CA866, 0xFF4E7F38, 0xFF355F27},
            MovementPoints::max, MovementPoints::fill, MovementPoints::available, MovementPoints::locked);

    private PointsHud() {
    }

    public static void register() {
        ActionPoints.refused = player -> ACTION_POINTS.refusedTicks = REFUSED_TICKS;
        MovementPoints.refused = player -> MOVEMENT_POINTS.refusedTicks = REFUSED_TICKS;
        HudElementRegistry.replaceElement(VanillaHudElements.INFO_BAR, vanilla -> (graphics, deltaTracker) -> {
            if (isShown()) {
                LocalPlayer player = Minecraft.getInstance().player;
                int left = (graphics.guiWidth() - WIDTH) / 2;
                int top = graphics.guiHeight() - MARGIN_BOTTOM - HEIGHT;
                ACTION_POINTS.draw(graphics, deltaTracker, player, left, top);
                MOVEMENT_POINTS.draw(graphics, deltaTracker, player, left + BAR_WIDTH + GAP, top);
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
        ACTION_POINTS.tick(client.player);
        MOVEMENT_POINTS.tick(client.player);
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

    /** A bar of points, with its colors and how it is shown: points refused, a point just come back. */
    private static final class Bar {
        private final int empty;
        private final int[] full;
        private final int[] filling;
        private final ToIntFunction<LivingEntity> max;
        private final BiFunction<LivingEntity, Float, Float> fill;
        private final ToIntFunction<LivingEntity> available;
        private final ToIntFunction<LivingEntity> locked;

        private int refusedTicks;
        private int glowTicks;
        private int glowSector = -1;
        private int lastAvailable = -1;

        private Bar(int empty, int[] full, int[] filling, ToIntFunction<LivingEntity> max,
                    BiFunction<LivingEntity, Float, Float> fill, ToIntFunction<LivingEntity> available,
                    ToIntFunction<LivingEntity> locked) {
            this.empty = empty;
            this.full = full;
            this.filling = filling;
            this.max = max;
            this.fill = fill;
            this.available = available;
            this.locked = locked;
        }

        private void tick(LocalPlayer player) {
            if (this.refusedTicks > 0) {
                this.refusedTicks--;
            }
            if (this.glowTicks > 0) {
                this.glowTicks--;
            }
            if (player == null) {
                this.lastAvailable = -1;
                return;
            }
            int available = this.available.applyAsInt(player);
            if (this.lastAvailable >= 0 && available > this.lastAvailable) {
                this.glowSector = available - 1;
                this.glowTicks = GLOW_TICKS;
            }
            this.lastAvailable = available;
        }

        private void draw(GuiGraphicsExtractor graphics, DeltaTracker deltaTracker, LocalPlayer player, int left, int top) {
            int max = this.max.applyAsInt(player);
            int locked = Math.min(max, this.locked.applyAsInt(player));
            // in sectors: 3.4 is 3 points to spend and the fourth sector 40% full. The points locked are taken off
            // what is filled, and shown at the end
            float filled = this.fill.apply(player, deltaTracker.getGameTimeDeltaPartialTick(false)) * max - locked;
            graphics.fill(left, top, left + BAR_WIDTH, top + HEIGHT, BORDER);
            boolean blink = this.refusedTicks > 0 && this.refusedTicks / 2 % 2 == 1;
            // the sectors share the inside of the bar, a line of the border between each two
            int inside = BAR_WIDTH - 1;
            for (int sector = 0; sector < max; sector++) {
                int x0 = left + 1 + Math.round((float) sector * inside / max);
                int x1 = left + Math.round((float) (sector + 1) * inside / max);
                if (sector >= max - locked) {
                    lockedSector(graphics, x0, x1, top);
                    continue;
                }
                float part = Mth.clamp(filled - sector, 0, 1);
                graphics.fill(x0, top + 1, x1, top + HEIGHT - 1, blink && part < 1 ? REFUSED : this.empty);
                if (part >= 1) {
                    rows(graphics, x0, x1, top, this.full);
                } else if (part > 0) {
                    rows(graphics, x0, x0 + Math.round((x1 - x0) * part), top, this.filling);
                }
                if (this.glowTicks > 0 && sector == this.glowSector) {
                    graphics.fill(x0, top + 1, x1, top + HEIGHT - 1, ARGB.white(0.7f * this.glowTicks / GLOW_TICKS));
                }
            }
        }

        private static void lockedSector(GuiGraphicsExtractor graphics, int x0, int x1, int top) {
            graphics.fill(x0, top + 1, x1, top + HEIGHT - 1, LOCKED);
            // stripes going up to the right, one pixel wide, every 3 pixels
            for (int x = x0; x < x1; x++) {
                for (int row = 0; row < HEIGHT - 2; row++) {
                    if ((x + row) % 3 == 0) {
                        graphics.fill(x, top + HEIGHT - 2 - row, x + 1, top + HEIGHT - 1 - row, LOCKED_STRIPE);
                    }
                }
            }
        }

        private static void rows(GuiGraphicsExtractor graphics, int x0, int x1, int top, int[] colors) {
            for (int row = 0; row < colors.length; row++) {
                graphics.fill(x0, top + 1 + row, x1, top + 2 + row, colors[row]);
            }
        }
    }
}
