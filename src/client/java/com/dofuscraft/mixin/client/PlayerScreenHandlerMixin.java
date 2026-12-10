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
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * The Dofus equipment of the player in his inventory, in place of the armor and the offhand of Minecraft: the amulet and
 * the rings at the left of the character, the hat, the cloak, the belt and the boots at his right, and under them a row
 * of their own, the weapon, the shield, and the six Dofus (none yet). The inventory moved down for that row, the screen
 * as much taller (see InventoryScreenMixin and its texture). In the creative inventory, see CreativeInventoryScreenMixin.
 */
@Environment(EnvType.CLIENT)
@Mixin(InventoryMenu.class)
public abstract class PlayerScreenHandlerMixin extends AbstractCraftingMenu {
	/** How much lower the inventory is, for the row of the weapon, the shield and the Dofus: a row of slots and a gap. */
	@Unique
	private static final int EQUIPMENT_ROW = 22;
	// the first of the slots of the equipment, after those of Minecraft (the offhand is the last of them)
	@Unique
	private static final int FIRST_EQUIPMENT = 46;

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
				Slot none = new Slot(inventory, 80, slot.x, slot.y) {
					@Override
					public boolean isActive() {
						return false;
					}

					// nothing in it, but never free: an armor of Minecraft, clicked with shift, would be lost there
					@Override
					public boolean hasItem() {
						return true;
					}

					@Override
					public boolean mayPlace(ItemStack stack) {
						return false;
					}
				};
				none.index = i;
				this.slots.add(i, none);
			}
		}

		// the inventory and the hotbar (9 to 44) moved down, under the row of the weapon, the shield and the Dofus
		for (int i = 9; i <= 44; i++) {
			Slot old = this.slots.get(i);
			Slot moved = new Slot(old.container, old.getContainerSlot(), old.x, old.y + EQUIPMENT_ROW);
			moved.index = i;
			this.slots.set(i, moved);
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
		// the row under them: the weapon and the shield, then the Dofus under the columns 4 to 9 of the inventory
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipment.WEAPON, 8, 84, DofusEquipmentType.WEAPON));
		this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipment.SHIELD, 26, 84, DofusEquipmentType.SHIELD));
		for (int i = 0; i < DofusEquipment.DOFUS_SLOTS; i++) {
			this.addSlot(new DofusEquipmentSlot(equipment, owner, DofusEquipment.FIRST_DOFUS + i, 62 + 18 * i, 84, DofusEquipmentType.DOFUS));
		}
	}

	@Inject(at = @At("HEAD"), method = "quickMoveStack", cancellable = true)
	public void quickMove(Player player, int slot, CallbackInfoReturnable<ItemStack> callback) {
		Slot currentSlot = this.slots.get(slot);
		int lastEquipment = FIRST_EQUIPMENT + DofusEquipment.SLOTS - 1;
		if (currentSlot.hasItem() && (currentSlot.index < FIRST_EQUIPMENT || currentSlot.index > lastEquipment)) {
			ItemStack currentStack = currentSlot.getItem();
			for (int i = FIRST_EQUIPMENT; i <= lastEquipment; i++) {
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