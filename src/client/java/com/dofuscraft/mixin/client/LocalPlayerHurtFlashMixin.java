package com.dofuscraft.mixin.client;

import com.dofuscraft.render.effect.HurtFlash;
import net.minecraft.client.player.LocalPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The player shaken (his camera tilted, his model red) when the health the server sends him goes down only if he was hit
 * then (HurtFlash): not for the pulses of a state dealing damage over time, which the server sends no hit for (see
 * DamageOverTimeHurtMixin).
 */
@Mixin(LocalPlayer.class)
public abstract class LocalPlayerHurtFlashMixin {
    @Unique
    private int dofuscraft$hurtTime;
    @Unique
    private int dofuscraft$hurtDuration;

    @Inject(method = "hurtTo", at = @At("HEAD"))
    private void dofuscraft$keepHurt(float health, CallbackInfo callback) {
        LocalPlayer player = (LocalPlayer) (Object) this;
        this.dofuscraft$hurtTime = player.hurtTime;
        this.dofuscraft$hurtDuration = player.hurtDuration;
    }

    @Inject(method = "hurtTo", at = @At("TAIL"))
    private void dofuscraft$noFlashWithoutHit(float health, CallbackInfo callback) {
        LocalPlayer player = (LocalPlayer) (Object) this;
        if (!HurtFlash.hitLately(player)) {
            player.hurtTime = this.dofuscraft$hurtTime;
            player.hurtDuration = this.dofuscraft$hurtDuration;
        }
    }
}
