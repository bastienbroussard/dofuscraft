package com.dofuscraft.mixin;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ExperienceOrb;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * No experience orbs: those made by hand (breeding, trading, fishing...) never get into the world, see
 * VanillaExperience.
 */
@Mixin(ServerLevel.class)
public abstract class ServerLevelMixin {
    @Inject(method = "addFreshEntity", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noExperienceOrbs(Entity entity, CallbackInfoReturnable<Boolean> callback) {
        if (entity instanceof ExperienceOrb) {
            callback.setReturnValue(false);
        }
    }
}
