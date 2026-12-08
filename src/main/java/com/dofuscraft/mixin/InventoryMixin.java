package com.dofuscraft.mixin;

import com.dofuscraft.WeaponHolding;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * The weapon held (see WeaponHolding): put away as the player picks a slot of his hotbar, the same one too; and the
 * item of the slot left alone while it is in his hand, not dropped in its place.
 */
@Mixin(Inventory.class)
public abstract class InventoryMixin {
    @Shadow
    @Final
    public Player player;

    @Inject(method = "setSelectedSlot", at = @At("HEAD"))
    private void dofuscraft$putWeaponAway(int selected, CallbackInfo callback) {
        if (WeaponHolding.isHeld(this.player)) {
            if (this.player.level().isClientSide()) {
                if (this.player.isLocalPlayer()) {
                    WeaponHolding.setByClient(this.player, false);
                }
            } else {
                WeaponHolding.set(this.player, false);
            }
        }
    }

    @Inject(method = "removeFromSelected", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noDropWithWeapon(boolean all, CallbackInfoReturnable<ItemStack> callback) {
        if (WeaponHolding.isHeld(this.player)) {
            callback.setReturnValue(ItemStack.EMPTY);
        }
    }
}
