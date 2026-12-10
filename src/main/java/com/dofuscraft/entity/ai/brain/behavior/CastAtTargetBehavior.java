package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;

import java.util.function.BiConsumer;

/**
 * Casts a spell at the attack target from where it stands: turns to face it, then casts it at {@code releaseTick} (the
 * mob throws something at it, sends a wave...), and stops after {@code duration} ticks. The spell costs its action
 * points as it starts ({@link #canStart} tells if it has enough). It may stop turning a while before it casts (see
 * {@link #lockAim}).
 */
public class CastAtTargetBehavior extends Behavior {
    private static final float TURN_SPEED = 20;

    private final int duration;
    private final int releaseTick;
    private final Spell spell;
    private final BiConsumer<DofusMobEntity, LivingEntity> release;
    // how many ticks before the release it stops turning to its target
    private int aimLockTicks = 0;

    private int ticks;

    public CastAtTargetBehavior(int duration, int releaseTick, Spell spell, BiConsumer<DofusMobEntity, LivingEntity> release) {
        this.duration = duration;
        this.releaseTick = releaseTick;
        this.spell = spell;
        this.release = release;
    }

    /**
     * Stops turning to its target this many ticks before it casts: a spell striking in front of it then strikes where
     * it aimed, and a target stepping aside meanwhile is missed. It turns until the release without it.
     */
    public CastAtTargetBehavior lockAim(int ticks) {
        this.aimLockTicks = ticks;
        return this;
    }

    /** Whether the mob has the action points to cast it. */
    public boolean canStart(DofusMobEntity entity) {
        return ActionPoints.canAfford(entity, this.spell.actionPoints());
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.ticks = 0;
        entity.getNavigation().stop();
        ActionPoints.spend(entity, this.spell.actionPoints());
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);
        this.ticks++;

        LivingEntity target = entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity living
                && living.isAlive() ? living : null;
        if (target != null && this.ticks <= this.releaseTick - this.aimLockTicks) {
            float wanted = DofusMobEntity.yawTowards(entity.position(), target.position());
            entity.setFacing(Mth.approachDegrees(entity.getYRot(), wanted, TURN_SPEED));
        }
        if (this.ticks == this.releaseTick && target != null) {
            this.release.accept(entity, target);
        }
        if (this.ticks >= this.duration) {
            this.stop(entity);
        }
    }
}
