package com.dofuscraft.mixin.client;

import com.dofuscraft.Miniature;
import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.client.player.AbstractClientPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/**
 * The view of a tiny player (see Miniature) moves like at the normal size: its field widens with his speed against
 * the walking one, and he walks an eighth as fast, which would zoom it in for good and hide the widening of a sprint.
 * The sway of his walk follows his steps as long as his body, not as many blocks (see GameRendererMixin for how far it
 * moves the view).
 */
@Mixin(AbstractClientPlayer.class)
public abstract class AbstractClientPlayerMixin {
    @ModifyExpressionValue(method = "getFieldOfViewModifier", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/player/AbstractClientPlayer;getAttributeValue(Lnet/minecraft/core/Holder;)D"))
    private double dofuscraft$speedAtNormalSize(double speed) {
        return Miniature.isShrunk((AbstractClientPlayer) (Object) this) ? speed / Miniature.SCALE : speed;
    }

    @ModifyVariable(method = "addWalkedDistance", at = @At("HEAD"), argsOnly = true)
    private float dofuscraft$walkAtSize(float distance) {
        return distance / this.dofuscraft$size();
    }

    @ModifyExpressionValue(method = "updateBob", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/phys/Vec3;horizontalDistance()D"))
    private double dofuscraft$swayAtSize(double speed) {
        return speed / this.dofuscraft$size();
    }

    private float dofuscraft$size() {
        return Math.min(1f, ((AbstractClientPlayer) (Object) this).getScale());
    }
}
