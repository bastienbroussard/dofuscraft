package com.dofuscraft.mixin.client;

import com.dofuscraft.WeaponHolding;
import com.dofuscraft.render.hud.StatesHud;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Local;
import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.Hud;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;

/**
 * The states of Dofus (the points taken off, the characteristics taken off or given...) are left out of the icons of
 * the effects at the top right of the screen: they are drawn under them, in frames of their own (see StatesHud). The
 * other icons close up as if they weren't there.
 * <p>
 * The cell of the offhand, at the left of the hotbar, is the one of the weapon the player wears (see WeaponCell): there
 * with a weapon only, lit up by the selection of the hotbar while he holds it, none of the hotbar lit up then; the name
 * of the weapon shown above the hotbar as he picks it, like the item of a slot.
 */
@Mixin(Hud.class)
public abstract class HudMixin {
    @Unique
    private static final Identifier SELECTION = Identifier.withDefaultNamespace("hud/hotbar_selection");
    // the selection around the cell, from its left: as around the slots of the hotbar, a pixel left of its frame
    @Unique
    private static final int SELECTION_X = -1;

    @WrapOperation(method = "extractItemHotbar",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/player/Player;getOffhandItem()Lnet/minecraft/world/item/ItemStack;"))
    private ItemStack dofuscraft$weaponInCell(Player player, Operation<ItemStack> getOffhandItem) {
        return WeaponHolding.weapon(player);
    }

    @WrapOperation(method = "tick()V",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/player/Inventory;getSelectedItem()Lnet/minecraft/world/item/ItemStack;"))
    private ItemStack dofuscraft$weaponName(Inventory inventory, Operation<ItemStack> getSelectedItem) {
        return WeaponHolding.isHeld(inventory.player) ? WeaponHolding.weapon(inventory.player) : getSelectedItem.call(inventory);
    }

    // at the left, whatever the main arm of the player
    @WrapOperation(method = "extractItemHotbar",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/HumanoidArm;getOpposite()Lnet/minecraft/world/entity/HumanoidArm;"))
    private HumanoidArm dofuscraft$cellAtLeft(HumanoidArm arm, Operation<HumanoidArm> getOpposite) {
        return HumanoidArm.LEFT;
    }

    // the selection of the hotbar, not drawn while the weapon is held
    @WrapOperation(method = "extractItemHotbar", at = @At(value = "INVOKE", ordinal = 1,
            target = "Lnet/minecraft/client/gui/GuiGraphicsExtractor;blitSprite(Lcom/mojang/renderpearl/api/pipeline/RenderPipeline;Lnet/minecraft/resources/Identifier;IIII)V"))
    private void dofuscraft$hotbarSelection(GuiGraphicsExtractor graphics, RenderPipeline pipeline, Identifier sprite, int x, int y,
                                            int width, int height, Operation<Void> blitSprite, @Local Player player) {
        if (!WeaponHolding.isHeld(player)) {
            blitSprite.call(graphics, pipeline, sprite, x, y, width, height);
        }
    }

    // drawn around the cell of the weapon instead, over its frame
    @WrapOperation(method = "extractItemHotbar", at = @At(value = "INVOKE", ordinal = 2,
            target = "Lnet/minecraft/client/gui/GuiGraphicsExtractor;blitSprite(Lcom/mojang/renderpearl/api/pipeline/RenderPipeline;Lnet/minecraft/resources/Identifier;IIII)V"))
    private void dofuscraft$weaponSelection(GuiGraphicsExtractor graphics, RenderPipeline pipeline, Identifier sprite, int x, int y,
                                            int width, int height, Operation<Void> blitSprite, @Local Player player) {
        blitSprite.call(graphics, pipeline, sprite, x, y, width, height);
        if (WeaponHolding.isHeld(player)) {
            blitSprite.call(graphics, pipeline, SELECTION, x + SELECTION_X, y, 24, 23);
        }
    }

    @WrapOperation(method = "extractEffects",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/effect/MobEffectInstance;showIcon()Z"))
    private boolean dofuscraft$leaveStatesOut(MobEffectInstance effect, Operation<Boolean> showIcon) {
        return showIcon.call(effect) && !StatesHud.draws(effect);
    }
}
