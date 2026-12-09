package com.dofuscraft.mixin;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/**
 * The pushes of Minecraft at the size of who gives and takes them (see Miniature): a tiny entity falls an eighth as
 * fast, the knockback of a hit and the leap of a sprint jump made for the normal size would throw it eight times as
 * high and as far for its size, and it would steer in the air as if it were big. Never more than at the normal size.
 */
@Mixin(LivingEntity.class)
public abstract class LivingEntitySizeMixin {
    // the knockback of a hit at the size of the smaller of the two: a tiny one hit by a tiny one is pushed as far for
    // his size as anyone, and a tiny one barely pushes a big one
    @WrapMethod(method = "knockback(DDDLnet/minecraft/world/damagesource/DamageSource;FZ)V")
    private void dofuscraft$knockbackAtSize(double power, double xd, double zd, DamageSource source, float damage,
                                            boolean comesFromEffect, Operation<Void> original) {
        float scale = size((LivingEntity) (Object) this);
        if (source != null && source.getEntity() instanceof LivingEntity attacker) {
            scale = Math.min(scale, size(attacker));
        }
        original.call(power * scale, xd, zd, source, damage, comesFromEffect);
    }

    // the leap forward of a sprint jump
    @ModifyArg(method = "jumpFromGround", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;addDeltaMovement(Lnet/minecraft/world/phys/Vec3;)V"))
    private Vec3 dofuscraft$sprintJumpAtSize(Vec3 leap) {
        return leap.scale(size((LivingEntity) (Object) this));
    }

    /**
     * How fast a mob steers in the air: its speed times this. A tiny mob runs with its speed times the root of its
     * size, as it covers as much ground as the square of it (see DofusMobEntity#updateSpeed): the other root here,
     * for it to go as far for its size in the air as on the ground. The players have theirs, see PlayerSizeMixin.
     */
    @ModifyReturnValue(method = "getFlyingSpeed", at = @At("RETURN"))
    private float dofuscraft$airControlAtSize(float speed) {
        return speed * (float) Math.sqrt(size((LivingEntity) (Object) this));
    }

    private static float size(LivingEntity entity) {
        return Math.min(1f, entity.getScale());
    }
}
