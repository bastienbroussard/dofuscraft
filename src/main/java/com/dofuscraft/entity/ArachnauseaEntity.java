package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Poisons;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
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
 * The Araknosé of Dofus 3, slow: it throws a thread at its target and pulls him in three tugs (Toile Fragile, once a
 * turn, no damage), dodged by a step aside and broken by hurting it; close up, it throws up on him (Rejet Acide: Fire
 * damage all along the next 2 turns), in front of it.
 */
public class ArachnauseaEntity extends UndergroundMobEntity {
    // its wisdom as in the data of Dofus, the one of its second grade too
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(11, 1200, 49, 4, 44, 44, 44, 44, 13, 6, 0, 1, 1, -9, 0, 0),
            new MobGrade(12, 1342, 56, 4, 48, 48, 48, 48, 36, 7, 0, 2, 2, -8, 0, 0),
            new MobGrade(13, 1488, 64, 4, 52, 52, 52, 52, 19, 8, 0, 3, 3, -7, 0, 0),
            new MobGrade(14, 1638, 72, 4, 56, 56, 56, 56, 22, 9, 0, 4, 4, -6, 0, 0),
            new MobGrade(15, 1792, 81, 4, 60, 60, 60, 60, 25, 10, 0, 5, 5, -5, 0, 0));
    public static final int MOVEMENT_POINTS = 3;
    private static final int DODGE = 10;

    private static final double CHASE_SPEED = 1;
    // Toile Fragile, from 2 to 5 cells: animation.model.web (tools/models/arachnees.py) throws the thread, then pulls on
    // it three times (see WebBallEntity); up to 4 cells in all
    private static final String WEB_TRIGGER = "web";
    private static final RawAnimation WEB_ANIM = RawAnimation.begin().thenPlay("animation.model.web");
    private static final double WEB_MIN_DISTANCE = 2.5;
    private static final double WEB_MAX_DISTANCE = Cells.range(5);
    private static final int WEB_TICKS = 30;
    private static final int WEB_RELEASE_TICK = 10;
    private static final int WEB_AIM_LOCK_TICKS = 2;
    private static final double WEB_SPEED = 1.3;
    private static final double TUG_BLOCKS = 4.0 / WebBallEntity.TUGS;
    private static final double TUG_END_GAP = 0.4;
    // Rejet Acide, in contact: animation.model.vomit, the jet falling 2 blocks ahead a moment after its release
    private static final String VOMIT_TRIGGER = "vomit";
    private static final RawAnimation VOMIT_ANIM = RawAnimation.begin().thenPlay("animation.model.vomit");
    private static final double VOMIT_START_GAP = 1.2;
    private static final int VOMIT_TICKS = 31;
    private static final int VOMIT_RELEASE_TICK = 15;
    private static final int VOMIT_AIM_LOCK_TICKS = 6;
    private static final int VOMIT_FALL_TICKS = 3;
    private static final double VOMIT_REACH = 2.3;
    private static final double VOMIT_HALF_WIDTH = 0.6;
    private static final int VOMIT_COOLDOWN = Spell.TURN_TICKS / 2;
    // where its open mouth is then
    private static final double VOMIT_MOUTH_DISTANCE = 0.3;
    private static final double VOMIT_MOUTH_HEIGHT = 0.85;

    // its thread out
    @Nullable
    private WebBallEntity web;

    public ArachnauseaEntity(EntityType<? extends ArachnauseaEntity> entityType, Level world) {
        super(entityType, world);
        this.mouthDistance = 0.67;
        this.mouthHeight = 0.31;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createUndergroundAttributes(GRADES, MOVEMENT_POINTS, DODGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(0)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, ArachnauseaEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(VOMIT_TRIGGER, VOMIT_TICKS, VOMIT_RELEASE_TICK, Spell.ARACHNAUSEA_ACID, VOMIT_COOLDOWN,
                        DofusSoundEventRegistry.ARACHNAUSEA_VOMIT, DofusSoundEventRegistry.ARACHNAUSEA_VOMIT_VOICE,
                        (ArachnauseaEntity arachnausea, LivingEntity target) -> { },
                        (ArachnauseaEntity arachnausea, LivingEntity target) -> arachnausea.vomit())
                        .lockAim(VOMIT_AIM_LOCK_TICKS)),
                Pair.of(EntityState.CASTING, cast(WEB_TRIGGER, WEB_TICKS, WEB_RELEASE_TICK, Spell.ARACHNAUSEA_WEB, ONCE_A_TURN_TICKS,
                        DofusSoundEventRegistry.ARACHNAUSEA_WEB, DofusSoundEventRegistry.ARACHNAUSEA_WEB_VOICE,
                        (ArachnauseaEntity arachnausea, LivingEntity target) -> { },
                        ArachnauseaEntity::throwWeb)
                        .lockAim(WEB_AIM_LOCK_TICKS))
        );
    }

    /** It throws up on a target close to it; else its thread, in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.ARACHNAUSEA_ACID) && ChaseBehavior.gap(entity, target) <= VOMIT_START_GAP
                && entity.hasLineOfSight(target)) {
            return EntityState.ATTACKING;
        }
        if (isCastReady(entity, Spell.ARACHNAUSEA_WEB) && canCastAt(entity, target, WEB_MIN_DISTANCE, WEB_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        return null;
    }

    // --- Toile Fragile ----------------------------------------------------------------------------------------------

    private void throwWeb(LivingEntity target) {
        this.web = this.shoot(DofusEntityRegistry.WEB_BALL, this.mouth(), target.position().add(0, target.getBbHeight() * 0.5, 0), WEB_SPEED);
    }

    /** Its thread caught a player: he is in its fight, and the tugs begin. */
    @Override
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
        if (struck != null && projectile instanceof WebBallEntity ball) {
            ball.catchPlayer(struck);
            this.playSoundAt(at, SoundEvents.COBWEB_PLACE, 1f, 1f);
            this.engage(struck);
        }
    }

    /** A tug on its thread: the player it is stuck on comes closer, up to it. */
    void tug(Player player) {
        double blocks = Math.min(TUG_BLOCKS, ChaseBehavior.gap(this, player) - TUG_END_GAP);
        if (blocks > 0) {
            this.knock(player, this.position().subtract(player.position()), blocks);
        }
    }

    /** Hurt by a player, its thread breaks. */
    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        boolean hurt = super.hurtServer(world, source, amount);
        if (hurt && this.web != null && source.getEntity() instanceof Player) {
            this.web.snap();
            this.web = null;
        }
        return hurt;
    }

    // --- Rejet Acide ------------------------------------------------------------------------------------------------

    private void vomit() {
        this.playEffect(DofusEntityRegistry.ACID_JET, this.ahead(VOMIT_MOUTH_DISTANCE).add(0, VOMIT_MOUTH_HEIGHT, 0));
        this.later(VOMIT_FALL_TICKS, () -> {
            ServerLevel world = this.serverLevel();
            Vec3 end = this.ahead(VOMIT_REACH - 0.4);
            world.sendParticles(new DustParticleOptions(Poisons.ACID_COLOR, 1.1f), end.x, end.y + 0.2, end.z, 14, 0.35, 0.1, 0.35, 0);
            for (Player player : this.playersAhead(VOMIT_REACH, VOMIT_HALF_WIDTH)) {
                player.addEffect(Poisons.acid(this.rollValue(Spell.ARACHNAUSEA_ACID, this.rollCritical(Spell.ARACHNAUSEA_ACID))), this);
                this.engage(player);
            }
        });
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(WEB_TRIGGER, WEB_ANIM).triggerableAnim(VOMIT_TRIGGER, VOMIT_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SQUIRROL_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.ARACHNAUSEA_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.ARACHNAUSEA_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.ARACHNEE_DEATH;
    }
}
