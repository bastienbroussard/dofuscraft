package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import net.minecraft.core.Holder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * A grade of a monster of Dofus: its level, the experience it gives (see PlayerLevel), its health, action points,
 * characteristics and resistances in percent, from the data of Dofus 3 (its fixed resistances are none for the gobballs, left at 0). A Dofus mob gets one at random when
 * it appears, see DofusMobEntity. Its parries of the action and movement points are the paLostDodge and mpLostDodge of
 * Dofus 3: added to the point per 10 wisdom of each (see PointsRemoval), often to keep the same parry from a grade to
 * the next, hence the negative ones.
 */
public record MobGrade(int level, int experience, int health, int actionPoints, int strength, int intelligence, int chance, int agility, int wisdom,
                       int neutralResistance, int earthResistance, int fireResistance, int waterResistance, int airResistance,
                       int actionPointsParry, int movementPointsParry) {
    /** Sets the base values of the attributes of a mob to it. */
    void apply(LivingEntity mob) {
        set(mob, Attributes.MAX_HEALTH, this.health);
        set(mob, Characteristic.ACTION_POINTS.getAttribute(), this.actionPoints);
        set(mob, Characteristic.STRENGTH.getAttribute(), this.strength);
        set(mob, Characteristic.INTELLIGENCE.getAttribute(), this.intelligence);
        set(mob, Characteristic.CHANCE.getAttribute(), this.chance);
        set(mob, Characteristic.AGILITY.getAttribute(), this.agility);
        set(mob, Characteristic.WISDOM.getAttribute(), this.wisdom);
        set(mob, Characteristic.NEUTRAL_RESISTANCE.getAttribute(), this.neutralResistance);
        set(mob, Characteristic.EARTH_RESISTANCE.getAttribute(), this.earthResistance);
        set(mob, Characteristic.FIRE_RESISTANCE.getAttribute(), this.fireResistance);
        set(mob, Characteristic.WATER_RESISTANCE.getAttribute(), this.waterResistance);
        set(mob, Characteristic.AIR_RESISTANCE.getAttribute(), this.airResistance);
        set(mob, Characteristic.AP_PARRY.getAttribute(), this.actionPointsParry);
        set(mob, Characteristic.MP_PARRY.getAttribute(), this.movementPointsParry);
    }

    /** Whether the mob already has it: the case of a mob saved with its grade. */
    boolean isApplied(LivingEntity mob) {
        AttributeInstance health = mob.getAttribute(Attributes.MAX_HEALTH);
        return health != null && health.getBaseValue() == this.health;
    }

    private static void set(LivingEntity mob, Holder<Attribute> attribute, double value) {
        AttributeInstance instance = mob.getAttribute(attribute);
        if (instance != null) {
            instance.setBaseValue(value);
        }
    }
}
