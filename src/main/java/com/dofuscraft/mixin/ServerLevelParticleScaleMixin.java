package com.dofuscraft.mixin;

import com.dofuscraft.particle.ParticleScale;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.minecraft.network.protocol.Packet;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;

/**
 * The particles an entity makes as it ticks (its spells, its trail...) are as big as it is, and the ones sent at another
 * size than the normal one carry it to the players (see ParticleScale).
 */
@Mixin(ServerLevel.class)
public abstract class ServerLevelParticleScaleMixin {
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

    @WrapMethod(method = "sendParticles(Lnet/minecraft/server/level/ServerPlayer;ZDDDLnet/minecraft/network/protocol/Packet;)Z")
    private boolean dofuscraft$carrySize(ServerPlayer player, boolean overrideLimiter, double x, double y, double z, Packet<?> packet,
                                         Operation<Boolean> original) {
        return original.call(player, overrideLimiter, x, y, z, ParticleScale.carried(player, packet));
    }
}
