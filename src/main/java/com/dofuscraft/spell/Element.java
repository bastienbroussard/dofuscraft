package com.dofuscraft.spell;

import com.dofuscraft.Characteristic;
import net.minecraft.ChatFormatting;

/** The elements of the damage of the spells, each made stronger by a characteristic and its fixed damage. */
public enum Element {
    NEUTRAL("neutral", Characteristic.STRENGTH, Characteristic.NEUTRAL_DAMAGE, Characteristic.NEUTRAL_RESISTANCE,
            Characteristic.NEUTRAL_FIXED_RESISTANCE, ChatFormatting.GRAY),
    EARTH("earth", Characteristic.STRENGTH, Characteristic.EARTH_DAMAGE, Characteristic.EARTH_RESISTANCE,
            Characteristic.EARTH_FIXED_RESISTANCE, ChatFormatting.GOLD),
    FIRE("fire", Characteristic.INTELLIGENCE, Characteristic.FIRE_DAMAGE, Characteristic.FIRE_RESISTANCE,
            Characteristic.FIRE_FIXED_RESISTANCE, ChatFormatting.RED),
    WATER("water", Characteristic.CHANCE, Characteristic.WATER_DAMAGE, Characteristic.WATER_RESISTANCE,
            Characteristic.WATER_FIXED_RESISTANCE, ChatFormatting.BLUE),
    AIR("air", Characteristic.AGILITY, Characteristic.AIR_DAMAGE, Characteristic.AIR_RESISTANCE,
            Characteristic.AIR_FIXED_RESISTANCE, ChatFormatting.GREEN);

    private final String name;
    private final Characteristic stat;
    private final Characteristic damage;
    private final Characteristic resistance;
    private final Characteristic fixedResistance;
    private final ChatFormatting color;

    Element(String name, Characteristic stat, Characteristic damage, Characteristic resistance, Characteristic fixedResistance,
            ChatFormatting color) {
        this.name = name;
        this.stat = stat;
        this.damage = damage;
        this.resistance = resistance;
        this.fixedResistance = fixedResistance;
        this.color = color;
    }

    public String getTranslationKey() {
        return "dofuscraft.element." + this.name;
    }

    /** Its damage increased by this characteristic, in percent: Strength for Earth and Neutral, Agility for Air... */
    public Characteristic getStat() {
        return this.stat;
    }

    /** The fixed damage added to its damage. */
    public Characteristic getDamage() {
        return this.damage;
    }

    /** What the target takes off its damage, in percent. */
    public Characteristic getResistance() {
        return this.resistance;
    }

    /** What the target takes off its damage first, in points. */
    public Characteristic getFixedResistance() {
        return this.fixedResistance;
    }

    public ChatFormatting getColor() {
        return this.color;
    }
}
