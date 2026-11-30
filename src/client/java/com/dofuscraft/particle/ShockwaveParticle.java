package com.dofuscraft.particle;

import com.dofuscraft.render.effect.ScreenShake;
import com.dofuscraft.render.effect.Shockwaves;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.NoRenderParticle;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.phys.Vec3;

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
    private final Vec3 position;
    private int nextWave = 0;

    protected ShockwaveParticle(ClientLevel world, double x, double y, double z, ShockwaveParticleEffect effect) {
        super(world, x, y, z);
        this.effect = effect;
        this.position = new Vec3(x, y, z);
        int span = Math.max(0, effect.waves() - 1) * Math.max(0, effect.interval());
        this.lifetime = span + 1;

        double distance = Minecraft.getInstance().gameRenderer.getMainCamera().position().distanceTo(this.position);
        float falloff = (float) Mth.clamp(1.0 - (distance - FULL_SHAKE_DISTANCE) / (NO_SHAKE_DISTANCE - FULL_SHAKE_DISTANCE), 0.0, 1.0);
        ScreenShake.add(effect.shake() * falloff, span + effect.duration());

        this.startDueWaves();
    }

    @Override
    public void tick() {
        this.startDueWaves();
        if (++this.age >= this.lifetime) {
            this.remove();
        }
    }

    private void startDueWaves() {
        while (this.nextWave < this.effect.waves() && this.nextWave * this.effect.interval() <= this.age) {
            float progress = this.effect.waves() > 1 ? (float) this.nextWave / (this.effect.waves() - 1) : 0f;
            float strength = this.effect.strength() * Mth.lerp(progress, 1f, LAST_WAVE_STRENGTH);
            Shockwaves.add(this.position, this.effect.radius(), strength, this.effect.duration());
            this.nextWave++;
        }
    }

    @Environment(EnvType.CLIENT)
    public static class Factory implements ParticleProvider<ShockwaveParticleEffect> {
        @Override
        public Particle createParticle(ShockwaveParticleEffect effect, ClientLevel world, double x, double y, double z,
                                       double velocityX, double velocityY, double velocityZ, RandomSource random) {
            return new ShockwaveParticle(world, x, y, z, effect);
        }
    }
}
