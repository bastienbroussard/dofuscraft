package com.dofuscraft.mixin.client;

import com.dofuscraft.render.item.BowSpellItemRendering;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.item.ItemRenderState;
import net.minecraft.client.util.math.MatrixStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(ItemRenderState.class)
public abstract class ItemRenderStateMixin {
    // the item being drawn, for its layers (see ItemLayerRenderStateMixin), which don't know it
    @Inject(method = "render", at = @At("HEAD"))
    private void dofuscraft$begin(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, int overlay, int outlineColor,
                                  CallbackInfo callback) {
        BowSpellItemRendering.beginItem(((ItemRenderState) (Object) this).getData(BowSpellItemRendering.HELD));
    }

    @Inject(method = "render", at = @At("RETURN"))
    private void dofuscraft$end(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, int overlay, int outlineColor,
                                CallbackInfo callback) {
        BowSpellItemRendering.endItem();
    }
}
