package com.dofuscraft.mixin;

import com.dofuscraft.particle.ParticleScale;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;

/**
 * The particles a player makes as he ticks (the states burning him...) are as big as he is (see ParticleScale): he
 * ticks with his connection, not with the other entities.
 */
@Mixin(ServerPlayer.class)
public abstract class ServerPlayerParticleScaleMixin {
    @WrapMethod(method = "doTick")
    private void dofuscraft$particlesAtHisSize(Operation<Void> original) {
        float previous = ParticleScale.begin(((ServerPlayer) (Object) this).getScale());
        try {
            original.call();
        } finally {
            ParticleScale.end(previous);
        }
    }
}
