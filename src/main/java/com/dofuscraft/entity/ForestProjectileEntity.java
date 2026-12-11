package com.dofuscraft.entity;

import com.dofuscraft.entity.spell.ForestSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * What the animals of the forest throw (see MobProjectileEntity):
 * <ul>
 * <li>the flaming quill of the prespic (Moquerie): straight and fast, on past its target until something stops it;</li>
 * <li>the acorn the squirrol bats with its tail (Taie de Gland): lobbed, over what stands in between.</li>
 * </ul>
 * Their models are made by tools/models/forest_spell_fx.py.
 */
public class ForestProjectileEntity extends MobProjectileEntity {
    private static final float QUILL_GRAVITY = 0.005f;
    private static final double QUILL_SPEED = 0.85;
    // how far the quill flies, in ticks: 10 blocks
    private static final int QUILL_MAX_AGE = 12;
    private static final float ACORN_GRAVITY = 0.06f;
    private static final int ACORN_FLIGHT_TICKS = 8;
    private static final double ACORN_FLIGHT_TICKS_PER_BLOCK = 1.1;
    private static final int ACORN_MAX_AGE = 80;

    public ForestProjectileEntity(EntityType<? extends ForestProjectileEntity> type, Level level) {
        super(type, level);
    }

    /** The quill of the prespic, from its tail to the middle of its target where it stands now. */
    static void shootQuill(PrespicEntity prespic, Vec3 from, LivingEntity target) {
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.5, 0);
        int ticks = Math.max(1, (int) Math.round(from.distanceTo(to) / QUILL_SPEED));
        launch(new ForestProjectileEntity(DofusEntityRegistry.PRESPIC_QUILL, prespic.level()), prespic, from,
                ProjectileArc.launchVelocity(from, to, ticks, QUILL_GRAVITY));
    }

    /** The acorn of the squirrol, in an arc to the chest of its target where it stands now. */
    static void batAcorn(SquirrolEntity squirrol, Vec3 from, LivingEntity target) {
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.4, 0);
        int ticks = (int) Math.round(ACORN_FLIGHT_TICKS + from.distanceTo(to) * ACORN_FLIGHT_TICKS_PER_BLOCK);
        launch(new ForestProjectileEntity(DofusEntityRegistry.ACORN, squirrol.level()), squirrol, from,
                ProjectileArc.launchVelocity(from, to, ticks, ACORN_GRAVITY));
    }

    private boolean isQuill() {
        return this.getType() == DofusEntityRegistry.PRESPIC_QUILL;
    }

    @Override
    protected double getDefaultGravity() {
        return this.isQuill() ? QUILL_GRAVITY : ACORN_GRAVITY;
    }

    @Override
    protected int maxAge() {
        return this.isQuill() ? QUILL_MAX_AGE : ACORN_MAX_AGE;
    }

    @Override
    protected void trail() {
        if (this.isQuill()) {
            this.level().addParticle(this.random.nextInt(3) == 0 ? ParticleTypes.SMOKE : ParticleTypes.SMALL_FLAME, this.getX(), this.getY(),
                    this.getZ(), 0, 0.01, 0);
        }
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
    protected void impact(ServerLevel world, HitResult hit) {
        Vec3 at = hit.getLocation();
        boolean quill = this.isQuill();
        ForestSpellFxEntity.play(world, quill ? DofusEntityRegistry.MOCKERY_BURST : DofusEntityRegistry.ACORN_IMPACT, at, this.getYRot());
        if (quill) {
            world.sendParticles(ParticleTypes.SMALL_FLAME, at.x, at.y, at.z, 8, 0.15, 0.15, 0.15, 0.03);
        }
        world.playSound(null, at.x, at.y, at.z, quill ? DofusSoundEventRegistry.PRESPIC_MOCKERY_IMPACT : DofusSoundEventRegistry.SQUIRROL_ACORN_IMPACT,
                SoundSource.HOSTILE, 0.9f, 0.95f + 0.1f * this.random.nextFloat());
        this.discard();
    }
}
