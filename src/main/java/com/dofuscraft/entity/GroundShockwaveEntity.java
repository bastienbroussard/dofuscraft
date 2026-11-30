package com.dofuscraft.entity;

import com.dofuscraft.registry.DofusEntityRegistry;
import net.minecraft.block.BlockState;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.predicate.entity.EntityPredicates;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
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
    private static final TrackedData<Float> START_RADIUS = DataTracker.registerData(GroundShockwaveEntity.class, TrackedDataHandlerRegistry.FLOAT);
    private static final TrackedData<Float> SPEED = DataTracker.registerData(GroundShockwaveEntity.class, TrackedDataHandlerRegistry.FLOAT);
    private static final TrackedData<Float> MAX_RADIUS = DataTracker.registerData(GroundShockwaveEntity.class, TrackedDataHandlerRegistry.FLOAT);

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
    private float damage;
    private double knockback;
    private double knockbackUp;

    public GroundShockwaveEntity(EntityType<? extends GroundShockwaveEntity> type, World world) {
        super(type, world);
        this.noClip = true;
    }

    /**
     * @param alreadyHit entities it leaves alone, e.g. already hit by the attack that made it
     */
    public GroundShockwaveEntity(World world, LivingEntity owner, Vec3d position, float startRadius, float speed, float maxRadius,
                                 float damage, double knockback, double knockbackUp, Collection<UUID> alreadyHit) {
        this(DofusEntityRegistry.GROUND_SHOCKWAVE, world);
        this.setPosition(position);
        this.owner = owner;
        this.damage = damage;
        this.knockback = knockback;
        this.knockbackUp = knockbackUp;
        this.hitEntities.addAll(alreadyHit);
        this.dataTracker.set(START_RADIUS, startRadius);
        this.dataTracker.set(SPEED, speed);
        this.dataTracker.set(MAX_RADIUS, maxRadius);
    }

    @Override
    protected void initDataTracker(DataTracker.Builder builder) {
        builder.add(START_RADIUS, 1f);
        builder.add(SPEED, 0.4f);
        builder.add(MAX_RADIUS, 16f);
    }

    public float getRadius(float tickDelta) {
        return Math.min(this.dataTracker.get(MAX_RADIUS),
                this.dataTracker.get(START_RADIUS) + this.dataTracker.get(SPEED) * (this.age + tickDelta));
    }

    /** 1, fading to 0 over the end of its run. */
    public float getOpacity(float tickDelta) {
        float start = this.dataTracker.get(START_RADIUS), max = this.dataTracker.get(MAX_RADIUS);
        float progress = (this.getRadius(tickDelta) - start) / Math.max(1e-3f, max - start);
        return MathHelper.clamp((1 - progress) / FADE_OUT, 0, 1);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.getEntityWorld().isClient()) {
            this.kickUpEarth(this.getRadius(0));
            return;
        }

        // what the front ran over since the last tick, where the players see it
        float radius = this.getRadius(-CLIENT_LAG_TICKS);
        float previous = this.getRadius(-CLIENT_LAG_TICKS - 1);
        var area = this.getBoundingBox().expand(radius + 1, 2, radius + 1);
        var victims = this.getEntityWorld().getEntitiesByClass(LivingEntity.class, area, entity -> entity != this.owner
                && entity.isAlive() && EntityPredicates.EXCEPT_CREATIVE_OR_SPECTATOR.test(entity)
                && !this.hitEntities.contains(entity.getUuid()));
        for (LivingEntity victim : victims) {
            // checked once, when the front goes under it: in the air at that moment, it jumped over it
            double distance = Math.hypot(victim.getX() - this.getX(), victim.getZ() - this.getZ());
            double feet = victim.getY() - this.getY();
            if (distance >= previous && distance < radius && feet > -1 && feet < HIT_HEIGHT) {
                this.hitEntities.add(victim.getUuid());
                this.hit(victim, distance);
            }
        }

        if (radius >= this.dataTracker.get(MAX_RADIUS)) {
            this.discard();
        }
    }

    private void hit(LivingEntity victim, double distance) {
        var source = this.owner != null ? this.getDamageSources().mobAttack(this.owner) : this.getDamageSources().generic();
        victim.damage((ServerWorld) this.getEntityWorld(), source, this.damage);
        Vec3d away = distance > 1e-3 ? new Vec3d(victim.getX() - this.getX(), 0, victim.getZ() - this.getZ()).normalize() : Vec3d.ZERO;
        double strength = 1 - MathHelper.clamp(victim.getAttributeValue(EntityAttributes.KNOCKBACK_RESISTANCE), 0, 1);
        victim.setVelocity(away.x * this.knockback * strength, this.knockbackUp * strength, away.z * this.knockback * strength);
        victim.velocityDirty = true;
    }

    /** Client side: clods of the ground thrown up along the front. */
    private void kickUpEarth(float radius) {
        int count = Math.min(24, (int) (radius * 1.5f) + 4);
        for (int k = 0; k < count; k++) {
            double angle = this.random.nextDouble() * Math.PI * 2;
            double x = this.getX() + Math.cos(angle) * radius, z = this.getZ() + Math.sin(angle) * radius;
            BlockState ground = this.getEntityWorld().getBlockState(BlockPos.ofFloored(x, this.getY() - 0.5, z));
            if (!ground.isAir()) {
                this.getEntityWorld().addParticleClient(new BlockStateParticleEffect(ParticleTypes.BLOCK, ground), x, this.getY() + 0.1, z,
                        Math.cos(angle) * 0.1, 0.2, Math.sin(angle) * 0.1);
            }
        }
    }

    /** Where it can be seen from: the whole ring, much wider than its box (see GroundShockwaveEntityRenderer). */
    public Box getVisibilityBox() {
        float radius = this.getRadius(0) + 1;
        return this.getBoundingBox().expand(radius, 1, radius);
    }

    @Override
    public boolean damage(ServerWorld world, DamageSource source, float amount) {
        return false;
    }

    @Override
    protected void readCustomData(ReadView view) {
        // never saved, see DofusEntityRegistry
    }

    @Override
    protected void writeCustomData(WriteView view) {
    }
}
