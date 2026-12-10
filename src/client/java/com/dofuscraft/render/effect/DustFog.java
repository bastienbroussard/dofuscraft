package com.dofuscraft.render.effect;

import com.dofuscraft.registry.DofusEffectRegistry;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.fog.FogData;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;

/**
 * The dust of the dustmight in the eyes (its Nuage de Poupoussière, see DustmightEntity): while the player has lost
 * range to it (DofusEffectRegistry#RANGE_LOSS), a fog of dust closes in around him and he sees only a few cells away.
 * Its distances are at his size, a tiny player seeing as many of his cells as a normal one (see Miniature). It thickens
 * and clears in half a second. Laid over the fog of Minecraft as it is worked out each frame (see FogRendererMixin):
 * it only ever brings it closer.
 */
@Environment(EnvType.CLIENT)
public final class DustFog {
    // where the dust starts to hide things and where nothing is seen any more, in blocks at the normal size (1 and 4
    // cells): an eighth of that for a tiny player
    private static final float START = 2f;
    private static final float END = 8f;
    // how much thicker or clearer it gets each tick
    private static final float FADE_PER_TICK = 0.1f;
    // the grey-green of the cloud of the dustmight, lit like where the player is: never brighter than the room
    private static final int COLOR = 0x9AA88A;
    private static final float MIN_LIGHT = 0.15f;

    // 0 without dust, 1 thick, now and a tick before
    private static float density;
    private static float previousDensity;

    private DustFog() {
    }

    /** Thickens while the player has lost range, clears without it. Called at the end of each client tick. */
    public static void tick(Minecraft client) {
        previousDensity = density;
        boolean dusted = client.player != null && client.player.hasEffect(DofusEffectRegistry.RANGE_LOSS);
        density = Mth.approach(density, dusted ? 1f : 0f, FADE_PER_TICK);
    }

    /** Brings the fog seen through this camera closer, as thick as the dust now. */
    public static void apply(FogData fog, Camera camera, ClientLevel level, float partialTick) {
        float amount = Mth.lerp(partialTick, previousDensity, density);
        if (amount <= 0 || !(camera.entity() instanceof LivingEntity viewer)) {
            return;
        }
        float scale = Math.min(1f, viewer.getScale());
        fog.environmentalStart = closer(fog.environmentalStart, START * scale, amount);
        fog.environmentalEnd = closer(fog.environmentalEnd, END * scale, amount);
        fog.skyEnd = closer(fog.skyEnd, END * scale, amount);
        fog.cloudEnd = closer(fog.cloudEnd, END * scale, amount);
        float light = MIN_LIGHT + (1 - MIN_LIGHT) * level.getMaxLocalRawBrightness(camera.blockPosition()) / 15f;
        fog.color.set(Mth.lerp(amount, fog.color.x(), ARGB.redFloat(COLOR) * light),
                Mth.lerp(amount, fog.color.y(), ARGB.greenFloat(COLOR) * light),
                Mth.lerp(amount, fog.color.z(), ARGB.blueFloat(COLOR) * light), fog.color.w());
    }

    // a distance of the fog brought toward the one of the dust as it thickens, never pushed further
    private static float closer(float distance, float dust, float amount) {
        return Math.min(distance, Mth.lerp(amount, distance, dust));
    }
}
