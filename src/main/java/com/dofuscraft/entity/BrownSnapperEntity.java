package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Element;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The brown snapper of Dofus 3, the Pichon Orange (monster 920): it keeps its distance and throws burning sand at its
 * target (Sable Brûlant: Fire damage, and again a while later, see SnapperProjectileEntity). Its Sel Marin, around
 * it, takes Intelligence off the players and heals its allies, now and again a turn later. Resists Fire, weak to
 * Earth and Air.
 */
public class BrownSnapperEntity extends SnapperEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 48, 10, -9, 50, 10, -9, -1, 0),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 51, 12, -7, 54, 12, -7, -1, 0),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 54, 14, -5, 58, 14, -5, -1, 0),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 57, 16, -3, 62, 16, -3, -1, 0),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 60, 18, -1, 66, 18, -1, -1, 0));
    public static final int MOVEMENT_POINTS = 3;

    // the distances it keeps from its target, close enough to have it in the zone of its Sel Marin now and then
    private static final double MIN_DISTANCE = 3.5;
    private static final double MAX_DISTANCE = 6;
    private static final double SKIRMISH_SPEED = 1;
    // throws its sand from that far at a target it sees
    private static final double MIN_THROW_DISTANCE = 2.5;
    private static final double MAX_THROW_DISTANCE = 12;
    // animation.model.attack (a spit, tools/models/pichons.py) throws it at 0.35 s, on the server 2 ticks later
    private static final int ATTACK_TICKS = 18;
    private static final int ATTACK_RELEASE_TICK = 9;
    // it casts its Sel Marin as soon as it can for an ally around it this hurt, even without a player in its zone
    private static final float HURT_ALLY_HEALTH = 0.7f;
    private static final int SALT_COLOR = 0xF4EEDC;

    public BrownSnapperEntity(EntityType<? extends BrownSnapperEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createSnapperAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior throwSand = attackAt(ATTACK_TICKS, ATTACK_RELEASE_TICK, Spell.BROWN_SNAPPER_BURNING_SAND,
                DofusSoundEventRegistry.BROWN_SNAPPER_ATTACK,
                (snapper, target) -> SnapperProjectileEntity.throwAt(snapper, DofusEntityRegistry.BURNING_SAND, target));
        CastAtTargetBehavior seaSalt = castAround(CAST_TICKS, CAST_RELEASE_TICK, Spell.BROWN_SNAPPER_SEA_SALT,
                DofusSoundEventRegistry.BROWN_SNAPPER_CAST, (snapper, critical) -> ((BrownSnapperEntity) snapper).seaSalt(critical));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, BrownSnapperEntity::choose))),
                Pair.of(EntityState.ATTACKING, throwSand),
                Pair.of(EntityState.CASTING, seaSalt)
        );
    }

    /** Its Sel Marin when it can, for a player in its zone or a hurt ally; else its sand, at a target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.BROWN_SNAPPER_SEA_SALT)
                && (entity.distanceTo(target) <= ZONE_RADIUS || ((BrownSnapperEntity) entity).hasHurtAllyAround())) {
            return EntityState.CASTING;
        }
        if (ActionPoints.canAfford(entity, Spell.BROWN_SNAPPER_BURNING_SAND.actionPoints())
                && canThrowAt(entity, target, MIN_THROW_DISTANCE, MAX_THROW_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    private boolean hasHurtAllyAround() {
        return this.alliesAround(ZONE_RADIUS).stream().anyMatch(ally -> ally.getHealth() < ally.getMaxHealth() * HURT_ALLY_HEALTH);
    }

    /** Sel Marin: Intelligence taken off the players around it, its allies there healed, now and a turn later. */
    private void seaSalt(boolean critical) {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        this.weakenAround(DofusEffectRegistry.INTELLIGENCE_LOSS, critical);
        this.healAround(world, critical);
        this.showZone(world, SALT_COLOR, ParticleTypes.WHITE_ASH);
        this.setDelayedEvent(Spell.TURN_TICKS, () -> {
            if (this.isAlive()) {
                this.healAround(world, critical);
            }
        });
    }

    /** Heals its allies around it, itself included, by the values of Sel Marin with its Intelligence. */
    private void healAround(ServerLevel world, boolean critical) {
        Spell.Rank rank = Spell.BROWN_SNAPPER_SEA_SALT.ranks().getFirst();
        for (DofusMobEntity ally : this.alliesAround(ZONE_RADIUS)) {
            if (ally.getHealth() >= ally.getMaxHealth()) {
                continue;
            }
            int base = critical
                    ? this.random.nextIntBetweenInclusive(rank.minCriticalDamage(), rank.maxCriticalDamage())
                    : this.random.nextIntBetweenInclusive(rank.minDamage(), rank.maxDamage());
            ally.heal(SpellDamage.damage(this, Element.FIRE, base, critical));
            world.sendParticles(ParticleTypes.HEART, ally.getX(), ally.getY() + ally.getBbHeight() + 0.3, ally.getZ(), 3, 0.3, 0.1, 0.3, 0);
        }
    }
}
