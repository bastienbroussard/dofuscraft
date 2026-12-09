package com.dofuscraft;

import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

import java.util.EnumMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/**
 * The characteristics a player gets from its level and the Dofus equipment it wears: the values rolled on each item
 * (see DofusEquipmentItem) and the points of base bought with its capital (see PlayerLevel), added to its attributes
 * by a modifier each, and its vitality to its health, one point each like in Dofus, above the health of its level. The
 * modifiers are saved with the player, so that its health is right when it joins again, and worked out again whenever
 * its equipment or its level changes, when it joins and when it respawns.
 */
public final class EquipmentCharacteristics {
    private static final Identifier MODIFIER = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "equipment");
    private static final Identifier BASE_MODIFIER = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "base");
    // Dofus: 50 health points and 5 more per level, 55 at the level 1, instead of the 20 of Minecraft
    private static final int HEALTH = 50;
    private static final int HEALTH_PER_LEVEL = 5;

    private EquipmentCharacteristics() {
    }

    public static void register() {
        ServerPlayerEvents.JOIN.register(EquipmentCharacteristics::update);
        ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer, alive) -> {
            update(newPlayer);
            // back from death with all its health, its vitality included
            if (!alive) {
                newPlayer.setHealth(newPlayer.getMaxHealth());
            }
        });
    }

    /** The sum of the characteristics of everything it wears, and of the bonuses of the sets it wears items of. */
    public static Map<Characteristic, Integer> of(Player player) {
        Map<Characteristic, Integer> totals = new EnumMap<>(Characteristic.class);
        Set<ItemSet> sets = new HashSet<>();
        for (int slot = 0; slot < DofusEquipment.SLOTS; slot++) {
            ItemStack stack = DofusEquipment.get(player, slot);
            CompoundTag rolled = DofusEquipmentItem.getRolledEffects(stack);
            if (!(stack.getItem() instanceof DofusEquipmentItem item) || rolled == null) {
                continue;
            }
            for (EquipmentEffect effect : item.getEffects()) {
                Characteristic characteristic = effect.getEffect();
                totals.merge(characteristic, rolled.getIntOr(characteristic.getName(), 0), Integer::sum);
            }
            if (item.getItemSet() != null) {
                sets.add(item.getItemSet());
            }
        }
        for (ItemSet set : sets) {
            for (EquipmentEffect bonus : set.getBonus(set.countWorn(player))) {
                totals.merge(bonus.getEffect(), bonus.getMinValue(), Integer::sum);
            }
        }
        return totals;
    }

    /** Applies what it wears to its attributes, on the server: they are sent to its client. */
    public static void update(Player player) {
        if (player.level().isClientSide()) {
            return;
        }
        DofusEquipment.rollWorn(player);
        Map<Characteristic, Integer> totals = of(player);
        for (Characteristic characteristic : Characteristic.values()) {
            AttributeInstance instance = player.getAttribute(characteristic.getAttribute());
            apply(instance, MODIFIER, totals.getOrDefault(characteristic, 0));
            apply(instance, BASE_MODIFIER, PlayerLevel.getBase(player, characteristic));
        }
        int level = PlayerLevel.getLevel(player);
        // like in Dofus, an action point more from the level 100
        player.getAttribute(Characteristic.ACTION_POINTS.getAttribute()).setBaseValue(Characteristic.ACTION_POINTS.getDefaultValue()
                + (level >= PlayerLevel.EXTRA_ACTION_POINT_LEVEL ? 1 : 0));
        float maxBefore = player.getMaxHealth();
        AttributeInstance maxHealth = player.getAttribute(Attributes.MAX_HEALTH);
        maxHealth.setBaseValue(HEALTH + HEALTH_PER_LEVEL * level);
        apply(maxHealth, MODIFIER, totals.getOrDefault(Characteristic.VITALITY, 0));
        apply(maxHealth, BASE_MODIFIER, PlayerLevel.getBase(player, Characteristic.VITALITY));
        // like in Dofus, its health goes up and down with its maximum: putting on vitality heals as much, taking it off
        // hurts as much, but never kills
        float change = player.getMaxHealth() - maxBefore;
        if (change != 0 && player.isAlive()) {
            player.setHealth(Mth.clamp(player.getHealth() + change, Math.min(1, player.getHealth()), player.getMaxHealth()));
        }
        // tiny with the Baguette Rikiki as its weapon
        Miniature.update(player);
    }

    private static void apply(AttributeInstance instance, Identifier modifier, int value) {
        if (instance == null) {
            return;
        }
        if (value == 0) {
            instance.removeModifier(modifier);
        } else {
            instance.addOrReplacePermanentModifier(new AttributeModifier(modifier, value, AttributeModifier.Operation.ADD_VALUE));
        }
    }
}
