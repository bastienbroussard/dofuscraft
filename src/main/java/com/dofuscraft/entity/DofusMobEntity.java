package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.DofusEntityBrain;
import com.dofuscraft.entity.ai.EntityEvent;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.registry.DofusTrackedDataHandlerRegistry;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.ai.brain.MemoryModuleType;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.mob.PathAwareEntity;
import net.minecraft.predicate.entity.EntityPredicates;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

public abstract class DofusMobEntity extends PathAwareEntity {
    public static final TrackedData<EntityState> STATE;

    protected final DofusEntityBrain brain = new DofusEntityBrain(this);
    private final List<EntityEvent> events = new ArrayList<>();

    protected DofusMobEntity(EntityType<? extends DofusMobEntity> entityType, World world) {
        super(entityType, world);

        if (!world.isClient()) {
            this.initBrain();
        }
    }

    @Override
    public void tick() {
        super.tick();

        // handle ai
        if (!this.getEntityWorld().isClient()) {
            this.brain.tick();
        }

        // handle events
        if (!this.getEntityWorld().isClient()) {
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
    protected void initDataTracker(DataTracker.Builder builder) {
        super.initDataTracker(builder);
        builder.add(STATE, EntityState.IDLING);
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
        this.setYaw(yaw);
        this.setBodyYaw(yaw);
        this.setHeadYaw(yaw);
    }

    /** The yaw in degrees of a horizontal direction, the opposite of {@code Vec3d.fromPolar(0, yaw)}. */
    public static float yawOf(Vec3d direction) {
        return (float) Math.toDegrees(Math.atan2(direction.z, direction.x)) - 90f;
    }

    public static float yawTowards(Vec3d from, Vec3d to) {
        return yawOf(to.subtract(from));
    }

    /**
     * The attack target in memory, as long as it can still be attacked: alive, in the same world, not in creative or
     * spectator mode and closer than {@code maxDistance}. Otherwise it is forgotten and this returns null.
     */
    @Nullable
    public LivingEntity getValidAttackTarget(double maxDistance) {
        if (this.brain.getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity target
                && target.isAlive() && target.getEntityWorld() == this.getEntityWorld()
                && EntityPredicates.EXCEPT_CREATIVE_OR_SPECTATOR.test(target)
                && target.squaredDistanceTo(this) <= maxDistance * maxDistance) {
            return target;
        }
        this.brain.setMemory(MemoryCell.ATTACK_TARGET, null);
        return null;
    }

    @Override
    public boolean damage(ServerWorld world, DamageSource source, float amount) {
        // mobs that can't fight back yet (no APPROACHING behavior) keep doing what they do
        if (this.dataTracker.get(STATE) == EntityState.IDLING && this.brain.hasBehavior(EntityState.APPROACHING)) {
            if (source.getAttacker() instanceof LivingEntity attacker && attacker.isAlive() && attacker.getEntityWorld() == this.getEntityWorld()) {
                this.brain.setMemory(MemoryCell.ATTACK_TARGET, attacker);
                this.dataTracker.set(STATE, EntityState.APPROACHING);
            }
        }

        return super.damage(world, source, amount);
    }

    static {
        STATE = DataTracker.registerData(DofusMobEntity.class, DofusTrackedDataHandlerRegistry.STATE);
    }
}
