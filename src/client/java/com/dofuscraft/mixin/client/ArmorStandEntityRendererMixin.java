package com.dofuscraft.mixin.client;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.render.entity.feature.DofusEquipmentFeatureRenderer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.model.object.armorstand.ArmorStandArmorModel;
import net.minecraft.client.renderer.entity.ArmorStandRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.state.ArmorStandRenderState;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(ArmorStandRenderer.class)
public abstract class ArmorStandEntityRendererMixin
        extends LivingEntityRenderer<ArmorStand, ArmorStandRenderState, ArmorStandArmorModel> {
    public ArmorStandEntityRendererMixin(EntityRendererProvider.Context ctx, ArmorStandArmorModel model, float shadowRadius) {
        super(ctx, model, shadowRadius);
    }

    @Inject(at = @At("RETURN"), method = "<init>")
    public void ArmorStandEntityRenderer(EntityRendererProvider.Context context, CallbackInfo callback) {
        this.addLayer(new DofusEquipmentFeatureRenderer<>(this, false));
    }

    // the weapon it wears (a hammer) held in its hand, if nothing else is: a player holds his only as he picks it
    @Inject(at = @At("RETURN"), method = "extractRenderState(Lnet/minecraft/world/entity/decoration/ArmorStand;Lnet/minecraft/client/renderer/entity/state/ArmorStandRenderState;F)V")
    private void dofuscraft$weaponInHand(ArmorStand entity, ArmorStandRenderState state, float partialTicks, CallbackInfo callback) {
        ItemStack weapon = DofusEquipment.get(entity, DofusEquipment.WEAPON);
        if (weapon.isEmpty()) {
            return;
        }
        boolean right = state.mainArm == HumanoidArm.RIGHT;
        if (right ? !state.rightHandItemStack.isEmpty() : !state.leftHandItemStack.isEmpty()) {
            return;
        }
        if (right) {
            this.itemModelResolver.updateForLiving(state.rightHandItemState, weapon, ItemDisplayContext.THIRD_PERSON_RIGHT_HAND, entity);
            state.rightHandItemStack = weapon.copy();
        } else {
            this.itemModelResolver.updateForLiving(state.leftHandItemState, weapon, ItemDisplayContext.THIRD_PERSON_LEFT_HAND, entity);
            state.leftHandItemStack = weapon.copy();
        }
    }
}
