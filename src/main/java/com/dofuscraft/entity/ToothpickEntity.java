package com.dofuscraft.entity;

import com.dofuscraft.entity.spell.VilinsektSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * The toothpick shot by the roarcher with its paperclip bow (Tir de Cure-dent, its missile FX 3064, made by
 * tools/models/vilinsekt_spell_fx.py): it flies nearly straight to where its target stood, a player on the move
 * dodging it like the other projectiles of the mobs, and bursts into flames and smoke where it lands (FX 3065), Fire
 * damage to the player it hits. At the size of the tiny insects. Flown by the clients from the packet spawning it (see
 * ProjectileArc#launch), never saved.
 */
public class ToothpickEntity extends ThrowableProjectile implements GeoEntity {
    // a light arc: its gravity at the size of the insects
    public static final float GRAVITY = 0.01f * VilinsektEntity.SCALE;
    // its flight: this many ticks, plus this many per cell to its target
    private static final int FLIGHT_TICKS = 3;
    private static final double FLIGHT_TICKS_PER_CELL = 0.8;
    // in case it never lands
    private static final int MAX_AGE = 60;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.model.idle");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public ToothpickEntity(EntityType<? extends ToothpickEntity> type, Level level) {
        super(type, level);
    }

    private ToothpickEntity(Level level, LivingEntity shooter, Vec3 position) {
        super(DofusEntityRegistry.TOOTHPICK, position.x, position.y, position.z, level);
        this.setOwner(shooter);
    }

    /** Shot by the roarcher from its bow at where its target stands now, a cell being this many blocks. */
    public static void shoot(LivingEntity shooter, Vec3 from, LivingEntity target, double cell) {
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.5, 0);
        ToothpickEntity toothpick = new ToothpickEntity(shooter.level(), shooter, from);
        int ticks = (int) Math.round(FLIGHT_TICKS + from.distanceTo(to) / cell * FLIGHT_TICKS_PER_CELL);
        Vec3 velocity = ProjectileArc.launchVelocity(from, to, ticks, GRAVITY);
        toothpick.face(velocity);
        ProjectileArc.launch(toothpick, velocity);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
    }

    @Override
    protected double getDefaultGravity() {
        return GRAVITY;
    }

    @Override
    public void tick() {
        super.tick();
        // its point ahead, as it flies (GeckoLib turns the model by its yaw, its renderer by its pitch)
        this.face(this.getDeltaMovement());
        if (!this.level().isClientSide() && this.tickCount > MAX_AGE) {
            this.discard();
        }
    }

    private void face(Vec3 velocity) {
        if (velocity.lengthSqr() < 1.0E-10) {
            return;
        }
        this.setYRot(DofusMobEntity.yawOf(velocity));
        this.setXRot((float) -Math.toDegrees(Math.atan2(velocity.y, velocity.horizontalDistance())));
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        // only the players: it flies through the other mobs
        return super.canHitEntity(entity) && entity instanceof Player player && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player);
    }

    @Override
    protected void onHitEntity(EntityHitResult hitResult) {
        super.onHitEntity(hitResult);
        if (hitResult.getEntity() instanceof Player player && this.getOwner() instanceof RoarcherEntity roarcher) {
            roarcher.toothpickHit(player);
        }
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (!(this.level() instanceof ServerLevel world) || this.isRemoved()) {
            return;
        }
        Vec3 at = hitResult.getLocation();
        VilinsektSpellFxEntity.play(world, DofusEntityRegistry.TOOTHPICK_BURST, at, this.getYRot(), VilinsektEntity.SCALE);
        world.sendParticles(ParticleTypes.SMALL_FLAME, at.x, at.y, at.z, 6, 0.05, 0.05, 0.05, 0.02);
        world.playSound(null, at.x, at.y, at.z, SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 0.4f, 1.6f);
        this.discard();
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>("idle", state -> state.setAndContinue(IDLE)));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
