package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Chafer Débutant of Incarnam (monster 4046 of Dofus 3), level 5 to 9, a bucket as a helmet. Petit coup du Chafer with
 * its sword, in contact; Souffle Spectral, once a turn, from 2 to 3 cells.
 */
public class ChaferNoviceEntity extends ChaferEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(5, 110, 28, 5, 20, 0, 0, 0, 10, 10, 0, 0, 0, 0, 2, 2),
            new MobGrade(6, 130, 32, 5, 30, 0, 0, 0, 20, 11, 0, 0, 0, 0, 1, 2),
            new MobGrade(7, 160, 36, 5, 40, 0, 0, 0, 30, 12, 0, 0, 0, 0, 1, 2),
            new MobGrade(8, 190, 40, 5, 50, 0, 0, 0, 40, 13, 0, 0, 0, 0, 1, 2),
            new MobGrade(9, 230, 44, 5, 60, 0, 0, 0, 50, 14, 0, 0, 0, 0, 0, 2));
    private static final int MOVEMENT_POINTS = 3;

    private static final double SLICE_KNOCKBACK = 0.35;

    public ChaferNoviceEntity(EntityType<? extends ChaferNoviceEntity> entityType, Level world) {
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
        this.brain.setBehaviors(
                lookForTarget(),
                chase(ChaferNoviceEntity::choose),
                Pair.of(EntityState.ATTACKING, slice(SLICE_KNOCKBACK, DofusSoundEventRegistry.CHAFER_SLICE, DofusEntityRegistry.CHAFER_SLASH)),
                Pair.of(EntityState.SPITTING, breath())
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.CHAFER_SPECTRAL_BREATH) && canCastAt(entity, target, BREATH_MIN_DISTANCE, BREATH_MAX_DISTANCE)) {
            return EntityState.SPITTING;
        }
        return canStrike(entity, target, Spell.CHAFER_SLICE) ? EntityState.ATTACKING : null;
    }
}
