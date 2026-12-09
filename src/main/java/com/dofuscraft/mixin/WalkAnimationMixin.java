package com.dofuscraft.mixin;

import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/**
 * The legs of a tiny creature (a player with the Baguette Rikiki, the insects of the Cache de Kankreblath, see
 * Miniature) swing as fast as at its normal size: vanilla works their speed out from the blocks it moves, which a
 * creature an eighth the size covers eight times slower, its walk then looking like slow motion and too slow for the
 * walk animations of GeckoLib to start.
 */
@Mixin(LivingEntity.class)
public abstract class WalkAnimationMixin {
    @ModifyVariable(method = "updateWalkAnimation", at = @At("HEAD"), argsOnly = true)
    private float dofuscraft$strideAtItsSize(float distance) {
        float scale = ((LivingEntity) (Object) this).getScale();
        return scale < 1f && scale > 0f ? distance / scale : distance;
    }
}
