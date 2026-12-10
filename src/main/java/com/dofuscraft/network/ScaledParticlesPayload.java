package com.dofuscraft.network;

import com.dofuscraft.DofusCraft;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.network.protocol.game.ClientboundLevelParticlesPacket;
import net.minecraft.resources.Identifier;

/**
 * Particles sent by the server made by something of another size than the normal one (see ParticleScale): the packet
 * of Minecraft sending them, and how many times their normal size they are. The client makes them as it makes the
 * others, that big.
 */
public record ScaledParticlesPayload(float scale, ClientboundLevelParticlesPacket particles) implements CustomPacketPayload {
    public static final Type<ScaledParticlesPayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "scaled_particles"));
    public static final StreamCodec<RegistryFriendlyByteBuf, ScaledParticlesPayload> CODEC = StreamCodec.composite(
            ByteBufCodecs.FLOAT, ScaledParticlesPayload::scale,
            ClientboundLevelParticlesPacket.STREAM_CODEC, ScaledParticlesPayload::particles,
            ScaledParticlesPayload::new);

    @Override
    public Type<ScaledParticlesPayload> type() {
        return TYPE;
    }
}
