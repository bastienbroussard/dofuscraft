package com.dofuscraft.mixin.client;

import com.dofuscraft.render.effect.DustFog;
import net.minecraft.client.Camera;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.fog.FogData;
import net.minecraft.client.renderer.fog.FogRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** The fog of the frame, once Minecraft worked it out: the dust of the dustmight brings it closer (see DustFog). */
@Mixin(FogRenderer.class)
public class FogRendererMixin {
    @Inject(method = "setupFog", at = @At("RETURN"))
    private void dofuscraft$dustInTheEyes(Camera camera, int renderDistanceInChunks, DeltaTracker deltaTracker,
                                          float darkenWorldAmount, ClientLevel level, CallbackInfoReturnable<FogData> cir) {
        DustFog.apply(cir.getReturnValue(), camera, level, deltaTracker.getGameTimeDeltaPartialTick(false));
    }
}
