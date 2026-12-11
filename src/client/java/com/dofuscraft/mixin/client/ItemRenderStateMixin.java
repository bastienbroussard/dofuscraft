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
@Mixin(ItemStackRenderState.class)
public abstract class ItemRenderStateMixin {
    // the item being drawn, for its layers (see ItemLayerRenderStateMixin), which don't know it
    @Inject(method = "submit", at = @At("HEAD"))
    private void dofuscraft$begin(PoseStack matrices, SubmitNodeCollector queue, int light, int overlay, int outlineColor,
                                  CallbackInfo callback) {
        BowSpellItemRendering.beginItem(((ItemStackRenderState) (Object) this).getData(BowSpellItemRendering.HELD));
        PistolSpin.beginItem(((ItemStackRenderState) (Object) this).getData(PistolSpin.SPIN));
        ClockHandGears.beginItem(((ItemStackRenderState) (Object) this).getData(ClockHandGears.GEARS));
    }

    @Inject(method = "submit", at = @At("RETURN"))
    private void dofuscraft$end(PoseStack matrices, SubmitNodeCollector queue, int light, int overlay, int outlineColor,
                                CallbackInfo callback) {
        BowSpellItemRendering.endItem();
        PistolSpin.endItem();
        ClockHandGears.endItem();
    }
}
