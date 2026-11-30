package com.dofuscraft.mixin;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ExperienceOrb;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ExperienceOrb.class)
public abstract class ExperienceOrbMixin {
    // Mending doesn't take the experience to repair the items: the player gets all of it, see VanillaExperience
    @Inject(method = "repairPlayerItems", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$keepExperience(ServerPlayer player, int amount, CallbackInfoReturnable<Integer> callback) {
        callback.setReturnValue(amount);
    }
}
