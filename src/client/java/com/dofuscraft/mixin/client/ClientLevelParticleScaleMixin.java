package com.dofuscraft.mixin.client;

import com.dofuscraft.particle.ParticleScale;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;

/**
 * The particles an entity makes on a client as it ticks (its steps, its fuse, its trail...) are as big as it is (see
 * ParticleScale).
 */
@Mixin(ClientLevel.class)
public abstract class ClientLevelParticleScaleMixin {
    @WrapMethod(method = "tickNonPassenger")
    private void dofuscraft$particlesAtItsSize(Entity entity, Operation<Void> original) {
        float previous = ParticleScale.begin(ParticleScale.of(entity));
        try {
            original.call(entity);
        } finally {
            ParticleScale.end(previous);
        }
    }

    @WrapMethod(method = "tickPassenger")
    private void dofuscraft$passengerParticlesAtItsSize(Entity vehicle, Entity entity, Operation<Void> original) {
        float previous = ParticleScale.begin(ParticleScale.of(entity));
        try {
            original.call(vehicle, entity);
        } finally {
            ParticleScale.end(previous);
        }
    }
}
