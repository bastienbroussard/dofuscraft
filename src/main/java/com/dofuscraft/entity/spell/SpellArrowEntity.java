package com.dofuscraft.entity.spell;

import com.dofuscraft.Miniature;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * A magic arrow of the Cra, shot with a bow (see BowSpellItem): it falls like a vanilla arrow, up to the range of its
 * spell, with the Portée of its shooter, where it fades out. It hurts what it hits with its spell, the characteristics of
 * its shooter included, then does what the spell does besides. Its looks: a streak
 * drawn by SpellArrowEntityRenderer, and Snowstorm effects in snowstorm/spell/cra/, after the projectile and the impact
 * of the spell in Dofus 3. As small as its shooter (Miniature#scale): its box, its streak, its speed and its fall, so
 * that it flies the same arc, smaller, how close it brushes past a creature to hit it (see ProjectileUtilMixin), and its
 * effects, its trail and its impact, made as it ticks (see ParticleScale).
 */
public abstract class SpellArrowEntity extends ThrowableProjectile implements ParticleScale.Sized {
    // how many times its normal size it is, sent to the clients with it: they fly it too, and draw it
    private static final EntityDataAccessor<Float> SCALE = SynchedEntityData.defineId(SpellArrowEntity.class, EntityDataSerializers.FLOAT);
    // how far it flies, in blocks, sent to them too
    private static final EntityDataAccessor<Float> REACH = SynchedEntityData.defineId(SpellArrowEntity.class, EntityDataSerializers.FLOAT);
    // like a vanilla arrow: blocks per tick when fully drawn (less as drawn less, so it falls sooner and doesn't go as
    // far), its spread, and what it falls by each tick; the speed and the fall times its size
    private static final float MAX_SPEED = 3f;
    private static final float DIVERGENCE = 1f;
    private static final float GRAVITY = 0.05f;
    // it fades out after that long anyway (one loaded with its world doesn't know its range)
    private static final int MAX_AGE = 200;
    // the trail fills the last tick of flight behind the arrow: not before it left the face of the shooter
    private static final int TRAIL_START_AGE = 2;
    // the clients have it a tick or two after the server: at the end of its range it waits for them to see it there
    private static final int CLIENT_LAG_TICKS = 2;

    private final Spell spell;
    // the rank of the spell shot, the first one when loaded
    private Spell.Rank rank;
    // how far it flew, and for how long it has been at the end of its range
    private double flown;
    private int endedTicks;

    protected SpellArrowEntity(EntityType<? extends SpellArrowEntity> type, Level world, Spell spell) {
        super(type, world);
        this.spell = spell;
        this.rank = spell.ranks().getFirst();
    }

    /**
     * Shoots the arrow of an entity where it looks, as hard as the bow was drawn (0.1 to 1), as small as the entity:
     * as many times slower, falling as many times slower.
     */
    protected static <T extends SpellArrowEntity> T aim(T arrow, LivingEntity shooter, float pull, Spell.Rank rank) {
        float scale = Miniature.scale(shooter);
        arrow.setOwner(shooter);
        arrow.getEntityData().set(SCALE, scale);
        arrow.setPos(shooter.getX(), shooter.getEyeY() - 0.1 * scale, shooter.getZ());
        ((SpellArrowEntity) arrow).rank = rank;
        arrow.getEntityData().set(REACH, (float) Cells.look(shooter, arrow.getSpell().reach(rank, shooter) * scale));
        arrow.shootFromRotation(shooter, shooter.getXRot(), shooter.getYRot(), 0, pull * MAX_SPEED * scale, DIVERGENCE);
        return arrow;
    }

    public Spell getSpell() {
        return this.spell;
    }

    /** How many times its normal size it is: the size of its shooter. */
    @Override
    public float getScale() {
        return this.entityData.get(SCALE);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> accessor) {
        super.onSyncedDataUpdated(accessor);
        if (SCALE.equals(accessor)) {
            this.refreshDimensions();
        }
    }

    @Override
    public EntityDimensions getDimensions(Pose pose) {
        return super.getDimensions(pose).scale(this.getScale());
    }

    /** The Snowstorm effect following it in flight. */
    protected abstract String trail();

    /** The Snowstorm effects bursting where it lands, all given the way it flew. */
    protected abstract String[] impactEffects();

    protected abstract SoundEvent impactSound();

    /** What its spell does to what it hit, after the damage. */
    protected abstract void affect(ServerLevel world, LivingEntity victim, Vec3 direction);

    /** What else shows where it lands, after its effects. */
    protected void impact(ServerLevel world, Vec3 at) {
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(SCALE, 1f);
        builder.define(REACH, Float.MAX_VALUE);
    }

    @Override
    protected double getDefaultGravity() {
        return GRAVITY * this.getScale();
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double distance) {
        // like the vanilla arrows: seen from much farther than its size alone allows
        double range = this.getBoundingBox().getSize() * 10 * 64 * getViewScale();
        return distance < range * range;
    }

    @Override
    public void tick() {
        double left = this.entityData.get(REACH) - this.flown;
        if (left <= 0) {
            this.setOldPosAndRot();
            if (++this.endedTicks > CLIENT_LAG_TICKS) {
                this.fade();
            }
            return;
        }
        // not past the end of its range
        Vec3 motion = this.getDeltaMovement();
        if (motion.length() > left) {
            this.setDeltaMovement(motion.scale(left / motion.length()));
        }
        this.flown += motion.length();
        super.tick();
        if (this.level().isClientSide()) {
            if (this.tickCount == TRAIL_START_AGE) {
                // sparks left along the way, follow the arrow until it is gone
                SnowstormParticleEffect.spawn(this, this.trail());
            }
            return;
        }
        if (!this.isRemoved() && this.tickCount > MAX_AGE) {
            this.fade();
        }
    }

    private void fade() {
        if (this.level() instanceof ServerLevel world) {
            double spread = 0.1 * this.getScale();
            world.sendParticles(ParticleTypes.END_ROD, this.getX(), this.getY(), this.getZ(), 6, spread, spread, spread, 0.02);
            this.discard();
        }
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (this.level().isClientSide() || this.isRemoved()) {
            return;
        }
        ServerLevel world = (ServerLevel) this.level();
        Vec3 direction = this.getDeltaMovement().normalize();
        Vec3 at = hitResult.getLocation();
        LivingEntity victim = hitResult instanceof EntityHitResult entityHit && entityHit.getEntity() instanceof LivingEntity living
                ? living : null;
        if (victim != null) {
            this.hurt(world, victim);
            this.affect(world, victim, direction);
            at = victim.position().add(0, victim.getBbHeight() * 0.6, 0);
        }

        for (String effect : this.impactEffects()) {
            SnowstormParticleEffect.spawn(world, effect, at, null, direction);
        }
        this.impact(world, at);
        world.playSound(null, at.x, at.y, at.z, this.impactSound(), SoundSource.PLAYERS, victim != null ? 1.5f : 0.8f, 1f);
        this.discard();
    }

    private void hurt(ServerLevel world, LivingEntity victim) {
        Entity shooter = this.getOwner();
        // the characteristics of the shooter make it stronger (the ones of a player, its equipment), the resistances of
        // the victim weaker
        SpellDamage.Hit hit = SpellDamage.cast(shooter instanceof LivingEntity caster ? caster : null, victim,
                this.spell.element(), this.rank, this.damageSources().source(DamageTypes.ARROW, this, shooter), this.random);
        if (hit.critical()) {
            // the stars of the critical hits of Minecraft, following the victim
            if (shooter instanceof Player player) {
                player.crit(victim);
            } else {
                float scale = this.getScale();
                world.sendParticles(ParticleTypes.CRIT, victim.getX(), victim.getY(0.5), victim.getZ(), 15, 0.4 * scale, 0.5 * scale,
                        0.4 * scale, 0.3);
            }
        }
    }
}
