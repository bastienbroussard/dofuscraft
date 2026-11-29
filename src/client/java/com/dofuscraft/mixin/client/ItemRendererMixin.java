package com.dofuscraft.mixin.client;

import com.dofuscraft.BowSpellItem;
import com.dofuscraft.render.item.BowSpellItemRendering;
import com.llamalad7.mixinextras.sugar.Local;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.model.loading.v1.FabricBakedModelManager;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.item.ItemModels;
import net.minecraft.client.render.item.ItemRenderer;
import net.minecraft.client.render.model.BakedModel;
import net.minecraft.client.render.model.BakedModelManager;
import net.minecraft.client.render.model.json.ModelTransformationMode;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.LivingEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * The spells shot with a bow: a bow in the hand, the icon of the spell elsewhere, effects on the head of the arrow, see
 * {@link BowSpellItemRendering}.
 */
@Environment(EnvType.CLIENT)
@Mixin(ItemRenderer.class)
public abstract class ItemRendererMixin {
    private static final String RENDER_MODEL = "renderItem(Lnet/minecraft/item/ItemStack;Lnet/minecraft/client/render/model/json/ModelTransformationMode;ZLnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/VertexConsumerProvider;IILnet/minecraft/client/render/model/BakedModel;)V";
    private static final String RENDER_HELD = "renderItem(Lnet/minecraft/entity/LivingEntity;Lnet/minecraft/item/ItemStack;Lnet/minecraft/client/render/model/json/ModelTransformationMode;ZLnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/VertexConsumerProvider;Lnet/minecraft/world/World;III)V";

    @Shadow
    @Final
    private ItemModels models;

    // the entity holding the item being drawn, if any: the drawing of its model does not know it
    @Unique
    @Nullable
    private LivingEntity dofuscraft$holder;

    // the model chosen for an item before it is drawn, anywhere: the bow, drawn as far as its holder draws it
    @Inject(method = "getModel", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$bowSpellInHand(ItemStack stack, @Nullable World world, @Nullable LivingEntity entity, int seed,
                                           CallbackInfoReturnable<BakedModel> callback) {
        Identifier inHand = BowSpellItemRendering.inHandModel(stack.getItem());
        if (inHand == null) {
            return;
        }
        BakedModelManager manager = this.models.getModelManager();
        // a model loaded on its own has no ModelIdentifier: Fabric finds it by its Identifier
        BakedModel bow = ((FabricBakedModelManager) manager).getModel(inHand);
        if (bow == null) {
            // not loaded: the icon everywhere
            return;
        }
        BakedModel drawn = bow.getOverrides().apply(bow, stack, world instanceof ClientWorld clientWorld ? clientWorld : null, entity, seed);
        callback.setReturnValue(drawn != null ? drawn : manager.getMissingModel());
    }

    // where it is drawn out of a hand, like the trident: the icon of the spell
    @ModifyVariable(method = RENDER_MODEL, at = @At("HEAD"), argsOnly = true)
    private BakedModel dofuscraft$bowSpellIcon(BakedModel model, @Local(argsOnly = true) ItemStack stack,
                                               @Local(argsOnly = true) ModelTransformationMode renderMode) {
        if (stack.getItem() instanceof BowSpellItem && (renderMode == ModelTransformationMode.GUI
                || renderMode == ModelTransformationMode.GROUND || renderMode == ModelTransformationMode.FIXED)) {
            return this.models.getModel(stack);
        }
        return model;
    }

    @Inject(method = RENDER_HELD, at = @At("HEAD"))
    private void dofuscraft$holderStart(@Nullable LivingEntity entity, ItemStack item, ModelTransformationMode renderMode, boolean leftHanded,
                                        MatrixStack matrices, VertexConsumerProvider vertexConsumers, @Nullable World world,
                                        int light, int overlay, int seed, CallbackInfo callback) {
        this.dofuscraft$holder = entity;
    }

    @Inject(method = RENDER_HELD, at = @At("RETURN"))
    private void dofuscraft$holderEnd(@Nullable LivingEntity entity, ItemStack item, ModelTransformationMode renderMode, boolean leftHanded,
                                      MatrixStack matrices, VertexConsumerProvider vertexConsumers, @Nullable World world,
                                      int light, int overlay, int seed, CallbackInfo callback) {
        this.dofuscraft$holder = null;
    }

    // once placed where it is drawn, its model going from 0 to 1: where the head of the arrow of a drawn bow is
    @Inject(method = RENDER_MODEL, at = @At(value = "INVOKE", target = "Lnet/minecraft/client/util/math/MatrixStack;translate(FFF)V", shift = At.Shift.AFTER))
    private void dofuscraft$bowSpellArrowHead(ItemStack stack, ModelTransformationMode renderMode, boolean leftHanded, MatrixStack matrices,
                                              VertexConsumerProvider vertexConsumers, int light, int overlay, BakedModel model,
                                              CallbackInfo callback) {
        BowSpellItemRendering.onHeldItemRendered(this.dofuscraft$holder, stack, renderMode, matrices, vertexConsumers);
    }
}
