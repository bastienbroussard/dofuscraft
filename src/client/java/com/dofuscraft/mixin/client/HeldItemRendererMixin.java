package com.dofuscraft.mixin.client;

import com.dofuscraft.SpellItem;
import com.dofuscraft.SpellTelegraphAccessor;
import com.dofuscraft.entity.TelegraphEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(ItemInHandRenderer.class)
public abstract class HeldItemRendererMixin {
    @Inject(at = @At("HEAD"), method = "renderArmWithItem", cancellable = true)
    public void renderFirstPersonItem(
            AbstractClientPlayer player, float tickDelta, float pitch, InteractionHand hand, float swingProgress,
            ItemStack item, float equipProgress, PoseStack matrices, SubmitNodeCollector queue, int light, CallbackInfo callback) {
        if (item.getItem() instanceof SpellItem) {
            // set spell telegraph
            Minecraft client = Minecraft.getInstance();
            if (client.getCameraEntity() != null && client.level != null) {
                HitResult hit = client.getCameraEntity().pick(1000, tickDelta, false);
                switch (hit.getType()) {
                    case HitResult.Type.MISS:
                        //nothing near enough
                        break;
                    case HitResult.Type.BLOCK:
                        var telegraphEntity = ((SpellTelegraphAccessor)player).dofuscraft$getSpellTelegraph();
                        if (telegraphEntity == null) {
                            telegraphEntity = new TelegraphEntity(player.level(), player);
                            ((SpellTelegraphAccessor)player).dofuscraft$setSpellTelegraph(telegraphEntity);
                            player.level().addFreshEntity(telegraphEntity);
                        }

                        telegraphEntity.absSnapTo(hit.getLocation().x, (int)hit.getLocation().y, hit.getLocation().z);
                        break;
                    case HitResult.Type.ENTITY:
                        EntityHitResult entityHit = (EntityHitResult) hit;
                        Entity entity = entityHit.getEntity();
                        break;
                }
            }

            // disabled item rendering in main hand
            boolean isMainHand = hand == InteractionHand.MAIN_HAND;
            HumanoidArm arm = isMainHand ? player.getMainArm() : player.getMainArm().getOpposite();
            if (isMainHand && !player.isInvisible()) {
                matrices.pushPose();
                this.renderPlayerArm(matrices, queue, light, equipProgress, swingProgress, arm);
                matrices.popPose();
                callback.cancel();
            }
        }
        else if (hand == InteractionHand.MAIN_HAND) {
            ((SpellTelegraphAccessor)player).dofuscraft$setSpellTelegraph(null);
        }
    }

    @Shadow protected abstract void renderPlayerArm(
            PoseStack matrices, SubmitNodeCollector queue, int light, float equipProgress, float swingProgress, HumanoidArm arm);
}
