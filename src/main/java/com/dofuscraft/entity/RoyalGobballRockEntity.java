package com.dofuscraft.entity;

import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.registry.DofusEntityRegistry;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.entity.projectile.thrown.ThrownEntity;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.predicate.entity.EntityPredicates;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

/**
 * Clod of earth dug out and thrown by the royal gobball: flies in an arc, then breaks apart where it lands, hurting
 * and pushing away what is close. Nothing is taken from the ground: it only looks like the block it was dug from.
 */
public class RoyalGobballRockEntity extends ThrownEntity {
    private static final TrackedData<BlockState> BLOCK = DataTracker.registerData(RoyalGobballRockEntity.class, TrackedDataHandlerRegistry.BLOCK_STATE);

    // heavier than a snowball (0.03); thrown entities also lose 1% of their speed every tick
    public static final float GRAVITY = 0.05f;
    private static final double DRAG = 0.99;
    private static final float DAMAGE = 6;
    // what is this close to where it lands is hit
    private static final double RADIUS = 1.5;
    private static final double KNOCKBACK = 0.7;
    private static final double KNOCKBACK_UP = 0.35;
    // in case it never lands
    private static final int MAX_AGE = 100;
    private static final ShockwaveParticleEffect IMPACT_SHOCKWAVE = new ShockwaveParticleEffect(2.5f, 0.5f, 10, 0.5f, 1, 0);

    public RoyalGobballRockEntity(EntityType<? extends RoyalGobballRockEntity> type, World world) {
        super(type, world);
    }

    public RoyalGobballRockEntity(World world, LivingEntity thrower, Vec3d position, BlockState block) {
        super(DofusEntityRegistry.ROYAL_GOBBALL_ROCK, position.x, position.y, position.z, world);
        this.setOwner(thrower);
        this.dataTracker.set(BLOCK, block);
    }

    @Override
    protected void initDataTracker(DataTracker.Builder builder) {
        builder.add(BLOCK, Blocks.COARSE_DIRT.getDefaultState());
    }

    /** The block it looks like. */
    public BlockState getBlockState() {
        return this.dataTracker.get(BLOCK);
    }

    @Override
    protected double getGravity() {
        return GRAVITY;
    }

    /**
     * Speed to give it so that it lands on {@code to} after {@code ticks} ticks. Each tick a thrown entity moves by
     * its speed, then its speed is multiplied by the drag and loses the gravity: after t ticks it went
     * v * S - g / (1 - drag) * (t - S) with S = (1 - drag^t) / (1 - drag).
     */
    public static Vec3d launchVelocity(Vec3d from, Vec3d to, int ticks) {
        double s = (1 - Math.pow(DRAG, ticks)) / (1 - DRAG);
        double fall = GRAVITY / (1 - DRAG) * (ticks - s);
        Vec3d distance = to.subtract(from);
        return new Vec3d(distance.x / s, (distance.y + fall) / s, distance.z / s);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.getEntityWorld().isClient()) {
            // bits of earth falling off behind it
            this.getEntityWorld().addParticleClient(new BlockStateParticleEffect(ParticleTypes.BLOCK, this.getBlockState()),
                    this.getX() + (this.random.nextDouble() - 0.5) * 0.6, this.getY() + this.random.nextDouble() * 0.6,
                    this.getZ() + (this.random.nextDouble() - 0.5) * 0.6, 0, 0, 0);
        } else if (this.age > MAX_AGE) {
            this.discard();
        }
    }

    @Override
    protected void onCollision(HitResult hitResult) {
        super.onCollision(hitResult);
        if (!this.getEntityWorld().isClient() && !this.isRemoved()) {
            this.breakApart(hitResult.getPos());
            this.discard();
        }
    }

    private void breakApart(Vec3d at) {
        ServerWorld world = (ServerWorld) this.getEntityWorld();
        Entity thrower = this.getOwner();
        var source = this.getDamageSources().mobProjectile(this, thrower instanceof LivingEntity living ? living : null);
        var victims = world.getEntitiesByClass(LivingEntity.class, new Box(at, at).expand(RADIUS), entity -> entity != thrower
                && entity.isAlive() && EntityPredicates.EXCEPT_CREATIVE_OR_SPECTATOR.test(entity));
        for (LivingEntity victim : victims) {
            victim.damage(world, source, DAMAGE);
            // pushed away from where it landed, replacing the small knockback of the damage
            Vec3d away = new Vec3d(victim.getX() - at.x, 0, victim.getZ() - at.z);
            away = away.lengthSquared() > 1e-4 ? away.normalize() : this.getVelocity().multiply(1, 0, 1).normalize();
            double strength = 1 - MathHelper.clamp(victim.getAttributeValue(EntityAttributes.KNOCKBACK_RESISTANCE), 0, 1);
            victim.setVelocity(away.x * KNOCKBACK * strength, KNOCKBACK_UP * strength, away.z * KNOCKBACK * strength);
            victim.velocityDirty = true;
        }

        BlockState block = this.getBlockState();
        world.spawnParticles(new BlockStateParticleEffect(ParticleTypes.BLOCK, block), at.x, at.y + 0.2, at.z, 50, 0.4, 0.3, 0.4, 0.2);
        world.spawnParticles(IMPACT_SHOCKWAVE, at.x, at.y + 0.5, at.z, 1, 0, 0, 0, 0);
        world.playSound(null, at.x, at.y, at.z, block.getSoundGroup().getBreakSound(), SoundCategory.HOSTILE, 1.5f, 0.6f);
    }
}
