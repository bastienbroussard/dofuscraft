package com.dofuscraft.mixin.client;

import com.dofuscraft.render.item.BowSpellItemRendering;
import com.dofuscraft.render.item.ClockHandGears;
import com.dofuscraft.render.item.PistolSpin;
import com.mojang.blaze3d.vertex.PoseStack;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(ItemStackRenderState.LayerRenderState.class)
public abstract class ItemLayerRenderStateMixin {
    // once placed where it is drawn, its model going from 0 to 1: where the head of the arrow of a drawn bow is; the
    // blunderbuss of the Rogue spinning; the gears around the hand of the clock of the Xélor
    @Inject(method = "submit", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/renderer/item/ItemStackRenderState$LayerRenderState;applyTransform(Lcom/mojang/blaze3d/vertex/PoseStack$Pose;)V",
            shift = At.Shift.AFTER))
    private void dofuscraft$layerPlaced(PoseStack matrices, SubmitNodeCollector queue, int light, int overlay, int outlineColor,
                                              CallbackInfo callback) {
        BowSpellItemRendering.onItemLayerRendered(matrices, queue);
        PistolSpin.onItemLayerPlaced(matrices, queue);
        ClockHandGears.onItemLayerPlaced(matrices, queue);
    }
}
