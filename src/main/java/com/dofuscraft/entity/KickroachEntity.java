package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;

import java.util.List;

/**
 * The Kankreblath of Dofus 3 (monster 3945), the boss of the Cache de Kankreblath: a big cockroach, a ring for a
 * hula hoop. Its model only for now (tools/models/kickroach.py): it makes its entrance as it appears
 * (animation.model.spawn) and follows the players it fights, its spells and its mechanic still to be chosen.
 */
public class KickroachEntity extends VilinsektEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(40, 17000, 820, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0),
            new MobGrade(40, 21000, 910, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0),
            new MobGrade(40, 25000, 1000, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0),
            new MobGrade(40, 30000, 1100, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0),
            new MobGrade(40, 34650, 1200, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0));
    public static final int MOVEMENT_POINTS = 4;
    private static final int DODGE = 30;

    private static final double CHASE_SPEED = 1;
    private static final double CHASE_REACH = cells(1);
    // its entrance: animation.model.spawn, 2 s
    private static final int ENTER_TICKS = 40;

    public KickroachEntity(EntityType<? extends KickroachEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createVilinsektAttributes(GRADES, MOVEMENT_POINTS, DODGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    public boolean isBoss() {
        return true;
    }

    @Override
    protected EntityState spawnState() {
        return EntityState.ENTERING;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.ENTERING, new WaitBehavior(ENTER_TICKS)
                        .onStart(entity -> playSound(entity, DofusSoundEventRegistry.KICKROACH_ENTRANCE, 1f, 1f))
                        .onStop(FieldPlantEntity::backToTarget)),
                // no spell yet: it only follows its target
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(CHASE_REACH)
                        .until((entity, target) -> false)
                        .onStop(FieldPlantEntity::backToTarget))
        );
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.KICKROACH_DEATH;
    }
}
