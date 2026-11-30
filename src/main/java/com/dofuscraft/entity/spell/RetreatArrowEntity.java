package com.dofuscraft.entity.spell;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Flèche de Recul (Retreat Arrow) of the Cra: a magic arrow, falling like a vanilla arrow, that hurts what it hits and
 * pushes it back. Its looks: the trail, the flash, the gust and the push are Snowstorm effects in
 * snowstorm/spell/cra/, after the projectile and the impact of the spell in Dofus 3 (bones 8201 and 8183).
 */
public class RetreatArrowEntity extends ThrowableProjectile {
    // like a vanilla arrow: blocks per tick when fully drawn (less as drawn less, so it falls sooner and doesn't go as
    // far), its spread, and what it falls by each tick
    private static final float MAX_SPEED = 3f;
    private static final float DIVERGENCE = 1f;
    private static final float GRAVITY = 0.05f;
    // its damage is the one of the spell in Dofus (see Spell.RETREAT_ARROW), how far it pushes back doesn't depend on
    // how hard the bow was drawn: about 3 blocks
    private static final double PUSH = 1.1;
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

    // the rank of the spell shot, the first one when loaded
    private Spell.Rank rank = Spell.RETREAT_ARROW.ranks().getFirst();

    public RetreatArrowEntity(EntityType<? extends RetreatArrowEntity> type, Level world) {
        super(type, world);
    }

    /** Shot by an entity, where it looks, as hard as the bow was drawn (0.1 to 1). */
    public static RetreatArrowEntity shoot(Level world, LivingEntity shooter, float pull, Spell.Rank rank) {
        var arrow = new RetreatArrowEntity(DofusEntityRegistry.RETREAT_ARROW, world);
        arrow.setOwner(shooter);
        arrow.setPos(shooter.getX(), shooter.getEyeY() - 0.1, shooter.getZ());
        arrow.rank = rank;
        arrow.shootFromRotation(shooter, shooter.getXRot(), shooter.getYRot(), 0, pull * MAX_SPEED, DIVERGENCE);
        return arrow;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
    }

    @Override
    protected double getDefaultGravity() {
        return GRAVITY;
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double distance) {
        // like the vanilla arrows: seen from much farther than its size alone allows
        double range = this.getBoundingBox().getSize() * 10 * 64 * getViewScale();
        return distance < range * range;
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            if (this.tickCount == TRAIL_START_AGE) {
                // sparks left along the way, follow the arrow until it is gone
                SnowstormParticleEffect.spawn(this, "retreat_arrow_trail");
            }
            return;
        }
        if (!this.isRemoved() && this.tickCount > MAX_AGE) {
            ((ServerLevel) this.level()).sendParticles(ParticleTypes.END_ROD, this.getX(), this.getY(), this.getZ(), 6, 0.1, 0.1, 0.1, 0.02);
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
            this.hit(world, victim, direction);
            at = victim.position().add(0, victim.getBbHeight() * 0.6, 0);
        }

        for (String effect : IMPACT_EFFECTS) {
            SnowstormParticleEffect.spawn(world, effect, at, null, direction);
        }
        // and the air pushed away
        world.sendParticles(IMPACT_SHOCKWAVE, at.x, at.y, at.z, 1, 0, 0, 0, 0);
        world.playSound(null, at.x, at.y, at.z, DofusSoundEventRegistry.RETREAT_ARROW_IMPACT, SoundSource.PLAYERS,
                victim != null ? 1.5f : 0.8f, 1f);
        this.discard();
    }

    private void hit(ServerLevel world, LivingEntity victim, Vec3 direction) {
        Entity shooter = this.getOwner();
        // the characteristics of the shooter make it stronger: the ones of a player, its equipment
        SpellDamage.Hit hit = shooter instanceof LivingEntity caster
                ? SpellDamage.roll(caster, Spell.RETREAT_ARROW.element(), this.rank, this.random)
                : new SpellDamage.Hit(false, this.random.nextIntBetweenInclusive(this.rank.minDamage(), this.rank.maxDamage()));
        if (hit.critical()) {
            // the stars of the critical hits of Minecraft, following the victim
            if (shooter instanceof Player player) {
                player.crit(victim);
            } else {
                world.sendParticles(ParticleTypes.CRIT, victim.getX(), victim.getY(0.5), victim.getZ(), 15, 0.4, 0.5, 0.4, 0.3);
            }
            if (victim instanceof DofusMobEntity mob) {
                mob.markCriticalHit();
            }
        }
        victim.hurtServer(world, this.damageSources().source(DamageTypes.ARROW, this, shooter), hit.damage());

        // pushed back the way the arrow flew, replacing the small knockback of the damage
        Vec3 push = new Vec3(direction.x, 0, direction.z);
        push = push.lengthSqr() > 1e-4 ? push.normalize() : Vec3.ZERO;
        double strength = 1 - Mth.clamp(victim.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1);
        victim.setDeltaMovement(push.x * PUSH * strength, Math.max(victim.getDeltaMovement().y, PUSH_UP * strength), push.z * PUSH * strength);
        victim.needsSync = true;
        // wind streaming off it while it slides back
        SnowstormParticleEffect.spawn(world, "retreat_arrow_push", victim.position(), victim, push.lengthSqr() > 0 ? push : direction);
    }
}
