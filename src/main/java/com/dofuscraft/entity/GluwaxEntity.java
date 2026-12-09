package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.spell.WaxGlyphEntity;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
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
 * The Céglumen of Dofus 3 (monster 3944), a Vilinsekt: a stocky bug with a cotton bud, one end smeared with ear wax.
 * From up to 4 cells, it twirls its cotton bud and catches its target with it, pulling it 3 cells (Attrape Coton-tige,
 * twice a turn: Earth damage, -10 movement points parry), and every 3 turns smears a puddle of wax 2 cells in front of
 * it (Badigeonnage de Cérumen, see WaxGlyphEntity).
 */
public class GluwaxEntity extends VilinsektEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(32, 5248, 310, 6, 128, 128, 128, 128, 96, 10, 0, 0, -33, 10, -2, 0),
            new MobGrade(34, 5712, 340, 6, 136, 136, 136, 136, 102, 12, 0, 0, -31, 13, -3, 0),
            new MobGrade(36, 6192, 370, 6, 144, 144, 144, 144, 108, 14, 0, 0, -29, 16, -3, 0),
            new MobGrade(38, 6688, 410, 6, 152, 152, 152, 152, 114, 16, 0, 0, -27, 19, -3, 0),
            new MobGrade(40, 7200, 440, 6, 160, 160, 160, 160, 120, 18, 0, 0, -25, 22, -3, 0));
    public static final int MOVEMENT_POINTS = 4;
    private static final int DODGE = 20;

    private static final double CHASE_SPEED = 1;
    // Attrape Coton-tige, from 1 to 4 cells, twice a turn: animation.model.attack (tools/models/gluwax.py) twirls it
    // then harpoons at 0.55 s, on the server 2 ticks later; pulled 3 cells, to its feet at most
    private static final double CATCH_MIN_DISTANCE = cells(0.8);
    private static final double CATCH_MAX_DISTANCE = cells(4);
    private static final int CATCH_TICKS = 24;
    private static final int CATCH_RELEASE_TICK = 13;
    private static final int CATCH_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final double PULL = cells(3);
    private static final double PULL_STOP = cells(0.7);
    // Badigeonnage de Cérumen, every 3 turns: animation.model.cast smears at 0.6 s, the puddle 2 cells away, on 2 cells
    // around (a disc of 2.5 cells here, the cells at 2 included)
    private static final double SMEAR_DISTANCE = cells(2);
    private static final double SMEAR_MAX_DISTANCE = cells(4.5);
    private static final double PUDDLE_RADIUS = cells(2.5);
    private static final int SMEAR_TICKS = 26;
    private static final int SMEAR_RELEASE_TICK = 14;
    private static final int SMEAR_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final int COTTON_COLOR = 0xF2EEE2;
    private static final int WAX_COLOR = 0xE0A040;

    public GluwaxEntity(EntityType<? extends GluwaxEntity> entityType, Level world) {
        super(entityType, world);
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
        CastAtTargetBehavior cottonBudCatch = castAt(CATCH_TICKS, CATCH_RELEASE_TICK, Spell.GLUWAX_COTTON_BUD_CATCH, ATTACK_TRIGGER,
                CATCH_COOLDOWN, DofusSoundEventRegistry.GLUWAX_COTTON_BUD_CATCH,
                (GluwaxEntity gluwax, LivingEntity target) -> gluwax.cottonBudCatch(target));
        CastAtTargetBehavior smearwax = castAt(SMEAR_TICKS, SMEAR_RELEASE_TICK, Spell.GLUWAX_SMEARWAX, CAST_TRIGGER,
                SMEAR_COOLDOWN, DofusSoundEventRegistry.GLUWAX_SMEARWAX,
                (GluwaxEntity gluwax, LivingEntity target) -> gluwax.smearwax(target));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(CATCH_MIN_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, GluwaxEntity::choose))),
                Pair.of(EntityState.ATTACKING, cottonBudCatch),
                Pair.of(EntityState.CASTING, smearwax)
        );
    }

    /** Its wax under its target when it can; else its cotton bud at a target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.GLUWAX_SMEARWAX) && canCastAt(entity, target, 0, SMEAR_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.GLUWAX_COTTON_BUD_CATCH) && canCastAt(entity, target, CATCH_MIN_DISTANCE, CATCH_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Attrape Coton-tige: its cotton bud harpoons its target, pulled toward it, its parry of movement points down. */
    private void cottonBudCatch(LivingEntity target) {
        ServerLevel world = this.serverLevel();
        if (world == null || !(target instanceof Player player) || !canCastAt(this, target, 0, CATCH_MAX_DISTANCE + cells(1))) {
            return;
        }
        Vec3 from = this.position().add(0, this.getBbHeight() * 0.6, 0);
        Vec3 to = player.position().add(0, player.getBbHeight() * 0.5, 0);
        int steps = (int) Math.ceil(from.distanceTo(to) / cells(0.25));
        DustParticleOptions cotton = new DustParticleOptions(COTTON_COLOR, 0.6f);
        for (int k = 0; k <= steps; k++) {
            Vec3 at = from.lerp(to, k / (double) steps);
            world.sendParticles(cotton, at.x, at.y, at.z, 1, 0, 0, 0, 0);
        }
        SpellDamage.Hit hit = this.hit(player, Spell.GLUWAX_COTTON_BUD_CATCH);
        player.addEffect(new MobEffectInstance(DofusEffectRegistry.MP_PARRY_LOSS, Spell.TURN_TICKS, hit.critical() ? 2 : 1), this);
        // pulled 3 cells towards it, not past it
        Vec3 toward = this.position().subtract(player.position());
        double distance = Math.min(PULL, horizontalDistance(this.position(), player.position()) - PULL_STOP);
        if (distance > cells(0.2)) {
            this.knock(player, toward, distance);
        }
    }

    /** Badigeonnage de Cérumen: a puddle of wax 2 cells away toward its target. */
    private void smearwax(LivingEntity target) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 at = this.toward(target.position(), SMEAR_DISTANCE);
        WaxGlyphEntity.smear(world, this, at, PUDDLE_RADIUS);
        world.sendParticles(new DustParticleOptions(WAX_COLOR, 1f), at.x, at.y + cells(0.1), at.z, 20,
                PUDDLE_RADIUS / 3, cells(0.1), PUDDLE_RADIUS / 3, 0);
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.GLUWAX_DEATH;
    }
}
