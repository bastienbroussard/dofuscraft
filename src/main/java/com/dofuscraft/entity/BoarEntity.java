package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChargeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.PrepareChargeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Sanglier of Dofus 3 (monster 104). Its tusks throw its target back 4 cells (Perce-vessie: Neutral damage, and the
 * push damage of what he is thrown against, see PushDamage): mind the trees behind. From further away it presses itself
 * to the ground, shivering, then charges for 6 seconds (Charge Forcée: 4 movement points more): straight on, sliding
 * sideways a little after its target; when it misses, it brakes, turns around and comes again, until it hits (its tusks
 * then) or runs into something, dazed for 2 seconds. Resists Earth, weak to Fire.
 */
public class BoarEntity extends ForestMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3168, 170, 5, 88, 88, 88, 88, 66, 6, 16, -14, 0, 6, -1, 0),
            new MobGrade(24, 3552, 190, 5, 96, 96, 96, 96, 72, 7, 17, -13, 0, 7, -2, 0),
            new MobGrade(26, 3952, 220, 5, 104, 104, 104, 104, 78, 8, 18, -12, 0, 8, -2, 0),
            new MobGrade(28, 4368, 250, 5, 112, 112, 112, 112, 84, 9, 19, -11, 0, 9, -2, 0),
            new MobGrade(30, 4800, 280, 5, 120, 120, 120, 120, 90, 10, 20, -10, 0, 10, -2, 0));
    public static final int MOVEMENT_POINTS = 3;
    private static final int PUSH_DAMAGE = 10;

    private static final double CHASE_SPEED = 1;
    // Perce-vessie: animation.model.attack (tools/models/boar.py) lunges and tosses its tusks up at 0.5 s, on the server 2
    // ticks later, on what is still in front of it, pushed back 4 cells
    private static final double TUSKS_START_DISTANCE = 0.8;
    private static final int TUSKS_TICKS = 26;
    private static final int TUSKS_TICK = 12;
    private static final double TUSKS_REACH = 1.5;
    private static final int PUSH_CELLS = 4;
    // Charge Forcée: animation.model.charge_up presses itself down, shivering, springs up and scrapes the ground, then
    // animation.model.charge while it runs
    private static final String CHARGE_UP_TRIGGER = "charge_up";
    private static final RawAnimation CHARGE_UP_ANIM = RawAnimation.begin().thenPlay("animation.model.charge_up");
    private static final RawAnimation CHARGE_ANIM = RawAnimation.begin().thenLoop("animation.model.charge");
    private static final double MIN_CHARGE_DISTANCE = 4.5;
    private static final double MAX_CHARGE_DISTANCE = 16;
    private static final int CHARGE_UP_TICKS = 32;
    private static final int CHARGE_UP_RELEASE_TICK = 14;
    private static final int CHARGE_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final int CHARGE_POINTS = 4;
    private static final int CHARGE_CRITICAL_POINTS = 6;
    // a turn of charges, each run this long at most, going on a while past its target; a moment to turn around between
    // two. Its speed is the one of its movement points, 8.4 blocks per second with 7; it slides sideways at 3.2 at most
    private static final int CHARGE_TICKS = Spell.TURN_TICKS;
    private static final int RUN_MAX_TICKS = 45;
    private static final int OVERSHOOT_TICKS = 8;
    private static final int TURN_BACK_TICKS = 14;
    private static final double CHARGE_SIDE_SPEED = 0.16;
    private static final double MIN_CHARGE_SPEED = 0.2;
    private static final double MAX_CHARGE_SPEED = 0.55;
    // dazed after running into something
    private static final int STUN_TICKS = 40;

    private long chargeEnd;
    private boolean chargeHit;

    public BoarEntity(EntityType<? extends BoarEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createForestAttributes(GRADES, MOVEMENT_POINTS, 0)
                .add(Characteristic.PUSH_DAMAGE.getAttribute(), PUSH_DAMAGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        BiteBehavior tusks = strike(TUSKS_TICKS, TUSKS_TICK, Spell.BOAR_BLADDER_BURSTER, TUSKS_REACH, 0,
                DofusSoundEventRegistry.BOAR_TUSKS, DofusSoundEventRegistry.BOAR_ATTACK_VOICE,
                (entity, target, hit) -> ((BoarEntity) entity).tusksHit(target, target.position().subtract(entity.position())));
        ChargeBehavior charge = new ChargeBehavior();
        charge.sideSpeed(CHARGE_SIDE_SPEED)
                .maxDuration(RUN_MAX_TICKS)
                .overshoot(OVERSHOOT_TICKS)
                .spell(Spell.BOAR_BLADDER_BURSTER)
                .knockback(0, 0)
                .onHit((entity, victim) -> ((BoarEntity) entity).chargeHit(victim))
                .onBump(entity -> {
                    playSound(entity, SoundEvents.GOAT_RAM_IMPACT, 1.5f, 0.9f);
                    playSound(entity, DofusSoundEventRegistry.BOAR_HURT_VOICE, 1f, 1f);
                    ((BoarEntity) entity).endCharge();
                    setState(entity, EntityState.STUNNED);
                })
                .onStart(entity -> charge.speed(((BoarEntity) entity).chargeSpeed()))
                .onStop(entity -> ((BoarEntity) entity).afterRun());
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(TUSKS_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, BoarEntity::choose))),
                Pair.of(EntityState.ATTACKING, tusks),
                Pair.of(EntityState.PREPARING_CHARGE, new PrepareChargeBehavior(CHARGE_UP_TICKS)
                        .onStart(entity -> ((BoarEntity) entity).chargeUp())
                        .onStop(entity -> ((BoarEntity) entity).startCharge())),
                Pair.of(EntityState.CHARGING, charge),
                // braking, turning around for another run
                Pair.of(EntityState.WAITING, new PrepareChargeBehavior(TURN_BACK_TICKS)
                        .onStart(entity -> ((BoarEntity) entity).skid())
                        .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null ? EntityState.CHARGING : EntityState.IDLING))),
                Pair.of(EntityState.STUNNED, new WaitBehavior(STUN_TICKS).onStop(FieldPlantEntity::backToTarget))
        );
    }

    /** Its tusks on a target close to it; else its charge, in range, in sight. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (ChaseBehavior.gap(entity, target) <= TUSKS_START_DISTANCE
                && ActionPoints.canAfford(entity, Spell.BOAR_BLADDER_BURSTER.actionPoints())) {
            return EntityState.ATTACKING;
        }
        if (isCastReady(entity, Spell.BOAR_FORCED_CHARGE) && Math.abs(target.getY() - entity.getY()) < 2
                && canCastAt(entity, target, MIN_CHARGE_DISTANCE, MAX_CHARGE_DISTANCE)) {
            return EntityState.PREPARING_CHARGE;
        }
        return null;
    }

    /** Perce-vessie struck it: thrown that way, the stars of the blow too. */
    private void tusksHit(LivingEntity victim, Vec3 direction) {
        playSound(this, DofusSoundEventRegistry.BOAR_TUSKS_IMPACT, 1f, 1f);
        this.playEffect(DofusEntityRegistry.TUSK_BLOW, victim.position().add(0, victim.getBbHeight() * 0.5, 0));
        if (victim instanceof Player player) {
            this.pushBack(player, direction, PUSH_CELLS);
        }
    }

    // --- Charge Forcée ----------------------------------------------------------------------------------------------

    private void chargeUp() {
        ActionPoints.spend(this, Spell.BOAR_FORCED_CHARGE.actionPoints());
        this.cooldown(Spell.BOAR_FORCED_CHARGE, CHARGE_COOLDOWN);
        this.triggerAnim(ATTACK_CONTROLLER, CHARGE_UP_TRIGGER);
        playSound(this, DofusSoundEventRegistry.BOAR_CHARGE, 1.2f, 1f);
        this.setDelayedEvent(CHARGE_UP_RELEASE_TICK, () -> {
            if (this.isAlive() && this.entityData.get(STATE) == EntityState.PREPARING_CHARGE) {
                this.playEffect(DofusEntityRegistry.RAGE_RING, this.position());
                playSound(this, DofusSoundEventRegistry.BOAR_ATTACK_VOICE, 1f, 0.9f);
            }
        });
    }

    private void startCharge() {
        if (this.getValidAttackTarget() == null) {
            setState(this, EntityState.IDLING);
            return;
        }
        int points = this.rollCritical(Spell.BOAR_FORCED_CHARGE) ? CHARGE_CRITICAL_POINTS : CHARGE_POINTS;
        this.addEffect(new MobEffectInstance(DofusEffectRegistry.MOVEMENT_POINTS_BOOST, CHARGE_TICKS, points - 1), this);
        this.chargeEnd = this.level().getGameTime() + CHARGE_TICKS;
        this.chargeHit = false;
        setState(this, EntityState.CHARGING);
    }

    // as fast as its movement points make it run, in blocks per tick: the points taken off slow it down
    private double chargeSpeed() {
        double points = this.getAttributeValue(Characteristic.MOVEMENT_POINTS.getAttribute()) - MovementPoints.locked(this);
        return Mth.clamp(points * MovementPoints.MOB_BLOCKS_PER_SECOND / 20, MIN_CHARGE_SPEED, MAX_CHARGE_SPEED);
    }

    /**
     * Its charge hit: Perce-vessie, ahead of it and a little aside, which costs it its action points too, what it has
     * left of them: no blow of its tusks right after.
     */
    private void chargeHit(LivingEntity victim) {
        Vec3 away = victim.position().subtract(this.position()).multiply(1, 0, 1);
        this.tusksHit(victim, Vec3.directionFromRotation(0, this.getYRot()).add(away.normalize().scale(0.5)));
        ActionPoints.spend(this, Math.min(Spell.BOAR_BLADDER_BURSTER.actionPoints(), ActionPoints.available(this)));
        if (victim instanceof Player player) {
            this.chargeHit = true;
            this.engage(player);
        }
    }

    /** Missed: it turns around for another run as long as it lasts. */
    private void afterRun() {
        if (!this.chargeHit && this.getValidAttackTarget() != null && this.level().getGameTime() < this.chargeEnd) {
            setState(this, EntityState.WAITING);
            return;
        }
        this.endCharge();
        act(this, BoarEntity::choose);
    }

    private void endCharge() {
        this.chargeEnd = 0;
        this.removeEffect(DofusEffectRegistry.MOVEMENT_POINTS_BOOST);
    }

    /** The ground thrown up ahead of its hooves as it brakes. */
    private void skid() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        BlockState ground = world.getBlockState(BlockPos.containing(this.getX(), this.getY() - 0.2, this.getZ()));
        if (ground.getRenderShape() != RenderShape.INVISIBLE) {
            Vec3 at = this.ahead(this.getBbWidth() / 2);
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), at.x, at.y + 0.1, at.z, 16, 0.4, 0.05, 0.4, 0.15);
        }
        playSound(this, DofusSoundEventRegistry.BOAR_HURT_VOICE, 0.6f, 1.1f);
    }

    @Override
    public void tick() {
        super.tick();
        EntityState state = this.entityData.get(STATE);
        if (state == EntityState.CHARGING || state == EntityState.WAITING) {
            this.setYBodyRot(this.getYRot());
            this.setYHeadRot(this.getYRot());
        }
        // stars going round its head while dazed
        if (state == EntityState.STUNNED && this.tickCount % 2 == 0 && this.level() instanceof ServerLevel world) {
            double angle = this.tickCount * 0.4;
            Vec3 head = this.ahead(0.4);
            world.sendParticles(ParticleTypes.CRIT, head.x + Math.cos(angle) * 0.5, this.getY() + this.getBbHeight() + 0.35,
                    head.z + Math.sin(angle) * 0.5, 1, 0, 0, 0, 0);
        }
    }

    // --- animations -------------------------------------------------------------------------------------------------

    @Override
    protected RawAnimation runAnimation() {
        return this.entityData.get(STATE) == EntityState.CHARGING ? CHARGE_ANIM : super.runAnimation();
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(CHARGE_UP_TRIGGER, CHARGE_UP_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.BOAR_RUN : DofusSoundEventRegistry.BOAR_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.BOAR_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.BOAR_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.BOAR_DEATH;
    }
}
