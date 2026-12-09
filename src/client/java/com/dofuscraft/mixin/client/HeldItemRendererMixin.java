package com.dofuscraft.mixin.client;

import com.dofuscraft.SpellItem;
import com.dofuscraft.render.player.SpellGestures;
import com.dofuscraft.render.player.SwordPlanting;
import com.dofuscraft.render.player.SwordRaising;
import com.dofuscraft.spell.SpellGesture;
import com.mojang.blaze3d.vertex.PoseStack;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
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
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(FirstPersonHandsAndItemsRenderer.class)
public abstract class HeldItemRendererMixin {
    // the sword lifted in the main hand, maybe swung (see SwordRaising): its pose popped once it is drawn
    @Unique
    private boolean dofuscraft$lifted;

    // a spell in the main hand: the bare arm is drawn instead of its item (where it would be cast: see SpellTelegraph);
    // the sword planted for Pression held in both hands (see SwordPlanting), nothing else in the other one; pointed
    // forward for Concentration and Bond, then raised up and back as they hit (see SwordRaising); a hammer raised, then
    // swung like a vanilla swing as it is slammed
    @Inject(at = @At("HEAD"), method = "submitArmWithItem", cancellable = true)
    private void dofuscraft$spellInHand(PlayerRenderState playerState, FirstPersonHandsAndItemsRenderState state, float partialTicks,
                                        float xRot, InteractionHand hand, float attack, ItemStack itemStack, float inverseArmHeight,
                                        PoseStack poseStack, SubmitNodeCollector submitNodeCollector, int lightCoords, CallbackInfo callback) {
        AvatarRenderState avatar = playerState.avatarRenderState;
        Minecraft client = Minecraft.getInstance();
        SpellGestures.Playing gesture = client.player != null && avatar != null && !state.isScoping
                ? SpellGestures.playing(client.player, partialTicks) : null;
        if (gesture != null && gesture.gesture() == SpellGesture.PLANT_SWORD) {
            if (hand == InteractionHand.MAIN_HAND) {
                SwordPlanting.submitFirstPerson(gesture.time(), client.player.getMainHandItem(), avatar.mainArm, poseStack, submitNodeCollector,
                        lightCoords, avatar.isInvisible ? null : (arm, pose) -> this.renderPlayerHand(pose, submitNodeCollector, lightCoords,
                                arm, playerState));
            }
            callback.cancel();
            return;
        }
        if (gesture != null && hand == InteractionHand.MAIN_HAND && SpellGestures.handEmptied(gesture)) {
            // the bomb of the Rogue thrown: nothing in his hand a moment
            callback.cancel();
            return;
        }
        if (gesture != null && hand == InteractionHand.MAIN_HAND) {
            SwordRaising.Style style = SwordRaising.style(gesture.gesture());
            SwordRaising.lift(poseStack, avatar.mainArm, style, gesture.time(), gesture.strike(), gesture.lowered());
            float swing = SwordRaising.swing(style, gesture.strike());
            if (swing > 0) {
                this.swingArm(swing, poseStack, avatar.mainArm == HumanoidArm.RIGHT ? 1 : -1, avatar.mainArm);
            }
            SwordRaising.fromHand(poseStack, avatar.mainArm);
            this.dofuscraft$lifted = true;
            return;
        }
        if (hand == InteractionHand.MAIN_HAND && itemStack.getItem() instanceof SpellItem && !state.isScoping
                && avatar != null && !avatar.isInvisible) {
            poseStack.pushPose();
            this.renderPlayerArm(poseStack, submitNodeCollector, lightCoords, inverseArmHeight, attack, avatar.mainArm, playerState);
            poseStack.popPose();
            callback.cancel();
        }
    }

    @Inject(at = @At("RETURN"), method = "submitArmWithItem")
    private void dofuscraft$swordLifted(PlayerRenderState playerState, FirstPersonHandsAndItemsRenderState state, float partialTicks,
                                        float xRot, InteractionHand hand, float attack, ItemStack itemStack, float inverseArmHeight,
                                        PoseStack poseStack, SubmitNodeCollector submitNodeCollector, int lightCoords, CallbackInfo callback) {
        if (this.dofuscraft$lifted) {
            this.dofuscraft$lifted = false;
            poseStack.popPose();
        }
    }

    @Shadow
    protected abstract void renderPlayerHand(PoseStack poseStack, SubmitNodeCollector submitNodeCollector, int lightCoords, HumanoidArm arm,
                                             PlayerRenderState playerState);

    @Shadow
    protected abstract void renderPlayerArm(PoseStack poseStack, SubmitNodeCollector submitNodeCollector, int lightCoords,
                                            float inverseArmHeight, float attackValue, HumanoidArm arm, PlayerRenderState playerState);

    @Shadow
    protected abstract void swingArm(float animation, PoseStack poseStack, int invert, HumanoidArm arm);
}
