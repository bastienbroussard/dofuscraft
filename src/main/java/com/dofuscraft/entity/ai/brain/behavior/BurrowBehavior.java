package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.state.BlockState;

import java.util.function.Consumer;

/**
 * Dives into the ground and swims in it to its target, then comes out next to it: for {@code diveTicks} the mob dives
 * where it stands, turned to its target (its animation takes it under the ground), then it is hidden, out of reach,
 * and goes at its target under the ground, earth thrown up above it showing where it is, until it is close to it or
 * after {@code maxUnderTicks}; then it comes out ({@link #onEmerge}, its animation), and its spell takes effect at
 * {@code effectTick} of that ({@link #onEffect}). The spell costs its action points as it starts.
 */
public class BurrowBehavior extends Behavior {
    // the path to its moving target is worked out again this often
    private static final int REPATH_INTERVAL = 4;
    private static final float TURN_SPEED = 20;
    // how often it is heard going under the ground
    private static final int SOUND_INTERVAL = 6;

    private final int diveTicks;
    private final int maxUnderTicks;
    private final int emergeTicks;
    private final int effectTick;
    private final Spell spell;
    // at this share of its running speed under the ground (see MovementPoints#gait)
    private double speed = 1;
    // it comes out this close to its target, between their boxes
    private double emergeDistance = 1;
    private Consumer<DofusMobEntity> onEmergeCallback = entity -> { };
    private Consumer<DofusMobEntity> onEffectCallback = entity -> { };

    private Phase phase;
    private int ticks;

    private enum Phase {
        DIVING, UNDER, EMERGING
    }

    public BurrowBehavior(int diveTicks, int maxUnderTicks, int emergeTicks, int effectTick, Spell spell) {
        this.diveTicks = diveTicks;
        this.maxUnderTicks = maxUnderTicks;
        this.emergeTicks = emergeTicks;
        this.effectTick = effectTick;
        this.spell = spell;
    }

    /** Under the ground, it goes at this share of its running speed, and comes out this close to its target. */
    public BurrowBehavior under(double speed, double emergeDistance) {
        this.speed = speed;
        this.emergeDistance = emergeDistance;
        return this;
    }

    /** Called as it comes out of the ground, seen again. */
    public BurrowBehavior onEmerge(Consumer<DofusMobEntity> callback) {
        this.onEmergeCallback = callback;
        return this;
    }

    /** Called when its spell takes effect, out of the ground. */
    public BurrowBehavior onEffect(Consumer<DofusMobEntity> callback) {
        this.onEffectCallback = callback;
        return this;
    }

    /** Whether the mob has the action points for it, and stands on the ground, out of the water. */
    public boolean canStart(DofusMobEntity entity) {
        return ActionPoints.canAfford(entity, this.spell.actionPoints()) && entity.onGround() && !entity.isInWater();
    }

    /** Whether a mob is under the ground: hidden and out of reach. */
    public static boolean isHidden(DofusMobEntity entity) {
        return entity.isInvisible() && entity.isPermanentlyInvulnerable();
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.phase = Phase.DIVING;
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
        switch (this.phase) {
            case DIVING -> {
                if (target != null) {
                    float wanted = DofusMobEntity.yawTowards(entity.position(), target.position());
                    entity.setFacing(Mth.approachDegrees(entity.getYRot(), wanted, TURN_SPEED));
                }
                if (this.ticks >= this.diveTicks) {
                    hide(entity, true);
                    this.throwUpEarth(entity, 24);
                    this.phase = Phase.UNDER;
                    this.ticks = 0;
                }
            }
            case UNDER -> {
                if (target != null && (this.ticks % REPATH_INTERVAL == 1 || entity.getNavigation().isDone())) {
                    entity.getNavigation().moveTo(target, MovementPoints.gait(this.speed));
                }
                this.throwUpEarth(entity, 3);
                if (this.ticks % SOUND_INTERVAL == 0) {
                    BlockState ground = groundUnder(entity);
                    entity.level().playSound(null, entity.getX(), entity.getY(), entity.getZ(), ground.getSoundType().getHitSound(),
                            SoundSource.HOSTILE, 0.6f, 0.7f + entity.getRandom().nextFloat() * 0.2f);
                }
                if (target == null || ChaseBehavior.gap(entity, target) <= this.emergeDistance || this.ticks >= this.maxUnderTicks) {
                    entity.getNavigation().stop();
                    if (target != null) {
                        entity.setFacing(DofusMobEntity.yawTowards(entity.position(), target.position()));
                    }
                    hide(entity, false);
                    this.throwUpEarth(entity, 30);
                    BlockState ground = groundUnder(entity);
                    entity.level().playSound(null, entity.getX(), entity.getY(), entity.getZ(), ground.getSoundType().getBreakSound(),
                            SoundSource.HOSTILE, 1f, 0.8f);
                    this.onEmergeCallback.accept(entity);
                    this.phase = Phase.EMERGING;
                    this.ticks = 0;
                }
            }
            case EMERGING -> {
                if (this.ticks == this.effectTick) {
                    this.onEffectCallback.accept(entity);
                }
                if (this.ticks >= this.emergeTicks) {
                    this.stop(entity);
                }
            }
        }
    }

    @Override
    public void stop(DofusMobEntity entity) {
        // never left hidden, whatever stops it
        hide(entity, false);
        super.stop(entity);
    }

    /** Hides the mob under the ground, out of reach, or shows it again. */
    public static void hide(DofusMobEntity entity, boolean hidden) {
        entity.setInvisible(hidden);
        entity.setPermanentlyInvulnerable(hidden);
    }

    private static BlockState groundUnder(DofusMobEntity entity) {
        return entity.level().getBlockState(BlockPos.containing(entity.getX(), entity.getY() - 0.2, entity.getZ()));
    }

    /** Clods of the ground it is under thrown up above it. */
    private void throwUpEarth(DofusMobEntity entity, int count) {
        BlockState ground = groundUnder(entity);
        if (entity.level() instanceof ServerLevel world && !ground.isAir()) {
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), entity.getX(), entity.getY() + 0.1, entity.getZ(),
                    count, entity.getBbWidth() / 3, 0.05, entity.getBbWidth() / 3, 0.15);
        }
    }
}
