package com.dofuscraft.mixin;

import com.dofuscraft.entity.spell.SpellArrowEntity;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * A magic arrow of the Cra as small as its shooter (see SpellArrowEntity) hits a creature it flies by as close as it is
 * small: up to 0.3 blocks from its box for one of normal size, which would be a few blocks of a tiny player, wider than
 * the insects of the Cache de Kankreblath.
 */
@Mixin(ProjectileUtil.class)
public abstract class ProjectileUtilMixin {
    @Inject(method = "computeMargin", at = @At("RETURN"), cancellable = true)
    private static void dofuscraft$marginAtArrowSize(Entity source, CallbackInfoReturnable<Float> callback) {
        if (source instanceof SpellArrowEntity arrow) {
            callback.setReturnValue(callback.getReturnValue() * arrow.getScale());
        }
    }
}
