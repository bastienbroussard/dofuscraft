package com.dofuscraft.mixin;

import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerInput;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The offhand of Minecraft is not there, the Dofus equipment and the cell of the weapon in its place (see
 * PlayerScreenHandlerMixin, WeaponHolding): its key (F) over a slot swaps nothing with it, else the item would go where
 * it can't be seen, the equipment too (see ServerGamePacketListenerMixin for the key out of the screens).
 */
@Mixin(AbstractContainerMenu.class)
public abstract class ContainerMenuMixin {
    @Inject(method = "doClick", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noOffhandSwap(int slotIndex, int buttonNum, ContainerInput containerInput, Player player,
                                          CallbackInfo callback) {
        if (containerInput == ContainerInput.SWAP && buttonNum == Inventory.SLOT_OFFHAND) {
            callback.cancel();
        }
    }
}
