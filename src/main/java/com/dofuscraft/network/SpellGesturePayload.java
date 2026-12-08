package com.dofuscraft.network;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.spell.SpellGesture;
import io.netty.buffer.ByteBuf;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;

/**
 * A player casts a spell with a gesture (SpellGesture): for the players around to see it. He plays his own as he casts
 * it.
 */
public record SpellGesturePayload(int entityId, SpellGesture gesture) implements CustomPacketPayload {
    public static final Type<SpellGesturePayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "spell_gesture"));
    private static final StreamCodec<ByteBuf, SpellGesture> GESTURE = ByteBufCodecs.idMapper(id -> SpellGesture.values()[id],
            SpellGesture::ordinal);
    public static final StreamCodec<RegistryFriendlyByteBuf, SpellGesturePayload> CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, SpellGesturePayload::entityId,
            GESTURE, SpellGesturePayload::gesture,
            SpellGesturePayload::new);

    /** Tells the players seeing the player, never himself, that he makes the gesture. On the server. */
    public static void sendAround(ServerPlayer player, SpellGesture gesture) {
        SpellGesturePayload payload = new SpellGesturePayload(player.getId(), gesture);
        for (ServerPlayer other : PlayerLookup.tracking(player)) {
            if (other != player) {
                ServerPlayNetworking.send(other, payload);
            }
        }
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
