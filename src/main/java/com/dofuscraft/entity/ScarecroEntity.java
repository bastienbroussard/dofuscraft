package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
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
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Épouvanteur of Dofus 3 (monster 4820), a scarecrow hopping on its pole: it hooks its target from afar with a gust
 * and pulls it to itself (Protection des Champs: Air damage, pulled 3 cells), then frightens the players next to it
 * (Fuyez ! Pauvres fous !: Water damage, 40 Power taken off for a turn, 60 on a critical hit). Resists Water and Air,
 * weak to Fire.
 */
public class ScarecroEntity extends FieldPlantEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 110, 6, 64, 64, 64, 64, 48, 1, 0, -9, 11, 6, -1, 0),
            new MobGrade(17, 2278, 120, 6, 68, 68, 68, 68, 51, 2, 0, -8, 12, 7, -1, 0),
            new MobGrade(18, 2448, 130, 6, 72, 72, 72, 72, 54, 3, 0, -7, 13, 8, -1, 0),
            new MobGrade(19, 2622, 140, 6, 76, 76, 76, 76, 57, 4, 0, -6, 14, 9, -1, 0),
            new MobGrade(20, 2800, 160, 6, 80, 80, 80, 80, 60, 5, 0, -5, 15, 10, -1, 0));
    public static final int MOVEMENT_POINTS = 3;

    private static final double CHASE_SPEED = 1;
    // Protection des Champs, from 1 to 4 cells, twice a turn: animation.model.attack (tools/models/field_plants.py)
    // hooks at 0.4 s, on the server 2 ticks later; the target is pulled 3 cells, to its feet at most
    private static final double HOOK_MIN_DISTANCE = 2.5;
    private static final double HOOK_MAX_DISTANCE = 8;
    private static final int HOOK_TICKS = 20;
    private static final int HOOK_RELEASE_TICK = 10;
    private static final int HOOK_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final double PULL_DISTANCE = 6;
    private static final double PULL_STOP = 1.5;
    // the upward speed of the pull, and how far it carries for a horizontal speed of 1 (airborne then sliding)
    private static final double PULL_LIFT = 0.3;
    private static final double PULL_CARRY = 6.5;
    // Fuyez ! Pauvres fous !, around it (a cross of a cell in Dofus: a disc here), once a turn: animation.model.cast
    // frightens at 0.5 s
    private static final double FLEE_RADIUS = 2.5;
    private static final int FLEE_TICKS = 24;
    private static final int FLEE_RELEASE_TICK = 12;
    private static final int FLEE_COLOR = 0x3C3350;

    public ScarecroEntity(EntityType<? extends ScarecroEntity> entityType, Level world) {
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
        CastAtTargetBehavior fieldProtection = castAt(HOOK_TICKS, HOOK_RELEASE_TICK, Spell.SCARECRO_FIELD_PROTECTION, ATTACK_TRIGGER,
                HOOK_COOLDOWN, DofusSoundEventRegistry.SCARECRO_ATTACK,
                (ScarecroEntity scarecro, LivingEntity target) -> scarecro.fieldProtection(target));
        CastAtTargetBehavior flee = castAt(FLEE_TICKS, FLEE_RELEASE_TICK, Spell.SCARECRO_FLEE, CAST_TRIGGER,
                ONCE_A_TURN_TICKS, DofusSoundEventRegistry.SCARECRO_CAST,
                (ScarecroEntity scarecro, LivingEntity target) -> scarecro.flee());
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(FLEE_RADIUS - 1)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, ScarecroEntity::choose))),
                Pair.of(EntityState.ATTACKING, fieldProtection),
                Pair.of(EntityState.CASTING, flee)
        );
    }

    /** Frightens the players next to it when it can; else pulls its target to it from afar. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        ScarecroEntity scarecro = (ScarecroEntity) entity;
        if (isCastReady(entity, Spell.SCARECRO_FLEE) && !scarecro.playersAround(scarecro.position(), FLEE_RADIUS).isEmpty()) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.SCARECRO_FIELD_PROTECTION) && canCastAt(entity, target, HOOK_MIN_DISTANCE, HOOK_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Protection des Champs: a gust from it to its target, Air damage, the target pulled to it. */
    private void fieldProtection(LivingEntity target) {
        ServerLevel world = this.serverLevel();
        if (world == null || !(target instanceof Player player) || !canCastAt(this, target, 0, HOOK_MAX_DISTANCE + 1)) {
            return;
        }
        Vec3 from = this.position().add(0, this.getBbHeight() * 0.6, 0);
        Vec3 to = player.position().add(0, player.getBbHeight() * 0.5, 0);
        int steps = (int) Math.ceil(from.distanceTo(to) * 2);
        for (int k = 0; k <= steps; k++) {
            Vec3 at = from.lerp(to, k / (double) steps);
            world.sendParticles(ParticleTypes.CLOUD, at.x, at.y, at.z, 1, 0.05, 0.05, 0.05, 0);
        }
        world.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.BREEZE_WIND_CHARGE_BURST.value(), SoundSource.HOSTILE,
                0.6f, 1.3f);
        this.hit(player, Spell.SCARECRO_FIELD_PROTECTION);
        // pulled 3 cells towards it, not past it
        Vec3 toward = new Vec3(this.getX() - player.getX(), 0, this.getZ() - player.getZ());
        double distance = Math.min(PULL_DISTANCE, toward.length() - PULL_STOP);
        if (distance > 0.3) {
            Vec3 speed = toward.normalize().scale(distance / PULL_CARRY);
            player.setDeltaMovement(speed.x, PULL_LIFT, speed.z);
            player.needsSync = true;
        }
    }

    /** Fuyez ! Pauvres fous !: Water damage to the players next to it, their Power down for a turn. */
    private void flee() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        DustParticleOptions dust = new DustParticleOptions(FLEE_COLOR, 1.5f);
        for (int k = 0; k < 24; k++) {
            double angle = Math.PI * 2 * k / 24;
            world.sendParticles(dust, this.getX() + Math.cos(angle) * FLEE_RADIUS, this.getY() + 0.2,
                    this.getZ() + Math.sin(angle) * FLEE_RADIUS, 1, 0.05, 0.05, 0.05, 0);
        }
        world.sendParticles(ParticleTypes.SPLASH, this.getX(), this.getY() + 0.5, this.getZ(), 40, FLEE_RADIUS / 2, 0.3, FLEE_RADIUS / 2, 0.1);
        world.sendParticles(ParticleTypes.ANGRY_VILLAGER, this.getX(), this.getY() + this.getBbHeight() + 0.3, this.getZ(), 3,
                0.4, 0.2, 0.4, 0);
        for (Player player : this.playersAround(this.position(), FLEE_RADIUS)) {
            SpellDamage.Hit hit = this.hit(player, Spell.SCARECRO_FLEE);
            player.addEffect(new MobEffectInstance(DofusEffectRegistry.POWER_LOSS, Spell.TURN_TICKS, hit.critical() ? 2 : 1), this);
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SCARECRO_STEP;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        // the thud of its pole, once per hop
        return running ? 5 : 8;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.SCARECRO_DEATH;
    }
}
