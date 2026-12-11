package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;

import java.util.List;

/**
 * The four living fires of Incarnam (Feu Vif, Feu de Joie, Feu Furieux, Feu Follet: monsters 3270 to 3273 of Dofus 3),
 * level 1 to 5: little flames floating over the ground, the first mobs a player fights. One spell in contact, Brûlure
 * légère, each in its element: Earth, Air, Fire, Water. The same mob, told apart by its type; the bonfire is also
 * summoned by the purrsnikit.
 */
public class IncarnamFireEntity extends IncarnamMobEntity {
    // its animation.model.attack (tools/models/incarnam_fires.py) burns at 0.7 s, at 0.5 s for the will-o'-the-wisp: a
    // flame flies off it a moment before
    private static final int BURN_TICKS = 32;
    private static final int BURN_TICK = 16;
    private static final int WISP_BURN_TICKS = 28;
    private static final int WISP_BURN_TICK = 12;
    private static final int FLAME_FLIGHT_TICKS = 3;
    private static final double BURN_KNOCKBACK = 0.25;
    private static final int VOICE_TICK = 5;

    private static final float SPARK_SIZE = 0.6f;

    /** What makes each one: its spell, its movement points, the color of the sparks it leaves, its grades. */
    public enum Kind {
        HIGH_HEAT(Spell.HIGH_HEAT_LIGHT_BURN, 3, 0x51F3B1, List.of(
                new MobGrade(1, 50, 15, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0),
                new MobGrade(2, 60, 18, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 11, 0, 0),
                new MobGrade(3, 70, 21, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 12, 0, 0),
                new MobGrade(4, 90, 24, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0),
                new MobGrade(5, 110, 28, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0))),
        BONFIRE(Spell.BONFIRE_LIGHT_BURN, 3, 0xCDF987, List.of(
                new MobGrade(1, 50, 15, 2, 0, 0, 0, 0, 0, 0, 10, 0, 0, 0, 0, 0),
                new MobGrade(2, 60, 18, 2, 0, 0, 0, 0, 0, 0, 11, 0, 0, 0, 0, 0),
                new MobGrade(3, 70, 21, 2, 0, 0, 0, 0, 0, 0, 12, 0, 0, 0, 0, 0),
                new MobGrade(4, 90, 24, 2, 0, 0, 0, 0, 0, 0, 13, 0, 0, 0, 0, 0),
                new MobGrade(5, 110, 28, 2, 0, 0, 0, 0, 0, 0, 15, 0, 0, 0, 0, 0))),
        FIREBRAIN(Spell.FIREBRAIN_LIGHT_BURN, 4, 0x25FCEE, List.of(
                new MobGrade(1, 50, 15, 2, 0, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 0),
                new MobGrade(2, 60, 18, 2, 0, 0, 0, 0, 0, 0, 0, 0, 11, 0, 0, 0),
                new MobGrade(3, 70, 21, 2, 0, 0, 0, 0, 0, 0, 0, 0, 12, 0, 0, 0),
                new MobGrade(4, 90, 24, 2, 0, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0, 0),
                new MobGrade(5, 110, 28, 2, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0, 0))),
        WILL_O_THE_WISP(Spell.WILL_O_THE_WISP_LIGHT_BURN, 3, 0xB9FFFB, List.of(
                new MobGrade(1, 50, 15, 2, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 0, 0),
                new MobGrade(2, 60, 18, 2, 0, 0, 0, 0, 0, 0, 0, 11, 0, 0, 0, 0),
                new MobGrade(3, 70, 21, 2, 0, 0, 0, 0, 0, 0, 0, 12, 0, 0, 1, 1),
                new MobGrade(4, 90, 24, 2, 0, 0, 0, 0, 0, 0, 0, 13, 0, 0, 1, 1),
                new MobGrade(5, 110, 28, 2, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0, 2, 2)));

        private final Spell burn;
        private final int movementPoints;
        private final DustParticleOptions spark;
        private final List<MobGrade> grades;

        Kind(Spell burn, int movementPoints, int color, List<MobGrade> grades) {
            this.burn = burn;
            this.movementPoints = movementPoints;
            this.spark = new DustParticleOptions(color, SPARK_SIZE);
            this.grades = grades;
        }
    }

