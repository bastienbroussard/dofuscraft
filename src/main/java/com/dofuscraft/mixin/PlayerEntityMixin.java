package com.dofuscraft.mixin;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusEquipment;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.network.DamageNumberPayload;
import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.gamerules.GameRules;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Player.class)
public abstract class PlayerEntityMixin {
    // the characteristics of Dofus, the action points to cast spells included
    @ModifyReturnValue(method = "createAttributes", at = @At("RETURN"))
    private static AttributeSupplier.Builder dofuscraft$addCharacteristics(AttributeSupplier.Builder attributes) {
        for (Characteristic characteristic : Characteristic.values()) {
            attributes.add(characteristic.getAttribute());
        }
        return attributes;
    }

    // the Dofus equipment drops with the rest of the inventory (else it is kept on respawn, see DofusEquipment)
    @Inject(method = "dropEquipment", at = @At("TAIL"))
    private void dofuscraft$dropEquipment(ServerLevel world, CallbackInfo callback) {
        if (!world.getGameRules().get(GameRules.KEEP_INVENTORY)) {
            Player player = (Player) (Object) this;
            DofusEquipment.takeAll(player, stack -> {
                ItemEntity drop = player.createItemStackToDrop(stack, true, false);
                if (drop != null) {
                    player.level().addFreshEntity(drop);
                }
            });
        }
    }

    // the experience of Minecraft is the one of Dofus: what still gives it (the /xp command, the orbs being gone) gives
    // the one of Dofus, and the experience to the next level is the one of Dofus (for /xp query), see PlayerLevel
    @Inject(method = "giveExperiencePoints", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$giveDofusExperience(int experience, CallbackInfo callback) {
        if ((Object) this instanceof ServerPlayer player) {
            PlayerLevel.addExperience(player, experience);
        }
        callback.cancel();
    }

    @Inject(method = "giveExperienceLevels", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$giveDofusLevels(int levels, CallbackInfo callback) {
        if ((Object) this instanceof ServerPlayer player) {
            PlayerLevel.addLevels(player, levels);
        }
        callback.cancel();
    }

    @Inject(method = "getXpNeededForNextLevel", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$dofusExperienceNeeded(CallbackInfoReturnable<Integer> callback) {
        callback.setReturnValue(Math.clamp(PlayerLevel.neededForNextLevel((Player) (Object) this), 1, Integer.MAX_VALUE));
    }

    // a critical hit with a weapon (falling on the target): the 1.5 times damage are dealt right after this check
    @Inject(method = "canCriticalAttack", at = @At("RETURN"))
    private void dofuscraft$markCriticalHit(Entity target, CallbackInfoReturnable<Boolean> callback) {
        if (callback.getReturnValueZ() && target instanceof LivingEntity living && !living.level().isClientSide()) {
            DamageNumberPayload.markCriticalHit(living);
        }
    }
}
