package com.dofuscraft.network;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.PlayerLevel;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

/**
 * A player clicked the reset of its characteristics: all the points of base it bought are taken back and their capital
 * given back, see PlayerLevel.
 */
public record ResetCharacteristicsPayload() implements CustomPacketPayload {
    public static final ResetCharacteristicsPayload INSTANCE = new ResetCharacteristicsPayload();
    public static final Type<ResetCharacteristicsPayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "reset_characteristics"));
    public static final StreamCodec<RegistryFriendlyByteBuf, ResetCharacteristicsPayload> CODEC = StreamCodec.unit(INSTANCE);

    public static void receive(ResetCharacteristicsPayload payload, ServerPlayNetworking.Context context) {
        PlayerLevel.reset(context.player());
    }

    @Override
    public Type<ResetCharacteristicsPayload> type() {
        return TYPE;
    }
}
