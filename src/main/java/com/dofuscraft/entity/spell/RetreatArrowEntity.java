package com.dofuscraft.entity.spell;

import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.damage.DamageTypes;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.projectile.thrown.ThrownEntity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.util.hit.EntityHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

/**
 * Flèche de Recul (Retreat Arrow) of the Cra: a magic arrow, falling like a vanilla arrow, that hurts what it hits and
 * pushes it back. Its looks: the trail, the flash, the gust and the push are Snowstorm effects in
 * snowstorm/spell/cra/, after the projectile and the impact of the spell in Dofus 3 (bones 8201 and 8183).
 */
public class RetreatArrowEntity extends ThrownEntity {
    // like a vanilla arrow: blocks per tick when fully drawn (less as drawn less, so it falls sooner), its spread,
    // and what it falls by each tick
    private static final float MAX_SPEED = 3f;
    private static final float DIVERGENCE = 1f;
    private static final float GRAVITY = 0.05f;
    // Dofus: 15 to 28 Air damage and pushed back 2 cells; here 1 to 3 hearts and about 3 blocks, fully drawn
    private static final float MIN_DAMAGE = 2;
    private static final float MAX_DAMAGE = 6;
    private static final float CRITICAL_CHANCE = 0.1f;
    private static final float CRITICAL_MULTIPLIER = 1.5f;
    private static final double MIN_PUSH = 0.5;
    private static final double MAX_PUSH = 1.1;
    private static final double PUSH_UP = 0.3;
    // it fades out if it hit nothing after that long (shot in the sky)
    private static final int MAX_AGE = 200;
    private static final ShockwaveParticleEffect IMPACT_SHOCKWAVE = new ShockwaveParticleEffect(1.6f, 0.6f, 8, 0.2f, 1, 0);
    // the trail fills the last tick of flight behind the arrow: not before it left the face of the shooter
    private static final int TRAIL_START_AGE = 2;
    // what bursts where it lands, all blown the way it flew (Dofus 3 impact 8183): a flash, glowing rings, wind
    // crescents, streaks of wind, and green orbs with a few leaves
    private static final String[] IMPACT_EFFECTS = {
            "retreat_arrow_flash", "retreat_arrow_ring", "retreat_arrow_wind", "retreat_arrow_gust", "retreat_arrow_orbs"
    };

    private float pull = 1;

    public RetreatArrowEntity(EntityType<? extends RetreatArrowEntity> type, World world) {
        super(type, world);
    }

    /** Shot by an entity, where it looks, as hard as the bow was drawn (0.1 to 1). */
    public static RetreatArrowEntity shoot(World world, LivingEntity shooter, float pull) {
        var arrow = new RetreatArrowEntity(DofusEntityRegistry.RETREAT_ARROW, world);
        arrow.setOwner(shooter);
        arrow.setPosition(shooter.getX(), shooter.getEyeY() - 0.1, shooter.getZ());
        arrow.pull = pull;
        arrow.setVelocity(shooter, shooter.getPitch(), shooter.getYaw(), 0, pull * MAX_SPEED, DIVERGENCE);
        return arrow;
    }

    @Override
    protected void initDataTracker(DataTracker.Builder builder) {
    }

    @Override
    protected double getGravity() {
        return GRAVITY;
    }

    @Override
    public boolean shouldRender(double distance) {
        // like the vanilla arrows: seen from much farther than its size alone allows
        double range = this.getBoundingBox().getAverageSideLength() * 10 * 64 * getRenderDistanceMultiplier();
        return distance < range * range;
    }

    @Override
    public void tick() {
        super.tick();
        if (this.getEntityWorld().isClient()) {
            if (this.age == TRAIL_START_AGE) {
                // sparks left along the way, follow the arrow until it is gone
                SnowstormParticleEffect.spawn(this, "retreat_arrow_trail");
            }
            return;
        }
        if (!this.isRemoved() && this.age > MAX_AGE) {
            ((ServerWorld) this.getEntityWorld()).spawnParticles(ParticleTypes.END_ROD, this.getX(), this.getY(), this.getZ(), 6, 0.1, 0.1, 0.1, 0.02);
            this.discard();
        }
    }

    @Override
    protected void onCollision(HitResult hitResult) {
        super.onCollision(hitResult);
        if (this.getEntityWorld().isClient() || this.isRemoved()) {
            return;
        }
        ServerWorld world = (ServerWorld) this.getEntityWorld();
        Vec3d direction = this.getVelocity().normalize();
        Vec3d at = hitResult.getPos();
        LivingEntity victim = hitResult instanceof EntityHitResult entityHit && entityHit.getEntity() instanceof LivingEntity living
                ? living : null;
        if (victim != null) {
            this.hit(world, victim, direction);
            at = victim.getEntityPos().add(0, victim.getHeight() * 0.6, 0);
        }

        for (String effect : IMPACT_EFFECTS) {
            SnowstormParticleEffect.spawn(world, effect, at, null, direction);
        }
        // and the air pushed away
        world.spawnParticles(IMPACT_SHOCKWAVE, at.x, at.y, at.z, 1, 0, 0, 0, 0);
        world.playSound(null, at.x, at.y, at.z, DofusSoundEventRegistry.RETREAT_ARROW_IMPACT, SoundCategory.PLAYERS,
                victim != null ? 1.5f : 0.8f, 1f);
        this.discard();
    }

    private void hit(ServerWorld world, LivingEntity victim, Vec3d direction) {
        Entity shooter = this.getOwner();
        float damage = MathHelper.lerp(this.pull, MIN_DAMAGE, MAX_DAMAGE);
        boolean critical = this.random.nextFloat() < CRITICAL_CHANCE;
        if (critical) {
            damage *= CRITICAL_MULTIPLIER;
            world.spawnParticles(ParticleTypes.CRIT, victim.getX(), victim.getBodyY(0.5), victim.getZ(), 15, 0.4, 0.5, 0.4, 0.3);
        }
        victim.damage(world, this.getDamageSources().create(DamageTypes.ARROW, this, shooter), damage);

        // pushed back the way the arrow flew, replacing the small knockback of the damage
        Vec3d push = new Vec3d(direction.x, 0, direction.z);
        push = push.lengthSquared() > 1e-4 ? push.normalize() : Vec3d.ZERO;
        double strength = MathHelper.lerp(this.pull, MIN_PUSH, MAX_PUSH)
                * (1 - MathHelper.clamp(victim.getAttributeValue(EntityAttributes.KNOCKBACK_RESISTANCE), 0, 1));
        victim.setVelocity(push.x * strength, Math.max(victim.getVelocity().y, PUSH_UP * strength / MAX_PUSH), push.z * strength);
        victim.velocityDirty = true;
        // wind streaming off it while it slides back
        SnowstormParticleEffect.spawn(world, "retreat_arrow_push", victim.getEntityPos(), victim, push.lengthSquared() > 0 ? push : direction);
    }
}
