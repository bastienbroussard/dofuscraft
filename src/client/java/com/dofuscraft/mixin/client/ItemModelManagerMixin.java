package com.dofuscraft.mixin.client;

import com.dofuscraft.BowSpellItem;
import com.dofuscraft.render.item.BowSpellItemRendering;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.item.ItemModelManager;
import net.minecraft.client.render.item.ItemRenderState;
import net.minecraft.item.ItemDisplayContext;
import net.minecraft.item.ItemStack;
import net.minecraft.util.HeldItemContext;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(ItemModelManager.class)
public abstract class ItemModelManagerMixin {
    // a bow spell held by an entity: who holds it, for the drawing of its model (see BowSpellItemRendering)
    @Inject(method = "update", at = @At("TAIL"))
    private void dofuscraft$bowSpellHolder(ItemRenderState renderState, ItemStack stack, ItemDisplayContext displayContext, @Nullable World world,
                                           @Nullable HeldItemContext heldItemContext, int seed, CallbackInfo callback) {
        var holder = heldItemContext != null ? heldItemContext.getEntity() : null;
        renderState.setData(BowSpellItemRendering.HELD, holder != null && stack.getItem() instanceof BowSpellItem
                ? new BowSpellItemRendering.Held(holder, stack, displayContext) : null);
    }
}
