package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Element;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Gardienne Champêtre of Dofus 3 (monster 4821), a seed tending the field: it keeps its distance and throws its weed
 * killer at its target once a turn (Désherbant: Fire damage around where it breaks, stealing life, see
 * PlantProjectileEntity), and spreads fertiliser on its allies around it once a turn (Engrais: 50 Power for a turn, 75 on
 * a critical hit, and a heal), itself included. Resists Water and Air, weak to the others.
 */
public class CountryGuardianEntity extends FieldPlantEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 48, -9, -9, -14, 16, 21, -1, 0),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 51, -8, -8, -13, 17, 22, -1, 0),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 54, -7, -7, -12, 18, 23, -1, 0),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 57, -6, -6, -11, 19, 24, -1, 0),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 60, -5, -5, -10, 20, 25, -1, 0));
    public static final int MOVEMENT_POINTS = 3;

    // the distances it keeps from its target, its allies between them
    private static final double MIN_DISTANCE = 3.5;
    private static final double MAX_DISTANCE = 5.5;
    private static final double SKIRMISH_SPEED = 1;
    // Désherbant, from 1 to 5 cells, once a turn: animation.model.attack (tools/models/field_plants.py) throws it at
    // 0.4 s, on the server 2 ticks later
    private static final double THROW_MIN_DISTANCE = 2;
    private static final double THROW_MAX_DISTANCE = Cells.range(5);
    private static final int THROW_TICKS = 20;
    private static final int THROW_RELEASE_TICK = 10;
    // Engrais, on its allies around it (a circle of 3 cells), once a turn: animation.model.cast sprinkles at 0.5 s. It
    // casts it for an ally around it (other than itself), or for itself once hurt
    private static final double FERTILISER_RADIUS = Cells.range(3);
    private static final int FERTILISER_TICKS = 26;
    private static final int FERTILISER_RELEASE_TICK = 12;
    private static final float HURT_HEALTH = 0.8f;
    private static final int FERTILISER_COLOR = 0x8A6A2E;

    public CountryGuardianEntity(EntityType<? extends CountryGuardianEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createPlantAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior weedKiller = castAt(THROW_TICKS, THROW_RELEASE_TICK, Spell.COUNTRY_GUARDIAN_WEED_KILLER, ATTACK_TRIGGER,
                ONCE_A_TURN_TICKS, DofusSoundEventRegistry.COUNTRY_GUARDIAN_ATTACK,
                (CountryGuardianEntity guardian, LivingEntity target) ->
                        PlantProjectileEntity.throwAt(guardian, DofusEntityRegistry.WEED_KILLER, target));
        CastAtTargetBehavior fertiliser = castAt(FERTILISER_TICKS, FERTILISER_RELEASE_TICK, Spell.COUNTRY_GUARDIAN_FERTILISER, CAST_TRIGGER,
                ONCE_A_TURN_TICKS, DofusSoundEventRegistry.COUNTRY_GUARDIAN_CAST,
                (CountryGuardianEntity guardian, LivingEntity target) -> guardian.fertiliser());
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, CountryGuardianEntity::choose))),
                Pair.of(EntityState.ATTACKING, weedKiller),
                Pair.of(EntityState.CASTING, fertiliser)
        );
    }

    /** Its fertiliser when it can, for an ally around it or itself hurt; else its weed killer, at a target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        CountryGuardianEntity guardian = (CountryGuardianEntity) entity;
        if (isCastReady(entity, Spell.COUNTRY_GUARDIAN_FERTILISER)
                && (guardian.alliesAround(FERTILISER_RADIUS).size() > 1 || guardian.getHealth() < guardian.getMaxHealth() * HURT_HEALTH)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.COUNTRY_GUARDIAN_WEED_KILLER) && canCastAt(entity, target, THROW_MIN_DISTANCE, THROW_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Engrais: Power for a turn to its allies around it, itself included, and a heal with its Intelligence. */
    private void fertiliser() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        boolean critical = this.rollCritical(Spell.COUNTRY_GUARDIAN_FERTILISER);
        for (DofusMobEntity ally : this.alliesAround(FERTILISER_RADIUS)) {
            ally.addEffect(new MobEffectInstance(DofusEffectRegistry.POWER_BOOST, Spell.TURN_TICKS, critical ? 2 : 1), this);
            if (ally.getHealth() < ally.getMaxHealth()) {
                Spell.Rank rank = Spell.COUNTRY_GUARDIAN_FERTILISER.ranks().getFirst();
                int base = critical
                        ? this.random.nextIntBetweenInclusive(rank.minCriticalDamage(), rank.maxCriticalDamage())
                        : this.random.nextIntBetweenInclusive(rank.minDamage(), rank.maxDamage());
                ally.heal(SpellDamage.damage(this, Element.FIRE, base, critical));
                world.sendParticles(ParticleTypes.HEART, ally.getX(), ally.getY() + ally.getBbHeight() + 0.3, ally.getZ(), 2,
                        0.3, 0.1, 0.3, 0);
            }
            world.sendParticles(ParticleTypes.HAPPY_VILLAGER, ally.getX(), ally.getY() + ally.getBbHeight() / 2, ally.getZ(), 8,
                    ally.getBbWidth() / 2, ally.getBbHeight() / 3, ally.getBbWidth() / 2, 0);
        }
        DustParticleOptions dust = new DustParticleOptions(FERTILISER_COLOR, 1.3f);
        for (int k = 0; k < 32; k++) {
            double angle = Math.PI * 2 * k / 32;
            world.sendParticles(dust, this.getX() + Math.cos(angle) * FERTILISER_RADIUS, this.getY() + 0.2,
                    this.getZ() + Math.sin(angle) * FERTILISER_RADIUS, 1, 0.05, 0.05, 0.05, 0);
        }
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.BONE_MEAL_USE, SoundSource.HOSTILE, 1f, 0.9f);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.COUNTRY_GUARDIAN_RUN : DofusSoundEventRegistry.COUNTRY_GUARDIAN_STEP;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.COUNTRY_GUARDIAN_DEATH;
    }
}
