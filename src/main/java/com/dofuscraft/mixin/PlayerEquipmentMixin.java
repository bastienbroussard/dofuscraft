package com.dofuscraft.mixin;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.WeaponHolding;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.player.PlayerEquipment;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * The weapon a player holds (see WeaponHolding) is the item of his main hand, in place of the one of his hotbar: drawn
 * in his hand, used, sent to the players around. What is put in his hand then goes in its slot, but for the players
 * of the others (their main hand only told by the server, the weapon coming with their equipment).
 */
@Mixin(PlayerEquipment.class)
public abstract class PlayerEquipmentMixin {
    @Shadow
    @Final
    private Player player;

    @Inject(method = "get", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$weaponHeld(EquipmentSlot slot, CallbackInfoReturnable<ItemStack> callback) {
        if (slot == EquipmentSlot.MAINHAND && WeaponHolding.isHeld(this.player)) {
            callback.setReturnValue(WeaponHolding.weapon(this.player));
        }
    }

    @Inject(method = "set", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$weaponHeldSet(EquipmentSlot slot, ItemStack itemStack, CallbackInfoReturnable<ItemStack> callback) {
        boolean others = this.player.level().isClientSide() && !this.player.isLocalPlayer();
        if (slot == EquipmentSlot.MAINHAND && !others && WeaponHolding.isHeld(this.player)) {
            ItemStack before = WeaponHolding.weapon(this.player);
            DofusEquipment.set(this.player, DofusEquipment.WEAPON, itemStack);
            callback.setReturnValue(before);
        }
    }
}
