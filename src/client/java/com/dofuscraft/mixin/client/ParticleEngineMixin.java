package com.dofuscraft.mixin.client;

import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.particle.snowstorm.SnowstormEmitter;
import com.dofuscraft.particle.snowstorm.SnowstormParticle;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleEngine;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * A particle is as big as what makes it (see ParticleScale): made by a tiny player, an insect of the Cache de
 * Kankreblath or their spells, it is shrunk as much, its size, its speed and its gravity, and a Snowstorm effect its
 * whole emitter. The ones of the blocks around a tiny player (the flame of a candle...) keep their size.
 */
@Mixin(ParticleEngine.class)
public class ParticleEngineMixin {
    @Inject(method = "add", at = @At("HEAD"))
    private void dofuscraft$atEmitterSize(Particle particle, CallbackInfo ci) {
        float scale = ParticleScale.current();
        if (scale == 1f || particle instanceof SnowstormParticle) {
            // the particles of a Snowstorm effect are made by its emitter, as big as it
            return;
        }
        if (particle instanceof SnowstormEmitter emitter) {
            emitter.setScale(scale);
            return;
        }
        ParticleAccessor access = (ParticleAccessor) particle;
        particle.scale(scale);
        particle.setParticleSpeed(access.dofuscraft$getXd() * scale, access.dofuscraft$getYd() * scale,
                access.dofuscraft$getZd() * scale);
        access.dofuscraft$setGravity(access.dofuscraft$getGravity() * scale);
    }
}
