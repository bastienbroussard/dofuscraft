package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;

import java.util.List;

/**
 * The Bouftou Nuageux of Incarnam (monster 971 of Dofus 3), level 4 to 8: a gobball with a fleece of clouds. Morsure: a
 * little bite in contact.
 */
public class LittleGobballEntity extends IncarnamMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(4, 90, 24, 5, 0, 0, 0, 10, 5, 10, -10, -15, 0, 0, 0, 0),
            new MobGrade(5, 110, 28, 5, 0, 0, 0, 11, 6, 11, -9, -14, 0, 0, 0, 0),
            new MobGrade(6, 130, 32, 5, 0, 0, 0, 12, 7, 12, -8, -13, 0, 0, 0, 0),
            new MobGrade(7, 160, 36, 5, 0, 0, 0, 13, 8, 13, -7, -12, 0, 0, 0, 0),
            new MobGrade(8, 190, 40, 5, 0, 0, 0, 14, 9, 14, -6, -11, 0, 0, 0, 0));
    private static final int MOVEMENT_POINTS = 3;

    // animation.model.attack (tools/models/incarnam_gobballs.py) snaps its mouth shut at 0.4 s, then munches
    private static final int BITE_TICKS = 28;
    private static final int BITE_TICK = 10;
    private static final double BITE_KNOCKBACK = 0.35;

    public LittleGobballEntity(EntityType<? extends LittleGobballEntity> entityType, Level world) {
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
                chase((entity, target) -> canStrike(entity, target, Spell.LITTLE_GOBBALL_BITE) ? EntityState.ATTACKING : null),
                Pair.of(EntityState.ATTACKING, melee(ATTACK_TRIGGER, BITE_TICKS, BITE_TICK, Spell.LITTLE_GOBBALL_BITE, BITE_KNOCKBACK, 0,
                        Cue.of(DofusSoundEventRegistry.GOBBALL_BITE),
                        (entity, target, hit) -> playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE_HIT, 0.8f, 1f)))
        );
    }

    // --- sounds: the ones of the gobball, as in Dofus ----------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.GOBBALL_RUN : DofusSoundEventRegistry.GOBBALL_WALK;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.GOBBALL_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.GOBBALL_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.GOBBALL_DEATH;
    }
}
