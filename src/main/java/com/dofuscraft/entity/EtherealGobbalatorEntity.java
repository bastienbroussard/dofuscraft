package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChargeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.PrepareChargeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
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
 * The Bouftor Éthéré of Incarnam (monster 984 of Dofus 3), level 5 to 9: the ram of the gobballs of the clouds. Morsure du
 * Bouftou in contact; Fureur du Bouftou, every 2 turns, at a target up to 4 cells away: it lowers its horns, then charges
 * straight on over 3 cells, throwing back who stands in its way. A step aside is enough.
 */
public class EtherealGobbalatorEntity extends IncarnamMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(5, 110, 28, 6, 10, 0, 0, 25, 10, 0, 0, -10, -10, -4, 9, 12),
            new MobGrade(6, 130, 32, 6, 15, 0, 0, 30, 20, 0, 0, -8, -8, -3, 11, 16),
            new MobGrade(7, 160, 36, 6, 20, 0, 0, 35, 30, 0, 0, -6, -6, -2, 14, 20),
            new MobGrade(8, 190, 40, 6, 25, 0, 0, 40, 40, 0, 0, -4, -4, -1, 16, 24),
            new MobGrade(9, 230, 44, 6, 30, 0, 0, 45, 50, 0, 0, -2, -2, 0, 19, 28));
    private static final int MOVEMENT_POINTS = 4;

    // animation.model.attack (tools/models/incarnam_gobballs.py) bites at 0.4 s
    private static final int BITE_TICKS = 32;
    private static final int BITE_TICK = 10;
    private static final double BITE_KNOCKBACK = 0.4;
    // animation.model.cast lowers its horns until 0.7 s, gallops until 1.1 s, then shakes its head until 1.5 s
    private static final double RAGE_MIN_GAP = 1.5;
    private static final double RAGE_MAX_GAP = 7;
    private static final int RAGE_PREPARE_TICKS = 16;
    private static final int RAGE_VOICE_TICK = 10;
    private static final double RAGE_SPEED = 0.6;
    private static final int RAGE_TICKS = 11;
    private static final int RAGE_OVERSHOOT_TICKS = 4;
    private static final int RAGE_RECOVER_TICKS = 9;
    private static final double RAGE_KNOCKBACK = 0.7;
    private static final double RAGE_KNOCKBACK_UP = 0.3;
    private static final int RAGE_COOLDOWN = 2 * Spell.TURN_TICKS;

    public EtherealGobbalatorEntity(EntityType<? extends EtherealGobbalatorEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createIncarnamAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        PrepareChargeBehavior prepare = new PrepareChargeBehavior(RAGE_PREPARE_TICKS);
        prepare.onStart(entity -> {
            EtherealGobbalatorEntity gobbalator = (EtherealGobbalatorEntity) entity;
            ActionPoints.spend(entity, Spell.ETHEREAL_GOBBALATOR_RAGE.actionPoints());
            gobbalator.cooldown(Spell.ETHEREAL_GOBBALATOR_RAGE, RAGE_COOLDOWN);
            gobbalator.triggerAnim(ATTACK_CONTROLLER, CAST_TRIGGER);
            playSound(entity, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_STRIKE, 1f, 1f);
            gobbalator.later(RAGE_VOICE_TICK, () -> playSound(gobbalator, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_ATTACK, 1f, 1f));
        }).onStop(entity -> setState(entity, EntityState.CHARGING));
        ChargeBehavior charge = new ChargeBehavior()
                .speed(RAGE_SPEED)
                .maxDuration(RAGE_TICKS)
                .overshoot(RAGE_OVERSHOOT_TICKS)
                .spell(Spell.ETHEREAL_GOBBALATOR_RAGE)
                .knockback(RAGE_KNOCKBACK, RAGE_KNOCKBACK_UP)
                .onHit((entity, victim) -> {
                    EtherealGobbalatorEntity gobbalator = (EtherealGobbalatorEntity) entity;
                    gobbalator.playEffect(DofusEntityRegistry.FURY_IMPACT, victim.position());
                    gobbalator.playSoundAt(victim.position(), DofusSoundEventRegistry.INCARNAM_GOBBALL_FURY_IMPACT, 1f, 1f);
                })
                .onBump(entity -> setState(entity, EntityState.WAITING));
        charge.onStop(entity -> setState(entity, EntityState.WAITING));
        this.brain.setBehaviors(
                lookForTarget(),
                chase(EtherealGobbalatorEntity::choose),
                Pair.of(EntityState.ATTACKING, melee(ATTACK_TRIGGER, BITE_TICKS, BITE_TICK, Spell.ETHEREAL_GOBBALATOR_BITE, BITE_KNOCKBACK, 0,
                        Cue.of(DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_BITE), (entity, target, hit) -> {
                            EtherealGobbalatorEntity gobbalator = (EtherealGobbalatorEntity) entity;
                            gobbalator.playEffectOn(DofusEntityRegistry.GOBBALL_BITE, target);
                            gobbalator.playSoundAt(target.position(), DofusSoundEventRegistry.INCARNAM_GOBBALL_BITE_IMPACT, 1f, 1f);
                        })),
                Pair.of(EntityState.PREPARING_CHARGE, prepare),
                Pair.of(EntityState.CHARGING, charge),
                Pair.of(EntityState.WAITING, new WaitBehavior(RAGE_RECOVER_TICKS).onStop(FieldPlantEntity::backToTarget))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        double gap = ChaseBehavior.gap(entity, target);
        if (isCastReady(entity, Spell.ETHEREAL_GOBBALATOR_RAGE) && gap >= RAGE_MIN_GAP && gap <= RAGE_MAX_GAP
                && Math.abs(target.getY() - entity.getY()) < 1.5 && entity.hasLineOfSight(target)) {
            return EntityState.PREPARING_CHARGE;
        }
        return canStrike(entity, target, Spell.ETHEREAL_GOBBALATOR_BITE) ? EntityState.ATTACKING : null;
    }

    // --- sounds: the ones of the war chief, as in Dofus ---------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_RUN : DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_WALK;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_DEATH;
    }
}
