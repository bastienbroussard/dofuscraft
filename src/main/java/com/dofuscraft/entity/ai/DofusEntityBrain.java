package com.dofuscraft.entity.ai;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.DofusMobEntity;
import com.mojang.datafixers.util.Pair;

import java.util.HashMap;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

import static com.dofuscraft.entity.DofusMobEntity.STATE;

public class DofusEntityBrain {
    private static final Set<String> WARNED_MISSING_BEHAVIORS = ConcurrentHashMap.newKeySet();

    private final DofusMobEntity entity;
    private final HashMap<MemoryCell, Object> memories = new HashMap<>();
    private final HashMap<EntityState, Behavior> behaviors = new HashMap<>();

    private EntityState currentState = null;

    public DofusEntityBrain(DofusMobEntity entity) {
        this.entity = entity;
    }

    public Object getMemory(MemoryCell cell) {
        return this.memories.get(cell);
    }

    public void setMemory(MemoryCell cell, Object value) {
        this.memories.put(cell, value);
    }

    @SafeVarargs
    public final void setBehaviors(Pair<EntityState, Behavior>... behaviors) {
        for (var behavior : behaviors) {
            this.behaviors.put(behavior.getFirst(), behavior.getSecond());
        }
    }

    public boolean hasBehavior(EntityState state) {
        return this.behaviors.containsKey(state);
    }

    public void tick() {
        var state = this.entity.getDataTracker().get(STATE);
        var behavior = this.behaviors.get(state);
        var previousState = this.currentState;
        var stateChanged = previousState != state;
        // remembered even without behavior, so that coming back to the previous state starts it again
        this.currentState = state;

        if (behavior == null) {
            // a state without behavior does nothing (e.g. an idle piwi): say it once per mob type, not every tick
            if (stateChanged && WARNED_MISSING_BEHAVIORS.add(this.entity.getType().getUntranslatedName() + ":" + state)) {
                DofusCraft.LOGGER.warn("No behavior for state {} of {}, it does nothing in this state", state, this.entity.getType().getUntranslatedName());
            }
            return;
        }

        if (stateChanged) {
            // stop the old behavior
            /*if (previousState != null && this.behaviors.containsKey(previousState)) {
                this.behaviors.get(previousState).stop(this.entity);
            }*/

            // start the new behavior
            behavior.start(this.entity);
        }

        behavior.tick(this.entity);
    }
}
