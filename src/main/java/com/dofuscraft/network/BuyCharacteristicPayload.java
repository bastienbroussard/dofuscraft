package com.dofuscraft.network;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.PlayerLevel;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

/**
 * A player clicked a "+" of its characteristics: it spends its capital on up to this many points of base of the
 * characteristic (by its name), as many as it can pay, see PlayerLevel.
 */
public record BuyCharacteristicPayload(String characteristic, int points) implements CustomPacketPayload {
    public static final Type<BuyCharacteristicPayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "buy_characteristic"));
    public static final StreamCodec<RegistryFriendlyByteBuf, BuyCharacteristicPayload> CODEC = StreamCodec.composite(
            ByteBufCodecs.STRING_UTF8, BuyCharacteristicPayload::characteristic,
            ByteBufCodecs.VAR_INT, BuyCharacteristicPayload::points,
            BuyCharacteristicPayload::new);
    // the most a click buys
    private static final int MAX_POINTS = 100;

    public static void receive(BuyCharacteristicPayload payload, ServerPlayNetworking.Context context) {
        for (Characteristic characteristic : Characteristic.values()) {
            if (characteristic.getName().equals(payload.characteristic())) {
                PlayerLevel.buy(context.player(), characteristic, Math.clamp(payload.points(), 0, MAX_POINTS));
            }
        }
    }

    @Override
    public Type<BuyCharacteristicPayload> type() {
        return TYPE;
    }
}
