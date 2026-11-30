package com.dofuscraft.mixin.client;

import net.minecraft.client.gui.screens.recipebook.RecipeBookComponent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** The recipe book is never open, even if it was before it was disabled: see RecipeBookMixin. */
@Mixin(RecipeBookComponent.class)
public abstract class RecipeBookComponentMixin {
    @Inject(method = "isVisible", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$neverVisible(CallbackInfoReturnable<Boolean> callback) {
        callback.setReturnValue(false);
    }
}
