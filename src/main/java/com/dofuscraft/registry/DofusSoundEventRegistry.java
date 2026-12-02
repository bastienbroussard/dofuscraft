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
    public static SoundEvent GOBBALL_ROCK_THROW;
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
    public static SoundEvent GOBBLY_WALK;
    public static SoundEvent GOBBLY_RUN;
    public static SoundEvent GOBBLY_SPIT;
    public static SoundEvent GOBBLY_SLOBBER;
    public static SoundEvent GOBBLY_HURT;
    public static SoundEvent GOBBLY_DEATH;
    public static SoundEvent WHITE_GOBBLY_AMBIENT;
    public static SoundEvent BLACK_GOBBLY_AMBIENT;
    public static SoundEvent GOBBALL_WAR_CHIEF_WALK;
    public static SoundEvent GOBBALL_WAR_CHIEF_RUN;
    public static SoundEvent GOBBALL_WAR_CHIEF_BITE;
    public static SoundEvent GOBBALL_WAR_CHIEF_STRIKE;
    public static SoundEvent GOBBALL_WAR_CHIEF_CHARGE_HIT;
    public static SoundEvent GOBBALL_WAR_CHIEF_RALLY_ARROW;
    public static SoundEvent GOBBALL_WAR_CHIEF_RALLY_STRIKE;
    public static SoundEvent GOBBALL_WAR_CHIEF_ATTACK;
    public static SoundEvent GOBBALL_WAR_CHIEF_HURT;
    public static SoundEvent GOBBALL_WAR_CHIEF_DEATH;
    public static SoundEvent GOBBALL_WAR_CHIEF_FALL;
    public static SoundEvent GOBBALL_WAR_CHIEF_AMBIENT;
    public static SoundEvent CRITICAL_HIT;
    // the jingle of Dofus 3 as a fight starts (Fight_Intro)
    public static SoundEvent FIGHT_START;

    // spells
    public static SoundEvent HAND;
    public static SoundEvent RETREAT_ARROW_DRAW;
    public static SoundEvent RETREAT_ARROW_SHOOT;
    public static SoundEvent RETREAT_ARROW_IMPACT;
    public static SoundEvent LASHING_ARROW_DRAW;
    public static SoundEvent LASHING_ARROW_SHOOT;
    public static SoundEvent LASHING_ARROW_IMPACT;

    public static void registerAll() {
        PIWI_ATTACK = register("piwi_attack");
        PIWI_HURT = register("piwi_hurt");
        PIWI_DEATH = register("piwi_death");
        ROYAL_GOBBALL_ROAR = register("royal_gobball_roar");
        ROYAL_GOBBALL_CHARGE = register("royal_gobball_charge");
        ROYAL_GOBBALL_RUN = register("royal_gobball_run");
        ROYAL_GOBBALL_WALK = register("royal_gobball_walk");
        GOBBALL_ROCK_THROW = register("gobball_rock_throw");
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
        GOBBLY_WALK = register("gobbly_walk");
        GOBBLY_RUN = register("gobbly_run");
        GOBBLY_SPIT = register("gobbly_spit");
        GOBBLY_SLOBBER = register("gobbly_slobber");
        GOBBLY_HURT = register("gobbly_hurt");
        GOBBLY_DEATH = register("gobbly_death");
        WHITE_GOBBLY_AMBIENT = register("white_gobbly_ambient");
        BLACK_GOBBLY_AMBIENT = register("black_gobbly_ambient");
        GOBBALL_WAR_CHIEF_WALK = register("gobball_war_chief_walk");
        GOBBALL_WAR_CHIEF_RUN = register("gobball_war_chief_run");
        GOBBALL_WAR_CHIEF_BITE = register("gobball_war_chief_bite");
        GOBBALL_WAR_CHIEF_STRIKE = register("gobball_war_chief_strike");
        GOBBALL_WAR_CHIEF_CHARGE_HIT = register("gobball_war_chief_charge_hit");
        GOBBALL_WAR_CHIEF_RALLY_ARROW = register("gobball_war_chief_rally_arrow");
        GOBBALL_WAR_CHIEF_RALLY_STRIKE = register("gobball_war_chief_rally_strike");
        GOBBALL_WAR_CHIEF_ATTACK = register("gobball_war_chief_attack");
        GOBBALL_WAR_CHIEF_HURT = register("gobball_war_chief_hurt");
        GOBBALL_WAR_CHIEF_DEATH = register("gobball_war_chief_death");
        GOBBALL_WAR_CHIEF_FALL = register("gobball_war_chief_fall");
        GOBBALL_WAR_CHIEF_AMBIENT = register("gobball_war_chief_ambient");
        CRITICAL_HIT = register("critical_hit");
        FIGHT_START = register("fight_start");
        HAND = register("hand");
        RETREAT_ARROW_DRAW = register("retreat_arrow_draw");
        RETREAT_ARROW_SHOOT = register("retreat_arrow_shoot");
        RETREAT_ARROW_IMPACT = register("retreat_arrow_impact");
        LASHING_ARROW_DRAW = register("lashing_arrow_draw");
        LASHING_ARROW_SHOOT = register("lashing_arrow_shoot");
        LASHING_ARROW_IMPACT = register("lashing_arrow_impact");
    }

    private static SoundEvent register(String name) {
        var identifier = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name);
        var soundEvent = SoundEvent.createVariableRangeEvent(identifier);
        return Registry.register(BuiltInRegistries.SOUND_EVENT, identifier, soundEvent);
    }
}
