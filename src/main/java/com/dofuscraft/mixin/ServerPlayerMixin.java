package com.dofuscraft.mixin;

import com.dofuscraft.PlayerLevel;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** /xp set: the level and the experience of Dofus, see PlayerLevel. */
@Mixin(ServerPlayer.class)
public abstract class ServerPlayerMixin {
    @Inject(method = "setExperienceLevels", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$setDofusLevel(int level, CallbackInfo callback) {
        PlayerLevel.setLevel((ServerPlayer) (Object) this, level);
        callback.cancel();
    }

    @Inject(method = "setExperiencePoints", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$setDofusExperience(int experience, CallbackInfo callback) {
        PlayerLevel.setExperienceInLevel((ServerPlayer) (Object) this, experience);
        callback.cancel();
    }
}
