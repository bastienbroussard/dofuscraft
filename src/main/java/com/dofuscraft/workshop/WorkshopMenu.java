package com.dofuscraft.workshop;

import com.dofuscraft.registry.DofusMenuRegistry;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Prediction;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

import java.util.List;

/**
 * The menu of a workshop: its recipes, the one selected, and the inventory of the player, from which a recipe takes its
 * ingredients and into which it gives what it makes (dropped when full). Making is instant: once, or as many times as
 * the ingredients allow.
 * <p>
 * Its buttons (clickMenuButton): the index of a recipe selects it, CRAFT_ONCE and CRAFT_ALL make the selected one.
 */
public class WorkshopMenu extends AbstractContainerMenu {
    public static final int CRAFT_ONCE = 1000;
    public static final int CRAFT_ALL = 1001;
    /** Where the slots of the inventory start, below the recipes (see WorkshopScreen). */
    public static final int INVENTORY_X = 8;
    public static final int INVENTORY_Y = 106;
    private static final int INVENTORY_SLOTS = 27;
    private static final int SLOTS = 36;

    private final ContainerLevelAccess access;
    private final WorkshopBlock workshop;
    private final Inventory inventory;
    private final List<WorkshopRecipe> recipes;
    private final DataSlot selected = DataSlot.standalone();

    public WorkshopMenu(int containerId, Inventory inventory, ContainerLevelAccess access, WorkshopBlock workshop) {
        super(DofusMenuRegistry.workshop(workshop), containerId);
        this.access = access;
        this.workshop = workshop;
        this.inventory = inventory;
        this.recipes = WorkshopRecipe.of(inventory.player.registryAccess(), workshop);
        this.addStandardInventorySlots(inventory, INVENTORY_X, INVENTORY_Y);
        // the first recipe is selected when the menu opens, on both sides
        this.selected.set(this.recipes.isEmpty() ? -1 : 0);
        this.addDataSlot(this.selected);
    }

    public WorkshopBlock getWorkshop() {
        return this.workshop;
    }

    public List<WorkshopRecipe> getRecipes() {
        return this.recipes;
    }

    public int getSelectedIndex() {
        return this.selected.get();
    }

    public WorkshopRecipe getSelectedRecipe() {
        int index = this.selected.get();
        return index >= 0 && index < this.recipes.size() ? this.recipes.get(index) : null;
    }

    /** The items the recipes take their ingredients from: the inventory and the hotbar, not the armor. */
    public List<ItemStack> getInventoryItems() {
        return this.inventory.getNonEquipmentItems();
    }

    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (buttonId >= 0 && buttonId < this.recipes.size()) {
            this.selected.set(buttonId);
            return true;
        }
        if ((buttonId == CRAFT_ONCE || buttonId == CRAFT_ALL) && !player.level().isClientSide()) {
            return this.craft(player, buttonId == CRAFT_ALL ? Integer.MAX_VALUE : 1) > 0;
        }
        return false;
    }

    /** Makes the selected recipe up to that many times, as long as the inventory holds its ingredients. */
    private int craft(Player player, int times) {
        WorkshopRecipe recipe = this.getSelectedRecipe();
        if (recipe == null) {
            return 0;
        }
        List<ItemStack> items = this.getInventoryItems();
        int crafted = 0;
        while (crafted < times && recipe.takeFrom(items)) {
            crafted++;
        }
        if (crafted == 0) {
            return 0;
        }
        this.inventory.setChanged();

        // what it makes, in stacks (a dropped one never holds more than a stack)
        ItemStack result = recipe.result().create();
        int count = result.getCount() * crafted;
        while (count > 0) {
            ItemStack stack = result.copyWithCount(Math.min(count, result.getMaxStackSize()));
            count -= stack.getCount();
            // Dofus equipment rolls its effects there
            stack.onCraftedBy(player, stack.getCount());
            this.inventory.placeItemBackInInventory(stack, Prediction.SERVER_ONLY);
        }
        this.access.execute((level, pos) -> level.playSound(null, pos, this.workshop.getCraftSound(), SoundSource.BLOCKS,
                1.0F, 0.9F + level.getRandom().nextFloat() * 0.2F));
        return crafted;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        // only the inventory: between it and the hotbar
        Slot slot = this.slots.get(index);
        if (!slot.hasItem()) {
            return ItemStack.EMPTY;
        }
        ItemStack stack = slot.getItem();
        ItemStack moved = stack.copy();
        boolean done = index < INVENTORY_SLOTS
                ? this.moveItemStackTo(stack, INVENTORY_SLOTS, SLOTS, false)
                : this.moveItemStackTo(stack, 0, INVENTORY_SLOTS, false);
        if (!done) {
            return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) {
            slot.setByPlayer(ItemStack.EMPTY);
        } else {
            slot.setChanged();
        }
        return moved;
    }

    @Override
    public boolean stillValid(Player player) {
        return stillValid(this.access, player, this.workshop);
    }
}
