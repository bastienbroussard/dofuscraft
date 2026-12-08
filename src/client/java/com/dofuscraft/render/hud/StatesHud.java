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
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix3x2fStack;

import java.util.ArrayList;
import java.util.List;

/**
 * The states of Dofus on the player (all the effects of DofusEffectRegistry: the points taken off by a spell, the
 * characteristics taken off or given by the snappers, Savonné...), at the top right of the screen, under the icons of
 * the effects of Minecraft (see Hud#extractEffects, which leaves these ones out, see HudMixin): one frame each,
 * stacked down, a bit transparent, holding the icon of the state with what it takes off (in red) or gives (in green) at
 * its corner, and at its right the seconds left. Unlike the icons of Minecraft, it doesn't blink as it ends. This is how
 * every state is shown. The bars of the points hatch the points taken off (PointsHud).
 */
public final class StatesHud {
    private static final Identifier ELEMENT = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "states");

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

    // all a bit transparent; what is taken off red like the sectors locked on the bars, what is given green
    private static final float ALPHA = 0.8f;
    private static final int TINT = ARGB.white(ALPHA);
    private static final int TAKEN = ARGB.color(ALPHA, 0xFF5A4A);
    private static final int GIVEN = ARGB.color(ALPHA, 0x7CE85A);
    private static final int SECONDS = ARGB.white(ALPHA);

    private StatesHud() {
    }

    public static void register() {
        HudElementRegistry.attachElementAfter(VanillaHudElements.MOB_EFFECTS, ELEMENT, (graphics, deltaTracker) -> draw(graphics));
    }

    /** Whether the effect is drawn here: Minecraft leaves it out of its icons. */
    public static boolean draws(MobEffectInstance effect) {
        return DofusEffectRegistry.isState(effect);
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
        for (Holder<MobEffect> effect : DofusEffectRegistry.states()) {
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
            String amount = amount(player, effect);
            if (amount != null) {
                amount(graphics, font, amount, effect.getEffect().value().isBeneficial() ? GIVEN : TAKEN, x, y);
            }
            // centered, its shadow taking the place of the space after the last letter
            String seconds = seconds(effect);
            graphics.text(font, seconds, x + FRAME + SECONDS_GAP + (secondsWidth - font.width(seconds)) / 2,
                    y + (FRAME - (font.lineHeight - 1)) / 2, SECONDS, true);
            y += SPACING;
        }
    }

    /**
     * What the state takes off or gives, in the bottom right corner of its icon, inside the border, like the count of a
     * stack of items (the digits are 7 pixels high, their shadow one more); smaller if it is too wide for the icon, like
     * +10%.
     */
    private static void amount(GuiGraphicsExtractor graphics, Font font, String amount, int color, int x, int y) {
        int room = FRAME - 2 * BORDER;
        int width = font.width(amount);
        float scale = width > room ? (float) room / width : 1f;
        Matrix3x2fStack pose = graphics.pose();
        pose.pushMatrix();
        pose.translate(x + FRAME - BORDER, y + FRAME - BORDER);
        pose.scale(scale, scale);
        graphics.text(font, amount, -width, -(font.lineHeight - 1), color, true);
        pose.popMatrix();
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

    /**
     * What the state takes off or gives, as written on it: for the points taken off, as many as it says but at most as
     * many as the player has; null if it says no number.
     */
    @Nullable
    private static String amount(LocalPlayer player, MobEffectInstance effect) {
        if (effect.is(DofusEffectRegistry.ACTION_POINTS_LOSS) || effect.is(DofusEffectRegistry.MOVEMENT_POINTS_LOSS)) {
            int lost = effect.is(DofusEffectRegistry.ACTION_POINTS_LOSS) ? ActionPoints.locked(player) : MovementPoints.locked(player);
            return lost > 0 ? "-" + lost : null;
        }
        return DofusEffectRegistry.amount(effect);
    }
}
