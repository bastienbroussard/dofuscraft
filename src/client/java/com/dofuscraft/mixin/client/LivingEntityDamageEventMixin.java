package com.dofuscraft.mixin.client;

import com.dofuscraft.render.effect.HurtFlash;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** The hits the server tells the client of, remembered for the player of this client (see HurtFlash). */
@Mixin(LivingEntity.class)
public abstract class LivingEntityDamageEventMixin {
    @Inject(method = "handleDamageEvent", at = @At("HEAD"))
    private void dofuscraft$rememberHit(DamageSource source, CallbackInfo callback) {
        HurtFlash.hit((LivingEntity) (Object) this);
    }
}
