package com.dofuscraft.mixin.client;

import com.dofuscraft.render.effect.ScreenShake;
import net.minecraft.client.render.GameRenderer;
import net.minecraft.client.util.math.MatrixStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(GameRenderer.class)
public class GameRendererMixin {
    // the vanilla hurt tilt is applied to the view of both the world and the hand: the shake goes with it
    @Inject(method = "tiltViewWhenHurt", at = @At("HEAD"))
    private void dofuscraft$applyScreenShake(MatrixStack matrices, float tickDelta, CallbackInfo ci) {
        ScreenShake.apply(matrices, tickDelta);
    }
}
