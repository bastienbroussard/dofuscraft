package com.dofuscraft.render.hud;

import com.dofuscraft.DofusCraft;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudStatusBarHeightRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffects;

/**
 * The health of the player in health points, like in Dofus, instead of the hearts of Minecraft: a red bar above the
 * action points, its health and maximum written on it. The armor goes above it on the left, the food and the air on the
 * right. Its color tells poison (green), wither (black) and freezing (blue); what was just lost stays a moment in pale
 * before going.
 */
public final class HealthHud {
    private static final Identifier ELEMENT = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "health_bar");
    // as wide as the action points bar, above it with a pixel between them
    private static final int WIDTH = 182;
    private static final int HEIGHT = 9;
    private static final int BOTTOM = 24 + 5 + 1;
    // what the bars above it are raised by: its height and a pixel
    private static final int ROOM = HEIGHT + 1;

    private static final int BORDER = 0xFF1A0A0D;
    private static final int EMPTY = 0xFF3A1A20;
    // the rows inside, from the top: a light one, the color, a dark one at the bottom
    private static final int[] HEALTH = {0xFFFF7A8C, 0xFFE52140, 0xFFA3122C};
    private static final int[] POISON = {0xFFA6D86A, 0xFF5A9E2A, 0xFF3C6E1C};
    private static final int[] WITHER = {0xFF6A6A6A, 0xFF3A3A3A, 0xFF202020};
    private static final int[] FROZEN = {0xFFD6F2FF, 0xFF8FD3F0, 0xFF5AA8C8};
    private static final int ABSORPTION = 0xFFF2C21A;
    private static final int LOST = 0xFFFFD0D6;
    private static final int TEXT = 0xFFFFFFFF;
    // what was just lost stays, then shrinks to the health left
    private static final int TRAIL_DELAY_TICKS = 10;
    private static final float TRAIL_SHRINK = 0.15f;

    private static float trail = -1;
    private static float previousTrail = -1;
    private static float lastHealth = -1;
    private static int trailDelay;

    private HealthHud() {
    }

    public static void register() {
        HudElementRegistry.attachElementAfter(VanillaHudElements.INFO_BAR, ELEMENT, (graphics, deltaTracker) -> {
            if (isShown()) {
                draw(graphics, deltaTracker.getGameTimeDeltaPartialTick(false));
            }
        });
        // a status bar on both sides, right above the action points: the armor goes above it on the left, the health
        // of the mount, the food and the air on the right (Fabric only moves them when a bar is added, not only replaced)
        HudStatusBarHeightRegistry.addLeft(ELEMENT, player -> isShown() ? ROOM : 0);
        HudStatusBarHeightRegistry.addRight(ELEMENT, player -> isShown() ? ROOM : 0);
        // no hearts, taking no room
        HudElementRegistry.replaceElement(VanillaHudElements.HEALTH_BAR, vanilla -> (graphics, deltaTracker) -> { });
        HudStatusBarHeightRegistry.replaceLeft(VanillaHudElements.HEALTH_BAR, vanilla -> player -> 0);
    }

    /** Like the hearts: when the player can be hurt (survival and adventure). */
    private static boolean isShown() {
        Minecraft client = Minecraft.getInstance();
        return client.player != null && client.gameMode != null && client.gameMode.canHurtPlayer();
    }

    public static void tick(Minecraft client) {
        LocalPlayer player = client.player;
        if (player == null) {
            trail = previousTrail = lastHealth = -1;
            return;
        }
        float health = player.getHealth();
        if (lastHealth >= 0 && health < lastHealth) {
            trailDelay = TRAIL_DELAY_TICKS;
        }
        lastHealth = health;
        previousTrail = trail;
        if (health >= trail) {
            trail = previousTrail = health;
        } else if (trailDelay > 0) {
            trailDelay--;
        } else {
            trail = Math.max(health, trail - Math.max((trail - health) * TRAIL_SHRINK, 0.05f));
        }
    }

    private static void draw(GuiGraphicsExtractor graphics, float partialTick) {
        LocalPlayer player = Minecraft.getInstance().player;
        float max = Math.max(player.getMaxHealth(), 1);
        float health = Mth.clamp(player.getHealth(), 0, max);
        int left = (graphics.guiWidth() - WIDTH) / 2;
        int top = graphics.guiHeight() - BOTTOM - HEIGHT;
        int inside = WIDTH - 2;

        graphics.fill(left, top, left + WIDTH, top + HEIGHT, BORDER);
        graphics.fill(left + 1, top + 1, left + WIDTH - 1, top + HEIGHT - 1, EMPTY);
        int filled = Math.round(inside * health / max);
        float shownTrail = Mth.lerp(partialTick, previousTrail, trail);
        int lost = Math.round(inside * Mth.clamp(shownTrail, health, max) / max);
        if (lost > filled) {
            graphics.fill(left + 1 + filled, top + 1, left + 1 + lost, top + HEIGHT - 1, LOST);
        }
        if (filled > 0) {
            int[] colors = colors(player);
            // a light row at the top, the dark ones at the bottom
            graphics.fill(left + 1, top + 1, left + 1 + filled, top + 2, colors[0]);
            graphics.fill(left + 1, top + 2, left + 1 + filled, top + HEIGHT - 3, colors[1]);
            graphics.fill(left + 1, top + HEIGHT - 3, left + 1 + filled, top + HEIGHT - 1, colors[2]);
        }
        // the absorption of golden apples: a golden line along the top, over as much of the bar
        float absorption = player.getAbsorptionAmount();
        if (absorption > 0) {
            int width = Math.round(inside * Math.min(absorption, max) / max);
            graphics.fill(left + 1, top + 1, left + 1 + width, top + 3, ABSORPTION);
        }

        Font font = Minecraft.getInstance().font;
        String text = Mth.ceil(health + absorption) + " / " + Mth.ceil(max);
        graphics.text(font, text, (graphics.guiWidth() - font.width(text)) / 2, top + 1, TEXT, true);
    }

    private static int[] colors(LocalPlayer player) {
        if (player.hasEffect(MobEffects.WITHER)) {
            return WITHER;
        }
        if (player.hasEffect(MobEffects.POISON)) {
            return POISON;
        }
        return player.isFullyFrozen() ? FROZEN : HEALTH;
    }
}
