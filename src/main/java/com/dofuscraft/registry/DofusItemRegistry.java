package com.dofuscraft.registry;

import com.dofuscraft.*;
import com.dofuscraft.entity.spell.LashingArrowEntity;
import com.dofuscraft.entity.spell.RetreatArrowEntity;
import com.dofuscraft.spell.Spell;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.Item;

import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

import static com.dofuscraft.Characteristic.*;
import static com.dofuscraft.DofusEquipmentType.*;

public class DofusItemRegistry {
    // the six piwi sets of Dofus 3 (sets 60, 61, 62, 70, 71, 72), their items with the levels and effects of Dofus and
    // the bonuses of the sets: for each color <color>_piwi_hat, _cape, _amulet, _ring, _belt, _sandals, and the feather
    // dropped by its piwi they are made of
    public static final List<String> PIWI_COLORS = List.of("red", "blue", "purple", "pink", "yellow", "green");
    public static final Map<String, ItemSet> PIWI_SETS = new LinkedHashMap<>();
    public static final Map<String, Map<DofusEquipmentType, DofusEquipmentItem>> PIWI_EQUIPMENT = new LinkedHashMap<>();
    public static final Map<String, Item> PIWI_FEATHERS = new LinkedHashMap<>();

    static {
        // Panoplie du Piou Rouge: Intelligence and Fire
        piwiSet("red", List.of(
                        List.of(effect(INTELLIGENCE, 10)),
                        List.of(effect(INTELLIGENCE, 20)),
                        List.of(effect(INTELLIGENCE, 30)),
                        List.of(effect(INTELLIGENCE, 30), effect(FIRE_DAMAGE, 3)),
                        List.of(effect(INTELLIGENCE, 30), effect(FIRE_DAMAGE, 3), effect(RANGE, 1))),
                piece(HAT, 12, effect(WISDOM, 7, 10), effect(FIRE_DAMAGE, 1)),
                piece(CLOAK, 8, effect(VITALITY, 16, 20), effect(SUMMON, 1)),
                piece(AMULET, 11, effect(INTELLIGENCE, 16, 20), effect(CRITICAL, 2, 3)),
                piece(RING, 10, effect(INTELLIGENCE, 16, 20), effect(VITALITY, 16, 20)),
                piece(BELT, 7, effect(VITALITY, 16, 20), effect(FIRE_DAMAGE, 1)),
                piece(BOOTS, 9, effect(INTELLIGENCE, 16, 20), effect(FIRE_DAMAGE, 1)));
        // Panoplie du Piou Bleu: Chance and Water
        piwiSet("blue", List.of(
                        List.of(effect(CHANCE, 10)),
                        List.of(effect(CHANCE, 20)),
                        List.of(effect(CHANCE, 30)),
                        List.of(effect(CHANCE, 30), effect(WATER_DAMAGE, 3)),
                        List.of(effect(CHANCE, 30), effect(WATER_DAMAGE, 3), effect(RANGE, 1))),
                piece(HAT, 11, effect(CHANCE, 16, 20), effect(CRITICAL, 2, 3)),
                piece(CLOAK, 7, effect(VITALITY, 16, 20), effect(WATER_DAMAGE, 1)),
                piece(AMULET, 10, effect(CHANCE, 16, 20), effect(VITALITY, 16, 20)),
                piece(RING, 9, effect(CHANCE, 16, 20), effect(WATER_DAMAGE, 1)),
                piece(BELT, 12, effect(WISDOM, 7, 10), effect(WATER_DAMAGE, 1)),
                piece(BOOTS, 8, effect(VITALITY, 16, 20), effect(SUMMON, 1)));
        // Panoplie du Piou Violet: Power and Initiative
        piwiSet("purple", List.of(
                        List.of(effect(POWER, 5)),
                        List.of(effect(POWER, 10)),
                        List.of(effect(POWER, 15)),
                        List.of(effect(POWER, 20)),
                        List.of(effect(POWER, 20), effect(RANGE, 1))),
                piece(HAT, 10, effect(POWER, 7, 10), effect(CRITICAL, 2, 3)),
                piece(CLOAK, 12, effect(VITALITY, 16, 20), effect(INITIATIVE, 31, 50)),
                piece(AMULET, 9, effect(VITALITY, 16, 20), effect(POWER, 7, 10)),
                piece(RING, 8, effect(POWER, 7, 10), effect(INITIATIVE, 31, 50)),
                piece(BELT, 11, effect(WISDOM, 7, 10), effect(INITIATIVE, 31, 50)),
                piece(BOOTS, 7, effect(VITALITY, 16, 20), effect(SUMMON, 1)));
        // Panoplie du Piou Rose: Vitality, Heals and Dodge
        piwiSet("pink", List.of(
                        List.of(effect(VITALITY, 20), effect(HEALS, 2)),
                        List.of(effect(VITALITY, 30), effect(HEALS, 4)),
                        List.of(effect(VITALITY, 40), effect(HEALS, 6)),
                        List.of(effect(VITALITY, 50), effect(HEALS, 8)),
                        List.of(effect(VITALITY, 50), effect(HEALS, 8), effect(RANGE, 1))),
                piece(HAT, 9, effect(CRITICAL, 2, 3), effect(DODGE, 1, 2)),
                piece(CLOAK, 11, effect(VITALITY, 21, 30), effect(HEALS, 4, 5)),
                piece(AMULET, 8, effect(VITALITY, 16, 20), effect(DODGE, 2, 3)),
                piece(RING, 7, effect(DODGE, 2, 3), effect(HEALS, 1)),
                piece(BELT, 10, effect(WISDOM, 7, 10), effect(HEALS, 1)),
                piece(BOOTS, 12, effect(VITALITY, 16, 20), effect(SUMMON, 1)));
        // Panoplie du Piou Jaune: Agility and Air
        piwiSet("yellow", List.of(
                        List.of(effect(AGILITY, 10)),
                        List.of(effect(AGILITY, 20)),
                        List.of(effect(AGILITY, 30)),
                        List.of(effect(AGILITY, 30), effect(AIR_DAMAGE, 3)),
                        List.of(effect(AGILITY, 30), effect(AIR_DAMAGE, 3), effect(RANGE, 1))),
                piece(HAT, 8, effect(VITALITY, 16, 20), effect(SUMMON, 1)),
                piece(CLOAK, 10, effect(AGILITY, 16, 20), effect(VITALITY, 16, 20)),
                piece(AMULET, 7, effect(VITALITY, 16, 20), effect(AIR_DAMAGE, 1)),
                piece(RING, 12, effect(WISDOM, 7, 10), effect(AIR_DAMAGE, 1)),
                piece(BELT, 9, effect(AGILITY, 16, 20), effect(AIR_DAMAGE, 1)),
                piece(BOOTS, 11, effect(AGILITY, 16, 20), effect(CRITICAL, 2, 3)));
        // Panoplie du Piou Vert: Strength and Earth
        piwiSet("green", List.of(
                        List.of(effect(STRENGTH, 10)),
                        List.of(effect(STRENGTH, 20)),
                        List.of(effect(STRENGTH, 30)),
                        List.of(effect(STRENGTH, 30), effect(EARTH_DAMAGE, 3)),
                        List.of(effect(STRENGTH, 30), effect(EARTH_DAMAGE, 3), effect(RANGE, 1))),
                piece(HAT, 7, effect(VITALITY, 16, 20), effect(EARTH_DAMAGE, 1)),
                piece(CLOAK, 9, effect(STRENGTH, 16, 20), effect(EARTH_DAMAGE, 1)),
                piece(AMULET, 12, effect(WISDOM, 7, 10), effect(EARTH_DAMAGE, 1)),
                piece(RING, 11, effect(STRENGTH, 16, 20), effect(CRITICAL, 2, 3)),
                piece(BELT, 8, effect(VITALITY, 16, 20), effect(SUMMON, 1)),
                piece(BOOTS, 10, effect(STRENGTH, 16, 20), effect(VITALITY, 16, 20)));
    }

