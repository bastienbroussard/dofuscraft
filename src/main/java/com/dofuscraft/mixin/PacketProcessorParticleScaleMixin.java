package com.dofuscraft.mixin;

import com.dofuscraft.particle.ParticleScale;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.minecraft.network.PacketListener;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;

/**
 * The particles made by what a player does (his spells, his attacks, his landings...) are as big as he is (see
 * ParticleScale): the packets of a player are handled at his size, on the server.
 */
@Mixin(targets = "net.minecraft.network.PacketProcessor$ListenerAndPacket")
public abstract class PacketProcessorParticleScaleMixin {
    @Shadow
    @Final
    private PacketListener listener;

    @WrapMethod(method = "handle")
    private void dofuscraft$particlesAtHisSize(Operation<Void> original) {
        if (!(this.listener instanceof ServerGamePacketListenerImpl game)) {
            original.call();
            return;
        }
        float previous = ParticleScale.begin(game.player.getScale());
        try {
            original.call();
        } finally {
            ParticleScale.end(previous);
        }
    }
}
