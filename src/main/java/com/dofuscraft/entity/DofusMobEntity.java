package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.entity.ai.DofusEntityBrain;
import com.dofuscraft.entity.ai.EntityEvent;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.registry.DofusTrackedDataHandlerRegistry;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

/**
 * A mob of Dofus: its AI is a brain going from a behavior to the next (see DofusEntityBrain), and it has the
 * characteristics of Dofus (see Characteristic) and action points to cast its spells. A monster of Dofus gets one of
 * its grades at random when it appears ({@link #getGrades}, or {grade:3} when summoned): its level, shown above it,
 * its health, characteristics and resistances, and the experience it gives when killed.
 */
public abstract class DofusMobEntity extends PathfinderMob {
    public static final EntityDataAccessor<EntityState> STATE;
    // the level of its grade, for the clients: 0 without one
    public static final EntityDataAccessor<Integer> LEVEL;
    private static final String GRADE = "grade";

    protected final DofusEntityBrain brain = new DofusEntityBrain(this);
    private final List<EntityEvent> events = new ArrayList<>();
    // game time of a critical hit about to be dealt to it, see markCriticalHit
    private long criticalHitTime = -1;
    // from 1, 0 before it gets one
    private int grade;

    protected DofusMobEntity(EntityType<? extends DofusMobEntity> entityType, Level world) {
        super(entityType, world);

        if (!world.isClientSide()) {
            this.initBrain();
        }
    }

    /** The attributes of a mob with the characteristics of Dofus, its action points included. */
    public static AttributeSupplier.Builder createDofusMobAttributes() {
        AttributeSupplier.Builder attributes = createMobAttributes();
        for (Characteristic characteristic : Characteristic.values()) {
            attributes.add(characteristic.getAttribute());
        }
        return attributes;
    }

    /** The grades it can have, as in Dofus: none for a mob that isn't a monster of Dofus. */
    protected List<MobGrade> getGrades() {
        return List.of();
    }

    /** A variant of its texture for the clients, e.g. the color of a piwi, or null. */
    @Nullable
    public String getTextureVariant() {
        return null;
    }

    /** The level of its grade, 0 without one. */
    public int getDofusLevel() {
        return this.entityData.get(LEVEL);
    }

    /** Gives it a grade, from 1, with all its health. */
    public void setGrade(int grade) {
        List<MobGrade> grades = this.getGrades();
        if (grades.isEmpty()) {
            return;
        }
        this.grade = Mth.clamp(grade, 1, grades.size());
        MobGrade values = grades.get(this.grade - 1);
        values.apply(this);
        this.entityData.set(LEVEL, values.level());
        this.setHealth(this.getMaxHealth());
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        if (this.grade > 0) {
            output.putInt(GRADE, this.grade);
        }
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        int grade = input.getIntOr(GRADE, 0);
        List<MobGrade> grades = this.getGrades();
        if (grade > 0 && !grades.isEmpty()) {
            MobGrade values = grades.get(Mth.clamp(grade, 1, grades.size()) - 1);
            if (values.isApplied(this)) {
                // saved with it: its health too
                this.grade = Mth.clamp(grade, 1, grades.size());
                this.entityData.set(LEVEL, values.level());
            } else {
                // summoned with {grade:3}
                this.setGrade(grade);
            }
        }
    }

    @Override
    public void tick() {
        super.tick();

        // handle ai
        if (!this.level().isClientSide()) {
            // a grade at random when it appears, or when loaded from before it had one
            if (this.grade == 0 && !this.getGrades().isEmpty()) {
                this.setGrade(1 + this.random.nextInt(this.getGrades().size()));
            }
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
        builder.define(LEVEL, 0);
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

    /**
     * Like in Dofus, the experience of its grade goes to the player who won the fight: for now the one who killed it,
     * alone (see PlayerLevel).
     */
    @Override
    public void die(DamageSource source) {
        boolean dying = !this.isRemoved() && !this.dead;
        super.die(source);
        if (!dying || this.grade == 0 || !(this.level() instanceof ServerLevel)) {
            return;
        }
        ServerPlayer player = source.getEntity() instanceof ServerPlayer killer ? killer
                : this.getKillCredit() instanceof ServerPlayer credited ? credited : null;
        if (player != null) {
            MobGrade grade = this.getGrades().get(this.grade - 1);
            PlayerLevel.winFight(player, grade.level(), grade.experience());
        }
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
        LEVEL = SynchedEntityData.defineId(DofusMobEntity.class, EntityDataSerializers.INT);
    }
}
