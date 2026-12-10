package com.dofuscraft;

import com.dofuscraft.registry.DofusAttributeRegistry;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;

/**
 * The characteristics of Dofus, each an attribute of the players (see DofusAttributeRegistry) and of the Dofus mobs:
 * given to the players by their equipment (see EquipmentCharacteristics) and to the mobs by their grade (see MobGrade),
 * they make their spells stronger and their damage weaker (see SpellDamage). Their names are the keys of the values
 * rolled on the equipment: never to be changed.
 */
public enum Characteristic {
    VITALITY("vitality"),
    STRENGTH("strength"),
    INTELLIGENCE("intelligence"),
    CHANCE("chance"),
    AGILITY("agility"),
    WISDOM("wisdom"),
    ACTION_POINTS("action_points", 6),
    // to sprint in a fight for the players (see MovementPoints), their speed for the mobs
    MOVEMENT_POINTS("movement_points", 3),
    POWER("power"),
    CRITICAL("critical"),
    SUMMON("summon"),
    NEUTRAL_DAMAGE("neutral_damage"),
    EARTH_DAMAGE("earth_damage"),
    FIRE_DAMAGE("fire_damage"),
    WATER_DAMAGE("water_damage"),
    AIR_DAMAGE("air_damage"),
    CRITICAL_DAMAGE("critical_damage"),
    // in percent of the damage of their element taken off, more taken when negative
    NEUTRAL_RESISTANCE("neutral_resistance"),
    EARTH_RESISTANCE("earth_resistance"),
    FIRE_RESISTANCE("fire_resistance"),
    WATER_RESISTANCE("water_resistance"),
    AIR_RESISTANCE("air_resistance"),
    // taken off the damage of their element before the percentage, more taken when negative
    NEUTRAL_FIXED_RESISTANCE("neutral_fixed_resistance"),
    EARTH_FIXED_RESISTANCE("earth_fixed_resistance"),
    FIRE_FIXED_RESISTANCE("fire_fixed_resistance"),
    WATER_FIXED_RESISTANCE("water_fixed_resistance"),
    AIR_FIXED_RESISTANCE("air_fixed_resistance"),
    // taken off the damage of the critical hits, with the fixed resistance of their element
    CRITICAL_RESISTANCE("critical_resistance"),
    // what a creature pushed into an obstacle takes more, from the one pushing it, and less, from its own (see PushDamage)
    PUSH_DAMAGE("push_damage"),
    PUSH_RESISTANCE("push_resistance"),
    // given by equipment, without effect for now; the heals are for the healing spells to come
    RANGE("range"),
    INITIATIVE("initiative"),
    DODGE("dodge"),
    HEALS("heals"),
    // to take action or movement points off a target, and to keep one's own: a point of each per 10 wisdom besides
    // (see PointsRemoval)
    AP_REDUCTION("ap_reduction"),
    MP_REDUCTION("mp_reduction"),
    AP_PARRY("ap_parry"),
    MP_PARRY("mp_parry"),
    // the weight a player can carry in Dofus, given by equipment: without effect for now
    PODS("pods");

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

    /** Written with a %: the chance of critical hits, the resistances in percent. */
    public boolean isPercent() {
        return switch (this) {
            case CRITICAL, NEUTRAL_RESISTANCE, EARTH_RESISTANCE, FIRE_RESISTANCE, WATER_RESISTANCE, AIR_RESISTANCE -> true;
            default -> false;
        };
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
            case STRENGTH, EARTH_DAMAGE, EARTH_RESISTANCE, EARTH_FIXED_RESISTANCE -> ChatFormatting.GOLD;
            case CHANCE, WATER_DAMAGE, WATER_RESISTANCE, WATER_FIXED_RESISTANCE -> ChatFormatting.BLUE;
            case WISDOM -> ChatFormatting.DARK_PURPLE;
            case INTELLIGENCE, FIRE_DAMAGE, FIRE_RESISTANCE, FIRE_FIXED_RESISTANCE -> ChatFormatting.RED;
            case AGILITY, AIR_DAMAGE, AIR_RESISTANCE, AIR_FIXED_RESISTANCE -> ChatFormatting.GREEN;
            case NEUTRAL_DAMAGE, NEUTRAL_RESISTANCE, NEUTRAL_FIXED_RESISTANCE -> ChatFormatting.GRAY;
            case ACTION_POINTS, AP_REDUCTION, AP_PARRY -> ChatFormatting.AQUA;
            case MOVEMENT_POINTS, MP_REDUCTION, MP_PARRY -> ChatFormatting.GREEN;
            default -> ChatFormatting.WHITE;
        };
    }
}
