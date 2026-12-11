package com.dofuscraft.mixin.client;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.EffectsInInventory;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * No list of the effects at the right of the inventory. Told that it isn't shown, the game leaves the icons of the
 * effects at the top right of the screen while the inventory is open, and the states of Dofus with them (see StatesHud).
 */
@Mixin(EffectsInInventory.class)
public abstract class EffectsInInventoryMixin {
    @Inject(method = "canSeeEffects", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$notShown(CallbackInfoReturnable<Boolean> callback) {
        callback.setReturnValue(false);
    }

    @Inject(method = "extractRenderState", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noList(GuiGraphicsExtractor graphics, int mouseX, int mouseY, CallbackInfo callback) {
        callback.cancel();
    }
}
