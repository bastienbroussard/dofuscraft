package com.dofuscraft.entity;

import com.dofuscraft.entity.spell.ForestSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * What the animals of the forest throw at where their target stands as they let go, never after it: a player stepping
 * aside is missed.
 * <ul>
 * <li>the flaming quill of the prespic (Moquerie): straight and fast, on past its target until something stops it;</li>
 * <li>the acorn the squirrol bats with its tail (Taie de Gland): lobbed, over what stands in between.</li>
 * </ul>
 * Their models are made by tools/models/forest_spell_fx.py. Flown by the clients from the packet spawning them (see
 * ProjectileArc#launch), never saved.
 */
public class ForestProjectileEntity extends Projectile implements GeoEntity {
    private static final float QUILL_GRAVITY = 0.005f;
    private static final double QUILL_SPEED = 0.85;
    // how far the quill flies, in ticks: 14 blocks
    private static final int QUILL_MAX_AGE = 17;
    private static final float ACORN_GRAVITY = 0.06f;
    private static final int ACORN_FLIGHT_TICKS = 8;
    private static final double ACORN_FLIGHT_TICKS_PER_BLOCK = 1.1;
    private static final int ACORN_MAX_AGE = 80;
    // the part of its speed it keeps every tick, like the thrown things of Minecraft (see ProjectileArc)
    private static final double DRAG = 0.99;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.model.idle");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public ForestProjectileEntity(EntityType<? extends ForestProjectileEntity> type, Level level) {
        super(type, level);
    }

    /** The quill of the prespic, from its tail to the middle of its target where it stands now. */
    static void shootQuill(PrespicEntity prespic, Vec3 from, LivingEntity target) {
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.5, 0);
        int ticks = Math.max(1, (int) Math.round(from.distanceTo(to) / QUILL_SPEED));
        launch(DofusEntityRegistry.PRESPIC_QUILL, prespic, from, ProjectileArc.launchVelocity(from, to, ticks, QUILL_GRAVITY));
    }

    /** The acorn of the squirrol, in an arc to the chest of its target where it stands now. */
    static void batAcorn(SquirrolEntity squirrol, Vec3 from, LivingEntity target) {
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.4, 0);
        int ticks = (int) Math.round(ACORN_FLIGHT_TICKS + from.distanceTo(to) * ACORN_FLIGHT_TICKS_PER_BLOCK);
        launch(DofusEntityRegistry.ACORN, squirrol, from, ProjectileArc.launchVelocity(from, to, ticks, ACORN_GRAVITY));
    }

    private static void launch(EntityType<ForestProjectileEntity> type, LivingEntity thrower, Vec3 from, Vec3 velocity) {
        ForestProjectileEntity projectile = new ForestProjectileEntity(type, thrower.level());
        projectile.setPos(from);
        projectile.setOwner(thrower);
        projectile.face(velocity);
        ProjectileArc.launch(projectile, velocity);
    }

    private boolean isQuill() {
        return this.getType() == DofusEntityRegistry.PRESPIC_QUILL;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
    }

    @Override
    protected double getDefaultGravity() {
        return this.isQuill() ? QUILL_GRAVITY : ACORN_GRAVITY;
    }

    @Override
    public void tick() {
        // like ThrowableProjectile#tick: its speed loses the gravity and the drag, then it goes as far, stopped by what
        // it hits on its way
        this.applyGravity();
        this.setDeltaMovement(this.getDeltaMovement().scale(DRAG));
        HitResult hit = ProjectileUtil.getHitResultOnMoveVector(this, this::canHitEntity);
        this.setPos(hit.getType() != HitResult.Type.MISS ? hit.getLocation() : this.position().add(this.getDeltaMovement()));
        this.applyEffectsFromBlocks();
        super.tick();
        if (hit.getType() != HitResult.Type.MISS && this.isAlive()) {
            this.hitTargetOrDeflectSelf(hit);
        }
        // its point ahead, as it flies (GeckoLib turns the model by its yaw, its renderer by its pitch)
        this.face(this.getDeltaMovement());
        if (this.level().isClientSide()) {
            if (this.isQuill()) {
                this.level().addParticle(this.random.nextInt(3) == 0 ? ParticleTypes.SMOKE : ParticleTypes.SMALL_FLAME, this.getX(), this.getY(),
                        this.getZ(), 0, 0.01, 0);
            }
        } else if (this.tickCount > (this.isQuill() ? QUILL_MAX_AGE : ACORN_MAX_AGE)) {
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
    public boolean shouldRenderAtSqrDistance(double distance) {
        return distance < 64 * 64;
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        // only the players: it flies through the other mobs
        return super.canHitEntity(entity) && entity instanceof Player player && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player);
    }

    @Override
    protected void onHitEntity(EntityHitResult hitResult) {
        super.onHitEntity(hitResult);
        if (this.level().isClientSide() || !(hitResult.getEntity() instanceof Player player)) {
            return;
        }
        if (this.getOwner() instanceof PrespicEntity prespic) {
            prespic.quillHit(player);
        } else if (this.getOwner() instanceof SquirrolEntity squirrol) {
            squirrol.acornHit(player);
        }
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (!(this.level() instanceof ServerLevel world) || this.isRemoved()) {
            return;
        }
        Vec3 at = hitResult.getLocation();
        boolean quill = this.isQuill();
        ForestSpellFxEntity.play(world, quill ? DofusEntityRegistry.MOCKERY_BURST : DofusEntityRegistry.ACORN_IMPACT, at, this.getYRot());
        if (quill) {
            world.sendParticles(ParticleTypes.SMALL_FLAME, at.x, at.y, at.z, 8, 0.15, 0.15, 0.15, 0.03);
        }
        world.playSound(null, at.x, at.y, at.z, quill ? DofusSoundEventRegistry.PRESPIC_MOCKERY_IMPACT : DofusSoundEventRegistry.SQUIRROL_ACORN_IMPACT,
                SoundSource.HOSTILE, 0.9f, 0.95f + 0.1f * this.random.nextFloat());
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
