package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.SpitBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Boufton Pâlichon and the Boufton Orageux of Incarnam (monsters 972 and 973 of Dofus 3), level 3 to 7: the lambs of
 * the clouds, the same mob told apart by its type. The pale one spits Bavouille, taking 2 action points off, and bites
 * with Mâchouillage (Air); the stormy one spits Crachouille, 2 movement points off, and bites with Mordillement (Water).
 * Their slobber is the one of the gobblies (see SlobberEntity). Slow, they spit from up to 3 cells, then bite.
 */
public class CloudGobblyEntity extends IncarnamMobEntity {
    private static final List<MobGrade> PALE_GRADES = List.of(
            new MobGrade(3, 70, 21, 4, 0, 0, 0, 15, 0, 0, -4, -5, -5, 1, 0, 0),
            new MobGrade(4, 90, 24, 4, 0, 0, 0, 20, 0, 0, -3, -4, -4, 2, 0, 0),
            new MobGrade(5, 110, 28, 4, 0, 0, 0, 25, 0, 0, -2, -3, -3, 3, 0, 0),
            new MobGrade(6, 130, 32, 4, 0, 0, 0, 30, 0, 0, -1, -2, -2, 4, 0, 0),
            new MobGrade(7, 160, 36, 4, 0, 0, 0, 35, 0, 0, 0, -1, -1, 5, 0, 0));
    private static final List<MobGrade> STORMY_GRADES = List.of(
            new MobGrade(3, 70, 21, 4, 0, 0, 0, 15, 0, -3, -10, -8, -8, -2, 0, 0),
            new MobGrade(4, 90, 24, 4, 0, 0, 0, 20, 0, -3, -8, -9, -9, -2, 0, 0),
            new MobGrade(5, 110, 28, 4, 0, 0, 0, 25, 0, -2, -6, -10, -10, -1, 0, 0),
            new MobGrade(6, 130, 32, 4, 0, 0, 0, 30, 0, -1, -4, -11, -11, 0, 0, 0),
            new MobGrade(7, 160, 36, 4, 0, 0, 0, 35, 0, -1, -2, -12, -12, 0, 0, 0));
    private static final int MOVEMENT_POINTS = 2;

    // animation.model.attack (tools/models/incarnam_gobballs.py) bites at 0.4 s, then munches
    private static final int BITE_TICKS = 28;
    private static final int BITE_TICK = 10;
    private static final double BITE_KNOCKBACK = 0.25;
    // animation.model.cast spits at 0.4 s; its slobber flies as the one of the gobblies
    private static final double SPIT_MIN_DISTANCE = 2;
    private static final double SPIT_MAX_DISTANCE = 6.5;
    private static final int SPIT_TICKS = 18;
    private static final int SPIT_RELEASE_TICK = 10;
    private static final int SPIT_COOLDOWN = Spell.TURN_TICKS;
    private static final double MOUTH_DISTANCE = 0.45;
    private static final double MOUTH_HEIGHT = 0.45;
    private static final int SPIT_FLIGHT_TICKS = 5;
    private static final double SPIT_FLIGHT_TICKS_PER_BLOCK = 0.5;

    public CloudGobblyEntity(EntityType<? extends CloudGobblyEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createIncarnamAttributes(PALE_GRADES, MOVEMENT_POINTS);
    }

    private boolean isStormy() {
        return this.getType() == DofusEntityRegistry.YOUNG_BLACK_GOBBLY;
    }

    @Override
    protected List<MobGrade> getGrades() {
        return this.isStormy() ? STORMY_GRADES : PALE_GRADES;
    }

    @Override
    protected void initBrain() {
        boolean stormy = this.isStormy();
        Spell bite = stormy ? Spell.YOUNG_BLACK_GOBBLY_NIBBLING : Spell.YOUNG_WHITE_GOBBLY_CHOMPION;
        // the spells of the gobblies, with the same values
        Spell slobber = stormy ? Spell.BLACK_GOBBLY_SLOBBER : Spell.WHITE_GOBBLY_SLOBBER;
        SpitBehavior spit = new SpitBehavior(SPIT_TICKS, SPIT_RELEASE_TICK, slobber, stormy)
                .releasePoint(MOUTH_DISTANCE, MOUTH_HEIGHT)
                .flight(SPIT_FLIGHT_TICKS, SPIT_FLIGHT_TICKS_PER_BLOCK);
        spit.onStart(entity -> {
            CloudGobblyEntity gobbly = (CloudGobblyEntity) entity;
            gobbly.cooldown(slobber, SPIT_COOLDOWN);
            gobbly.triggerAnim(ATTACK_CONTROLLER, CAST_TRIGGER);
            playSound(entity, DofusSoundEventRegistry.GOBBLY_SPIT, 1f, 1f);
        }).onStop(FieldPlantEntity::backToTarget);
        this.brain.setBehaviors(
                lookForTarget(),
                chase((entity, target) -> choose(entity, target, bite, slobber)),
                Pair.of(EntityState.ATTACKING, melee(ATTACK_TRIGGER, BITE_TICKS, BITE_TICK, bite, BITE_KNOCKBACK, 0,
                        Cue.of(DofusSoundEventRegistry.GOBBALL_BITE),
                        (entity, target, hit) -> playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE_HIT, 0.8f, 1.1f))),
                Pair.of(EntityState.SPITTING, spit)
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target, Spell bite, Spell slobber) {
        if (canStrike(entity, target, bite)) {
            return EntityState.ATTACKING;
        }
        return isCastReady(entity, slobber) && canCastAt(entity, target, SPIT_MIN_DISTANCE, SPIT_MAX_DISTANCE) ? EntityState.SPITTING : null;
    }

    // --- sounds: the ones of the gobblies, as in Dofus ---------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.GOBBLY_RUN : DofusSoundEventRegistry.GOBBLY_WALK;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return this.isStormy() ? DofusSoundEventRegistry.BLACK_GOBBLY_AMBIENT : DofusSoundEventRegistry.WHITE_GOBBLY_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.GOBBLY_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.GOBBLY_DEATH;
    }
}
