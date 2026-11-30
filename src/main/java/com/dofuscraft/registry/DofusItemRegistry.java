package com.dofuscraft.registry;

import com.dofuscraft.*;
import com.dofuscraft.entity.spell.RetreatArrowEntity;
import com.dofuscraft.spell.Spell;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.Item;

import java.util.Arrays;
import java.util.function.Function;

public class DofusItemRegistry {
    // hats
    public static final DofusEquipmentItem YELLOW_PIWI_HAT = register("yellow_piwi_hat", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.HAT,
            7,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20),
                    new EquipmentEffect(Characteristic.EARTH_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem RED_PIWI_HAT = register("red_piwi_hat", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.HAT,
            12,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.WISDOM, 7, 10),
                    new EquipmentEffect(Characteristic.FIRE_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem BLUE_PIWI_HAT = register("blue_piwi_hat", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.HAT,
            11,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.CHANCE, 16, 20),
                    new EquipmentEffect(Characteristic.CRITICAL, 2, 3)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem GREEN_PIWI_HAT = register("green_piwi_hat", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.HAT,
            8,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20),
                    new EquipmentEffect(Characteristic.SUMMON, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));

    // capes
    public static final DofusEquipmentItem YELLOW_PIWI_CAPE = register("yellow_piwi_cape", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.CLOAK,
            9,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.STRENGTH, 16, 20),
                    new EquipmentEffect(Characteristic.EARTH_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem RED_PIWI_CAPE = register("red_piwi_cape", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.CLOAK,
            8,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20),
                    new EquipmentEffect(Characteristic.SUMMON, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem BLUE_PIWI_CAPE = register("blue_piwi_cape", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.CLOAK,
            7,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20),
                    new EquipmentEffect(Characteristic.WATER_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem GREEN_PIWI_CAPE = register("green_piwi_cape", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.CLOAK,
            10,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.AGILITY, 16, 20),
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));

    // amulets
    public static final DofusEquipmentItem YELLOW_PIWI_AMULET = register("yellow_piwi_amulet", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.AMULET,
            12,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.WISDOM, 7, 10),
                    new EquipmentEffect(Characteristic.EARTH_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_GOLD));
    public static final DofusEquipmentItem RED_PIWI_AMULET = register("red_piwi_amulet", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.AMULET,
            11,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.INTELLIGENCE, 16, 20),
                    new EquipmentEffect(Characteristic.CRITICAL, 2, 3)
            ),
            SoundEvents.ARMOR_EQUIP_GOLD));
    public static final DofusEquipmentItem BLUE_PIWI_AMULET = register("blue_piwi_amulet", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.AMULET,
            10,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.CHANCE, 16, 20),
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20)
            ),
            SoundEvents.ARMOR_EQUIP_GOLD));
    public static final DofusEquipmentItem GREEN_PIWI_AMULET = register("green_piwi_amulet", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.AMULET,
            7,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20),
                    new EquipmentEffect(Characteristic.AIR_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_GOLD));

    // rings
    public static final DofusEquipmentItem YELLOW_PIWI_RING = register("yellow_piwi_ring", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.RING,
            11,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.STRENGTH, 16, 20),
                    new EquipmentEffect(Characteristic.CRITICAL, 2, 3)
            ),
            SoundEvents.ARMOR_EQUIP_GOLD));
    public static final DofusEquipmentItem RED_PIWI_RING = register("red_piwi_ring", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.RING,
            10,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.INTELLIGENCE, 16, 20),
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20)
            ),
            SoundEvents.ARMOR_EQUIP_GOLD));
    public static final DofusEquipmentItem BLUE_PIWI_RING = register("blue_piwi_ring", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.RING,
            9,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.CHANCE, 16, 20),
                    new EquipmentEffect(Characteristic.WATER_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_GOLD));
    public static final DofusEquipmentItem GREEN_PIWI_RING = register("green_piwi_ring", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.RING,
            12,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.WISDOM, 7, 10),
                    new EquipmentEffect(Characteristic.AIR_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_GOLD));

    // belts
    public static final DofusEquipmentItem YELLOW_PIWI_BELT = register("yellow_piwi_belt", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.BELT,
            8,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20),
                    new EquipmentEffect(Characteristic.SUMMON, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem RED_PIWI_BELT = register("red_piwi_belt", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.BELT,
            7,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20),
                    new EquipmentEffect(Characteristic.FIRE_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem BLUE_PIWI_BELT = register("blue_piwi_belt", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.BELT,
            12,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.WISDOM, 7, 10),
                    new EquipmentEffect(Characteristic.WATER_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem GREEN_PIWI_BELT = register("green_piwi_belt", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.BELT,
            9,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.AGILITY, 16, 20),
                    new EquipmentEffect(Characteristic.AIR_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));

    // boots
    public static final DofusEquipmentItem YELLOW_PIWI_SANDALS = register("yellow_piwi_sandals", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.BOOTS,
            10,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.STRENGTH, 16, 20),
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem RED_PIWI_SANDALS = register("red_piwi_sandals", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.BOOTS,
            9,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.INTELLIGENCE, 16, 20),
                    new EquipmentEffect(Characteristic.FIRE_DAMAGE, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem BLUE_PIWI_SANDALS = register("blue_piwi_sandals", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.BOOTS,
            8,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.VITALITY, 16, 20),
                    new EquipmentEffect(Characteristic.SUMMON, 1, 1)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));
    public static final DofusEquipmentItem GREEN_PIWI_SANDALS = register("green_piwi_sandals", settings -> new DofusEquipmentItem(settings,
            DofusEquipmentType.BOOTS,
            11,
            Arrays.asList(
                    new EquipmentEffect(Characteristic.AGILITY, 16, 20),
                    new EquipmentEffect(Characteristic.CRITICAL, 2, 3)
            ),
            SoundEvents.ARMOR_EQUIP_LEATHER));

    // drops
    public static final Item YELLOW_PIWI_FEATHER = register("yellow_piwi_feather", Item::new);
    public static final Item RED_PIWI_FEATHER = register("red_piwi_feather", Item::new);
    public static final Item BLUE_PIWI_FEATHER = register("blue_piwi_feather", Item::new);
    public static final Item GREEN_PIWI_FEATHER = register("green_piwi_feather", Item::new);

    // spells
    // Xelor, Aiguille: 2 action points like in Dofus 3
    public static final Item SPELLITEM_HAND = register("hand", settings -> new SpellItem(settings, 2));
    // Cra: drawn and shot like a bow, its cost and damage from Dofus 3; green energy gathers on the head of the arrow
    // while drawing and bursts out of the bow when shot (Dofus 3: casting animation AnimAttaque919)
    public static final Item SPELLITEM_RETREAT_ARROW = register("retreat_arrow", settings -> new BowSpellItem(settings, RetreatArrowEntity::shoot,
            () -> DofusSoundEventRegistry.RETREAT_ARROW_DRAW, () -> DofusSoundEventRegistry.RETREAT_ARROW_SHOOT, Spell.RETREAT_ARROW,
            new BowSpellItem.Effects("retreat_arrow_drawing",
                    "retreat_arrow_shot_burst", "retreat_arrow_shot_wind", "retreat_arrow_shot_sparks")));

    /** Registers the items, which happens when this class loads: called by the common initializer. */
    public static void registerAll() {
    }

    // the settings given to an item know its id, which it needs from its constructor on
    private static <T extends Item> T register(String name, Function<Item.Properties, T> factory) {
        ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name));
        return Registry.register(BuiltInRegistries.ITEM, key, factory.apply(new Item.Properties().setId(key)));
    }
}
