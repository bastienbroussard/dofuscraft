package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvent;

public class DofusSoundEventRegistry {
    // mobs
    public static SoundEvent PIWI_ATTACK;
    public static SoundEvent PIWI_HURT;
    public static SoundEvent PIWI_DEATH;
    public static SoundEvent ROYAL_GOBBALL_ROAR;
    public static SoundEvent ROYAL_GOBBALL_CHARGE;
    public static SoundEvent ROYAL_GOBBALL_RUN;
    public static SoundEvent ROYAL_GOBBALL_WALK;
    public static SoundEvent ROYAL_GOBBALL_ROCK_THROW;
    public static SoundEvent ROYAL_GOBBALL_STOMP;
    public static SoundEvent ROYAL_GOBBALL_CHARGE_HIT;
    public static SoundEvent ROYAL_GOBBALL_HURT;
    public static SoundEvent GOBBALL_AMBIENT;
    public static SoundEvent GOBBALL_WALK;
    public static SoundEvent GOBBALL_RUN;
    public static SoundEvent GOBBALL_BITE;
    public static SoundEvent GOBBALL_BITE_HIT;
    public static SoundEvent GOBBALL_ATTACK;
    public static SoundEvent GOBBALL_HURT;
    public static SoundEvent GOBBALL_DEATH;
    public static SoundEvent GOBBALL_FALL;
    public static SoundEvent CRITICAL_HIT;
    // the jingle of Dofus 3 as a fight starts (Fight_Intro)
    public static SoundEvent FIGHT_START;

    // spells
    public static SoundEvent HAND;
    public static SoundEvent RETREAT_ARROW_DRAW;
    public static SoundEvent RETREAT_ARROW_SHOOT;
    public static SoundEvent RETREAT_ARROW_IMPACT;

    public static void registerAll() {
        PIWI_ATTACK = register("piwi_attack");
        PIWI_HURT = register("piwi_hurt");
        PIWI_DEATH = register("piwi_death");
        ROYAL_GOBBALL_ROAR = register("royal_gobball_roar");
        ROYAL_GOBBALL_CHARGE = register("royal_gobball_charge");
        ROYAL_GOBBALL_RUN = register("royal_gobball_run");
        ROYAL_GOBBALL_WALK = register("royal_gobball_walk");
        ROYAL_GOBBALL_ROCK_THROW = register("royal_gobball_rock_throw");
        ROYAL_GOBBALL_STOMP = register("royal_gobball_stomp");
        ROYAL_GOBBALL_CHARGE_HIT = register("royal_gobball_charge_hit");
        ROYAL_GOBBALL_HURT = register("royal_gobball_hurt");
        GOBBALL_AMBIENT = register("gobball_ambient");
        GOBBALL_WALK = register("gobball_walk");
        GOBBALL_RUN = register("gobball_run");
        GOBBALL_BITE = register("gobball_bite");
        GOBBALL_BITE_HIT = register("gobball_bite_hit");
        GOBBALL_ATTACK = register("gobball_attack");
        GOBBALL_HURT = register("gobball_hurt");
        GOBBALL_DEATH = register("gobball_death");
        GOBBALL_FALL = register("gobball_fall");
        CRITICAL_HIT = register("critical_hit");
        FIGHT_START = register("fight_start");
        HAND = register("hand");
        RETREAT_ARROW_DRAW = register("retreat_arrow_draw");
        RETREAT_ARROW_SHOOT = register("retreat_arrow_shoot");
        RETREAT_ARROW_IMPACT = register("retreat_arrow_impact");
    }

    private static SoundEvent register(String name) {
        var identifier = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name);
        var soundEvent = SoundEvent.createVariableRangeEvent(identifier);
        return Registry.register(BuiltInRegistries.SOUND_EVENT, identifier, soundEvent);
    }
}
