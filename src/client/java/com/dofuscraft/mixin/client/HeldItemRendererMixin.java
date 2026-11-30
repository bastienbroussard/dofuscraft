package com.dofuscraft.mixin.client;

import com.dofuscraft.SpellItem;
import com.mojang.blaze3d.vertex.PoseStack;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.FirstPersonHandsAndItemsRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.state.level.FirstPersonHandsAndItemsRenderState;
import net.minecraft.client.renderer.state.level.PlayerRenderState;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(FirstPersonHandsAndItemsRenderer.class)
public abstract class HeldItemRendererMixin {
    // a spell in the main hand: the bare arm is drawn instead of its item (its telegraph: see DofusCraftClient)
    @Inject(at = @At("HEAD"), method = "submitArmWithItem", cancellable = true)
    private void dofuscraft$spellInHand(PlayerRenderState playerState, FirstPersonHandsAndItemsRenderState state, float partialTicks,
                                        float xRot, InteractionHand hand, float attack, ItemStack itemStack, float inverseArmHeight,
                                        PoseStack poseStack, SubmitNodeCollector submitNodeCollector, int lightCoords, CallbackInfo callback) {
        AvatarRenderState avatar = playerState.avatarRenderState;
        if (hand == InteractionHand.MAIN_HAND && itemStack.getItem() instanceof SpellItem && !state.isScoping
                && avatar != null && !avatar.isInvisible) {
            poseStack.pushPose();
            this.renderPlayerArm(poseStack, submitNodeCollector, lightCoords, inverseArmHeight, attack, avatar.mainArm, playerState);
            poseStack.popPose();
            callback.cancel();
        }
    }

    @Shadow
    protected abstract void renderPlayerArm(PoseStack poseStack, SubmitNodeCollector submitNodeCollector, int lightCoords,
                                            float inverseArmHeight, float attackValue, HumanoidArm arm, PlayerRenderState playerState);
}
