package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The chafers of Incarnam, the skeletons of the crypt of Kardorim (tools/models/incarnam_chafers.py), and their lord with
 * them: what they share, their breath, the spells strengthening the whole group, their sounds.
 */
public abstract class ChaferEntity extends IncarnamMobEntity {
    // Petit coup du Chafer (animation.model.attack, the blade down at 0.4 s): its slash drawn as it falls
    protected static final int SLICE_TICKS = 22;
    protected static final int SLICE_TICK = 10;
    private static final int SLASH_TICKS = 2;
    private static final double SLASH_HEIGHT = 1;
    protected static final int VOICE_TICK = 6;
    // Souffle Spectral, from 2 to 3 cells (animation.model.cast, its jaw open at 0.4 s): this fast, where its target
    // stands as it lets go
    protected static final double BREATH_MIN_DISTANCE = 2;
    protected static final double BREATH_MAX_DISTANCE = Cells.range(3);
    protected static final int BREATH_TICKS = 22;
    protected static final int BREATH_RELEASE_TICK = 10;
    private static final int BREATH_VOICE_TICK = 2;
    protected static final int BREATH_AIM_LOCK_TICKS = 2;
    protected static final int BREATH_COOLDOWN = Spell.TURN_TICKS;
    private static final double BREATH_SPEED = 0.55;
    // how far the spells on their group reach: all over a room
    private static final double GROUP_RADIUS = 16;

    protected ChaferEntity(EntityType<? extends ChaferEntity> entityType, Level world) {
        super(entityType, world);
        this.mouthDistance = 0.8;
        this.mouthHeight = 1.4;
    }

    // --- Petit coup du Chafer ---------------------------------------------------------------------------------------

    /** Its blade in contact with these sounds, its slash drawn in front of it. */
    protected static BiteBehavior slice(SoundEvent sound, EntityType<UndergroundSpellFxEntity> slash) {
        BiteBehavior slice = melee(ATTACK_TRIGGER, SLICE_TICKS, SLICE_TICK, Spell.CHAFER_SLICE, 0,
                Cue.of(sound, DofusSoundEventRegistry.CHAFER_ATTACK_VOICE, VOICE_TICK), null);
        slice.onStart(entity -> ((ChaferEntity) entity).playEffectAhead(slash, 0, SLASH_HEIGHT, SLICE_TICK - SLASH_TICKS));
        return slice;
    }

    // --- Souffle Spectral -------------------------------------------------------------------------------------------

    protected static CastAtTargetBehavior breath() {
        return cast(CAST_TRIGGER, BREATH_TICKS, BREATH_RELEASE_TICK, Spell.CHAFER_SPECTRAL_BREATH, BREATH_COOLDOWN,
                Cue.of(DofusSoundEventRegistry.CHAFER_BREATH, DofusSoundEventRegistry.CHAFER_ATTACK_VOICE, BREATH_VOICE_TICK), null,
                (ChaferEntity chafer, LivingEntity target) -> chafer.breathe(target))
                .lockAim(BREATH_AIM_LOCK_TICKS);
    }

    private void breathe(LivingEntity target) {
        this.shoot(DofusEntityRegistry.SPECTRAL_BREATH, this.mouth(), target.position().add(0, target.getBbHeight() * 0.5, 0), BREATH_SPEED);
    }

    @Override
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
        ServerLevel world = this.serverLevel();
        if (world != null && projectile.getType() == DofusEntityRegistry.SPECTRAL_BREATH) {
            this.playEffect(DofusEntityRegistry.SPECTRAL_BURST, struck != null ? struck.position() : this.onGround(at));
            this.playSoundAt(at, DofusSoundEventRegistry.INCARNAM_SPECTRAL_BURST, 1f, 1f);
            if (struck != null) {
                this.hit(struck, Spell.CHAFER_SPECTRAL_BREATH);
            }
        }
    }

    // --- the spells on their group ----------------------------------------------------------------------------------

    /** Gives this to all the mobs of its fight, itself included, with this effect at the feet of each, if any. */
    protected void strengthen(Holder<MobEffect> effect, int ticks, int amplifier, @Nullable EntityType<UndergroundSpellFxEntity> shown) {
        this.strengthen(effect, ticks, amplifier, GROUP_RADIUS, shown);
    }

    /** The same, to the ones within this radius only. */
    protected void strengthen(Holder<MobEffect> effect, int ticks, int amplifier, double radius,
                              @Nullable EntityType<UndergroundSpellFxEntity> shown) {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            for (DofusMobEntity ally : this.comrades(radius)) {
                ally.addEffect(new MobEffectInstance(effect, ticks, amplifier), this);
                if (shown != null) {
                    UndergroundSpellFxEntity.playOn(world, shown, ally, 0, 0);
                }
            }
        }
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.CHAFER_STEP;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.CHAFER_AMBIENT;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 160;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.CHAFER_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.CHAFER_DEATH;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.CHAFER_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.CHAFER_DEATH_VOICE;
    }
}
