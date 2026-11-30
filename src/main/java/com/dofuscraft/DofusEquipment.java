package com.dofuscraft;

import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.minecraft.resources.Identifier;
import net.minecraft.world.Container;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.function.Consumer;

/**
 * The Dofus equipment worn by a living entity, a player or an armor stand: a stack per slot, saved with the entity and
 * sent to the players around, who draw it (see DofusEquipmentFeatureRenderer). Before 1.21.5 it was the armor of the
 * entity, made bigger: the armor slots are now fixed.
 */
public final class DofusEquipment {
    /** One slot per type of equipment, two for the rings: the slot of a type is its id, see DofusEquipmentType. */
    public static final int SLOTS = 7;
    public static final int SECOND_RING = 4;

    // never changed in place but replaced by a new list, so that the change is saved and sent to the players around.
    // Kept on death with keepInventory: else dropped first, see PlayerEntityMixin
    public static final AttachmentType<List<ItemStack>> ATTACHMENT = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "equipment"), builder -> builder
                    .persistent(ItemStack.OPTIONAL_CODEC.listOf())
                    .syncWith(ItemStack.OPTIONAL_LIST_STREAM_CODEC, AttachmentSyncPredicate.all())
                    .copyOnDeath());

    private DofusEquipment() {
    }

    /** Called by the common initializer: the attachment must exist before any entity is loaded. */
    public static void register() {
    }

    public static ItemStack get(LivingEntity entity, int slot) {
        List<ItemStack> stacks = entity.getAttached(ATTACHMENT);
        return stacks != null && slot < stacks.size() ? stacks.get(slot) : ItemStack.EMPTY;
    }

    public static void set(LivingEntity entity, int slot, ItemStack stack) {
        List<ItemStack> stacks = new ArrayList<>(Collections.nCopies(SLOTS, ItemStack.EMPTY));
        List<ItemStack> worn = entity.getAttached(ATTACHMENT);
        if (worn != null) {
            for (int i = 0; i < Math.min(worn.size(), SLOTS); i++) {
                stacks.set(i, worn.get(i));
            }
        }
        stacks.set(slot, stack);
        entity.setAttached(ATTACHMENT, stacks);
    }

    /** Takes off everything the entity wears, giving each stack to the consumer, e.g. to drop it. */
    public static void takeAll(LivingEntity entity, Consumer<ItemStack> consumer) {
        List<ItemStack> stacks = entity.removeAttached(ATTACHMENT);
        if (stacks != null) {
            stacks.stream().filter(stack -> !stack.isEmpty()).forEach(consumer);
        }
    }

    /** The slots of an entity as an inventory, for the slots of a screen. */
    public static Container inventory(LivingEntity entity) {
        return new View(entity);
    }

    private record View(LivingEntity entity) implements Container {
        @Override
        public int getContainerSize() {
            return SLOTS;
        }

        @Override
        public boolean isEmpty() {
            List<ItemStack> stacks = this.entity.getAttached(ATTACHMENT);
            return stacks == null || stacks.stream().allMatch(ItemStack::isEmpty);
        }

        @Override
        public ItemStack getItem(int slot) {
            return get(this.entity, slot);
        }

        @Override
        public ItemStack removeItem(int slot, int amount) {
            ItemStack stack = get(this.entity, slot);
            if (stack.isEmpty() || amount <= 0) {
                return ItemStack.EMPTY;
            }
            ItemStack left = stack.copy();
            ItemStack taken = left.split(amount);
            set(this.entity, slot, left);
            return taken;
        }

        @Override
        public ItemStack removeItemNoUpdate(int slot) {
            ItemStack stack = get(this.entity, slot);
            set(this.entity, slot, ItemStack.EMPTY);
            return stack;
        }

        @Override
        public void setItem(int slot, ItemStack stack) {
            set(this.entity, slot, stack);
        }

        @Override
        public void setChanged() {
        }

        @Override
        public boolean stillValid(Player player) {
            return true;
        }

        @Override
        public void clearContent() {
            this.entity.removeAttached(ATTACHMENT);
        }
    }
}
