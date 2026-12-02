package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ProjectileArc;
import com.dofuscraft.entity.RoyalGobballRockEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.spell.Spell;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * Digs the ground in front of it and throws what it dug out at the attack target, in an arc: turns to face the
 * target until it throws, earth flies while it digs, and the clod leaves at {@code releaseTick}. It looks like the
 * block it was dug from but nothing is taken from the ground. Stops after {@code duration} ticks.
 */
public class RockThrowBehavior extends Behavior {
    private final int duration;
    private final int releaseTick;
    private int digFrom;
    private int digTo;
    // where the clod leaves from and where the earth flies while digging, in blocks in front of the feet
    private double forward = 1.4;
    private double height = 1.2;
    private float turnSpeed = 12;
    // flight time: base + ticks per block of distance, longer for a higher arc when it can't see its target
    private int flightBase = 8;
    private double flightPerBlock = 1;
    private double hiddenTargetFlight = 1.35;
    // what the clod does to what it hits, and its size
    private Spell spell = Spell.ROYAL_GOBBALL_CLOD;
    private float rockScale = 1;

    private int ticks;

    public RockThrowBehavior(int duration, int releaseTick) {
        this.duration = duration;
        this.releaseTick = releaseTick;
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);

        this.ticks = 0;
        entity.getNavigation().stop();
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
        if (this.ticks >= this.digFrom && this.ticks < this.digTo && this.ticks % 2 == 0) {
            this.throwUpEarth(entity);
        }
        if (this.ticks == this.releaseTick && target != null) {
            this.throwRock(entity, target);
        }
        if (this.ticks >= this.duration) {
            this.stop(entity);
        }
    }

    private Vec3 front(DofusMobEntity entity, double up) {
        return entity.position().add(Vec3.directionFromRotation(0, entity.getYRot()).scale(this.forward)).add(0, up, 0);
    }

    private BlockState groundInFront(DofusMobEntity entity) {
        BlockPos pos = BlockPos.containing(this.front(entity, -0.5));
        return entity.level().getBlockState(pos);
    }

    private void throwUpEarth(DofusMobEntity entity) {
        BlockState ground = this.groundInFront(entity);
        if (ground.isAir() || !(entity.level() instanceof ServerLevel world)) {
            return;
        }
        Vec3 at = this.front(entity, 0.2);
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), at.x, at.y, at.z, 8, 0.4, 0.1, 0.4, 0.25);
    }

    /** What the clod looks like: the ground it was dug from, earth rather than grass, a rock on anything odd. */
    private BlockState dugOut(DofusMobEntity entity) {
        BlockState ground = this.groundInFront(entity);
        if (ground.is(Blocks.GRASS_BLOCK) || ground.is(Blocks.DIRT_PATH) || ground.is(Blocks.PODZOL) || ground.is(Blocks.MYCELIUM)) {
            return Blocks.DIRT.defaultBlockState();
        }
        boolean solid = ground.isSolidRender();
        if (solid && (ground.is(BlockTags.DIRT) || ground.is(BlockTags.BASE_STONE_OVERWORLD) || ground.is(BlockTags.SAND)
                || ground.is(Blocks.PACKED_MUD) || ground.is(Blocks.GRAVEL) || ground.is(Blocks.COBBLESTONE))) {
            return ground;
        }
        return Blocks.COARSE_DIRT.defaultBlockState();
    }

    private void throwRock(DofusMobEntity entity, LivingEntity target) {
        Vec3 from = this.front(entity, this.height);
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.4, 0);
        double distance = Math.hypot(to.x - from.x, to.z - from.z);
        double flight = this.flightBase + distance * this.flightPerBlock;
        if (!entity.hasLineOfSight(target)) {
            flight *= this.hiddenTargetFlight;
        }
        var rock = new RoyalGobballRockEntity(entity.level(), entity, from, this.dugOut(entity)).spell(this.spell).scale(this.rockScale);
        ProjectileArc.launch(rock, RoyalGobballRockEntity.launchVelocity(from, to, (int) Math.round(flight)));
    }

    /** Ticks during which earth flies from the ground in front of it. */
    public RockThrowBehavior digging(int fromTick, int toTick) {
        this.digFrom = fromTick;
        this.digTo = toTick;
        return this;
    }

    /** What the clod does to what it hits, with the characteristics of the mob: the one of the royal gobball by default. */
    public RockThrowBehavior spell(Spell spell) {
        this.spell = spell;
        return this;
    }

    /** The size of the clod compared to the one of the royal gobball, and of the area it hits. */
    public RockThrowBehavior rockScale(float scale) {
        this.rockScale = scale;
        return this;
    }

    /** Where the clod leaves from, in blocks in front of its feet and above the ground. */
    public RockThrowBehavior releasePoint(double forward, double height) {
        this.forward = forward;
        this.height = height;
        return this;
    }
}
