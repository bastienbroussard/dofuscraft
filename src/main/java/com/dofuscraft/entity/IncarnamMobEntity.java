package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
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
import java.util.function.BiConsumer;
import java.util.function.BiFunction;

/**
 * The mobs of Incarnam, the floating islands where every character of Dofus begins, level 1 to 11: the living fires, the
 * gobballs of the clouds, the misty plants, the gloots, the thieving cats (Chapardams), the aminita, and the chafers of
 * the crypt of their lord, Kardorim. Their grades, their spells, their looks, their animations, the effects of their spells
 * and their sounds are the ones of Dofus 3 (tools/models/incarnam_*.py, aminita.py, chimeric_tofu.py, kardorib.py,
 * kardorim.py; incarnam_spell_fx.py and crypt_spell_fx.py for the effects). They use the brain of the mobs of the
 * undergrounds (UndergroundMobEntity), with the behaviors here.
 */
public abstract class IncarnamMobEntity extends UndergroundMobEntity {
    // a blow in contact: starts that close (between their boxes), strikes what is still that close in front of it
    protected static final double MELEE_START_GAP = 0.6;
    private static final double MELEE_REACH = 1.2;
    private static final float MELEE_HALF_ANGLE = 60;
    // those which die in an effect: it bursts a moment after the last blow, hiding the body as it goes (see deathEffect)
    private static final int DEATH_EFFECT_TICK = 3;
    public static final int VANISH_TICKS = 9;

    // where its ball lands, or its blow (see aim)
    @Nullable
    private Vec3 aimedSpot;

    protected IncarnamMobEntity(EntityType<? extends IncarnamMobEntity> entityType, Level world) {
        super(entityType, world);
    }

    /** Their grades and movement points. */
    protected static AttributeSupplier.Builder createIncarnamAttributes(List<MobGrade> grades, int movementPoints) {
        return createUndergroundAttributes(grades, movementPoints, 0);
    }

    // --- their brain ------------------------------------------------------------------------------------------------

