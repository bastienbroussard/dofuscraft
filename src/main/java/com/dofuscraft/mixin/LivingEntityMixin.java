package com.dofuscraft.mixin;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * No invulnerability after a hit, for the players and the mobs: vanilla ignores the hits of the half second after one
 * (but for what they deal more), so that blows follow each other in combos. Only for the hits of the players and the
 * mobs (their weapons, spells and projectiles): what has no one behind it, like lava, fire or a cactus, hurts every
 * tick and keeps it.
 */
@Mixin(LivingEntity.class)
public abstract class LivingEntityMixin {
    @Inject(method = "hurtServer", at = @At("HEAD"))
    private void dofuscraft$noInvulnerabilityAfterHit(ServerLevel level, DamageSource source, float damage,
                                                       CallbackInfoReturnable<Boolean> callback) {
        if (source.getEntity() != null) {
            ((LivingEntity) (Object) this).damageCooldownTime = 0;
        }
    }
}
