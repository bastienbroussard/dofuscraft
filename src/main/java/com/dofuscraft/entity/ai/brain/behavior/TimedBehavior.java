package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import org.jetbrains.annotations.Nullable;

import java.util.function.ObjIntConsumer;

/**
 * Stands there for that many ticks, doing something at some of them. Unlike a WaitBehavior, it keeps its own count: left
 * in the middle for another state, it doesn't stop later.
 */
public class TimedBehavior extends Behavior {
    private final int duration;
    @Nullable
    private final ObjIntConsumer<DofusMobEntity> onTick;

    private int ticks;

    public TimedBehavior(int duration) {
        this(duration, null);
    }

    /** {@code onTick} gets how many ticks it has been there, from 1. */
    public TimedBehavior(int duration, @Nullable ObjIntConsumer<DofusMobEntity> onTick) {
        this.duration = duration;
        this.onTick = onTick;
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.ticks = 0;
        entity.getNavigation().stop();
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);
        this.ticks++;
        if (this.ticks <= this.duration && this.onTick != null) {
            this.onTick.accept(entity, this.ticks);
        }
        if (this.ticks == this.duration) {
            this.stop(entity);
        }
    }
}
