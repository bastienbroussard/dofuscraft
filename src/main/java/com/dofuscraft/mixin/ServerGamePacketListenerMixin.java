package com.dofuscraft.mixin;

import net.minecraft.network.protocol.game.ServerboundPlayerActionPacket;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The key of the offhand (F) swaps nothing with it, the offhand of Minecraft not being there (see ContainerMenuMixin):
 * it would take the item of the hotbar where it can't be seen, or the weapon held (see WeaponHolding) off its slot,
 * the Baguette Rikiki too in a fight (see DofusEquipmentSlot#isLocked).
 */
@Mixin(ServerGamePacketListenerImpl.class)
public abstract class ServerGamePacketListenerMixin {
    @Inject(method = "handlePlayerAction", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noOffhandSwap(ServerboundPlayerActionPacket packet, CallbackInfo callback) {
        if (packet.getAction() == ServerboundPlayerActionPacket.Action.SWAP_ITEM_WITH_OFFHAND) {
            callback.cancel();
        }
    }
}
