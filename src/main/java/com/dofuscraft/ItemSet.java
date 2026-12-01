package com.dofuscraft;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * A set of Dofus equipment ("panoplie"): wearing several of its items gives bonuses on top of theirs, more with more
 * items. The same item worn twice (two rings) counts once.
 */
public final class ItemSet {
    private final String name;
    // what 2 items give, then 3...
    private final List<List<EquipmentEffect>> bonuses;
    private final List<DofusEquipmentItem> items = new ArrayList<>();

    public ItemSet(String name, List<List<EquipmentEffect>> bonuses) {
        this.name = name;
        this.bonuses = bonuses;
    }

    public String getTranslationKey() {
        return "item_set." + DofusCraft.MOD_ID + "." + this.name;
    }

    void add(DofusEquipmentItem item) {
        this.items.add(item);
    }

    public List<DofusEquipmentItem> getItems() {
        return this.items;
    }

    /** The bonuses for this many of its items worn: none for one. */
    public List<EquipmentEffect> getBonus(int count) {
        return count < 2 || this.bonuses.isEmpty() ? List.of() : this.bonuses.get(Math.min(count, this.bonuses.size() + 1) - 2);
    }

    /** How many of its items an entity wears, each counted once. */
    public int countWorn(LivingEntity entity) {
        Set<Item> worn = new HashSet<>();
        for (int slot = 0; slot < DofusEquipment.SLOTS; slot++) {
            ItemStack stack = DofusEquipment.get(entity, slot);
            if (stack.getItem() instanceof DofusEquipmentItem item && item.getItemSet() == this) {
                worn.add(item);
            }
        }
        return worn.size();
    }
}
