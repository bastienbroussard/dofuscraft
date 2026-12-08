package com.dofuscraft.network;

import com.dofuscraft.DofusCraft;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

/** The player takes his weapon in his hand (true) or puts it away (false): sent by his client (see WeaponHolding). */
public record SelectWeaponPayload(boolean held) implements CustomPacketPayload {
    public static final Type<SelectWeaponPayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "select_weapon"));
    public static final StreamCodec<RegistryFriendlyByteBuf, SelectWeaponPayload> CODEC = StreamCodec.composite(
            ByteBufCodecs.BOOL, SelectWeaponPayload::held,
            SelectWeaponPayload::new);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
