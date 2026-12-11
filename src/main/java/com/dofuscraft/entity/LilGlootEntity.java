package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * The Petit Gloot of Incarnam (monster 4109 of Dofus 3), level 2 to 6. Glougloutte: a jet of water up to 2 cells,
 * pushing back a cell (with push damage, see PushDamage).
 */
public class LilGlootEntity extends GlootEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(2, 60, 18, 5, 0, 0, 0, 0, 0, 0, 0, 0, 10, -20, 3, 0),
            new MobGrade(3, 70, 21, 5, 0, 0, 0, 0, 0, 0, 0, 0, 11, -19, 3, 2),
            new MobGrade(4, 90, 24, 5, 0, 0, 0, 0, 0, 0, 0, 0, 12, -18, 4, 3),
            new MobGrade(5, 110, 28, 5, 0, 0, 0, 0, 0, 0, 0, 0, 13, -17, 5, 4),
            new MobGrade(6, 130, 32, 5, 0, 0, 0, 0, 0, 0, 0, 0, 14, -16, 5, 5));
    private static final int MOVEMENT_POINTS = 3;

    private static final double MIN_DISTANCE = 1.3;
    private static final double MAX_DISTANCE = 2.9;
    // animation.model.attack (tools/models/incarnam_gloots.py): its whole body stretches into a spike, this far ahead, from
    // 0.4 s to 0.75 s, where its target stood a little before
    private static final double SPIKE_START_DISTANCE = 2.9;
    private static final int SPIKE_TICKS = 25;
    private static final int SPIKE_RELEASE_TICK = 10;
    private static final int SPIKE_OUT_TICKS = 7;
    private static final int SPIKE_AIM_LOCK_TICKS = 4;
    private static final double SPIKE_REACH = Cells.range(2);
    private static final double SPIKE_HALF_WIDTH = 0.35;
    private static final double SPIKE_PUSH_CELLS = 1;

    public LilGlootEntity(EntityType<? extends LilGlootEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createIncarnamAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                skirmish(MIN_DISTANCE, MAX_DISTANCE, LilGlootEntity::choose),
                Pair.of(EntityState.ATTACKING, cast(ATTACK_TRIGGER, SPIKE_TICKS, SPIKE_RELEASE_TICK, Spell.LIL_GLOOT_GLOOGLOOT, 0,
                        Cue.of(DofusSoundEventRegistry.LIL_GLOOT_ATTACK), null,
                        (LilGlootEntity gloot, LivingEntity target) -> gloot.stretch())
                        .lockAim(SPIKE_AIM_LOCK_TICKS))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        return isCastReady(entity, Spell.LIL_GLOOT_GLOOGLOOT) && canCastAt(entity, target, 0, SPIKE_START_DISTANCE) ? EntityState.ATTACKING : null;
    }

    /** Its body out in a spike for a moment: one hit for each player who is in it, or gets in it. */
    private void stretch() {
        Set<Player> struck = new HashSet<>();
        this.splash(this.ahead(SPIKE_REACH), 0.6, 14);
        for (int tick = 0; tick < SPIKE_OUT_TICKS; tick++) {
            this.later(tick, () -> this.strikeAhead(struck));
        }
    }

    private void strikeAhead(Set<Player> struck) {
        for (Player player : this.playersAhead(SPIKE_REACH, SPIKE_HALF_WIDTH)) {
            if (struck.add(player)) {
                this.hit(player, Spell.LIL_GLOOT_GLOOGLOOT);
                this.pushBack(player, player.position().subtract(this.position()), SPIKE_PUSH_CELLS);
                this.playEffectOn(DofusEntityRegistry.TONGUE_IMPACT, player);
                this.splash(player.position(), 0.5, 10);
            }
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.LIL_GLOOT_RUN : DofusSoundEventRegistry.LIL_GLOOT_WALK;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.LIL_GLOOT_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.LIL_GLOOT_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.LIL_GLOOT_DEATH;
    }
}
