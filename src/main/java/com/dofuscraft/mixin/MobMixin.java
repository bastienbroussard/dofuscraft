package com.dofuscraft.mixin;

import com.dofuscraft.VanillaMobs;
import net.minecraft.world.entity.Mob;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The mobs of Minecraft found in a level, saved there before they were kept out of it (see VanillaMobs), despawn at
 * their first tick.
 */
@Mixin(Mob.class)
public abstract class MobMixin {
    @Inject(method = "checkDespawn", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$despawnVanillaMobs(CallbackInfo callback) {
        Mob mob = (Mob) (Object) this;
        if (VanillaMobs.isKeptOut(mob)) {
            mob.discard();
            callback.cancel();
        }
    }
}
