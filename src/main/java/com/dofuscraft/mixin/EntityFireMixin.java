package com.dofuscraft.mixin;

import com.dofuscraft.spell.DamageOverTime;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/**
 * An entity burning by a state of Dofus (Brûlure, see DamageOverTime) is seen on fire like in the fire of Minecraft,
 * by every player: the server sends the flag of the fire to the clients, which draw the flames on it (as big as its
 * hitbox, small on a tiny one) and over the screen of a player in first person. Only the flag: the fire itself is the
 * fire ticks of the server, which stay as they are, so the state neither hurts as fire does nor lights anything. The
 * state decides: water puts nothing out, and the flames go out as it ends.
 */
@Mixin(Entity.class)
public abstract class EntityFireMixin {
    @ModifyArg(method = "baseTick", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/Entity;setSharedFlagOnFire(Z)V"))
    private boolean dofuscraft$burningState(boolean onFire) {
        return onFire || DamageOverTime.isBurning((Entity) (Object) this);
    }
}
