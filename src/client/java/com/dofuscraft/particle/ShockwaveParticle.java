package com.dofuscraft.particle;

import com.dofuscraft.render.effect.ScreenShake;
import com.dofuscraft.render.effect.Shockwaves;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.particle.NoRenderParticle;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleFactory;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.math.random.Random;

/**
 * Invisible particle playing a {@link ShockwaveParticleEffect}: shakes the screen of the local player depending on
 * the distance, and starts its rings one after the other.
 */
@Environment(EnvType.CLIENT)
public class ShockwaveParticle extends NoRenderParticle {
    // full shake up to this distance, fading out until the next one
    private static final double FULL_SHAKE_DISTANCE = 4.0;
    private static final double NO_SHAKE_DISTANCE = 32.0;
    // the last ring has this part of the strength of the first one
    private static final float LAST_WAVE_STRENGTH = 0.5f;

    private final ShockwaveParticleEffect effect;
    private final Vec3d position;
    private int nextWave = 0;

    protected ShockwaveParticle(ClientWorld world, double x, double y, double z, ShockwaveParticleEffect effect) {
        super(world, x, y, z);
        this.effect = effect;
        this.position = new Vec3d(x, y, z);
        int span = Math.max(0, effect.waves() - 1) * Math.max(0, effect.interval());
        this.maxAge = span + 1;

        double distance = MinecraftClient.getInstance().gameRenderer.getCamera().getCameraPos().distanceTo(this.position);
        float falloff = (float) MathHelper.clamp(1.0 - (distance - FULL_SHAKE_DISTANCE) / (NO_SHAKE_DISTANCE - FULL_SHAKE_DISTANCE), 0.0, 1.0);
        ScreenShake.add(effect.shake() * falloff, span + effect.duration());

        this.startDueWaves();
    }

    @Override
    public void tick() {
        this.startDueWaves();
        if (++this.age >= this.maxAge) {
            this.markDead();
        }
    }

    private void startDueWaves() {
        while (this.nextWave < this.effect.waves() && this.nextWave * this.effect.interval() <= this.age) {
            float progress = this.effect.waves() > 1 ? (float) this.nextWave / (this.effect.waves() - 1) : 0f;
            float strength = this.effect.strength() * MathHelper.lerp(progress, 1f, LAST_WAVE_STRENGTH);
            Shockwaves.add(this.position, this.effect.radius(), strength, this.effect.duration());
            this.nextWave++;
        }
    }

    @Environment(EnvType.CLIENT)
    public static class Factory implements ParticleFactory<ShockwaveParticleEffect> {
        @Override
        public Particle createParticle(ShockwaveParticleEffect effect, ClientWorld world, double x, double y, double z,
                                       double velocityX, double velocityY, double velocityZ, Random random) {
            return new ShockwaveParticle(world, x, y, z, effect);
        }
    }
}
