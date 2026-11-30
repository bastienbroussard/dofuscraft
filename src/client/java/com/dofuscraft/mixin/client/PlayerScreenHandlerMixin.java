package com.dofuscraft.mixin.client;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.DofusEquipmentSlot;
import com.dofuscraft.DofusEquipmentType;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.AbstractCraftingScreenHandler;
import net.minecraft.screen.PlayerScreenHandler;
import net.minecraft.screen.slot.Slot;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Environment(EnvType.CLIENT)
@Mixin(PlayerScreenHandler.class)
public abstract class PlayerScreenHandlerMixin extends AbstractCraftingScreenHandler {
	public PlayerScreenHandlerMixin() {
		super(null, 0, 2, 2);
	}

	@Inject(at = @At("TAIL"), method = "<init>")
	public void PlayerScreenHandler(PlayerInventory inventory, boolean onServer, final PlayerEntity owner, CallbackInfo callBack) {
		// disable crafting slots, armor slots and offhand slot
		for (int i = this.slots.size() - 1; i >= 0; i--) {
			var slot = this.slots.get(i);
			if ((slot.id >= 0 && slot.id <= 8) || (slot.id == 45)) {
				this.slots.remove(i);
				this.slots.add(i, new Slot(inventory, 80, slot.x, slot.y) {
					@Override
					public boolean isEnabled() {
						return false;
					}
				});
			}
		}

		// create custom slots, on the Dofus equipment of the player (see DofusEquipment)
		var equipment = DofusEquipment.inventory(owner);
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipmentType.AMULET.getId(), 8, 8, DofusEquipmentType.AMULET));
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipmentType.RING.getId(), 8, 26, DofusEquipmentType.RING));
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipment.SECOND_RING, 8, 44, DofusEquipmentType.RING));
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipmentType.HAT.getId(), 77, 8, DofusEquipmentType.HAT));
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipmentType.CLOAK.getId(), 77, 26, DofusEquipmentType.CLOAK));
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipmentType.BELT.getId(), 77, 44, DofusEquipmentType.BELT));
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipmentType.BOOTS.getId(), 77, 62, DofusEquipmentType.BOOTS));
	}

	@Inject(at = @At("HEAD"), method = "quickMove", cancellable = true)
	public void quickMove(PlayerEntity player, int slot, CallbackInfoReturnable<ItemStack> callback) {
		Slot currentSlot = this.slots.get(slot);
		if (currentSlot.hasStack() && (currentSlot.id < 46 || currentSlot.id > 52)) {
			ItemStack currentStack = currentSlot.getStack();
			for (int i = 46; i <= 52; i++) {
				var targetSlot = this.slots.get(i);
				if (!targetSlot.hasStack() && targetSlot.canInsert(currentStack)) {
					targetSlot.insertStack(currentStack);
					currentSlot.onTakeItem(player, currentStack);
					callback.setReturnValue(currentStack);
				}
			}
		}
	}
}