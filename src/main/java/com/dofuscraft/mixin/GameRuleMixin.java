package com.dofuscraft.mixin;

import net.minecraft.world.level.gamerules.GameRule;
import net.minecraft.world.level.gamerules.GameRules;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(GameRule.class)
public abstract class GameRuleMixin {
    // the players keep their things when they die: keepInventory on by default, in the new worlds (its button in the
    // screen that creates them too). The worlds that set it keep their choice, /gamerule changes it
    @Inject(method = "defaultValue", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$keepInventory(CallbackInfoReturnable<Object> info) {
        if ((Object) this == GameRules.KEEP_INVENTORY) {
            info.setReturnValue(Boolean.TRUE);
        }
    }
}
