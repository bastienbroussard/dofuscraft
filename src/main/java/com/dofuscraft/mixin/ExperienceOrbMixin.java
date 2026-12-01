package com.dofuscraft.mixin;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * No experience orbs (see VanillaExperience): the mobs, the blocks, the furnaces, the grindstones and the bottles o'
 * enchanting award none, and those of a world from before vanish.
 */
@Mixin(ExperienceOrb.class)
public abstract class ExperienceOrbMixin {
    @Inject(method = "award", at = @At("HEAD"), cancellable = true)
    private static void dofuscraft$awardNothing(ServerLevel level, Vec3 position, int amount, CallbackInfo callback) {
        callback.cancel();
    }

    @Inject(method = "awardWithDirection", at = @At("HEAD"), cancellable = true)
    private static void dofuscraft$awardNothingWithDirection(ServerLevel level, Vec3 position, Vec3 direction, int amount,
                                                             CallbackInfo callback) {
        callback.cancel();
    }

    @Inject(method = "tick", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$vanish(CallbackInfo callback) {
        ExperienceOrb orb = (ExperienceOrb) (Object) this;
        if (!orb.level().isClientSide()) {
            orb.discard();
        }
        callback.cancel();
    }

    @Inject(method = "playerTouch", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$giveNothing(Player player, CallbackInfo callback) {
        callback.cancel();
    }
}
