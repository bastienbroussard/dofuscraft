package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Chafer Furtif of Incarnam (monster 4047 of Dofus 3), level 6 to 10, a hood and a dagger. Petit coup du Chafer and
 * Souffle Spectral like the novice, and Camouflage, every 3 turns but the first: out of sight for a turn (see
 * Concealment), it slips away, then comes back from elsewhere and shows itself as it strikes, or as it is hit.
 */
public class ChaferSneakEntity extends ChaferEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(6, 130, 32, 5, 30, 0, 0, 0, 10, 0, 0, 0, 0, 10, 2, 3),
            new MobGrade(7, 160, 36, 5, 40, 0, 0, 0, 20, 0, 0, 0, 0, 11, 3, 4),
            new MobGrade(8, 190, 40, 5, 50, 0, 0, 0, 30, 0, 0, 0, 0, 12, 3, 5),
            new MobGrade(9, 230, 44, 5, 60, 0, 0, 0, 40, 0, 0, 0, 0, 13, 3, 6),
            new MobGrade(10, 280, 49, 5, 70, 0, 0, 0, 50, 0, 0, 0, 0, 14, 4, 7));
    private static final int MOVEMENT_POINTS = 3;

    private static final String HIDE_TRIGGER = "hide";
    private static final RawAnimation HIDE_ANIM = RawAnimation.begin().thenPlay("animation.model.hide");

    private static final double SLICE_KNOCKBACK = 0.25;
    // animation.model.hide (tools/models/incarnam_chafers.py) is bent, wrapped in its arms, at 0.4 s
    private static final int HIDE_TICKS = 22;
    private static final int HIDE_VOICE_TICK = 2;
    private static final int HIDE_RELEASE_TICK = 10;
    private static final int HIDE_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final int HIDDEN_TICKS = Spell.TURN_TICKS;
    // out of sight, it slips that far away for that long
    private static final int SLIP_AWAY_TICKS = 45;
    private static final double SLIP_AWAY_MIN_DISTANCE = 5;
    private static final double SLIP_AWAY_MAX_DISTANCE = 8;

    private final Concealment concealment = new Concealment(this);

    public ChaferSneakEntity(EntityType<? extends ChaferSneakEntity> entityType, Level world) {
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
    protected List<Spell> heldBack() {
        return List.of(Spell.CHAFER_SNEAK_CAMOUFLAGE);
    }

    @Override
    protected void initBrain() {
        BiteBehavior slice = slice(SLICE_KNOCKBACK, DofusSoundEventRegistry.CHAFER_SLICE, DofusEntityRegistry.CHAFER_SLASH);
        // seen as it raises its sword: the time to step back
        slice.onStart(entity -> ((ChaferSneakEntity) entity).concealment.reveal());
        this.brain.setBehaviors(
                lookForTarget(),
                chase(ChaferSneakEntity::choose),
                retreat(SLIP_AWAY_MIN_DISTANCE, SLIP_AWAY_MAX_DISTANCE, ChaferSneakEntity::choose),
                Pair.of(EntityState.ATTACKING, slice),
                Pair.of(EntityState.SPITTING, breath()),
                Pair.of(EntityState.CASTING, cast(HIDE_TRIGGER, HIDE_TICKS, HIDE_RELEASE_TICK, Spell.CHAFER_SNEAK_CAMOUFLAGE, HIDE_COOLDOWN,
                        Cue.of(DofusSoundEventRegistry.CHAFER_BREATH, DofusSoundEventRegistry.CHAFER_ATTACK_VOICE, HIDE_VOICE_TICK), null,
                        (ChaferSneakEntity chafer, LivingEntity target) -> chafer.hide()))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        Concealment concealment = ((ChaferSneakEntity) entity).concealment;
        boolean hidden = concealment.isHidden();
        if (concealment.ticksLeft() > HIDDEN_TICKS - SLIP_AWAY_TICKS) {
            return EntityState.FLEEING;
        }
        if (!hidden && isCastReady(entity, Spell.CHAFER_SNEAK_CAMOUFLAGE)) {
            return EntityState.CASTING;
        }
        if (!hidden && isCastReady(entity, Spell.CHAFER_SPECTRAL_BREATH) && canCastAt(entity, target, BREATH_MIN_DISTANCE, BREATH_MAX_DISTANCE)) {
            return EntityState.SPITTING;
        }
        return canStrike(entity, target, Spell.CHAFER_SLICE) ? EntityState.ATTACKING : null;
    }

    private void hide() {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            this.concealment.hide(HIDDEN_TICKS);
            world.sendParticles(ParticleTypes.LARGE_SMOKE, this.getX(), this.getY() + this.getBbHeight() / 2, this.getZ(), 14, 0.3, 0.5, 0.3, 0.01);
        }
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level() instanceof ServerLevel world) {
            this.concealment.tick(world);
        }
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        boolean hurt = super.hurtServer(world, source, amount);
        if (hurt) {
            this.concealment.reveal();
        }
        return hurt;
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(HIDE_TRIGGER, HIDE_ANIM);
    }
}
