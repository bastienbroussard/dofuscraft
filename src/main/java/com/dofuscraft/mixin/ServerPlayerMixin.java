package com.dofuscraft.mixin;

import com.dofuscraft.PlayerLevel;
import com.dofuscraft.dungeon.Dungeons;
import com.dofuscraft.network.DamageNumberPayload;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.level.portal.TeleportTransition;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * /xp set: the level and the experience of Dofus, see PlayerLevel. The health a player loses shows above it for the
 * other players, like the one of the mobs (see DamageNumberPayload). Dead in a dungeon, it comes back at its way in
 * (see Dungeons#respawn).
 */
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

    // dead in a dungeon: back at its way in
    @Inject(method = "findRespawnPositionAndUseSpawnBlock", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$respawnInDungeon(boolean useCharge, TeleportTransition.PostTeleportTransition then,
                                             CallbackInfoReturnable<TeleportTransition> callback) {
        ServerPlayer player = (ServerPlayer) (Object) this;
        // not back from the End
        if (player.isDeadOrDying()) {
            TeleportTransition transition = Dungeons.respawn(player, then);
            if (transition != null) {
                callback.setReturnValue(transition);
            }
        }
    }

    @WrapMethod(method = "hurtServer")
    private boolean dofuscraft$showHealthLost(ServerLevel level, DamageSource source, float damage, Operation<Boolean> original) {
        ServerPlayer player = (ServerPlayer) (Object) this;
        float healthBefore = player.getHealth();
        boolean hurt = original.call(level, source, damage);
        DamageNumberPayload.healthLost(player, healthBefore);
        return hurt;
    }
}
