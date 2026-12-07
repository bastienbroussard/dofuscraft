package com.dofuscraft.mixin.client;

import com.dofuscraft.DofusEquipment;
import com.dofuscraft.DofusEquipmentSlot;
import com.dofuscraft.DofusEquipmentType;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractCraftingMenu;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Environment(EnvType.CLIENT)
@Mixin(InventoryMenu.class)
public abstract class PlayerScreenHandlerMixin extends AbstractCraftingMenu {
	public PlayerScreenHandlerMixin() {
		super(null, 0, 2, 2);
	}

	@Inject(at = @At("TAIL"), method = "<init>")
	public void PlayerScreenHandler(Inventory inventory, boolean onServer, final Player owner, CallbackInfo callBack) {
		// disable the armor slots (5 to 8) and the offhand slot (45), the Dofus equipment taking their place. The crafting
		// grid (1 to 4) and its result (0) stay
		for (int i = this.slots.size() - 1; i >= 0; i--) {
			var slot = this.slots.get(i);
			if ((slot.index >= 5 && slot.index <= 8) || (slot.index == 45)) {
				this.slots.remove(i);
				this.slots.add(i, new Slot(inventory, 80, slot.x, slot.y) {
					@Override
					public boolean isActive() {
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

	@Inject(at = @At("HEAD"), method = "quickMoveStack", cancellable = true)
	public void quickMove(Player player, int slot, CallbackInfoReturnable<ItemStack> callback) {
		Slot currentSlot = this.slots.get(slot);
		if (currentSlot.hasItem() && (currentSlot.index < 46 || currentSlot.index > 52)) {
			ItemStack currentStack = currentSlot.getItem();
			for (int i = 46; i <= 52; i++) {
				var targetSlot = this.slots.get(i);
				if (!targetSlot.hasItem() && targetSlot.mayPlace(currentStack)) {
					targetSlot.safeInsert(currentStack);
					currentSlot.onTake(player, currentStack);
					callback.setReturnValue(currentStack);
				}
			}
		}
	}
}