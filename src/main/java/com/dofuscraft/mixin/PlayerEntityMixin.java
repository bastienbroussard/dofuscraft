package com.dofuscraft.mixin;

import com.dofuscraft.DofusEquipment;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.world.rule.GameRules;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(PlayerEntity.class)
public abstract class PlayerEntityMixin {
    // the Dofus equipment drops with the rest of the inventory (else it is kept on respawn, see DofusEquipment)
    @Inject(method = "dropInventory", at = @At("TAIL"))
    private void dofuscraft$dropEquipment(ServerWorld world, CallbackInfo callback) {
        if (!world.getGameRules().getValue(GameRules.KEEP_INVENTORY)) {
            PlayerEntity player = (PlayerEntity) (Object) this;
            DofusEquipment.takeAll(player, stack -> player.dropItem(stack, true, false));
        }
    }
}
