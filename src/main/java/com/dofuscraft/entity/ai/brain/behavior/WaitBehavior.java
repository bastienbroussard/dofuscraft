package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;

public class WaitBehavior extends Behavior {
    private final int minDelay;
    private final int maxDelay;

    public WaitBehavior(int delay) {
        this(delay, delay);
    }

    /**
     * Waits a random number of ticks between {@code minDelay} and {@code maxDelay} (inclusive).
     */
    public WaitBehavior(int minDelay, int maxDelay) {
        this.minDelay = minDelay;
        this.maxDelay = maxDelay;
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);

        int delay = entity.getRandom().nextIntBetweenInclusive(this.minDelay, this.maxDelay);
        entity.setDelayedEvent(delay, () -> this.stop(entity));
    }
}
