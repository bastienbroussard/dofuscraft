package com.dofuscraft.mixin.client;

import net.minecraft.client.Camera;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/**
 * The near plane of the view shrinks with the player (see Miniature): at 0.05 blocks, tiny with the Baguette Rikiki,
 * the walls next to him would be cut and seen through.
 */
@Mixin(Camera.class)
public class CameraMixin {
    @Shadow
    @Nullable
    private Entity entity;

    @ModifyArg(method = "update", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/Camera;setupPerspective(FFFFF)V"), index = 0)
    private float dofuscraft$shrinkNearPlane(float zNear) {
        return zNear * this.dofuscraft$scale();
    }

    @ModifyArg(method = "createProjectionMatrixForCulling", at = @At(value = "INVOKE",
            target = "Lorg/joml/Matrix4f;perspective(FFFFZ)Lorg/joml/Matrix4f;"), index = 2)
    private float dofuscraft$shrinkCullingNearPlane(float zNear) {
        return zNear * this.dofuscraft$scale();
    }

    private float dofuscraft$scale() {
        return this.entity instanceof LivingEntity living ? Math.min(1f, living.getScale()) : 1f;
    }
}
