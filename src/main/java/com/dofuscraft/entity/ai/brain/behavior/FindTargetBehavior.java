package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.predicate.entity.EntityPredicates;

/**
 * Looks for the closest player within a radius, a few times per second, ignoring players in creative or spectator
 * mode. Once found, it becomes the attack target and the behavior stops.
 */
public class FindTargetBehavior extends Behavior {
    private static final int SEARCH_INTERVAL = 10;

    private final int radius;
    private int cooldown;

    public FindTargetBehavior(int radius) {
        this.radius = radius;
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.cooldown = 0;
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);
        if (--this.cooldown > 0) {
            return;
        }
        this.cooldown = SEARCH_INTERVAL;

        PlayerEntity player = entity.getEntityWorld().getClosestPlayer(entity.getX(), entity.getY(), entity.getZ(), this.radius,
                EntityPredicates.EXCEPT_CREATIVE_OR_SPECTATOR.and(EntityPredicates.VALID_LIVING_ENTITY));
        if (player != null) {
            entity.getDofusBrain().setMemory(MemoryCell.ATTACK_TARGET, player);
            this.stop(entity);
        }
    }
}
