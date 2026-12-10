package com.dofuscraft.mixin.client;

import com.dofuscraft.particle.ParticleScale;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.minecraft.client.particle.TrackingEmitter;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;

/**
 * The stars of a critical hit (and the totem) burst out of an entity as big as it is (see ParticleScale): an insect of
 * the Cache de Kankreblath sparkles an eighth as much.
 */
@Mixin(TrackingEmitter.class)
public abstract class TrackingEmitterMixin {
    @Shadow
    @Final
    private Entity entity;

    @WrapMethod(method = "tick")
    private void dofuscraft$particlesAtItsSize(Operation<Void> original) {
        float previous = ParticleScale.begin(ParticleScale.of(this.entity));
        try {
            original.call();
        } finally {
            ParticleScale.end(previous);
        }
    }
}