    public IncarnamFireEntity(EntityType<? extends IncarnamFireEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes(Kind kind) {
        return createIncarnamAttributes(kind.grades, kind.movementPoints);
    }

    // by its type: asked for by the constructor, before its fields
    private Kind kind() {
        EntityType<?> type = this.getType();
        return type == DofusEntityRegistry.BONFIRE ? Kind.BONFIRE
                : type == DofusEntityRegistry.FIREBRAIN ? Kind.FIREBRAIN
                : type == DofusEntityRegistry.WILL_O_THE_WISP ? Kind.WILL_O_THE_WISP
                : Kind.HIGH_HEAT;
    }

    @Override
    protected List<MobGrade> getGrades() {
        return this.kind().grades;
    }

    @Override
    protected void initBrain() {
        Spell burn = this.kind().burn;
        boolean wisp = this.kind() == Kind.WILL_O_THE_WISP;
        int strikeTick = wisp ? WISP_BURN_TICK : BURN_TICK;
        Cue cue = this.hasDeepVoice() ? Cue.of(DofusSoundEventRegistry.FIREBRAIN_ATTACK)
                : Cue.of(DofusSoundEventRegistry.LIVING_FIRE_ATTACK, DofusSoundEventRegistry.LIVING_FIRE_ATTACK_VOICE, VOICE_TICK);
        BiteBehavior lick = melee(ATTACK_TRIGGER, wisp ? WISP_BURN_TICKS : BURN_TICKS, strikeTick, burn, BURN_KNOCKBACK, 0, cue,
                (entity, target, hit) -> ((IncarnamFireEntity) entity).singe(target));
        lick.onStart(entity -> ((IncarnamFireEntity) entity).playEffectAhead(DofusEntityRegistry.LIGHT_BURN, entity.getBbWidth() / 2,
                entity.getBbHeight() * 0.5, strikeTick - FLAME_FLIGHT_TICKS));
        this.brain.setBehaviors(
                lookForTarget(),
                chase((entity, target) -> canStrike(entity, target, burn) ? EntityState.ATTACKING : null),
                Pair.of(EntityState.ATTACKING, lick)
        );
    }

    // the firebrain and the will-o'-the-wisp sound the same, and so do the two others
    private boolean hasDeepVoice() {
        return this.kind() == Kind.FIREBRAIN || this.kind() == Kind.WILL_O_THE_WISP;
    }

    private void singe(LivingEntity target) {
        this.playSoundAt(target.position(), DofusSoundEventRegistry.INCARNAM_LIGHT_BURN, 0.7f, 1f);
    }

    @Override
    public void tick() {
        super.tick();
        // its sparks, on the clients
        if (this.level().isClientSide() && this.isAlive() && this.random.nextInt(6) == 0) {
            this.level().addParticle(this.kind().spark, this.getRandomX(0.5), this.getRandomY(), this.getRandomZ(0.5), 0, 0.03, 0);
        }
    }

    @Override
    protected EntityType<UndergroundSpellFxEntity> deathEffect() {
        return this.kind() == Kind.BONFIRE ? DofusEntityRegistry.FIRE_SWIRL_LIME : DofusEntityRegistry.FIRE_SWIRL;
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        if (this.hasDeepVoice()) {
            return running ? DofusSoundEventRegistry.FIREBRAIN_RUN : DofusSoundEventRegistry.FIREBRAIN_WALK;
        }
        return running ? DofusSoundEventRegistry.LIVING_FIRE_RUN : DofusSoundEventRegistry.LIVING_FIRE_WALK;
    }

    // a long breath
    @Override
    protected int getStepSoundGap(boolean running) {
        return 20;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.LIVING_FIRE_AMBIENT;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 200;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return this.hasDeepVoice() ? DofusSoundEventRegistry.FIREBRAIN_HURT : DofusSoundEventRegistry.LIVING_FIRE_HURT;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.LIVING_FIRE_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return this.hasDeepVoice() ? DofusSoundEventRegistry.FIREBRAIN_DEATH : DofusSoundEventRegistry.LIVING_FIRE_DEATH;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.LIVING_FIRE_DEATH_VOICE;
    }
}
