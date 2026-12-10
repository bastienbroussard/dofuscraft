package com.dofuscraft.mixin.client;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.DofusEquipmentSlot;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The Dofus equipment in the inventory tab of the creative inventory, with the slots of the inventory of survival (see
 * PlayerScreenHandlerMixin), in place of the armor and the offhand of Minecraft: the hat, the cloak, the belt and the
 * boots over the amulet and the rings at the left of the character, the weapon and the shield at his hands, the Dofus
 * at his right, around the buttons of the pages of tabs. Its texture: tools/textures/creative_inventory.py. What is put
 * in them is told to the server like the rest of the inventory (see ServerGamePacketListenerMixin).
 */
@Environment(EnvType.CLIENT)
@Mixin(CreativeModeInventoryScreen.class)
public abstract class CreativeInventoryScreenMixin {
    /** Where each slot of the equipment is, by its number (see DofusEquipment). */
    @Unique
    private static final int[] EQUIPMENT_X = new int[DofusEquipment.SLOTS];
    @Unique
    private static final int[] EQUIPMENT_Y = new int[DofusEquipment.SLOTS];
    /** How far to the right the character is, for the fourth column at his left. */
    @Unique
    private static final int CHARACTER_SHIFT = 10;

    static {
        // the hat, the cloak, the amulet, the rings, the belt and the boots, the weapon and the shield, then the Dofus
        int[][] places = {{9, 10}, {27, 10}, {9, 28}, {27, 28}, {45, 28}, {45, 10}, {63, 10}, {63, 28}, {119, 28},
                {119, 10}, {137, 10}, {155, 10}, {137, 28}, {155, 28}, {173, 28}};
        for (int slot = 0; slot < DofusEquipment.SLOTS; slot++) {
            EQUIPMENT_X[slot] = places[slot][0];
            EQUIPMENT_Y[slot] = places[slot][1];
        }
    }

    // Minecraft only knows its own 46 slots: the ones after them over the hotbar
    @ModifyArg(method = "selectTab", index = 2, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/gui/screens/inventory/CreativeModeInventoryScreen$SlotWrapper;<init>(Lnet/minecraft/world/inventory/Slot;III)V"))
    private int dofuscraft$equipmentX(Slot slot, int index, int x, int y) {
        return slot instanceof DofusEquipmentSlot ? EQUIPMENT_X[slot.getContainerSlot()] : x;
    }

    @ModifyArg(method = "selectTab", index = 3, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/gui/screens/inventory/CreativeModeInventoryScreen$SlotWrapper;<init>(Lnet/minecraft/world/inventory/Slot;III)V"))
    private int dofuscraft$equipmentY(Slot slot, int index, int x, int y) {
        return slot instanceof DofusEquipmentSlot ? EQUIPMENT_Y[slot.getContainerSlot()] : y;
    }

    // the left and the right of the character
    @ModifyArg(method = "extractBackground", index = 1, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/gui/screens/inventory/InventoryScreen;extractEntityInInventoryFollowsMouse(Lnet/minecraft/client/gui/GuiGraphicsExtractor;IIIIIFFFLnet/minecraft/world/entity/LivingEntity;)V"))
    private int dofuscraft$characterLeft(int left) {
        return left + CHARACTER_SHIFT;
    }

    @ModifyArg(method = "extractBackground", index = 3, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/gui/screens/inventory/InventoryScreen;extractEntityInInventoryFollowsMouse(Lnet/minecraft/client/gui/GuiGraphicsExtractor;IIIIIFFFLnet/minecraft/world/entity/LivingEntity;)V"))
    private int dofuscraft$characterRight(int right) {
        return right + CHARACTER_SHIFT;
    }

    // the key of the offhand (F) over an item of the tabs: none to put it in (see ContainerMenuMixin)
    @Inject(method = "slotClicked", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noOffhandSwap(Slot slot, int slotId, int buttonNum, ContainerInput containerInput, CallbackInfo callback) {
        if (containerInput == ContainerInput.SWAP && buttonNum == Inventory.SLOT_OFFHAND) {
            callback.cancel();
        }
    }

    // shift and a click on the cross throw everything away, but the equipment that can't be taken off
    @WrapOperation(method = "slotClicked", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/inventory/Slot;set(Lnet/minecraft/world/item/ItemStack;)V"))
    private void dofuscraft$keepLocked(Slot slot, ItemStack stack, Operation<Void> original) {
        if (slot.mayPickup(Minecraft.getInstance().player)) {
            original.call(slot, stack);
        }
    }
}
