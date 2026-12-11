package com.dofuscraft.mixin;

import com.dofuscraft.spell.CreatureStates;
import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Damage takes whole health points off, whatever took a part of it: what is left of it after the armor and the effects is
 * rounded, at least 1.
 * <p>
 * The states of Dofus on a creature are told to the players around as they change, see CreatureStates.
 * <p>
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

    @ModifyReturnValue(method = "getDamageAfterMagicAbsorb", at = @At("RETURN"))
    private float dofuscraft$wholeHealthPoints(float damage) {
        return damage > 0 ? Math.max(1, Math.round(damage)) : damage;
    }

    @Inject(method = "updateDirtyEffects", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;updateInvisibilityStatus()V"))
    private void dofuscraft$statesChanged(CallbackInfo callback) {
        LivingEntity creature = (LivingEntity) (Object) this;
        if (!creature.level().isClientSide()) {
            CreatureStates.update(creature);
        }
    }
}
