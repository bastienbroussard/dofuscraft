package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.PushDamage;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.phys.Vec3;

import java.util.List;
import java.util.function.BiConsumer;

/**
 * A bite that can be dodged: the mob opens its mouth while it keeps going towards its target ({@link #advance}, or
 * stands and turns towards it), then snaps it shut at {@code biteTick}. Only what is still in front of it and within
 * {@link #reach} then is bitten, by its spell: a target that ran away fast enough in the meantime is missed. It stands
 * still after that, until it stops after {@code duration} ticks. The spell costs its action points as it starts
 * ({@link #canStart} tells if it has enough).
 */
public class BiteBehavior extends Behavior {
    // the path to a moving target is worked out again this often
    private static final int REPATH_INTERVAL = 4;
    // degrees per tick when it stands while opening its mouth
    private static final float TURN_SPEED = 15;

    private final int duration;
    private final int biteTick;
    private double advanceSpeed = 0;
    private double reach = 1;
    // half of the angle in front of it that it bites, in degrees
    private float halfAngle = 60;
    // its lines of damage, the first giving its cost and its critical chance
    private List<Spell> spells = List.of(Spell.GOBBALL_BITE);
    private double knockback = 0.4;
    // how many cells the spell pushes back in Dofus, hurting what it throws against an obstacle: none for most
    private double pushCells = 0;
    private BiConsumer<DofusMobEntity, Boolean> onBiteCallback;
    private HitCallback onHitCallback;

    private int ticks;

    public BiteBehavior(int duration, int biteTick) {
        this.duration = duration;
        this.biteTick = biteTick;
    }

    /**
     * Keeps going towards its target while it opens its mouth, at this share of its running speed (see
     * MovementPoints#gait).
     */
    public BiteBehavior advance(double speed) {
        this.advanceSpeed = speed;
        return this;
    }

    /** Bites what is at most this many blocks from its box, horizontally, and within this angle each side of its face. */
    public BiteBehavior reach(double reach, float halfAngle) {
        this.reach = reach;
        this.halfAngle = halfAngle;
        return this;
    }

    /** What the bite does, with the characteristics of the mob, and how far it pushes back. */
    public BiteBehavior spell(Spell spell, double knockback) {
        return this.spells(List.of(spell), knockback);
    }

    /**
     * A bite of several lines of damage, each of its element, in a single hit (see SpellDamage#cast): the first gives
     * its cost and its critical chance, the others cost nothing.
     */
    public BiteBehavior spells(List<Spell> spells, double knockback) {
        this.spells = List.copyOf(spells);
        this.knockback = knockback;
        return this;
    }

    /** Whether the mob has the action points to bite. */
    public boolean canStart(DofusMobEntity entity) {
        return ActionPoints.canAfford(entity, this.spells.getFirst().actionPoints());
    }

    /** Called when the mouth snaps shut, with whether it bit its target. */
    public BiteBehavior onBite(BiConsumer<DofusMobEntity, Boolean> callback) {
        this.onBiteCallback = callback;
        return this;
    }

    /** The spell pushes back that many cells in Dofus: what it throws against an obstacle is hurt, see PushDamage. */
    public BiteBehavior pushes(double cells) {
        this.pushCells = cells;
        return this;
    }

    /** Called when it bites its target, after the damage and the push: what else the bite does to it. */
    public BiteBehavior onHit(HitCallback callback) {
        this.onHitCallback = callback;
        return this;
    }

    /** What else a bite does to its target, knowing the hit (critical or not, its damage). */
    @FunctionalInterface
    public interface HitCallback {
        void accept(DofusMobEntity entity, LivingEntity target, SpellDamage.Hit hit);
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.ticks = 0;
        ActionPoints.spend(entity, this.spells.getFirst().actionPoints());
        if (this.advanceSpeed <= 0) {
            entity.getNavigation().stop();
        }
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);
        this.ticks++;

        LivingEntity target = entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity living
                && living.isAlive() ? living : null;
        if (target != null && this.ticks < this.biteTick) {
            entity.getLookControl().setLookAt(target);
            if (this.advanceSpeed > 0) {
                if (this.ticks % REPATH_INTERVAL == 1 || entity.getNavigation().isDone()) {
                    entity.getNavigation().moveTo(target, MovementPoints.gait(this.advanceSpeed));
                }
            } else {
                float wanted = DofusMobEntity.yawTowards(entity.position(), target.position());
                entity.setFacing(Mth.approachDegrees(entity.getYRot(), wanted, TURN_SPEED));
            }
        }
        if (this.ticks == this.biteTick) {
            entity.getNavigation().stop();
            boolean bitten = target != null && this.canBite(entity, target);
            if (bitten) {
                this.bite(entity, target);
            }
            if (this.onBiteCallback != null) {
                this.onBiteCallback.accept(entity, bitten);
            }
        }
        if (this.ticks >= this.duration) {
            this.stop(entity);
        }
    }

    private boolean canBite(DofusMobEntity entity, LivingEntity target) {
        if (ChaseBehavior.gap(entity, target) > this.reach
                || Math.abs(target.getY() - entity.getY()) > entity.getBbHeight() + 0.5 * entity.getScale()) {
            return false;
        }
        float toTarget = DofusMobEntity.yawTowards(entity.position(), target.position());
        return Math.abs(Mth.wrapDegrees(toTarget - entity.getYRot())) <= this.halfAngle;
    }

    private void bite(DofusMobEntity entity, LivingEntity target) {
        SpellDamage.Hit hit = SpellDamage.cast(entity, target, this.spells, entity.damageSources().mobAttack(entity));
        // pushed back where the bite comes from, replacing the small knockback of the damage
        Vec3 away = new Vec3(target.getX() - entity.getX(), 0, target.getZ() - entity.getZ());
        away = away.lengthSqr() > 1e-4 ? away.normalize() : Vec3.directionFromRotation(0, entity.getYRot());
        // as far at the size of the mob: a tiny one pushes a tiny player as far in cells
        double strength = (1 - Mth.clamp(target.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1)) * this.knockback
                * entity.getScale();
        if (strength > 0) {
            target.setDeltaMovement(away.x * strength, Math.max(target.getDeltaMovement().y, 0.2 * strength), away.z * strength);
            target.needsSync = true;
            PushDamage.thrown(target, entity, this.pushCells);
        }
        if (this.onHitCallback != null) {
            this.onHitCallback.accept(entity, target, hit);
        }
    }
}
