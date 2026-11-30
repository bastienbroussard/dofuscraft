package com.dofuscraft.mixin;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.registry.DofusAttributeRegistry;
import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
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
    // the action points to cast spells, see ActionPoints
    @ModifyReturnValue(method = "createAttributes", at = @At("RETURN"))
    private static AttributeSupplier.Builder dofuscraft$addActionPoints(AttributeSupplier.Builder attributes) {
        return attributes.add(DofusAttributeRegistry.ACTION_POINTS);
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

    // a critical hit with a weapon (falling on the mob): the 1.5 times damage are dealt right after this check
    @Inject(method = "canCriticalAttack", at = @At("RETURN"))
    private void dofuscraft$markCriticalHit(Entity target, CallbackInfoReturnable<Boolean> callback) {
        if (callback.getReturnValueZ() && target instanceof DofusMobEntity mob && !mob.level().isClientSide()) {
            mob.markCriticalHit();
        }
    }
}
