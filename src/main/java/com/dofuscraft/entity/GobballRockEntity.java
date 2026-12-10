package com.dofuscraft.entity;

import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Clod of earth dug out and thrown by the royal gobball, or the black gobball: flies in an arc, then breaks apart where
 * it lands, hurting and pushing away what is close with the spell of its thrower. Nothing is taken from the ground: it
 * only looks like the block it was dug from. Smaller ones hit a smaller area.
 */
public class GobballRockEntity extends ThrowableProjectile {
    private static final EntityDataAccessor<BlockState> BLOCK = SynchedEntityData.defineId(GobballRockEntity.class, EntityDataSerializers.BLOCK_STATE);
    private static final EntityDataAccessor<Float> SCALE = SynchedEntityData.defineId(GobballRockEntity.class, EntityDataSerializers.FLOAT);

    // heavier than a snowball (0.03); thrown entities also lose 1% of their speed every tick
    public static final float GRAVITY = 0.05f;
    // what is this close to where it lands is hit, for a rock of scale 1
    private static final double RADIUS = 1.5;
    private static final double KNOCKBACK = 0.7;
    private static final double KNOCKBACK_UP = 0.35;
    // in case it never lands
    private static final int MAX_AGE = 100;
    private static final ShockwaveParticleEffect IMPACT_SHOCKWAVE = new ShockwaveParticleEffect(2.5f, 0.5f, 10, 0.5f, 1, 0);

    // what it does to what it hits, cast by its thrower
    private Spell spell = Spell.ROYAL_GOBBALL_CLOD;

    public GobballRockEntity(EntityType<? extends GobballRockEntity> type, Level world) {
        super(type, world);
    }

    public GobballRockEntity(Level world, LivingEntity thrower, Vec3 position, BlockState block) {
        super(DofusEntityRegistry.GOBBALL_ROCK, position.x, position.y, position.z, world);
        this.setOwner(thrower);
        this.entityData.set(BLOCK, block);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(BLOCK, Blocks.COARSE_DIRT.defaultBlockState());
        builder.define(SCALE, 1f);
    }

    /** The block it looks like. */
    public BlockState getBlockState() {
        return this.entityData.get(BLOCK);
    }

    /** Its size compared to the one of the royal gobball, for the clients. */
    public float getScale() {
        return this.entityData.get(SCALE);
    }

    /** What it does to what it hits: the clod of the royal gobball by default. */
    public GobballRockEntity spell(Spell spell) {
        this.spell = spell;
        return this;
    }

    /** Its size compared to the one of the royal gobball, the area it hits too. */
    public GobballRockEntity scale(float scale) {
        this.entityData.set(SCALE, scale);
        return this;
    }

    @Override
    protected double getDefaultGravity() {
        return GRAVITY;
    }

    /** Speed to give it so that it lands on {@code to} after {@code ticks} ticks. */
    public static Vec3 launchVelocity(Vec3 from, Vec3 to, int ticks) {
        return ProjectileArc.launchVelocity(from, to, ticks, GRAVITY);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            // bits of earth falling off behind it
            this.level().addParticle(new BlockParticleOption(ParticleTypes.BLOCK, this.getBlockState()),
                    this.getX() + (this.random.nextDouble() - 0.5) * 0.6, this.getY() + this.random.nextDouble() * 0.6,
                    this.getZ() + (this.random.nextDouble() - 0.5) * 0.6, 0, 0, 0);
        } else if (this.tickCount > MAX_AGE) {
            this.discard();
        }
    }

    /** It flies through the other mobs. */
    @Override
    protected boolean canHitEntity(Entity entity) {
        return super.canHitEntity(entity) && !(entity instanceof DofusMobEntity);
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (!this.level().isClientSide() && !this.isRemoved()) {
            this.breakApart(hitResult.getLocation());
            this.discard();
        }
    }

    private void breakApart(Vec3 at) {
        ServerLevel world = (ServerLevel) this.level();
        Entity thrower = this.getOwner();
        var source = this.damageSources().mobProjectile(this, thrower instanceof LivingEntity living ? living : null);
        var victims = world.getEntitiesOfClass(LivingEntity.class, new AABB(at, at).inflate(RADIUS * this.getScale()),
                entity -> DofusMobEntity.canHit(thrower, entity));
        for (LivingEntity victim : victims) {
            // the spell of its thrower, with its characteristics
            SpellDamage.cast(thrower instanceof LivingEntity living ? living : null, victim, this.spell, source);
            // pushed away from where it landed, replacing the small knockback of the damage
            Vec3 away = new Vec3(victim.getX() - at.x, 0, victim.getZ() - at.z);
            away = away.lengthSqr() > 1e-4 ? away.normalize() : this.getDeltaMovement().multiply(1, 0, 1).normalize();
            double strength = 1 - Mth.clamp(victim.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1);
            if (strength > 0) {
                victim.setDeltaMovement(away.x * KNOCKBACK * strength, KNOCKBACK_UP * strength, away.z * KNOCKBACK * strength);
                victim.needsSync = true;
            }
        }

        BlockState block = this.getBlockState();
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, block), at.x, at.y + 0.2, at.z, 50, 0.4, 0.3, 0.4, 0.2);
        world.sendParticles(IMPACT_SHOCKWAVE, at.x, at.y + 0.5, at.z, 1, 0, 0, 0, 0);
        world.playSound(null, at.x, at.y, at.z, block.getSoundType().getBreakSound(), SoundSource.HOSTILE, 1.5f, 0.6f);
    }
}
