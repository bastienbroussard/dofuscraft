package com.dofuscraft.mixin;

import com.dofuscraft.DofusEquipmentSlot;
import net.minecraft.network.protocol.game.ServerboundPlayerActionPacket;
import net.minecraft.network.protocol.game.ServerboundSetCreativeModeSlotPacket;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The key of the offhand (F) swaps nothing with it, the offhand of Minecraft not being there (see ContainerMenuMixin):
 * it would take the item of the hotbar where it can't be seen, or the weapon held (see WeaponHolding) off its slot,
 * the Baguette Rikiki too in a fight (see DofusEquipmentSlot#isLocked).
 * <p>
 * And the slots of the Dofus equipment changed in the creative inventory, after the ones of Minecraft, the only ones it
 * takes.
 */
@Mixin(ServerGamePacketListenerImpl.class)
public abstract class ServerGamePacketListenerMixin {
    @Shadow
    public ServerPlayer player;

    @Inject(method = "handlePlayerAction", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noOffhandSwap(ServerboundPlayerActionPacket packet, CallbackInfo callback) {
        if (packet.getAction() == ServerboundPlayerActionPacket.Action.SWAP_ITEM_WITH_OFFHAND) {
            callback.cancel();
        }
    }

    // once in creative
    @Inject(method = "handleSetCreativeModeSlot", cancellable = true, at = @At(value = "INVOKE", ordinal = 0,
            target = "Lnet/minecraft/network/protocol/game/ServerboundSetCreativeModeSlotPacket;slotNum()S"))
    private void dofuscraft$setEquipment(ServerboundSetCreativeModeSlotPacket packet, CallbackInfo callback) {
        AbstractContainerMenu menu = this.player.inventoryMenu;
        int index = packet.slotNum();
        if (index >= 0 && index < menu.slots.size() && menu.getSlot(index) instanceof DofusEquipmentSlot slot) {
            // a copy, its effects rolled as it is put on: the client told of them, as of what was refused
            ItemStack stack = packet.itemStack();
            slot.setByCreative(this.player, stack.copy());
            menu.setRemoteSlot(index, stack);
            menu.broadcastChanges();
            callback.cancel();
        }
    }
}
