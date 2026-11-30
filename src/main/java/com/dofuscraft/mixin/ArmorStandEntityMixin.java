package com.dofuscraft.mixin;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.DofusEquipmentItem;
import com.dofuscraft.DofusEquipmentType;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ArmorStand.class)
public abstract class ArmorStandEntityMixin {
    @Shadow public abstract void setShowArms(boolean showArms);

    @Inject(at = @At("HEAD"), method = "interactAt", cancellable = true)
    public void interactAt(Player player, Vec3 hitPos, InteractionHand hand, CallbackInfoReturnable<InteractionResult> callback) {
        if (hand != InteractionHand.MAIN_HAND) {
            callback.setReturnValue(InteractionResult.PASS);
            return;
        }

        ItemStack itemStack = player.getItemInHand(hand);
        if (itemStack.isEmpty()) {
            // hand is empty: try to retrieve armor from armor stand
            var potentialTypes = this.dofusCraft$getArmorItemFromHitPos(hitPos);
            boolean unequipped = false;
            for (var potentialType : potentialTypes) {
                if (!DofusEquipment.get(this.dofusCraft$self(), potentialType.getId()).isEmpty()) {
                    this.dofusCraft$unequip(player, potentialType, itemStack);
                    unequipped = true;
                    break;
                }
            }
            callback.setReturnValue(unequipped ? InteractionResult.SUCCESS : InteractionResult.FAIL);
        } else {
            // hand contains something: try to put armor in hand onto armor stand
            var item = itemStack.getItem();
            if (item instanceof DofusEquipmentItem equipmentItem) {
                if (!DofusEquipment.get(this.dofusCraft$self(), equipmentItem.getType().getId()).isEmpty()) {
                    // armor stand does already have an item of this type
                    callback.setReturnValue(InteractionResult.FAIL);
                }
                else {
                    // armor stand does not have an item of this type: we can safely equip it
                    this.dofusCraft$equip(player, equipmentItem.getType(), itemStack);
                    callback.setReturnValue(InteractionResult.SUCCESS);
                }
            } else {
                // item in hand is not an equipment item: does nothing
                callback.setReturnValue(InteractionResult.FAIL);
            }
        }
    }

    @Unique
    private DofusEquipmentType[] dofusCraft$getArmorItemFromHitPos(Vec3 hitPos) {
        if (hitPos.y < 0.6) {
            return new DofusEquipmentType[] { DofusEquipmentType.BOOTS };
        }
        else if (hitPos.y < 1.2) {
            return new DofusEquipmentType[] { DofusEquipmentType.RING, DofusEquipmentType.BELT, DofusEquipmentType.CLOAK };
        }
        else if (hitPos.y < 1.6) {
            return new DofusEquipmentType[] { DofusEquipmentType.AMULET };
        }
        else {
            return new DofusEquipmentType[] { DofusEquipmentType.HAT };
        }
    }

    @Unique
    private void dofusCraft$equip(Player player, DofusEquipmentType equipmentType, ItemStack handStack) {
        // put item on armor stand
        var item = (DofusEquipmentItem) handStack.getItem();
        DofusEquipment.set(this.dofusCraft$self(), equipmentType.getId(), handStack);

        // show arms if item is a ring
        if (equipmentType == DofusEquipmentType.RING) {
            this.setShowArms(true);
        }

        // remove item from player hand
        player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);

        // play sound an emit game event
        var entity = ((ArmorStand)(Object)this);
        if (!entity.level().isClientSide() && !entity.isSpectator()) {
            entity.level().playSound(null, entity.getX(), entity.getY(), entity.getZ(),
                    item.getEquipSound(), entity.getSoundSource(), 1.0f, 1.0f);
            entity.gameEvent(GameEvent.EQUIP);
        }
    }

    @Unique
    private void dofusCraft$unequip(Player player, DofusEquipmentType equipmentType, ItemStack handStack) {
        // remove item from armor stand
        var armorStandStack = DofusEquipment.get(this.dofusCraft$self(), equipmentType.getId());
        DofusEquipment.set(this.dofusCraft$self(), equipmentType.getId(), handStack);

        // hide arms if item is a ring
        if (equipmentType == DofusEquipmentType.RING) {
            this.setShowArms(false);
        }

        // add item to player hand
        player.setItemInHand(InteractionHand.MAIN_HAND, armorStandStack);

        // emit game event
        var entity = ((ArmorStand)(Object)this);
        entity.gameEvent(GameEvent.UNEQUIP);
    }

    // its Dofus equipment drops when it breaks, like its armor
    @Inject(at = @At("TAIL"), method = "brokenByAnything")
    private void dofusCraft$dropEquipment(ServerLevel world, DamageSource damageSource, CallbackInfo callback) {
        var entity = this.dofusCraft$self();
        DofusEquipment.takeAll(entity, stack -> Block.popResource(entity.level(), entity.blockPosition().above(), stack));
    }

    @Unique
    private ArmorStand dofusCraft$self() {
        return (ArmorStand) (Object) this;
    }
}
