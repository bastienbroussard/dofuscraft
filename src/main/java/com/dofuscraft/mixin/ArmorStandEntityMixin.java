package com.dofuscraft.mixin;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.DofusEquipmentItem;
import com.dofuscraft.DofusEquipmentType;
import com.dofuscraft.WeaponHolding;
import com.dofuscraft.fight.Fights;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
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

import java.util.ArrayList;
import java.util.List;

@Mixin(ArmorStand.class)
public abstract class ArmorStandEntityMixin {
    @Shadow public abstract void setShowArms(boolean showArms);

    @Inject(at = @At("HEAD"), method = "interact", cancellable = true)
    public void interact(Player player, InteractionHand hand, Vec3 hitPos, CallbackInfoReturnable<InteractionResult> callback) {
        if (hand != InteractionHand.MAIN_HAND) {
            callback.setReturnValue(InteractionResult.PASS);
            return;
        }
        // the weapon held is that of the equipment, which can't be changed in a fight (see DofusEquipmentSlot#isLocked)
        if (WeaponHolding.isHeld(player) && Fights.isInFight(player)) {
            callback.setReturnValue(InteractionResult.FAIL);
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

    // what is taken off where it is clicked, the first one it wears: by its height; in the middle, on its left side the
    // shield (on its forearm) first, on its right one the weapon (in its hand), then the items of the middle, then the
    // other one
    @Unique
    private List<DofusEquipmentType> dofusCraft$getArmorItemFromHitPos(Vec3 hitPos) {
        if (hitPos.y < 0.6) {
            return List.of(DofusEquipmentType.BOOTS);
        }
        if (hitPos.y >= 1.6) {
            return List.of(DofusEquipmentType.HAT);
        }
        float yaw = this.dofusCraft$self().getYRot() * Mth.DEG_TO_RAD;
        double left = hitPos.x * Mth.cos(yaw) + hitPos.z * Mth.sin(yaw);
        List<DofusEquipmentType> types = new ArrayList<>();
        if (left > 0.15) {
            types.add(DofusEquipmentType.SHIELD);
        } else if (left < -0.15) {
            types.add(DofusEquipmentType.WEAPON);
        }
        if (hitPos.y < 1.2) {
            types.addAll(List.of(DofusEquipmentType.RING, DofusEquipmentType.BELT, DofusEquipmentType.CLOAK));
        } else {
            types.add(DofusEquipmentType.AMULET);
        }
        for (DofusEquipmentType hand : List.of(DofusEquipmentType.WEAPON, DofusEquipmentType.SHIELD)) {
            if (!types.contains(hand)) {
                types.add(hand);
            }
        }
        return types;
    }

    // its arms shown while it wears something on them: a ring, a weapon or a shield
    @Unique
    private void dofusCraft$updateArms() {
        boolean worn = false;
        for (DofusEquipmentType type : List.of(DofusEquipmentType.RING, DofusEquipmentType.WEAPON, DofusEquipmentType.SHIELD)) {
            worn |= !DofusEquipment.get(this.dofusCraft$self(), type.getId()).isEmpty();
        }
        this.setShowArms(worn);
    }

    @Unique
    private void dofusCraft$equip(Player player, DofusEquipmentType equipmentType, ItemStack handStack) {
        // put item on armor stand
        var item = (DofusEquipmentItem) handStack.getItem();
        DofusEquipment.set(this.dofusCraft$self(), equipmentType.getId(), handStack);

        // show its arms for a ring, a weapon or a shield
        this.dofusCraft$updateArms();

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

        // hide its arms once nothing is on them
        this.dofusCraft$updateArms();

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
