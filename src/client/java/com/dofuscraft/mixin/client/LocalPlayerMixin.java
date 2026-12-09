package com.dofuscraft.mixin.client;

import com.dofuscraft.HammerItem;
import com.dofuscraft.AimedSpellItem;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.phys.Vec2;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Sprinting spends the movement points in a fight (see MovementPoints): no sprint started without a whole point, which
 * the bar shows while the sprint key is held, and the sprint stops with no point left, running or swimming. Casting a
 * spell slows the player down until it strikes (DofusEffectRegistry#CASTING), like drawing a bow: his moves, not his
 * speed, so that the view doesn't narrow. The sword of the Iop doesn't dip in first person as he casts a spell with it,
 * like items as they are used: he casts it with a gesture instead (see SpellGestures); nor a hammer as it is raised.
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

    @ModifyReturnValue(method = "modifyInput", at = @At("RETURN"))
    private Vec2 dofuscraft$slowWhileCasting(Vec2 input) {
        LocalPlayer player = (LocalPlayer) (Object) this;
        return DofusEffectRegistry.isCasting(player) && !player.isPassenger() ? input.scale(DofusEffectRegistry.CASTING_SPEED) : input;
    }

    @Inject(method = "itemUsed", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noDipCasting(InteractionHand hand, CallbackInfo callback) {
        Object item = ((LocalPlayer) (Object) this).getItemInHand(hand).getItem();
        if (item instanceof AimedSpellItem || item instanceof HammerItem) {
            callback.cancel();
        }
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
