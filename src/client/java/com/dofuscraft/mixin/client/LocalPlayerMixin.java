package com.dofuscraft.mixin.client;

import com.dofuscraft.fight.MovementPoints;
import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;

/**
 * Sprinting spends the movement points in a fight (see MovementPoints): no sprint started without a whole point, which
 * the bar shows while the sprint key is held, and the sprint stops with no point left, running or swimming.
 */
@Mixin(LocalPlayer.class)
public abstract class LocalPlayerMixin {
    // the bar blinks this often at most while the player keeps trying
    @Unique
    private static final int REFUSED_INTERVAL = 10;

    @Unique
    private int dofuscraft$refusedCooldown;

    // checked every tick the player could sprint, before looking at the sprint key
    @ModifyReturnValue(method = "canStartSprinting", at = @At("RETURN"))
    private boolean dofuscraft$needWholeMovementPoint(boolean canStart) {
        LocalPlayer player = (LocalPlayer) (Object) this;
        if (this.dofuscraft$refusedCooldown > 0) {
            this.dofuscraft$refusedCooldown--;
        }
        if (canStart && !MovementPoints.canStartSprint(player)) {
            if (this.dofuscraft$refusedCooldown == 0 && Minecraft.getInstance().options.keySprint.isDown()) {
                this.dofuscraft$refusedCooldown = REFUSED_INTERVAL;
                MovementPoints.refused.accept(player);
            }
            return false;
        }
        return canStart;
    }

    @ModifyReturnValue(method = "shouldStopRunSprinting", at = @At("RETURN"))
    private boolean dofuscraft$stopRunningExhausted(boolean stop) {
        return stop || MovementPoints.isExhausted((LocalPlayer) (Object) this);
    }

    @ModifyReturnValue(method = "shouldStopSwimSprinting", at = @At("RETURN"))
    private boolean dofuscraft$stopSwimmingExhausted(boolean stop) {
        return stop || MovementPoints.isExhausted((LocalPlayer) (Object) this);
    }
}
