package com.dofuscraft.entity;

import com.dofuscraft.registry.DofusEntityRegistry;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * What the mobs of the undergrounds and of the sewers of Astrub throw (see MobProjectileEntity), each telling its
 * thrower where it lands, which does the rest (UndergroundMobEntity#landed):
 * <ul>
 * <li>the gob of the sick arachnee (Glaire Obscure) and the ball of fire of the sewer arachnee (Mère Porteuse), lobbed
 * to the feet of their target;</li>
 * <li>the dust of the arachmutated (Jet de Poussière), straight;</li>
 * <li>the lance of the milirat (LanceEntity) and the web of the arachnausea (WebBallEntity), straight too.</li>
 * </ul>
 * Their models are made by tools/models/undergrounds_spell_fx.py and sewers_spell_fx.py.
 */
public class UndergroundProjectileEntity extends MobProjectileEntity {
    // how they are thrown: lobbed, falling like a thrown ball; straight, hardly falling
    private static final double LOB_GRAVITY = 0.06;
    private static final int LOB_MAX_AGE = 80;
    private static final double SHOT_GRAVITY = 0.005;
    private static final int SNOT_COLOR = 0x7FA646;
    private static final int DUST_COLOR = 0xC9D3D6;

    private final boolean lobbed;
    private final int maxAge;

    protected UndergroundProjectileEntity(EntityType<? extends UndergroundProjectileEntity> type, Level level, boolean lobbed, int maxAge) {
        super(type, level);
        this.lobbed = lobbed;
        this.maxAge = maxAge;
    }

    /** One lobbed to where it lands (see lob). */
    public static UndergroundProjectileEntity lobbed(EntityType<? extends UndergroundProjectileEntity> type, Level level) {
        return new UndergroundProjectileEntity(type, level, true, LOB_MAX_AGE);
    }

    /** One thrown straight (see shoot), gone after that many ticks. */
    public static EntityType.EntityFactory<UndergroundProjectileEntity> straight(int maxAge) {
        return (type, level) -> new UndergroundProjectileEntity(type, level, false, maxAge);
    }

    /** Lobs it from there to land there that many ticks later. */
    void lob(UndergroundMobEntity thrower, Vec3 from, Vec3 to, int ticks) {
        launch(this, thrower, from, ProjectileArc.launchVelocity(from, to, ticks, LOB_GRAVITY));
    }

    /** Throws it straight from there at this spot, that many blocks per tick. */
    void shoot(UndergroundMobEntity thrower, Vec3 from, Vec3 to, double speed) {
        int ticks = Math.max(1, (int) Math.round(from.distanceTo(to) / speed));
        launch(this, thrower, from, ProjectileArc.launchVelocity(from, to, ticks, SHOT_GRAVITY));
    }

    @Override
    protected double getDefaultGravity() {
        return this.lobbed ? LOB_GRAVITY : SHOT_GRAVITY;
    }

    @Override
    protected int maxAge() {
        return this.maxAge;
    }

    @Override
    protected void trail() {
        ParticleOptions particle = null;
        if (this.getType() == DofusEntityRegistry.SNOT_GLOB) {
            particle = this.tickCount % 2 == 0 ? new DustParticleOptions(SNOT_COLOR, 0.9f) : null;
        } else if (this.getType() == DofusEntityRegistry.DUST_GUST) {
            particle = new DustParticleOptions(DUST_COLOR, 1.1f);
        } else if (this.getType() == DofusEntityRegistry.BROOD_FIREBALL) {
            particle = this.random.nextInt(3) == 0 ? ParticleTypes.SMOKE : ParticleTypes.SMALL_FLAME;
        } else if (this.getType() == DofusEntityRegistry.CHAFER_ARROW) {
            particle = this.tickCount % 2 == 0 ? ParticleTypes.SMALL_FLAME : null;
        } else if (this.getType() == DofusEntityRegistry.SPECTRAL_BREATH) {
            particle = this.tickCount % 3 == 0 ? ParticleTypes.SOUL : null;
        }
        if (particle != null) {
            this.level().addParticle(particle, this.getRandomX(0.4), this.getRandomY(), this.getRandomZ(0.4), 0, 0, 0);
        }
    }

    @Override
    protected void impact(ServerLevel world, HitResult hit) {
        this.tellThrower(hit);
        this.discard();
    }

    /** The mob that threw it does what its spell does there, as long as it is still there. */
    protected void tellThrower(HitResult hit) {
        if (this.getOwner() instanceof UndergroundMobEntity thrower) {
            thrower.landed(this, hit.getLocation(), hit instanceof EntityHitResult struck && struck.getEntity() instanceof Player player ? player : null);
        }
    }
}
