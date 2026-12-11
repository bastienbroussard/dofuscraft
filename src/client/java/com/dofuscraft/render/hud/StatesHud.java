package com.dofuscraft.render.hud;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.DamageOverTime;
import com.dofuscraft.spell.Poisons;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.Hud;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix3x2fStack;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The states of Dofus on the player (all the effects of DofusEffectRegistry: the points taken off by a spell, the
 * characteristics taken off or given by the snappers, Savonné...), at the top right of the screen, under the icons of
 * the effects of Minecraft (see Hud#extractEffects, which leaves these ones out, see HudMixin): one tile each, stacked
 * down in the order the player got them, the last one at the bottom (a state given again keeps its place), a bit
 * transparent, holding the icon of the state and at its right what it takes off or gives, or the health it takes off
 * (its icon alone in the middle when it says no number). Its background, red for a state which harms and green for one which helps, is a bar
 * emptying with the time left, gone as it ends. Unlike the icons of Minecraft, it doesn't blink then. This is how every
 * state is shown, over the inventory too, which lists no effect (see EffectsInInventoryMixin). The bars of the points
 * hatch the points taken off (PointsHud).
 */
public final class StatesHud {
    private static final Identifier ELEMENT = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "states");

    // the frame of the icons of Minecraft, 24 pixels square, made longer: its left and right halves, with as much as
    // needed of its middle in between, the same from its 4th column to its 21st
    private static final Identifier BACKGROUND = Identifier.withDefaultNamespace("hud/effect_background");
    public static final int FRAME = 24;
    private static final int MIDDLE_FROM = 3;
    private static final int MIDDLE = 18;
    // its black outline and light border, all around
    private static final int BORDER = 2;
    // the icon in it, where Minecraft draws it
    private static final int ICON = 18;
    private static final int ICON_OFFSET = 3;
    // what it takes off or gives after it, with room for a sign and two digits at least, then 2 pixels before the border
    private static final String WIDEST_AMOUNT = "-00";
    private static final int AMOUNT_GAP = 1;
    private static final int AMOUNT_PADDING = 2;

    // where Minecraft draws its icons: from 1 pixel under the top (16 in the demo), its good effects on a first row,
    // the bad ones on a second, 26 pixels lower, all 1 pixel from the right
    private static final int TOP = 1;
    private static final int DEMO_TOP = 15;
    private static final int ROW = 26;
    private static final int RIGHT = 1;
    // the frames stacked under them
    private static final int SPACING = 25;

    // the tile a bit transparent, its icon and its number not
    private static final float ALPHA = 0.8f;
    // dark enough for the red and green arrows of the icons to stand out
    private static final Colors HARMFUL = new Colors(0xFF8A80, 0x84221C, 0xB8463C, 0x561210);
    private static final Colors BENEFICIAL = new Colors(0x8CFF8C, 0x226628, 0x48984C, 0x144418);

    // how long each state on the player lasts in all: the client only knows the time left; in the order he got them
    private static final Map<Holder<MobEffect>, Timer> TIMERS = new LinkedHashMap<>();
    // given again when its strength changes, or when its time left goes up by more than this many ticks: not only put
    // right by the server
    private static final int GIVEN_AGAIN = 5;

    private StatesHud() {
    }

    public static void register() {
        HudElementRegistry.attachElementAfter(VanillaHudElements.MOB_EFFECTS, ELEMENT,
                (graphics, deltaTracker) -> draw(graphics, deltaTracker.getGameTimeDeltaPartialTick(false)));
    }

    /** Whether the effect is drawn here: Minecraft leaves it out of its icons. */
    public static boolean draws(MobEffectInstance effect) {
        return DofusEffectRegistry.isState(effect);
    }

    /** Follows the time left of the states, each client tick. */
    public static void tick(Minecraft client) {
        LocalPlayer player = client.player;
        TIMERS.keySet().removeIf(effect -> player == null || !player.hasEffect(effect));
        if (player == null) {
            return;
        }
        for (Holder<MobEffect> effect : DofusEffectRegistry.states()) {
            MobEffectInstance instance = player.getEffect(effect);
            if (instance != null) {
                int left = instance.getDuration();
                Timer before = TIMERS.get(effect);
                boolean given = before == null || before.amplifier != instance.getAmplifier() || left > before.left + GIVEN_AGAIN;
                TIMERS.put(effect, new Timer(instance.getAmplifier(), left, given ? left : Math.max(before.full, left)));
            }
        }
    }

    private static void draw(GuiGraphicsExtractor graphics, float partialTick) {
        Minecraft client = Minecraft.getInstance();
        LocalPlayer player = client.player;
        if (player == null) {
            return;
        }
        List<MobEffectInstance> shown = new ArrayList<>();
        for (Holder<MobEffect> effect : TIMERS.keySet()) {
            MobEffectInstance instance = player.getEffect(effect);
            if (instance != null && instance.showIcon()) {
                shown.add(instance);
            }
        }
        if (shown.isEmpty()) {
            return;
        }

        // all as long, enough for the longest number
        Font font = client.font;
        int amountWidth = font.width(WIDEST_AMOUNT);
        for (MobEffectInstance effect : shown) {
            String amount = amount(player, effect);
            amountWidth = Math.max(amountWidth, amount != null ? font.width(amount) : 0);
        }
        int width = FRAME + AMOUNT_GAP + amountWidth + AMOUNT_PADDING + BORDER;
        int x = graphics.guiWidth() - RIGHT - width;
        int y = top(client, player);
        for (MobEffectInstance effect : shown) {
            Colors colors = effect.getEffect().value().isBeneficial() ? BENEFICIAL : HARMFUL;
            frame(graphics, x, y, width, ARGB.color(ALPHA, colors.frame));
            // by the pixel of the screen, so that it goes down smoothly
            bar(graphics, x, y, width, left(effect, partialTick), colors, client.getWindow().getGuiScale(), ALPHA);
            String amount = amount(player, effect);
            graphics.blitSprite(RenderPipelines.GUI_TEXTURED, Hud.getMobEffectSprite(effect.getEffect()),
                    x + (amount != null ? ICON_OFFSET : (width - ICON) / 2), y + ICON_OFFSET, ICON, ICON);
            if (amount != null) {
                // centered, its shadow taking the place of the space after the last letter
                graphics.text(font, amount, x + FRAME + AMOUNT_GAP + (amountWidth - font.width(amount)) / 2,
                        y + (FRAME - (font.lineHeight - 1)) / 2, 0xFFFFFFFF, true);
            }
            y += SPACING;
        }
    }

    /** How much of its time the effect has left, from 1 when given to 0 as it ends. */
    private static float left(MobEffectInstance effect, float partialTick) {
        Timer timer = TIMERS.get(effect.getEffect());
        if (effect.isInfiniteDuration() || timer == null || timer.full <= 0) {
            return 1;
        }
        return Mth.clamp((effect.getDuration() - partialTick) / timer.full, 0, 1);
    }

    /**
     * The background of a tile, inside its border, as long as the time left: lighter at its top and at its end, darker at
     * its bottom, these lines as thick as a pixel of the tile cut in this many.
     */
    private static void bar(GuiGraphicsExtractor graphics, int x, int y, int width, float left, Colors colors, int pixel, float alpha) {
        int start = BORDER * pixel;
        int end = start + Math.round((width - 2 * BORDER) * pixel * left);
        // the corners of the inside are rounded: a pixel less at each end of its first and last rows
        int rowStart = start + pixel;
        int rowEnd = Math.min(end, (width - BORDER - 1) * pixel);
        int top = BORDER * pixel;
        int bottom = (FRAME - BORDER) * pixel;
        int tip = left < 1 ? Math.max(start, end - pixel) : end;
        Matrix3x2fStack pose = graphics.pose();
        pose.pushMatrix();
        pose.translate(x, y);
        pose.scale(1f / pixel, 1f / pixel);
        fill(graphics, start, top + pixel, tip, bottom - pixel, colors.bar, alpha);
        fill(graphics, tip, top + pixel, end, bottom - pixel, colors.light, alpha);
        fill(graphics, rowStart, top, rowEnd, top + pixel, colors.light, alpha);
        fill(graphics, rowStart, bottom - pixel, rowEnd, bottom, colors.shade, alpha);
        pose.popMatrix();
    }

    private static void fill(GuiGraphicsExtractor graphics, int left, int top, int right, int bottom, int color, float alpha) {
        if (right > left) {
            graphics.fill(left, top, right, bottom, ARGB.color(alpha, color));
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
    private static void frame(GuiGraphicsExtractor graphics, int x, int y, int width, int tint) {
        int half = FRAME / 2;
        int end = x + width - half;
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, BACKGROUND, FRAME, FRAME, 0, 0, x, y, half, FRAME, tint);
        for (int from = x + half; from < end; from += MIDDLE) {
            graphics.blitSprite(RenderPipelines.GUI_TEXTURED, BACKGROUND, FRAME, FRAME, MIDDLE_FROM, 0, from, y,
                    Math.min(MIDDLE, end - from), FRAME, tint);
        }
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, BACKGROUND, FRAME, FRAME, half, 0, end, y, half, FRAME, tint);
    }

    /**
     * What the state takes off or gives, as written on it: for the points taken off, as many as it says but at most as
     * many as the player has; for the damage over time, the health points he loses every second, and for Poison Sauvage
     * for each action point he spends; null if it says no number.
     */
    @Nullable
    private static String amount(LocalPlayer player, MobEffectInstance effect) {
        if (effect.is(DofusEffectRegistry.ACTION_POINTS_LOSS) || effect.is(DofusEffectRegistry.MOVEMENT_POINTS_LOSS)) {
            int lost = effect.is(DofusEffectRegistry.ACTION_POINTS_LOSS) ? ActionPoints.locked(player) : MovementPoints.locked(player);
            return lost > 0 ? "-" + lost : null;
        }
        if (effect.getEffect().value() instanceof DamageOverTime.Effect) {
            return healthLost("second", DamageOverTime.perSecond(player, effect));
        }
        if (effect.is(DofusEffectRegistry.WILD_POISON)) {
            return healthLost("action_point", Poisons.perActionPoint(player, effect));
        }
        return DofusEffectRegistry.amount(effect);
    }

    private static String healthLost(String per, int points) {
        return Component.translatable("dofuscraft.states.health_per_" + per, points > 0 ? "-" + points : "0").getString();
    }

    /**
     * A square tile of this state, {@link #FRAME} wide, its icon alone in it, with this much of its time left (1 to 0): the
     * ones above the mobs (see MobLabels).
     */
    public static void icon(GuiGraphicsExtractor graphics, Holder<MobEffect> state, int x, int y, float left, float alpha) {
        Colors colors = state.value().isBeneficial() ? BENEFICIAL : HARMFUL;
        frame(graphics, x, y, FRAME, ARGB.color(ALPHA * alpha, colors.frame));
        bar(graphics, x, y, FRAME, left, colors, 1, ALPHA * alpha);
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, Hud.getMobEffectSprite(state), x + ICON_OFFSET, y + ICON_OFFSET, ICON, ICON,
                ARGB.white(alpha));
    }

    /** Of a tile: the tint of its frame, and the bar in it with its light and its shade. */
    private record Colors(int frame, int bar, int light, int shade) {
    }

    /** The strength of a state, and the ticks it had left at the last tick and when it was given. */
    private record Timer(int amplifier, int left, int full) {
    }
}
