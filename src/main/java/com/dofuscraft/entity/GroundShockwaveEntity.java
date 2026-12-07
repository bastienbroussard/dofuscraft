package com.dofuscraft.entity;

import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.Collection;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/**
 * A shockwave running along the ground: a ring growing at a fixed speed until its maximum radius. What its front
 * runs over with the feet near the ground is hurt and thrown back, once: jumping over it avoids it. It goes through
 * everything, and lives only a few seconds (never saved).
 */
public class GroundShockwaveEntity extends Entity {
    private static final EntityDataAccessor<Float> START_RADIUS = SynchedEntityData.defineId(GroundShockwaveEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> SPEED = SynchedEntityData.defineId(GroundShockwaveEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> MAX_RADIUS = SynchedEntityData.defineId(GroundShockwaveEntity.class, EntityDataSerializers.FLOAT);

    // hits what has its feet less than this high above the ground the wave runs on when its front goes under it:
    // a jump keeps the feet above that for 8 ticks (it goes about 1.25 high)
    public static final double HIT_HEIGHT = 0.6;
    // it fades out over the end of its run, this part of it
    private static final float FADE_OUT = 0.25f;
    // the clients start drawing it a tick or two after the server spawned it: the server hits where they see it
    private static final int CLIENT_LAG_TICKS = 2;

    @Nullable
    private LivingEntity owner;
    private final Set<UUID> hitEntities = new HashSet<>();
    // what it does to what it hits, cast by its owner
    private Spell spell = Spell.ROYAL_GOBBALL_SHOCKWAVE;
    private double knockback;
    private double knockbackUp;

    public GroundShockwaveEntity(EntityType<? extends GroundShockwaveEntity> type, Level world) {
        super(type, world);
        this.noPhysics = true;
    }

    /**
     * @param alreadyHit entities it leaves alone, e.g. already hit by the attack that made it
     */
    public GroundShockwaveEntity(Level world, LivingEntity owner, Vec3 position, float startRadius, float speed, float maxRadius,
                                 Spell spell, double knockback, double knockbackUp, Collection<UUID> alreadyHit) {
        this(DofusEntityRegistry.GROUND_SHOCKWAVE, world);
        this.setPos(position);
        this.owner = owner;
        this.spell = spell;
        this.knockback = knockback;
        this.knockbackUp = knockbackUp;
        this.hitEntities.addAll(alreadyHit);
        this.entityData.set(START_RADIUS, startRadius);
        this.entityData.set(SPEED, speed);
        this.entityData.set(MAX_RADIUS, maxRadius);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(START_RADIUS, 1f);
        builder.define(SPEED, 0.4f);
        builder.define(MAX_RADIUS, 16f);
    }

    public float getRadius(float tickDelta) {
        return Math.min(this.entityData.get(MAX_RADIUS),
                this.entityData.get(START_RADIUS) + this.entityData.get(SPEED) * (this.tickCount + tickDelta));
    }

    /** 1, fading to 0 over the end of its run. */
    public float getOpacity(float tickDelta) {
        float start = this.entityData.get(START_RADIUS), max = this.entityData.get(MAX_RADIUS);
        float progress = (this.getRadius(tickDelta) - start) / Math.max(1e-3f, max - start);
        return Mth.clamp((1 - progress) / FADE_OUT, 0, 1);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            this.kickUpEarth(this.getRadius(0));
            return;
        }

        // what the front ran over since the last tick, where the players see it
        float radius = this.getRadius(-CLIENT_LAG_TICKS);
        float previous = this.getRadius(-CLIENT_LAG_TICKS - 1);
        var area = this.getBoundingBox().inflate(radius + 1, 2, radius + 1);
        var victims = this.level().getEntitiesOfClass(LivingEntity.class, area, entity -> entity != this.owner
                && entity.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(entity)
                && !this.hitEntities.contains(entity.getUUID()));
        for (LivingEntity victim : victims) {
            // checked once, when the front goes under it: in the air at that moment, it jumped over it
            double distance = Math.hypot(victim.getX() - this.getX(), victim.getZ() - this.getZ());
            double feet = victim.getY() - this.getY();
            if (distance >= previous && distance < radius && feet > -1 && feet < HIT_HEIGHT) {
                this.hitEntities.add(victim.getUUID());
                this.hit(victim, distance);
            }
        }

        if (radius >= this.entityData.get(MAX_RADIUS)) {
            this.discard();
        }
    }

    private void hit(LivingEntity victim, double distance) {
        var source = this.owner != null ? this.damageSources().mobAttack(this.owner) : this.damageSources().generic();
        SpellDamage.cast(this.owner, victim, this.spell, source);
        Vec3 away = distance > 1e-3 ? new Vec3(victim.getX() - this.getX(), 0, victim.getZ() - this.getZ()).normalize() : Vec3.ZERO;
        double strength = 1 - Mth.clamp(victim.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1);
        if (strength > 0) {
            victim.setDeltaMovement(away.x * this.knockback * strength, this.knockbackUp * strength, away.z * this.knockback * strength);
            victim.needsSync = true;
        }
    }

    /** Client side: clods of the ground thrown up along the front. */
    private void kickUpEarth(float radius) {
        int count = Math.min(24, (int) (radius * 1.5f) + 4);
        for (int k = 0; k < count; k++) {
            double angle = this.random.nextDouble() * Math.PI * 2;
            double x = this.getX() + Math.cos(angle) * radius, z = this.getZ() + Math.sin(angle) * radius;
            BlockState ground = this.level().getBlockState(BlockPos.containing(x, this.getY() - 0.5, z));
            if (!ground.isAir()) {
                this.level().addParticle(new BlockParticleOption(ParticleTypes.BLOCK, ground), x, this.getY() + 0.1, z,
                        Math.cos(angle) * 0.1, 0.2, Math.sin(angle) * 0.1);
            }
        }
    }

    /** Where it can be seen from: the whole ring, much wider than its box (see GroundShockwaveEntityRenderer). */
    public AABB getVisibilityBox() {
        float radius = this.getRadius(0) + 1;
        return this.getBoundingBox().inflate(radius, 1, radius);
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        return false;
    }

    @Override
    protected void readAdditionalSaveData(ValueInput view) {
        // never saved, see DofusEntityRegistry
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput view) {
    }
}
