package com.dofuscraft.mixin.client;

import com.dofuscraft.particle.ParticleScale;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * The particles of the events of an entity on a client (its death, its hurt, the items it breaks...) are as big as it
 * is (see ParticleScale).
 */
@Mixin(ClientPacketListener.class)
public abstract class ClientPacketListenerParticleScaleMixin {
    @WrapOperation(method = "handleEntityEvent", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/Entity;handleEntityEvent(B)V"))
    private void dofuscraft$eventAtItsSize(Entity entity, byte event, Operation<Void> original) {
        float previous = ParticleScale.begin(ParticleScale.of(entity));
        try {
            original.call(entity, event);
        } finally {
            ParticleScale.end(previous);
        }
    }
}
