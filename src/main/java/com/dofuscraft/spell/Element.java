package com.dofuscraft.spell;

import com.dofuscraft.Characteristic;
import net.minecraft.ChatFormatting;

/** The elements of the damage of the spells, each made stronger by a characteristic and its fixed damage. */
public enum Element {
    NEUTRAL("neutral", Characteristic.STRENGTH, Characteristic.NEUTRAL_DAMAGE, ChatFormatting.GRAY),
    EARTH("earth", Characteristic.STRENGTH, Characteristic.EARTH_DAMAGE, ChatFormatting.GOLD),
    FIRE("fire", Characteristic.INTELLIGENCE, Characteristic.FIRE_DAMAGE, ChatFormatting.RED),
    WATER("water", Characteristic.CHANCE, Characteristic.WATER_DAMAGE, ChatFormatting.BLUE),
    AIR("air", Characteristic.AGILITY, Characteristic.AIR_DAMAGE, ChatFormatting.GREEN);

    private final String name;
    private final Characteristic stat;
    private final Characteristic damage;
    private final ChatFormatting color;

    Element(String name, Characteristic stat, Characteristic damage, ChatFormatting color) {
        this.name = name;
        this.stat = stat;
        this.damage = damage;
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

    public ChatFormatting getColor() {
        return this.color;
    }
}
