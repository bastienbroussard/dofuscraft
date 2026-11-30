package com.dofuscraft.mixin.client;

import com.dofuscraft.render.effect.ScreenShake;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(GameRenderer.class)
public class GameRendererMixin {
    // the vanilla hurt tilt is applied to the view of both the world and the hand: the shake goes with it
    @Inject(method = "bobHurt", at = @At("HEAD"))
    private void dofuscraft$applyScreenShake(CameraRenderState cameraState, PoseStack matrices, CallbackInfo ci) {
        ScreenShake.apply(matrices, cameraState.cameraEntityPartialTicks);
    }
}