    /** Goes at its target until {@code choose} finds something to do to it. */
    protected static Pair<EntityState, Behavior> chase(BiFunction<DofusMobEntity, LivingEntity, EntityState> choose) {
        return Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                .reach(0)
                .until((entity, target) -> choose.apply(entity, target) != null)
                .onStop(entity -> act(entity, choose)));
    }

    /** Stays this far from its target until {@code choose} finds something to do to it. */
    protected static Pair<EntityState, Behavior> skirmish(double min, double max, BiFunction<DofusMobEntity, LivingEntity, EntityState> choose) {
        return Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                .distance(min, max)
                .until((entity, target) -> choose.apply(entity, target) != null)
                .onStop(entity -> act(entity, choose)));
    }

    /** Out of reach of its target, this far from it, for as long as {@code choose} says so (FLEEING). */
    protected static Pair<EntityState, Behavior> retreat(double min, double max, BiFunction<DofusMobEntity, LivingEntity, EntityState> choose) {
        return Pair.of(EntityState.FLEEING, new SkirmishBehavior()
                .distance(min, max)
                .until((entity, target) -> choose.apply(entity, target) != EntityState.FLEEING)
                .onStop(entity -> act(entity, choose)));
    }

    /**
     * What is heard as it does something, as in Dofus: a sound, that many ticks after its animation starts, and what it
     * cries out, if anything.
     */
    protected record Cue(SoundEvent sound, int soundTick, @Nullable SoundEvent voice, int voiceTick) {
        protected static Cue of(SoundEvent sound) {
            return new Cue(sound, 0, null, 0);
        }

        protected static Cue of(SoundEvent sound, SoundEvent voice, int voiceTick) {
            return new Cue(sound, 0, voice, voiceTick);
        }

        private void play(IncarnamMobEntity mob) {
            heard(mob, this.sound, this.soundTick);
            if (this.voice != null) {
                heard(mob, this.voice, this.voiceTick);
            }
        }

        private static void heard(IncarnamMobEntity mob, SoundEvent sound, int tick) {
            if (tick > 0) {
                mob.later(tick, () -> playSound(mob, sound, 1f, 1f));
            } else {
                playSound(mob, sound, 1f, 1f);
            }
        }
    }

    /**
     * A spell with the animation of this trigger and these sounds (see UndergroundMobEntity#cast): {@code start} as it
     * starts, {@code release} as it goes off.
     */
    protected static <T extends IncarnamMobEntity> CastAtTargetBehavior cast(String trigger, int ticks, int releaseTick, Spell spell,
                                                                             int cooldown, Cue cue, @Nullable BiConsumer<T, LivingEntity> start,
                                                                             BiConsumer<T, LivingEntity> release) {
        CastAtTargetBehavior cast = castAt(ticks, releaseTick, spell, trigger, cooldown, null, release);
        cast.onStart(entity -> {
            cue.play((IncarnamMobEntity) entity);
            LivingEntity target = entity.getValidAttackTarget();
            if (start != null && target != null) {
                @SuppressWarnings("unchecked")
                T mob = (T) entity;
                start.accept(mob, target);
            }
        });
        return cast;
    }

    /**
     * A blow in contact, dodged by stepping away: the animation of this trigger with these sounds, the blow at
     * {@code strikeTick} on its target if it is still in reach in front of it, with the points its spell takes off,
     * then {@code onHit}. Cast again {@code cooldown} ticks later at the soonest.
     */
    protected static BiteBehavior melee(String trigger, int ticks, int strikeTick, Spell spell, double knockback, int cooldown,
                                        Cue cue, @Nullable BiteBehavior.HitCallback onHit) {
        BiteBehavior blow = new BiteBehavior(ticks, strikeTick)
                .reach(MELEE_REACH, MELEE_HALF_ANGLE)
                .spell(spell, knockback)
                .onHit((entity, target, hit) -> {
                    if (target instanceof Player player) {
                        ((IncarnamMobEntity) entity).engage(player);
                    }
                    if (spell.removal() != null) {
                        PointsRemoval.takeOff(target, spell.removal(), entity);
                    }
                    if (onHit != null) {
                        onHit.accept(entity, target, hit);
                    }
                });
        blow.onStart(entity -> {
            IncarnamMobEntity mob = (IncarnamMobEntity) entity;
            if (cooldown > 0) {
                mob.cooldown(spell, cooldown);
            }
            mob.triggerAnim(ATTACK_CONTROLLER, trigger);
            cue.play(mob);
        }).onStop(FieldPlantEntity::backToTarget);
        return blow;
    }

    /** Whether its target is close enough for a blow in contact with this spell, ready. */
    protected static boolean canStrike(DofusMobEntity entity, LivingEntity target, Spell spell) {
        return isCastReady(entity, spell) && ChaseBehavior.gap(entity, target) <= MELEE_START_GAP
                && Math.abs(target.getY() - entity.getY()) <= entity.getBbHeight() + 0.5;
    }

    /** The spells it doesn't cast in the first turn of a fight (délai initial). */
    protected List<Spell> heldBack() {
        return List.of();
    }

    @Override
    public void setFight(@Nullable Fight fight) {
        if (fight != null && this.getFight() == null) {
            this.heldBack().forEach(spell -> this.cooldown(spell, Spell.TURN_TICKS));
        }
        super.setFight(fight);
    }

    // --- their spells -----------------------------------------------------------------------------------------------

    /**
     * Aims at where its target stands, at most that far, turned to it, its zone shown on the ground until that many ticks
     * later.
     */
    protected void aim(LivingEntity target, double reach, double radius, int ticks) {
        this.setFacing(yawTowards(this.position(), target.position()));
        this.aimedSpot = this.spotOf(target, reach);
        this.markZone(this.aimedSpot, radius, ticks);
    }

    /** Where it aimed last, null before it did. */
    @Nullable
    protected Vec3 aimedSpot() {
        return this.aimedSpot;
    }

    /** Lobs its ball from there to where it aimed, there in that many ticks (see landed). */
    protected void throwAimed(EntityType<UndergroundProjectileEntity> type, Vec3 from, int flightTicks) {
        if (this.aimedSpot != null) {
            this.lob(type, from, this.aimedSpot.add(0, 0.1, 0), flightTicks);
        }
    }

    /** Plays the effect of one of its spells that many ticks after its animation started, in front of it, turned the way it faces. */
    protected void playEffectAhead(EntityType<UndergroundSpellFxEntity> effect, double distance, double height, int tick) {
        this.later(tick, () -> this.playEffect(effect, this.ahead(distance).add(0, height, 0)));
    }

    /** Pieces of the ground flying from there. */
    protected void groundDebris(Vec3 at, int amount, double spread) {
        BlockState ground = this.level().getBlockState(BlockPos.containing(at.x, at.y - 0.2, at.z));
        if (ground.getRenderShape() != RenderShape.INVISIBLE) {
            this.debris(ground, at, amount, spread);
        }
    }

    protected void debris(BlockState block, Vec3 at, int amount, double spread) {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, block), at.x, at.y + 0.2, at.z, amount, spread, 0.1, spread, 0.15);
        }
    }

    /** It and the mobs of its fight within this radius. */
    protected List<DofusMobEntity> comrades(double radius) {
        return this.alliesAround(radius).stream()
                .filter(ally -> ally == this || this.getFight() != null && ally.getFight() == this.getFight())
                .toList();
    }

    // --- their deaths -----------------------------------------------------------------------------------------------

    /** The effect it dies in, at its feet, gone at once instead of falling over, as in Dofus; null for the others. */
    @Nullable
    protected EntityType<UndergroundSpellFxEntity> deathEffect() {
        return null;
    }

    /** Whether it is gone in the effect of its death, instead of falling over. */
    public boolean vanishes() {
        return this.deathEffect() != null;
    }

    @Override
    protected void tickDeath() {
        EntityType<UndergroundSpellFxEntity> effect = this.deathEffect();
        if (effect == null) {
            super.tickDeath();
            return;
        }
        this.deathTime++;
        if (this.serverLevel() == null) {
            return;
        }
        if (this.deathTime == DEATH_EFFECT_TICK) {
            this.playEffect(effect, this.position());
        }
        if (this.deathTime >= VANISH_TICKS && !this.isRemoved()) {
            this.remove(RemovalReason.KILLED);
        }
    }

    // --- summoned: worth nothing, as in Dofus -----------------------------------------------------------------------

    @Override
    protected boolean givesExperience() {
        return !this.isSummoned();
    }

    @Override
    protected boolean shouldDropLoot(ServerLevel world) {
        return !this.isSummoned() && super.shouldDropLoot(world);
    }
}
