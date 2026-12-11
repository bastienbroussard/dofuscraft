package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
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
 * The Plikplok of Incarnam (monster 4108 of Dofus 3), level 3 to 7, a water lily on its head. Plouf, once a turn: it
 * jumps and falls flat, splashing all around it; its zone shows on the ground as it jumps.
 */
public class PliplopEntity extends GlootEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(3, 70, 21, 5, 0, 0, 0, 0, 0, 0, 0, -15, 15, 0, 3, 0),
            new MobGrade(4, 90, 24, 5, 0, 0, 0, 0, 0, 0, 0, -14, 16, 0, 3, 2),
            new MobGrade(5, 110, 28, 5, 0, 0, 0, 0, 0, 0, 0, -13, 17, 0, 4, 3),
            new MobGrade(6, 130, 32, 5, 0, 0, 0, 0, 0, 0, 0, -12, 18, 0, 5, 4),
            new MobGrade(7, 160, 36, 5, 0, 0, 0, 0, 0, 0, 0, -11, 19, 0, 5, 5));
    private static final int MOVEMENT_POINTS = 3;

    // animation.model.attack (tools/models/incarnam_gloots.py) jumps up, falls flat at 0.7 s
    private static final double SPLASH_START_GAP = 1.4;
    private static final int SPLASH_TICKS = 26;
    private static final int SPLASH_RELEASE_TICK = 16;
    private static final int SPLASH_SOUND_TICK = 4;
    private static final double SPLASH_RADIUS = Cells.range(2);

    public PliplopEntity(EntityType<? extends PliplopEntity> entityType, Level world) {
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
                chase(PliplopEntity::choose),
                Pair.of(EntityState.ATTACKING, cast(ATTACK_TRIGGER, SPLASH_TICKS, SPLASH_RELEASE_TICK, Spell.PLIPLOP_SPLASH, ONCE_A_TURN_TICKS,
                        new Cue(DofusSoundEventRegistry.PLIPLOP_ATTACK, SPLASH_SOUND_TICK, null, 0),
                        (PliplopEntity gloot, LivingEntity target) -> gloot.markZone(gloot.onGround(gloot.position()), SPLASH_RADIUS, SPLASH_RELEASE_TICK),
                        (PliplopEntity gloot, LivingEntity target) -> gloot.fallFlat()))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        return isCastReady(entity, Spell.PLIPLOP_SPLASH) && ChaseBehavior.gap(entity, target) <= SPLASH_START_GAP
                && Math.abs(target.getY() - entity.getY()) < 1.5 ? EntityState.ATTACKING : null;
    }

    private void fallFlat() {
        Vec3 at = this.onGround(this.position());
        this.playEffect(DofusEntityRegistry.WATER_SPLASH, at);
        this.splash(at, SPLASH_RADIUS, 40);
        for (Player player : this.playersAround(at, SPLASH_RADIUS)) {
            this.hit(player, Spell.PLIPLOP_SPLASH);
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.PLIPLOP_RUN : DofusSoundEventRegistry.PLIPLOP_WALK;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.PLIPLOP_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.PLIPLOP_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.PLIPLOP_DEATH;
    }
}
