package com.dofuscraft;

import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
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
 * Dofus. The modifiers are saved with the player, so that its health is right when it joins again, and worked out
 * again whenever its equipment changes, when it joins and when it respawns.
 */
public final class EquipmentCharacteristics {
    private static final Identifier MODIFIER = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "equipment");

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
        apply(player.getAttribute(Attributes.MAX_HEALTH), totals.getOrDefault(Characteristic.VITALITY, 0));
        // less vitality: no more health than it can have
        if (player.getHealth() > player.getMaxHealth()) {
            player.setHealth(player.getMaxHealth());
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
