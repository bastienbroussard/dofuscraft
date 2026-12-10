package com.dofuscraft.render.hud;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.spell.BurningGlassEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;

/**
 * The player dazzled by the sunlight the ring of the Kankreblath gathers on him (see BurningGlassEntity): a warm light
 * coming down from the top of his screen, brighter and redder as it is about to burst into flames. It clears as soon as
 * he is under something: he is in the shade, safe.
 */
@Environment(EnvType.CLIENT)
public final class SunGlare {
    private static final Identifier ELEMENT = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "sun_glare");
    private static final int SUN = 0xFFE08A;
    private static final int FIRE = 0xFF7A28;
    private static final float FADE_PER_TICK = 0.14f;
    // how opaque it is at the top of the screen at its brightest, and how far down it comes, in shares of the screen
    private static final float TOP_ALPHA = 0.65f;
    private static final float HEIGHT = 0.75f;
    private static final float ALL_OVER_ALPHA = 0.1f;

    // how bright it is now and a tick before, and how close to bursting into flames
    private static float glare;
    private static float glareO;
    private static float focus;

    private SunGlare() {
    }

    public static void register() {
        HudElementRegistry.attachElementAfter(VanillaHudElements.MISC_OVERLAYS, ELEMENT,
                (graphics, deltaTracker) -> draw(graphics, deltaTracker.getGameTimeDeltaPartialTick(false)));
    }

    /** Called at the end of each client tick. */
    public static void tick(Minecraft client) {
        glareO = glare;
        float wanted = 0;
        LocalPlayer player = client.player;
        if (player != null && client.level != null) {
            for (Entity entity : client.level.entitiesForRendering()) {
                if (entity instanceof BurningGlassEntity glass && glass.target() == player && glass.isFocusing() && glass.reaches(player)) {
                    focus = glass.focus(0);
                    wanted = Math.max(wanted, 0.35f + 0.65f * focus);
                }
            }
        }
        glare = Mth.approach(glare, wanted, FADE_PER_TICK);
    }

    private static void draw(GuiGraphicsExtractor graphics, float partialTick) {
        float amount = Mth.lerp(partialTick, glareO, glare);
        if (amount <= 0) {
            return;
        }
        int color = ARGB.srgbLerp(focus * focus, SUN, FIRE);
        int width = graphics.guiWidth();
        int height = graphics.guiHeight();
        graphics.fill(0, 0, width, height, ARGB.color(ALL_OVER_ALPHA * amount, color));
        graphics.fillGradient(0, 0, width, (int) (height * HEIGHT), ARGB.color(TOP_ALPHA * amount, color), ARGB.color(0f, color));
    }
}
