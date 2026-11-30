package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.DofusEntityBrain;
import com.dofuscraft.entity.ai.EntityEvent;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.registry.DofusTrackedDataHandlerRegistry;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

public abstract class DofusMobEntity extends PathfinderMob {
    public static final EntityDataAccessor<EntityState> STATE;

    protected final DofusEntityBrain brain = new DofusEntityBrain(this);
    private final List<EntityEvent> events = new ArrayList<>();
    // game time of a critical hit about to be dealt to it, see markCriticalHit
    private long criticalHitTime = -1;

    protected DofusMobEntity(EntityType<? extends DofusMobEntity> entityType, Level world) {
        super(entityType, world);

        if (!world.isClientSide()) {
            this.initBrain();
        }
    }

    @Override
    public void tick() {
        super.tick();

        // handle ai
        if (!this.level().isClientSide()) {
            this.brain.tick();
        }

        // handle events
        if (!this.level().isClientSide()) {
            var triggeredEvents = new ArrayList<EntityEvent>();

            for (var event : this.events) {
                event.increment();
                if (event.shouldBeTriggered()) {
                    event.getCallback().run();
                    triggeredEvents.add(event);
                }
            }

            this.events.removeAll(triggeredEvents);
        }
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(STATE, EntityState.IDLING);
    }

    protected void initBrain() {
        // nothing
    }

    public DofusEntityBrain getDofusBrain() {
        return this.brain;
    }

    public void setDelayedEvent(int ticks, Runnable callback) {
        this.events.add(new EntityEvent(ticks, callback));
    }

    /** Turns the whole mob, body and head, to this yaw in degrees. */
    public void setFacing(float yaw) {
        this.setYRot(yaw);
        this.setYBodyRot(yaw);
        this.setYHeadRot(yaw);
    }

    /** The yaw in degrees of a horizontal direction, the opposite of {@code Vec3.directionFromRotation(0, yaw)}. */
    public static float yawOf(Vec3 direction) {
        return (float) Math.toDegrees(Math.atan2(direction.z, direction.x)) - 90f;
    }

    public static float yawTowards(Vec3 from, Vec3 to) {
        return yawOf(to.subtract(from));
    }

    /**
     * The attack target in memory, as long as it can still be attacked: alive, in the same world, not in creative or
     * spectator mode and closer than {@code maxDistance}. Otherwise it is forgotten and this returns null.
     */
    @Nullable
    public LivingEntity getValidAttackTarget(double maxDistance) {
        if (this.brain.getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity target
                && target.isAlive() && target.level() == this.level()
                && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(target)
                && target.distanceToSqr(this) <= maxDistance * maxDistance) {
            return target;
        }
        this.brain.setMemory(MemoryCell.ATTACK_TARGET, null);
        return null;
    }

    /** The damage it takes next, during this tick, is a critical hit: shown as such to the players around. */
    public void markCriticalHit() {
        this.criticalHitTime = this.level().getGameTime();
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        // mobs that can't fight back yet (no APPROACHING behavior) keep doing what they do
        if (this.entityData.get(STATE) == EntityState.IDLING && this.brain.hasBehavior(EntityState.APPROACHING)) {
            if (source.getEntity() instanceof LivingEntity attacker && attacker.isAlive() && attacker.level() == this.level()) {
                this.brain.setMemory(MemoryCell.ATTACK_TARGET, attacker);
                this.entityData.set(STATE, EntityState.APPROACHING);
            }
        }

        float healthBefore = this.getHealth();
        boolean hurt = super.hurtServer(world, source, amount);
        boolean critical = this.criticalHitTime == world.getGameTime();
        this.criticalHitTime = -1;
        // the health it really lost, after its armor and without what was beyond its health, counted like the health
        // shown above it (rounded up)
        float healthAfter = Math.max(this.getHealth(), 0);
        if (healthAfter < healthBefore) {
            int points = Math.max(1, Mth.ceil(healthBefore) - Mth.ceil(healthAfter));
            DamageNumberPayload.send(this, points, (healthBefore - healthAfter) / this.getMaxHealth(), critical);
        }
        return hurt;
    }

    static {
        STATE = SynchedEntityData.defineId(DofusMobEntity.class, DofusTrackedDataHandlerRegistry.STATE);
    }
}
