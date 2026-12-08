package com.dofuscraft.mixin.client;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.render.entity.feature.DofusEquipmentFeatureRenderer;
import com.dofuscraft.render.player.SpellGestures;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.state.ArmedEntityRenderState;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(LivingEntityRenderer.class)
public abstract class LivingEntityRendererMixin {
    // the Dofus equipment worn, for DofusEquipmentFeatureRenderer, which only sees the render state
    @Inject(at = @At("TAIL"), method = "extractRenderState(Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/client/renderer/entity/state/LivingEntityRenderState;F)V")
    private void dofuscraft$equipment(LivingEntity entity, LivingEntityRenderState state, float tickDelta, CallbackInfo callback) {
        state.setData(DofusEquipmentFeatureRenderer.EQUIPMENT, entity.getAttached(DofusEquipment.ATTACHMENT));
        // a player casting a spell with a gesture (see SpellGestures)
        if (state instanceof ArmedEntityRenderState armed) {
            SpellGestures.extract(entity, armed, tickDelta);
        }
    }
}
