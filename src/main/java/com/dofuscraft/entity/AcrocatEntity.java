package com.dofuscraft.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Chakrobat of Incarnam (monster 982 of Dofus 3), level 4 to 8, a nimble cat. Souffle Céleste: its claws, in contact,
 * once a turn; Particules Spirituelles, every 2 turns: a glyph around it for 2 turns, whose spirits hurt who stays in it
 * (at the start of each turn in Dofus, little by little here, a hit a second).
 */
public class AcrocatEntity extends ChapardamEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(4, 90, 24, 4, 0, 0, 0, 0, 0, -10, -4, -4, -5, 0, 0, 0),
            new MobGrade(5, 110, 28, 4, 0, 0, 0, 0, 0, -8, -3, -3, -4, 0, 1, 1),
            new MobGrade(6, 130, 32, 4, 0, 0, 0, 0, 0, -6, -2, -2, -3, 0, 1, 1),
            new MobGrade(7, 160, 36, 4, 0, 0, 0, 0, 0, -4, -1, -1, -2, 0, 2, 2),
            new MobGrade(8, 190, 40, 4, 0, 0, 0, 0, 0, -2, 0, 0, -1, 0, 2, 2));
    private static final int MOVEMENT_POINTS = 3;

    // animation.model.attack (tools/models/incarnam_cats.py) blows at 0.75 s, flames rolling ahead of it
    private static final int BREATH_TICKS = 32;
    private static final int BREATH_TICK = 17;
    private static final int BREATH_FLAMES_TICK = 14;
    private static final Cue BREATH_CUE = new Cue(DofusSoundEventRegistry.ACROCAT_BREATH, 7, DofusSoundEventRegistry.CHAPARDAM_ATTACK_VOICE, 10);
    // animation.model.cast somersaults around its fire, on top of it at 1.05 s; cast at a target close enough to stand in it
    private static final double GLYPH_MAX_DISTANCE = 1.8;
    private static final int GLYPH_CAST_TICKS = 52;
    private static final int GLYPH_RELEASE_TICK = 23;
    private static final Cue GLYPH_CUE = new Cue(DofusSoundEventRegistry.ACROCAT_PARTICLES, 2, DofusSoundEventRegistry.CHAPARDAM_ATTACK_VOICE, 21);
    private static final int GLYPH_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final double GLYPH_RADIUS = Cells.range(1);
    // how far around its effect was made
    private static final double GLYPH_MODEL_RADIUS = 3;
    private static final int GLYPH_TICKS = 2 * Spell.TURN_TICKS;
    private static final int GLYPH_INTERVAL = 20;
    // without knockback: it would push its target out of it
    public static final ResourceKey<DamageType> GLYPH_DAMAGE =
            ResourceKey.create(Registries.DAMAGE_TYPE, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "spirit_glyph"));

    // its glyph: where it is, for how long, and its effect on the ground
    @Nullable
    private Vec3 glyph;
    private int glyphTicks;
    @Nullable
    private UndergroundSpellFxEntity glyphEffect;

    public AcrocatEntity(EntityType<? extends AcrocatEntity> entityType, Level world) {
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
        BiteBehavior breath = melee(ATTACK_TRIGGER, BREATH_TICKS, BREATH_TICK, Spell.ACROCAT_CELESTIAL_BREATH, ONCE_A_TURN_TICKS,
                BREATH_CUE, null);
        breath.onStart(entity -> ((AcrocatEntity) entity).playEffectAhead(DofusEntityRegistry.CELESTIAL_BREATH, 0, 0, BREATH_FLAMES_TICK));
        this.brain.setBehaviors(
                lookForTarget(),
                chase(AcrocatEntity::choose),
                Pair.of(EntityState.ATTACKING, breath),
                Pair.of(EntityState.CASTING, cast(CAST_TRIGGER, GLYPH_CAST_TICKS, GLYPH_RELEASE_TICK, Spell.ACROCAT_SPIRITUAL_PARTICLES, GLYPH_COOLDOWN,
                        GLYPH_CUE, null,
                        (AcrocatEntity cat, LivingEntity target) -> cat.drawGlyph()))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.ACROCAT_SPIRITUAL_PARTICLES) && ((AcrocatEntity) entity).glyph == null
                && canCastAt(entity, target, 0, GLYPH_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        return canStrike(entity, target, Spell.ACROCAT_CELESTIAL_BREATH) ? EntityState.ATTACKING : null;
    }

    // --- Particules Spirituelles ------------------------------------------------------------------------------------

    private void drawGlyph() {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            this.glyph = this.onGround(this.position());
            this.glyphTicks = GLYPH_TICKS;
            this.glyphEffect = UndergroundSpellFxEntity.play(world, DofusEntityRegistry.SPIRIT_GLYPH, this.glyph, 0,
                    (float) (GLYPH_RADIUS / GLYPH_MODEL_RADIUS));
            this.playSoundAt(this.glyph, DofusSoundEventRegistry.INCARNAM_SPIRIT_GLYPH, 1f, 1f);
        }
    }

    private void eraseGlyph() {
        this.glyph = null;
        if (this.glyphEffect != null) {
            this.glyphEffect.discard();
            this.glyphEffect = null;
        }
    }

    @Override
    public void tick() {
        super.tick();
        ServerLevel world = this.serverLevel();
        if (world == null || this.glyph == null) {
            return;
        }
        // gone with it, and with its fight
        if (--this.glyphTicks <= 0 || !this.isAlive() || this.getFight() == null) {
            this.eraseGlyph();
            return;
        }
        if (this.glyphTicks % GLYPH_INTERVAL != 0) {
            return;
        }
        for (Player player : this.playersAround(this.glyph, GLYPH_RADIUS)) {
            SpellDamage.cast(this, player, List.of(Spell.ACROCAT_SPIRITUAL_PARTICLES), false, (float) GLYPH_INTERVAL / Spell.TURN_TICKS,
                    this.damageSources().source(GLYPH_DAMAGE, this));
            this.engage(player);
            world.sendParticles(ParticleTypes.SOUL, player.getX(), player.getY() + 0.4, player.getZ(), 3, 0.2, 0.3, 0.2, 0.02);
        }
    }

    @Override
    public void onRemoval(RemovalReason reason) {
        this.eraseGlyph();
        super.onRemoval(reason);
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.ACROCAT_RUN : DofusSoundEventRegistry.ACROCAT_WALK;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.ACROCAT_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.ACROCAT_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.ACROCAT_DEATH;
    }
}
