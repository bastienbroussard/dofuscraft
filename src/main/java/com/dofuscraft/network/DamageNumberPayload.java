package com.dofuscraft.network;

import com.dofuscraft.DofusCraft;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;

/**
 * A mob lost health: the players around see how much above it, bigger the more of its health it was ({@code ratio},
 * of its maximum health), and apart when it was a critical hit.
 */
public record DamageNumberPayload(int entityId, int points, float ratio, boolean critical) implements CustomPacketPayload {
    public static final Type<DamageNumberPayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "damage_number"));
    public static final StreamCodec<RegistryFriendlyByteBuf, DamageNumberPayload> CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, DamageNumberPayload::entityId,
            ByteBufCodecs.VAR_INT, DamageNumberPayload::points,
            ByteBufCodecs.FLOAT, DamageNumberPayload::ratio,
            ByteBufCodecs.BOOL, DamageNumberPayload::critical,
            DamageNumberPayload::new);

    public static void send(Entity victim, int points, float ratio, boolean critical) {
        DamageNumberPayload payload = new DamageNumberPayload(victim.getId(), points, ratio, critical);
        for (ServerPlayer player : PlayerLookup.tracking(victim)) {
            ServerPlayNetworking.send(player, payload);
        }
    }

    @Override
    public Type<DamageNumberPayload> type() {
        return TYPE;
    }
}
