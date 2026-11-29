package com.dofuscraft.render.effect;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.RotationAxis;

import java.util.ArrayList;
import java.util.List;

/**
 * Camera shake, applied to the view like the vanilla hurt tilt (see GameRendererMixin), so it never changes where
 * the player aims. Scaled by the vanilla "Distortion Effects" accessibility option.
 */
@Environment(EnvType.CLIENT)
public final class ScreenShake {
    // rotation at full intensity, in degrees
    private static final float MAX_PITCH = 2.5f;
    private static final float MAX_YAW = 2.5f;
    private static final float MAX_ROLL = 1.5f;
    private static final int RAMP_UP_TICKS = 3;

    private record Shake(float intensity, int duration, int[] age) {
        float envelope(float tickDelta) {
            float time = this.age[0] + tickDelta;
            float rampUp = Math.min(1f, time / RAMP_UP_TICKS);
            float fade = 1f - MathHelper.clamp(time / this.duration, 0f, 1f);
            return this.intensity * rampUp * fade * fade;
        }
    }

    private static final List<Shake> SHAKES = new ArrayList<>();
    private static int time = 0;

    private ScreenShake() {
    }

    /**
     * @param intensity 0 to 1
     */
    public static void add(float intensity, int durationTicks) {
        if (intensity > 0 && durationTicks > 0) {
            SHAKES.add(new Shake(Math.min(intensity, 1f), durationTicks, new int[]{0}));
        }
    }

    public static void tick() {
        time++;
        SHAKES.removeIf(shake -> ++shake.age[0] >= shake.duration);
    }

    public static void clear() {
        SHAKES.clear();
    }

    public static void apply(MatrixStack matrices, float tickDelta) {
        if (SHAKES.isEmpty()) {
            return;
        }

        float intensity = 0;
        for (Shake shake : SHAKES) {
            intensity = Math.max(intensity, shake.envelope(tickDelta));
        }
        float scale = MinecraftClient.getInstance().options.getDistortionEffectScale().getValue().floatValue();
        // squared, so that weak shakes stay subtle
        float amount = intensity * intensity * scale;
        if (amount <= 0) {
            return;
        }

        float t = time + tickDelta;
        matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(MAX_PITCH * amount * noise(t, 0f)));
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(MAX_YAW * amount * noise(t, 17.3f)));
        matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(MAX_ROLL * amount * noise(t, 41.9f)));
    }

    /** Smooth pseudo-random value between -1 and 1, a few shakes per second. */
    private static float noise(float t, float seed) {
        return 0.5f * MathHelper.sin(t * 2.1f + seed)
                + 0.3f * MathHelper.sin(t * 3.7f + seed * 1.7f)
                + 0.2f * MathHelper.sin(t * 6.3f + seed * 2.3f);
    }
}
