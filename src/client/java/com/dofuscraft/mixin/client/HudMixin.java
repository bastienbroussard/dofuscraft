package com.dofuscraft.mixin.client;

import com.dofuscraft.render.hud.StatesHud;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import net.minecraft.client.gui.Hud;
import net.minecraft.world.effect.MobEffectInstance;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * The states of Dofus (the points taken off, the characteristics taken off or given...) are left out of the icons of
 * the effects at the top right of the screen: they are drawn under them, in frames of their own (see StatesHud). The
 * other icons close up as if they weren't there.
 */
@Mixin(Hud.class)
public abstract class HudMixin {
    @WrapOperation(method = "extractEffects",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/effect/MobEffectInstance;showIcon()Z"))
    private boolean dofuscraft$leaveStatesOut(MobEffectInstance effect, Operation<Boolean> showIcon) {
        return showIcon.call(effect) && !StatesHud.draws(effect);
    }
}
