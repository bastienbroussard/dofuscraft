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
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Grand Splatch of Incarnam (monster 4110 of Dofus 3), level 4 to 8, a living fountain. Splotch: a ball of water
 * lobbed up to 3 cells, splashing where its target stood (shown on the ground), a movement point off.
 */
public class SplatchFountainEntity extends GlootEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(4, 90, 24, 5, 0, 0, 0, 0, 0, 0, -10, 0, 20, 0, 3, 0),
            new MobGrade(5, 110, 28, 5, 0, 0, 0, 0, 0, 0, -9, 0, 21, 0, 3, 2),
            new MobGrade(6, 130, 32, 5, 0, 0, 0, 0, 0, 0, -8, 0, 22, 0, 4, 3),
            new MobGrade(7, 160, 36, 5, 0, 0, 0, 0, 0, 0, -7, 0, 23, 0, 5, 4),
            new MobGrade(8, 190, 40, 5, 0, 0, 0, 0, 0, 0, -6, 0, 24, 0, 5, 5));
    private static final int MOVEMENT_POINTS = 3;

    private static final double MIN_DISTANCE = 2.3;
    private static final double MAX_DISTANCE = 3.9;
    // animation.model.attack (tools/models/incarnam_gloots.py): it turns into a giant hand of water, raised, which slaps
    // at 1.05 s; the water bursts where it aimed
    private static final double SLAP_MAX_DISTANCE = Cells.range(3);
    private static final int SLAP_TICKS = 36;
    private static final int SLAP_RELEASE_TICK = 23;
    private static final int SLAP_AIM_TICK = 5;
    private static final double SLAP_RADIUS = 1.5;

    public SplatchFountainEntity(EntityType<? extends SplatchFountainEntity> entityType, Level world) {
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
                skirmish(MIN_DISTANCE, MAX_DISTANCE, SplatchFountainEntity::choose),
                Pair.of(EntityState.ATTACKING, cast(ATTACK_TRIGGER, SLAP_TICKS, SLAP_RELEASE_TICK, Spell.SPLATCH_FOUNTAIN_SPLOTCH, 0,
                        Cue.of(DofusSoundEventRegistry.SPLATCH_FOUNTAIN_ATTACK),
                        (SplatchFountainEntity fountain, LivingEntity target) -> fountain.later(SLAP_AIM_TICK, () ->
                                fountain.aim(target, SLAP_MAX_DISTANCE, SLAP_RADIUS, SLAP_RELEASE_TICK - SLAP_AIM_TICK)),
                        (SplatchFountainEntity fountain, LivingEntity target) -> fountain.slap())
                        .lockAim(SLAP_RELEASE_TICK - SLAP_AIM_TICK))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        return isCastReady(entity, Spell.SPLATCH_FOUNTAIN_SPLOTCH) && canCastAt(entity, target, 0, SLAP_MAX_DISTANCE) ? EntityState.ATTACKING : null;
    }

    private void slap() {
        Vec3 at = this.aimedSpot();
        if (at == null) {
            return;
        }
        this.playEffect(DofusEntityRegistry.SPLOTCH, at);
        this.splash(at, SLAP_RADIUS, 24);
        for (Player player : this.playersAround(at, SLAP_RADIUS)) {
            this.hit(player, Spell.SPLATCH_FOUNTAIN_SPLOTCH);
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.SPLATCH_FOUNTAIN_RUN : DofusSoundEventRegistry.SPLATCH_FOUNTAIN_WALK;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.SPLATCH_FOUNTAIN_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.SPLATCH_FOUNTAIN_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.SPLATCH_FOUNTAIN_DEATH;
    }
}
