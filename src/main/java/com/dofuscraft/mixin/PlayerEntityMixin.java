package com.dofuscraft.mixin;

import com.dofuscraft.DofusEquipment;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.gamerules.GameRules;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Player.class)
public abstract class PlayerEntityMixin {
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
}