    // spells
    // Xelor, Aiguille: 2 action points like in Dofus 3
    public static final Item SPELLITEM_HAND = register("hand", settings -> new SpellItem(settings, 2));
    // Cra: drawn and shot like a bow, its cost and damage from Dofus 3; green energy gathers on the head of the arrow
    // while drawing and bursts out of the bow when shot (Dofus 3: casting animation AnimAttaque919)
    public static final Item SPELLITEM_RETREAT_ARROW = register("retreat_arrow", settings -> new BowSpellItem(settings, RetreatArrowEntity::shoot,
            () -> DofusSoundEventRegistry.RETREAT_ARROW_DRAW, () -> DofusSoundEventRegistry.RETREAT_ARROW_SHOOT, Spell.RETREAT_ARROW,
            new BowSpellItem.Effects("retreat_arrow_drawing",
                    "retreat_arrow_shot_burst", "retreat_arrow_shot_wind", "retreat_arrow_shot_sparks")));
    // lime energy instead (Dofus 3: AnimAttaque911)
    public static final Item SPELLITEM_LASHING_ARROW = register("lashing_arrow", settings -> new BowSpellItem(settings, LashingArrowEntity::shoot,
            () -> DofusSoundEventRegistry.LASHING_ARROW_DRAW, () -> DofusSoundEventRegistry.LASHING_ARROW_SHOOT, Spell.LASHING_ARROW,
            new BowSpellItem.Effects("lashing_arrow_drawing", "lashing_arrow_shot_burst", "lashing_arrow_shot_sparks")));

