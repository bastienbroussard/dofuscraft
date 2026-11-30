package com.dofuscraft;

import com.dofuscraft.registry.DofusAttributeRegistry;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;

/**
 * The characteristics of Dofus, each an attribute of the players (see DofusAttributeRegistry): given by their
 * equipment (see EquipmentCharacteristics), they make their spells stronger (see SpellDamage). Their names are the
 * keys of the values rolled on the equipment: never to be changed.
 */
public enum Characteristic {
    VITALITY("vitality"),
    STRENGTH("strength"),
    INTELLIGENCE("intelligence"),
    CHANCE("chance"),
    AGILITY("agility"),
    WISDOM("wisdom"),
    ACTION_POINTS("action_points", 6),
    POWER("power"),
    CRITICAL("critical"),
    SUMMON("summon"),
    NEUTRAL_DAMAGE("neutral_damage"),
    EARTH_DAMAGE("earth_damage"),
    FIRE_DAMAGE("fire_damage"),
    WATER_DAMAGE("water_damage"),
    AIR_DAMAGE("air_damage"),
    CRITICAL_DAMAGE("critical_damage");

    private final String name;
    private final double defaultValue;

    Characteristic(String name) {
        this(name, 0);
    }

    Characteristic(String name, double defaultValue) {
        this.name = name;
        this.defaultValue = defaultValue;
    }

    public String getName() {
        return this.name;
    }

    /** What a player has without equipment. */
    public double getDefaultValue() {
        return this.defaultValue;
    }

    public String getTranslationKey() {
        return "attribute.name.generic." + this.name;
    }

    public Holder<Attribute> getAttribute() {
        return DofusAttributeRegistry.get(this);
    }

    /** What a living entity has, 0 if it can't have it (the mobs for now). */
    public int getValue(LivingEntity entity) {
        AttributeInstance instance = entity.getAttribute(this.getAttribute());
        return instance != null ? (int) Math.floor(instance.getValue()) : 0;
    }

    public ChatFormatting getColor() {
        return switch (this) {
            case STRENGTH, EARTH_DAMAGE -> ChatFormatting.GOLD;
            case CHANCE, WATER_DAMAGE -> ChatFormatting.BLUE;
            case WISDOM -> ChatFormatting.DARK_PURPLE;
            case INTELLIGENCE, FIRE_DAMAGE -> ChatFormatting.RED;
            case AGILITY, AIR_DAMAGE -> ChatFormatting.GREEN;
            case ACTION_POINTS -> ChatFormatting.AQUA;
            default -> ChatFormatting.WHITE;
        };
    }
}
