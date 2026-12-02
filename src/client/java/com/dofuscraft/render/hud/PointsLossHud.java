package com.dofuscraft.render.hud;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.spell.ActionPoints;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.Hud;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.core.Holder;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;

import java.util.ArrayList;
import java.util.List;

/**
 * The points taken off by a spell for a while (DofusEffectRegistry), at the top right of the screen, under the icons
 * of the other effects (see Hud#extractEffects, which leaves these ones out, see HudMixin): one frame each, stacked
 * down, a bit transparent, holding the icon of the effect with how many points are lost in red at its corner, and at
 * its right the seconds left. Unlike the icons of Minecraft, it doesn't blink as it ends. The bars of the points hatch
 * the same ones (PointsHud).
 */
public final class PointsLossHud {
    private static final Identifier ELEMENT = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "points_loss");
    // drawn here, in this order: the action points first, like their bar
    private static final List<Holder<MobEffect>> EFFECTS = List.of(DofusEffectRegistry.ACTION_POINTS_LOSS,
            DofusEffectRegistry.MOVEMENT_POINTS_LOSS);

    // the frame of the icons of Minecraft, 24 pixels square, made longer: its left and right halves, with as much as
    // needed of its middle in between, the same from its 4th column to its 21st
    private static final Identifier BACKGROUND = Identifier.withDefaultNamespace("hud/effect_background");
    private static final int FRAME = 24;
    private static final int MIDDLE_FROM = 3;
    private static final int MIDDLE = 18;
    // its black outline and light border, all around
    private static final int BORDER = 2;
    // the icon in it, where Minecraft draws it
    private static final int ICON = 18;
    private static final int ICON_OFFSET = 3;
    // the seconds left after it, with room for two digits at least, then 2 pixels before the border
    private static final String WIDEST_SECONDS = "00s";
    private static final String INFINITE = "∞";
    private static final int SECONDS_GAP = 1;
    private static final int SECONDS_PADDING = 2;

    // where Minecraft draws its icons: from 1 pixel under the top (16 in the demo), its good effects on a first row,
    // the bad ones on a second, 26 pixels lower, all 1 pixel from the right
    private static final int TOP = 1;
    private static final int DEMO_TOP = 15;
    private static final int ROW = 26;
    private static final int RIGHT = 1;
    // the frames stacked under them
    private static final int SPACING = 25;

    // all a bit transparent; the points lost red like the sectors locked on the bars
    private static final float ALPHA = 0.8f;
    private static final int TINT = ARGB.white(ALPHA);
    private static final int LOST = ARGB.color(ALPHA, 0xFF5A4A);
    private static final int SECONDS = ARGB.white(ALPHA);

    private PointsLossHud() {
    }

    public static void register() {
        HudElementRegistry.attachElementAfter(VanillaHudElements.MOB_EFFECTS, ELEMENT, (graphics, deltaTracker) -> draw(graphics));
    }

    /** Whether the effect is drawn here: Minecraft leaves it out of its icons. */
    public static boolean draws(MobEffectInstance effect) {
        for (Holder<MobEffect> drawn : EFFECTS) {
            if (effect.is(drawn)) {
                return true;
            }
        }
        return false;
    }

    private static void draw(GuiGraphicsExtractor graphics) {
        Minecraft client = Minecraft.getInstance();
        LocalPlayer player = client.player;
        Screen screen = client.gui.screen();
        // the inventory lists them, like the other effects
        if (player == null || screen != null && screen.showsActiveEffects()) {
            return;
        }
        List<MobEffectInstance> shown = new ArrayList<>();
        for (Holder<MobEffect> effect : EFFECTS) {
            MobEffectInstance instance = player.getEffect(effect);
            if (instance != null && instance.showIcon()) {
                shown.add(instance);
            }
        }
        if (shown.isEmpty()) {
            return;
        }

        // all as long, enough for the longest time left
        Font font = client.font;
        int secondsWidth = font.width(WIDEST_SECONDS);
        for (MobEffectInstance effect : shown) {
            secondsWidth = Math.max(secondsWidth, font.width(seconds(effect)));
        }
        int width = FRAME + SECONDS_GAP + secondsWidth + SECONDS_PADDING + BORDER;
        int x = graphics.guiWidth() - RIGHT - width;
        int y = top(client, player);
        for (MobEffectInstance effect : shown) {
            frame(graphics, x, y, width);
            graphics.blitSprite(RenderPipelines.GUI_TEXTURED, Hud.getMobEffectSprite(effect.getEffect()), x + ICON_OFFSET,
                    y + ICON_OFFSET, ICON, ICON, TINT);
            int lost = lost(player, effect);
            if (lost > 0) {
                // in the bottom right corner of the icon, inside the border, like the count of a stack of items: the
                // digits are 7 pixels high, their shadow one more
                String points = "-" + lost;
                graphics.text(font, points, x + FRAME - BORDER - font.width(points), y + FRAME - BORDER - (font.lineHeight - 1),
                        LOST, true);
            }
            // centered, its shadow taking the place of the space after the last letter
            String seconds = seconds(effect);
            graphics.text(font, seconds, x + FRAME + SECONDS_GAP + (secondsWidth - font.width(seconds)) / 2,
                    y + (FRAME - (font.lineHeight - 1)) / 2, SECONDS, true);
            y += SPACING;
        }
    }

    /** Under the rows of the icons Minecraft draws, if it draws some. */
    private static int top(Minecraft client, LocalPlayer player) {
        int rows = 0;
        for (MobEffectInstance effect : player.getActiveEffects()) {
            if (effect.showIcon() && !draws(effect)) {
                rows = Math.max(rows, effect.getEffect().value().isBeneficial() ? 1 : 2);
            }
        }
        return (client.isDemo() ? TOP + DEMO_TOP : TOP) + rows * ROW;
    }

    // the frame of Minecraft made longer, a bit transparent: no piece of it drawn over another
    private static void frame(GuiGraphicsExtractor graphics, int x, int y, int width) {
        int half = FRAME / 2;
        int end = x + width - half;
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, BACKGROUND, FRAME, FRAME, 0, 0, x, y, half, FRAME, TINT);
        for (int from = x + half; from < end; from += MIDDLE) {
            graphics.blitSprite(RenderPipelines.GUI_TEXTURED, BACKGROUND, FRAME, FRAME, MIDDLE_FROM, 0, from, y,
                    Math.min(MIDDLE, end - from), FRAME, TINT);
        }
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, BACKGROUND, FRAME, FRAME, half, 0, end, y, half, FRAME, TINT);
    }

    /** The seconds the effect has left, rounded up: 1s in its last one. */
    private static String seconds(MobEffectInstance effect) {
        return effect.isInfiniteDuration() ? INFINITE : Mth.ceil(effect.getDuration() / 20f) + "s";
    }

    /** The points the effect takes off the player: as many as it says, at most as many as the player has. */
    private static int lost(LocalPlayer player, MobEffectInstance effect) {
        return effect.is(DofusEffectRegistry.ACTION_POINTS_LOSS) ? ActionPoints.locked(player) : MovementPoints.locked(player);
    }
}
