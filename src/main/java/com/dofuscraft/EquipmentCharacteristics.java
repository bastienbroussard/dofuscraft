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
import java.util.Map;

/**
 * The characteristics a player gets from the Dofus equipment it wears: the values rolled on each item (see
 * DofusEquipmentItem), added to its attributes by a modifier, and its vitality to its health, one point each like in
 * Dofus, above the health of a character of Dofus without equipment. The modifiers are saved with the player, so that
 * its health is right when it joins again, and worked out again whenever its equipment changes, when it joins and when
 * it respawns.
 */
public final class EquipmentCharacteristics {
    private static final Identifier MODIFIER = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "equipment");
    // Dofus: 50 health points and 5 more per level, 55 at level 1 (the levels are to come), instead of the 20 of
    // Minecraft
    private static final int BASE_HEALTH = 55;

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

    /** The sum of the characteristics of everything it wears. */
    public static Map<Characteristic, Integer> of(Player player) {
        Map<Characteristic, Integer> totals = new EnumMap<>(Characteristic.class);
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
            apply(player.getAttribute(characteristic.getAttribute()), totals.getOrDefault(characteristic, 0));
        }
        float maxBefore = player.getMaxHealth();
        AttributeInstance maxHealth = player.getAttribute(Attributes.MAX_HEALTH);
        maxHealth.setBaseValue(BASE_HEALTH);
        apply(maxHealth, totals.getOrDefault(Characteristic.VITALITY, 0));
        // like in Dofus, its health goes up and down with its maximum: putting on vitality heals as much, taking it off
        // hurts as much, but never kills
        float change = player.getMaxHealth() - maxBefore;
        if (change != 0 && player.isAlive()) {
            player.setHealth(Mth.clamp(player.getHealth() + change, Math.min(1, player.getHealth()), player.getMaxHealth()));
        }
    }

    private static void apply(AttributeInstance instance, int value) {
        if (instance == null) {
            return;
        }
        if (value == 0) {
            instance.removeModifier(MODIFIER);
        } else {
            instance.addOrReplacePermanentModifier(new AttributeModifier(MODIFIER, value, AttributeModifier.Operation.ADD_VALUE));
        }
    }
}
