package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.fight.MovementPoints;
import net.minecraft.server.level.ServerPlayer;
import com.dofuscraft.entity.ai.navigation.FinePathNavigation;
import net.minecraft.world.entity.ai.util.LandRandomPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * Looks for a target a few times per second. In a fight: the closest player of its fight, wherever it is. Otherwise,
 * a peaceful mob (all of them for now: the default for a new one) waits for a player to get it into one, by hitting it
 * or a mob around it, or for its dungeon room to (see Dungeon); an aggressive mob spots the closest player within its
 * radius (its own, the fights having one zone for all), which gets it into a fight with that player (see Fights). Once found, it becomes the attack target and the behavior stops. Can also stroll around
 * meanwhile, see {@link #wander}.
 */
public class FindTargetBehavior extends Behavior {
    private static final int SEARCH_INTERVAL = 10;
    // how far a stroll goes, in blocks
    private static final int WANDER_DISTANCE = 8;
    private static final int WANDER_HEIGHT = 4;

    // how far an aggressive mob spots the players, 0 for a peaceful one
    private final int radius;
    private int cooldown;
    private double wanderSpeed = 0;
    private int minWanderDelay;
    private int maxWanderDelay;
    private int wanderCooldown;

    /** For a peaceful mob: it fights only the players who got it into a fight. */
    public FindTargetBehavior() {
        this(0);
    }

    /** For an aggressive mob: it spots the closest player within this radius, which gets them into a fight. */
    public FindTargetBehavior(int radius) {
        this.radius = radius;
    }

    /**
     * Walks to a random spot nearby every {@code minDelay} to {@code maxDelay} ticks while looking for a target, at
     * {@code speed} times its running speed, e.g. 0.4 to stroll (see MovementPoints#gait). Without it, it stays where
     * it is.
     */
    public FindTargetBehavior wander(double speed, int minDelay, int maxDelay) {
        this.wanderSpeed = speed;
        this.minWanderDelay = minDelay;
        this.maxWanderDelay = maxDelay;
        return this;
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.cooldown = 0;
        this.wanderCooldown = this.nextWanderDelay(entity);
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);
        if (this.wanderSpeed > 0 && --this.wanderCooldown <= 0) {
            this.wanderCooldown = this.nextWanderDelay(entity);
            // a tiny mob strolls as far at its size, on its grid of pixels (see FinePathNavigation)
            Vec3 destination = entity.getNavigation() instanceof FinePathNavigation
                    ? FinePathNavigation.randomSpot(entity, WANDER_DISTANCE * entity.getScale())
                    : LandRandomPos.getPos(entity, WANDER_DISTANCE, WANDER_HEIGHT);
            if (destination != null) {
                entity.getNavigation().moveTo(destination.x, destination.y, destination.z,
                        MovementPoints.gait(this.wanderSpeed));
            }
        }

        if (--this.cooldown > 0) {
            return;
        }
        this.cooldown = SEARCH_INTERVAL;

        Player player = null;
        if (entity.getFight() != null) {
            player = entity.getFight().closestParticipant(entity);
        } else if (this.radius > 0) {
            player = entity.level().getNearestPlayer(entity.getX(), entity.getY(), entity.getZ(), this.radius,
                    other -> other instanceof Player candidate && Fights.canFight(candidate));
            if (player instanceof ServerPlayer spotted) {
                Fights.engage(entity, spotted);
            }
        }
        if (player != null) {
            entity.getDofusBrain().setMemory(MemoryCell.ATTACK_TARGET, player);
            if (this.wanderSpeed > 0) {
                entity.getNavigation().stop();
            }
            this.stop(entity);
        }
    }

    private int nextWanderDelay(DofusMobEntity entity) {
        return entity.getRandom().nextIntBetweenInclusive(this.minWanderDelay, Math.max(this.minWanderDelay, this.maxWanderDelay));
    }
}
