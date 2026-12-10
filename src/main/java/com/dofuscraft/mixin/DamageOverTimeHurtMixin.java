package com.dofuscraft.mixin;

import com.dofuscraft.spell.DamageOverTime;
import com.llamalad7.mixinextras.injector.v2.WrapWithCondition;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * The pulses of a state dealing damage over time (DamageOverTime) hurt without a sound nor a flash: the health goes
 * down, that's all. No damage event is sent to the clients (the red flash of the creature, its hurt sound on their side,
 * the camera of a player shaken: see LocalPlayerHurtFlashMixin for the health he is sent), nor any hurt sound played. A
 * pulse that kills still plays the death sound.
 */
@Mixin(LivingEntity.class)
public abstract class DamageOverTimeHurtMixin {
    @WrapWithCondition(method = "hurtServer", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/server/level/ServerLevel;broadcastDamageEvent(Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/damagesource/DamageSource;)V"))
    private boolean dofuscraft$noPulseFlash(ServerLevel level, Entity entity, DamageSource source) {
        return !DamageOverTime.isDamageOverTime(source);
    }

    @WrapWithCondition(method = "hurtServer", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;playHurtSound(Lnet/minecraft/world/damagesource/DamageSource;)V"))
    private boolean dofuscraft$noPulseSound(LivingEntity entity, DamageSource source) {
        return !DamageOverTime.isDamageOverTime(source);
    }

    @WrapWithCondition(method = "hurtServer", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;playSecondaryHurtSound(Lnet/minecraft/world/damagesource/DamageSource;)V"))
    private boolean dofuscraft$noPulseSecondarySound(LivingEntity entity, DamageSource source) {
        return !DamageOverTime.isDamageOverTime(source);
    }
}
