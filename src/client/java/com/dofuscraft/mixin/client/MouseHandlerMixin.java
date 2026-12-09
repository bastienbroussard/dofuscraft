package com.dofuscraft.mixin.client;

import com.dofuscraft.WeaponHolding;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.MouseHandler;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * The cell of the weapon (see WeaponHolding) reached with the wheel like a slot of the hotbar, left of its first one:
 * scrolled to from the first slot or from the last one (around, like the hotbar), and from it to the last or the first
 * one. Only for a player wearing a weapon: without, the hotbar is scrolled as usual.
 */
@Environment(EnvType.CLIENT)
@Mixin(MouseHandler.class)
public abstract class MouseHandlerMixin {
    @WrapOperation(method = "onScroll", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/player/Inventory;setSelectedSlot(I)V"))
    private void dofuscraft$scrollToWeapon(Inventory inventory, int next, Operation<Void> setSelectedSlot) {
        Player player = inventory.player;
        if (WeaponHolding.weapon(player).isEmpty()) {
            setSelectedSlot.call(inventory, next);
            return;
        }
        int size = Inventory.getSelectionSize();
        int selected = inventory.getSelectedSlot();
        // the wheel moves one slot at a time: to the left if it is the one before
        boolean left = next == Math.floorMod(selected - 1, size);
        if (WeaponHolding.isHeld(player)) {
            // from the cell of the weapon: the last slot on its left (around), the first one on its right
            setSelectedSlot.call(inventory, left ? size - 1 : 0);
        } else if (left ? selected == 0 : selected == size - 1) {
            WeaponHolding.setByClient(player, true);
        } else {
            setSelectedSlot.call(inventory, next);
        }
    }
}