    /** Registers the items, which happens when this class loads: called by the common initializer. */
    public static void registerAll() {
    }

    private record Piece(DofusEquipmentType type, int level, List<EquipmentEffect> effects) {
    }

    private static Piece piece(DofusEquipmentType type, int level, EquipmentEffect... effects) {
        return new Piece(type, level, List.of(effects));
    }

    private static EquipmentEffect effect(Characteristic characteristic, int min, int max) {
        return new EquipmentEffect(characteristic, min, max);
    }

    private static EquipmentEffect effect(Characteristic characteristic, int value) {
        return new EquipmentEffect(characteristic, value, value);
    }

    /** The items of a set of a color of piwi, and its feather. */
    private static void piwiSet(String color, List<List<EquipmentEffect>> bonuses, Piece... pieces) {
        ItemSet set = new ItemSet(color + "_piwi", bonuses);
        PIWI_SETS.put(color, set);
        Map<DofusEquipmentType, DofusEquipmentItem> items = new EnumMap<>(DofusEquipmentType.class);
        for (Piece piece : pieces) {
            String name = color + "_piwi_" + switch (piece.type()) {
                case HAT -> "hat";
                case CLOAK -> "cape";
                case AMULET -> "amulet";
                case RING -> "ring";
                case BELT -> "belt";
                case BOOTS -> "sandals";
            };
            items.put(piece.type(), register(name, settings -> new DofusEquipmentItem(settings, piece.type(), piece.level(),
                    piece.effects(), SoundEvents.ARMOR_EQUIP_LEATHER).inSet(set)));
        }
        PIWI_EQUIPMENT.put(color, items);
        PIWI_FEATHERS.put(color, register(color + "_piwi_feather", Item::new));
    }

    // the settings given to an item know its id, which it needs from its constructor on
    private static <T extends Item> T register(String name, Function<Item.Properties, T> factory) {
        ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name));
        return Registry.register(BuiltInRegistries.ITEM, key, factory.apply(new Item.Properties().setId(key)));
    }
}
