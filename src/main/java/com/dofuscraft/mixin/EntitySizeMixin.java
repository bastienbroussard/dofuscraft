package com.dofuscraft.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * The steps of an entity counted at its size (see Miniature): a step sounds every block and a half or so walked, a tiny
 * player or insect would hear one every few seconds.
 */
@Mixin(Entity.class)
public abstract class EntitySizeMixin {
    @ModifyExpressionValue(method = "applyMovementEmissionAndPlaySound", at = {
            @At(value = "INVOKE", target = "Lnet/minecraft/world/phys/Vec3;length()D"),
            @At(value = "INVOKE", target = "Lnet/minecraft/world/phys/Vec3;horizontalDistance()D")})
    private double dofuscraft$stepsAtSize(double distance) {
        return (Object) this instanceof LivingEntity living ? distance / Math.min(1f, living.getScale()) : distance;
    }
}
