package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Poisons;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Pyrasite of Dofus 3 (monster 3941), a Vilinsekt: a louse carrying a big match on its shoulder. It comes at its
 * target, strikes its match and blows the flame on the 2 cells in front of it (Souffle Brûlant, once a turn: Fire
 * damage, then a burn at the start of the next 2 turns of the players hit, see Poisons#burn), and every 3 turns cries
 * out to its allies (Cri de l'Insecte Ardent: +2 movement points and +50 Power for a turn to every mob of its fight).
 */
public class PyrasiteEntity extends VilinsektEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(32, 5248, 280, 6, 128, 128, 128, 128, 96, -13, 0, 12, -28, 0, -2, 0),
            new MobGrade(34, 5712, 310, 6, 136, 136, 136, 136, 102, -11, 0, 14, -26, 0, -3, 0),
            new MobGrade(36, 6192, 340, 6, 144, 144, 144, 144, 108, -9, 0, 16, -24, 0, -3, 0),
            new MobGrade(38, 6688, 370, 6, 152, 152, 152, 152, 114, -7, 0, 18, -22, 0, -3, 0),
            new MobGrade(40, 7200, 400, 6, 160, 160, 160, 160, 120, -5, 0, 20, -20, 0, -3, 0));
    public static final int MOVEMENT_POINTS = 3;
    private static final int DODGE = 30;

    private static final double CHASE_SPEED = 1;
    // Souffle Brûlant, at its feet, once a turn: animation.model.attack (tools/models/pyrasite.py) strikes its match,
    // then blows at 0.75 s, on the server 2 ticks later, on a cone of 2 cells in front of it
    private static final double BLOW_START_DISTANCE = cells(0.6);
    private static final double BLOW_LENGTH = cells(2);
    private static final double BLOW_HALF_ANGLE = 40;
    private static final int BLOW_TICKS = 30;
    private static final int BLOW_RELEASE_TICK = 17;
    // Cri de l'Insecte Ardent, every 3 turns: animation.model.cast cries out at 0.4 s, to its allies of its fight
    private static final int CRY_TICKS = 20;
    private static final int CRY_RELEASE_TICK = 10;
    private static final int CRY_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final double CRY_RADIUS = cells(20);

    public PyrasiteEntity(EntityType<? extends PyrasiteEntity> entityType, Level world) {
        super(entityType, world);
        // the lit head of its match in front of its mouth as it blows (tools/models/pyrasite.py)
        this.mouthDistance = 0.77 * SCALE;
        this.mouthHeight = 0.56 * SCALE;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createVilinsektAttributes(GRADES, MOVEMENT_POINTS, DODGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior blow = castAt(BLOW_TICKS, BLOW_RELEASE_TICK, Spell.PYRASITE_BURNING_BLOW, ATTACK_TRIGGER,
                ONCE_A_TURN_TICKS, DofusSoundEventRegistry.PYRASITE_BURNING_BLOW,
                (PyrasiteEntity pyrasite, LivingEntity target) -> pyrasite.burningBlow());
        CastAtTargetBehavior cry = castAt(CRY_TICKS, CRY_RELEASE_TICK, Spell.PYRASITE_INSECT_CRY, CAST_TRIGGER,
                CRY_COOLDOWN, DofusSoundEventRegistry.PYRASITE_INSECT_CRY,
                (PyrasiteEntity pyrasite, LivingEntity target) -> pyrasite.insectCry());
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(BLOW_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, PyrasiteEntity::choose))),
                Pair.of(EntityState.ATTACKING, blow),
                Pair.of(EntityState.CASTING, cry)
        );
    }

    /** Its cry when it can; else its flame on a target at its feet. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.PYRASITE_INSECT_CRY)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.PYRASITE_BURNING_BLOW) && ChaseBehavior.gap(entity, target) <= BLOW_START_DISTANCE) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Souffle Brûlant: the flame of its match blown on the cone in front of it, burning the players in it. */
    private void burningBlow() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 mouth = this.mouth();
        for (int k = 0; k < 18; k++) {
            float yaw = this.getYRot() + (this.random.nextFloat() * 2 - 1) * (float) BLOW_HALF_ANGLE;
            Vec3 direction = Vec3.directionFromRotation(-5 + this.random.nextFloat() * 10, yaw);
            world.sendParticles(k % 3 == 0 ? ParticleTypes.SMOKE : ParticleTypes.FLAME, mouth.x, mouth.y, mouth.z, 0,
                    direction.x, direction.y, direction.z, 0.12 + this.random.nextFloat() * 0.08);
        }
        Vec3 facing = Vec3.directionFromRotation(0, this.getYRot());
        for (Player player : this.playersAround(this.position(), BLOW_LENGTH + this.getBbWidth() / 2)) {
            Vec3 toward = new Vec3(player.getX() - this.getX(), 0, player.getZ() - this.getZ());
            double angle = toward.lengthSqr() < 1.0E-8 ? 0
                    : Math.toDegrees(Math.acos(Mth.clamp(toward.normalize().dot(facing), -1, 1)));
            if (angle > BLOW_HALF_ANGLE) {
                continue;
            }
            SpellDamage.Hit hit = this.hit(player, Spell.PYRASITE_BURNING_BLOW);
            player.addEffect(Poisons.burn(this.rollValue(Spell.PYRASITE_BURN, hit.critical())), this);
        }
    }

    /** Cri de l'Insecte Ardent: every mob of its fight around it, itself included, faster and stronger for a turn. */
    private void insectCry() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        boolean critical = this.rollCritical(Spell.PYRASITE_INSECT_CRY);
        for (DofusMobEntity ally : this.alliesAround(CRY_RADIUS)) {
            if (ally != this && ally.getFight() != this.getFight()) {
                continue;
            }
            ally.addEffect(new MobEffectInstance(DofusEffectRegistry.MOVEMENT_POINTS_BOOST, Spell.TURN_TICKS, critical ? 2 : 1), this);
            ally.addEffect(new MobEffectInstance(DofusEffectRegistry.POWER_BOOST, Spell.TURN_TICKS, critical ? 2 : 1), this);
            world.sendParticles(ParticleTypes.FLAME, ally.getX(), ally.getY() + ally.getBbHeight(), ally.getZ(), 6,
                    ally.getBbWidth() / 2, ally.getBbHeight() / 4, ally.getBbWidth() / 2, 0.01);
        }
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.PYRASITE_DEATH;
    }
}
