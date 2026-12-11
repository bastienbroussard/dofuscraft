package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Kolérat Strubien of Dofus 3 (monster 4813), the rat the raeman summons out of an emmental (see
 * StrubianRaemanEntity): it bites (Morstrubien: Earth damage), and its eyes hypnotize (Hypnose Brûlante, every 2 turns but
 * the first of a fight): the ground glows under its target, then burns there (Fire damage), giving him the time to step
 * aside. It dies with the raeman, gives no experience and drops nothing.
 */
public class StrubianKoleratEntity extends StrubianRatEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 0, 72, 4, 96, 96, 96, 96, 75, -5, -5, -5, -5, -5, -2, 0),
            new MobGrade(24, 0, 76, 4, 102, 102, 102, 102, 80, -5, -5, -5, -5, -5, -2, 0),
            new MobGrade(26, 0, 79, 4, 108, 108, 108, 108, 85, -5, -5, -5, -5, -5, -2, 0),
            new MobGrade(28, 0, 83, 4, 114, 114, 114, 114, 90, -5, -5, -5, -5, -5, -2, 0),
            new MobGrade(30, 0, 87, 4, 120, 120, 120, 120, 95, -5, -5, -5, -5, -5, -2, 0));
    public static final int MOVEMENT_POINTS = 3;

    private static final double CHASE_SPEED = 1;
    // Morstrubien, in contact, dodged by stepping away: animation.model.bite (tools/models/strubian_kolerat.py)
    private static final String BITE_TRIGGER = "bite";
    private static final RawAnimation BITE_ANIM = RawAnimation.begin().thenPlay("animation.model.bite");
    private static final double BITE_START_GAP = 0.9;
    private static final double BITE_REACH = 1.2;
    private static final double BITE_KNOCKBACK = 0.2;
    private static final int BITE_TICKS = 25;
    private static final int BITE_RELEASE_TICK = 11;
    // Hypnose Brûlante, up to 8 cells: animation.model.hypnosis, then the ground glowing for a while before it burns,
    // 1.2 blocks around (burning_column in tools/models/sewers_spell_fx.py)
    private static final String HYPNOSIS_TRIGGER = "hypnosis";
    private static final RawAnimation HYPNOSIS_ANIM = RawAnimation.begin().thenPlay("animation.model.hypnosis");
    private static final double HYPNOSIS_MAX_DISTANCE = 16;
    private static final int HYPNOSIS_TICKS = 32;
    private static final int HYPNOSIS_RELEASE_TICK = 14;
    private static final int HYPNOSIS_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final int BURNING_TICK = 18;
    private static final double BURNING_RADIUS = 1.2;
    private static final double EYES_DISTANCE = 0.5;

    public StrubianKoleratEntity(EntityType<? extends StrubianKoleratEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createUndergroundAttributes(GRADES, MOVEMENT_POINTS, 0);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(0)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, StrubianKoleratEntity::choose))),
                Pair.of(EntityState.ATTACKING, strike(BITE_TRIGGER, BITE_TICKS, BITE_RELEASE_TICK, Spell.KOLERAT_BITE, BITE_REACH, BITE_KNOCKBACK,
                        DofusSoundEventRegistry.STRUBIAN_KOLERAT_BITE, DofusSoundEventRegistry.STRUBIAN_RAT_HURT_VOICE,
                        (entity, target, hit) -> ((StrubianKoleratEntity) entity).playEffectOn(DofusEntityRegistry.MORSTRUBIAN_SNAP, target))),
                Pair.of(EntityState.CASTING, cast(HYPNOSIS_TRIGGER, HYPNOSIS_TICKS, HYPNOSIS_RELEASE_TICK, Spell.KOLERAT_HYPNOSIS, HYPNOSIS_COOLDOWN,
                        DofusSoundEventRegistry.STRUBIAN_KOLERAT_HYPNOSIS, DofusSoundEventRegistry.STRUBIAN_RAT_HURT_VOICE,
                        (StrubianKoleratEntity kolerat, LivingEntity target) -> { },
                        StrubianKoleratEntity::hypnotize))
        );
    }

    /** Its eyes when it can; else its teeth, close to its target. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.KOLERAT_HYPNOSIS) && canCastAt(entity, target, 0, HYPNOSIS_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.KOLERAT_BITE) && ChaseBehavior.gap(entity, target) <= BITE_START_GAP) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    // not on the first turn of a fight
    @Override
    public void setFight(@Nullable Fight fight) {
        if (fight != null && this.getFight() == null) {
            this.cooldown(Spell.KOLERAT_HYPNOSIS, Spell.TURN_TICKS);
        }
        super.setFight(fight);
    }

    /** Hypnose Brûlante: the rings out of its eyes, and the ground about to burn where its target stands. */
    private void hypnotize(LivingEntity target) {
        this.playEffect(DofusEntityRegistry.HYPNOSIS_RINGS, this.ahead(EYES_DISTANCE).add(0, this.getEyeHeight(), 0));
        Vec3 spot = this.spotOf(target, HYPNOSIS_MAX_DISTANCE + 2);
        this.playEffect(DofusEntityRegistry.BURNING_COLUMN, spot);
        this.later(BURNING_TICK, () -> {
            this.playSoundAt(spot, DofusSoundEventRegistry.STRUBIAN_KOLERAT_HYPNOSIS_IMPACT, 1f, 1f);
            for (Player player : this.playersAround(spot, BURNING_RADIUS)) {
                this.hit(player, Spell.KOLERAT_HYPNOSIS);
            }
        });
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(BITE_TRIGGER, BITE_ANIM).triggerableAnim(HYPNOSIS_TRIGGER, HYPNOSIS_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.STRUBIAN_KOLERAT_STEP;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.STRUBIAN_KOLERAT_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.STRUBIAN_KOLERAT_DEATH;
    }
}
