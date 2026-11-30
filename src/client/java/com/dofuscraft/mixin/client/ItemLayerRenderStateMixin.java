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
@Mixin(ItemRenderState.LayerRenderState.class)
public abstract class ItemLayerRenderStateMixin {
    // once placed where it is drawn, its model going from 0 to 1: where the head of the arrow of a drawn bow is
    @Inject(method = "render", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/render/model/json/Transformation;apply(ZLnet/minecraft/client/util/math/MatrixStack$Entry;)V",
            shift = At.Shift.AFTER))
    private void dofuscraft$bowSpellArrowHead(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, int overlay, int outlineColor,
                                              CallbackInfo callback) {
        BowSpellItemRendering.onItemLayerRendered(matrices, queue);
    }
}
