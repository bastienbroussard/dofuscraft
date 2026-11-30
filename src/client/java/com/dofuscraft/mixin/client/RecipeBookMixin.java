package com.dofuscraft.mixin.client;

import net.minecraft.client.gui.screens.inventory.AbstractRecipeBookScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * No recipe book: the screens that have one (the inventory, the crafting table, the furnaces) don't get its button,
 * and it is never open (RecipeBookComponentMixin), nor announces new recipes (RecipeToastMixin).
 */
@Mixin(AbstractRecipeBookScreen.class)
public abstract class RecipeBookMixin {
    @Inject(method = "initButton", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noButton(CallbackInfo callback) {
        callback.cancel();
    }
}
