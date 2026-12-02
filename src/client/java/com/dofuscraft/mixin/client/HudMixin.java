package com.dofuscraft.mixin.client;

import com.dofuscraft.render.hud.PointsLossHud;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import net.minecraft.client.gui.Hud;
import net.minecraft.world.effect.MobEffectInstance;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * The effects taking points off are left out of the icons of the effects at the top right of the screen: they are drawn
 * under them, in frames of their own (see PointsLossHud). The other icons close up as if they weren't there.
 */
@Mixin(Hud.class)
public abstract class HudMixin {
    @WrapOperation(method = "extractEffects",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/effect/MobEffectInstance;showIcon()Z"))
    private boolean dofuscraft$leavePointsLossOut(MobEffectInstance effect, Operation<Boolean> showIcon) {
        return showIcon.call(effect) && !PointsLossHud.draws(effect);
    }
}
