package com.dofuscraft.mixin.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleEngine;
import net.minecraft.client.player.LocalPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Tiny with the Baguette Rikiki (see Miniature), the player sees the particles around him shrunk as much, size,
 * speed and gravity: the sparks of a spell in the Cache de Kankreblath are at the size of its insects. Not the ones
 * further away, at the size of the world.
 */
@Mixin(ParticleEngine.class)
public class ParticleEngineMixin {
    // around the tiny player, in blocks: the rooms of the cache are a few blocks wide
    private static final double DOFUSCRAFT$RANGE = 6;

    @Inject(method = "add", at = @At("HEAD"))
    private void dofuscraft$shrinkAroundTinyPlayer(Particle particle, CallbackInfo ci) {
        LocalPlayer player = Minecraft.getInstance().player;
        if (player == null) {
            return;
        }
        float scale = player.getScale();
        ParticleAccessor access = (ParticleAccessor) particle;
        if (scale >= 1f || player.distanceToSqr(access.dofuscraft$getX(), access.dofuscraft$getY(), access.dofuscraft$getZ())
                > DOFUSCRAFT$RANGE * DOFUSCRAFT$RANGE) {
            return;
        }
        particle.scale(scale);
        particle.setParticleSpeed(access.dofuscraft$getXd() * scale, access.dofuscraft$getYd() * scale,
                access.dofuscraft$getZd() * scale);
        access.dofuscraft$setGravity(access.dofuscraft$getGravity() * scale);
    }
}
