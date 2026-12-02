package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ProjectileArc;
import com.dofuscraft.entity.SlobberEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * Spits slobber at the attack target (see SlobberEntity): rears its head for a moment, turning to face the target,
 * then spits at {@code releaseTick}, aiming at the feet of the target where it stands then. The slobber flies slowly
 * enough for a player stepping aside to dodge it. The spell costs its action points as it starts ({@link #canStart}
 * tells if it has enough). Stops after {@code duration} ticks.
 */
public class SpitBehavior extends Behavior {
    private final int duration;
    private final int releaseTick;
    private final Spell spell;
    // the green slobber of the black gobbly, or the orange one of the white gobbly
    private final boolean green;
    // where the slobber leaves from, the mouth: in blocks in front of its feet and above the ground
    private double forward = 0.5;
    private double height = 0.5;
    private float turnSpeed = 20;
    // flight time: base + ticks per block of distance
    private int flightBase = 10;
    private double flightPerBlock = 1;

    private int ticks;

    public SpitBehavior(int duration, int releaseTick, Spell spell, boolean green) {
        this.duration = duration;
        this.releaseTick = releaseTick;
        this.spell = spell;
        this.green = green;
    }

    /** Whether the mob has the action points to spit. */
    public boolean canStart(DofusMobEntity entity) {
        return ActionPoints.canAfford(entity, this.spell.actionPoints());
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.ticks = 0;
        entity.getNavigation().stop();
        ActionPoints.spend(entity, this.spell.actionPoints());
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);
        this.ticks++;

        LivingEntity target = entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity living
                && living.isAlive() ? living : null;
        if (target != null && this.ticks <= this.releaseTick) {
            float wanted = DofusMobEntity.yawTowards(entity.position(), target.position());
            entity.setFacing(Mth.approachDegrees(entity.getYRot(), wanted, this.turnSpeed));
        }
        if (this.ticks == this.releaseTick && target != null) {
            this.spit(entity, target);
        }
        if (this.ticks >= this.duration) {
            this.stop(entity);
        }
    }

    private void spit(DofusMobEntity entity, LivingEntity target) {
        Vec3 from = entity.position().add(Vec3.directionFromRotation(0, entity.getYRot()).scale(this.forward)).add(0, this.height, 0);
        Vec3 to = target.position().add(0, 0.1, 0);
        double distance = Math.hypot(to.x - from.x, to.z - from.z);
        var slobber = new SlobberEntity(entity.level(), entity, from, this.green);
        ProjectileArc.launch(slobber, SlobberEntity.launchVelocity(from, to, (int) Math.round(this.flightBase + distance * this.flightPerBlock)));
    }

    /** Where the slobber leaves from, in blocks in front of its feet and above the ground. */
    public SpitBehavior releasePoint(double forward, double height) {
        this.forward = forward;
        this.height = height;
        return this;
    }

    /** Ticks the slobber flies: base + this many per block to its target. */
    public SpitBehavior flight(int base, double perBlock) {
        this.flightBase = base;
        this.flightPerBlock = perBlock;
        return this;
    }
}
