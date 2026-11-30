package com.dofuscraft.mixin.client;

import com.dofuscraft.render.effect.ScreenShake;
import com.dofuscraft.render.hud.WorldProjection;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.state.GameRenderState;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import org.joml.Matrix4f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(GameRenderer.class)
public class GameRendererMixin {
    @Shadow
    private void bobHurt(CameraRenderState cameraState, PoseStack poseStack) {
    }

    @Shadow
    private void bobView(CameraRenderState cameraState, PoseStack poseStack) {
    }

    // the vanilla hurt tilt is applied to the view of both the world and the hand: the shake goes with it
    @Inject(method = "bobHurt", at = @At("HEAD"))
    private void dofuscraft$applyScreenShake(CameraRenderState cameraState, PoseStack matrices, CallbackInfo ci) {
        ScreenShake.apply(matrices, cameraState.cameraEntityPartialTicks);
    }

    /**
     * The projection the world will be drawn with (see renderLevel), view bobbing and screen shake included, for what
     * the HUD draws over it. Worked out once the world is prepared and before the HUD is: the world is only drawn after
     * the HUD is prepared, the projection of the frame before would make what follows the mobs stutter.
     */
    @Inject(method = "extract", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/gui/Gui;extractRenderState(Lnet/minecraft/client/DeltaTracker;ZZ)V"))
    private void dofuscraft$captureProjection(DeltaTracker deltaTracker, boolean advanceGameTime, CallbackInfo ci) {
        GameRenderState state = ((GameRenderer) (Object) this).gameRenderState();
        if (!state.shouldRenderLevel) {
            return;
        }
        CameraRenderState cameraState = state.levelRenderState.cameraRenderState;
        PoseStack bob = new PoseStack();
        this.bobHurt(cameraState, bob);
        if (state.optionsRenderState.bobView) {
            this.bobView(cameraState, bob);
        }
        // without the warping of nausea and portals
        Matrix4f projection = new Matrix4f(cameraState.projectionMatrix).mul(bob.last().pose());
        WorldProjection.capture(projection, cameraState, state.levelRenderState.worldPartialTicks);
    }
}
