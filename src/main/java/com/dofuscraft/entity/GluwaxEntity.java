package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.spell.WaxGlyphEntity;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Céglumen of Dofus 3 (monster 3944), a Vilinsekt: a stocky bug with a cotton bud, one end smeared with ear wax.
 * From up to 4 cells, it twirls its cotton bud and catches its target with it, pulling it 3 cells (Attrape Coton-tige,
 * twice a turn: -10 movement points parry, no damage here), and every 3 turns smears a puddle of wax 2 cells in front
 * of it (Badigeonnage de Cérumen, see WaxGlyphEntity, no damage either). Its damage is a blow of its cotton bud on the
 * players at its feet, not in Dofus (Coup de Coton-tige, twice a turn, Earth): lifted over its head and brought down
 * on them, its waxy end first (animation.model.strike), dodged by stepping away.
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
    // Coup de Coton-tige, twice a turn on a player at its feet: animation.model.strike (tools/models/gluwax.py) lifts
    // the cotton bud over its head until 0.4 s and brings it down at 0.5 s, on the server 2 ticks later, on what is
    // still in front of it within the reach of its cotton bud: nearly a cell
    private static final RawAnimation STRIKE_ANIM = RawAnimation.begin().thenPlay("animation.model.strike");
    private static final String STRIKE_TRIGGER = "strike";
    private static final double STRIKE_START_DISTANCE = cells(0.6);
    private static final double STRIKE_REACH = cells(0.9);
    private static final int STRIKE_TICKS = 22;
    private static final int STRIKE_TICK = 12;
    private static final int STRIKE_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final double STRIKE_KNOCKBACK = 0.2;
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
        // heard with the sound of its smearing (Badigeonnage de Cérumen), its first squelch as the blow lands
        BiteBehavior cottonBudBlow = strike(STRIKE_TRIGGER, STRIKE_TICKS, STRIKE_TICK, Spell.GLUWAX_COTTON_BUD_BLOW, STRIKE_REACH,
                STRIKE_KNOCKBACK, DofusSoundEventRegistry.GLUWAX_SMEARWAX, null,
                (entity, target, hit) -> ((GluwaxEntity) entity).waxSplash(target));
        cottonBudBlow.onStart(entity -> ((GluwaxEntity) entity).cooldown(Spell.GLUWAX_COTTON_BUD_BLOW, STRIKE_COOLDOWN));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(STRIKE_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, GluwaxEntity::choose))),
                Pair.of(EntityState.ATTACKING, cottonBudCatch),
                Pair.of(EntityState.CASTING, smearwax),
                // its cotton bud lifted over its head and slammed down
                Pair.of(EntityState.STOMPING, cottonBudBlow)
        );
    }

    /** Its wax under its target when it can; else its cotton bud on a target at its feet, or at a target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.GLUWAX_SMEARWAX) && canCastAt(entity, target, 0, SMEAR_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.GLUWAX_COTTON_BUD_BLOW) && ChaseBehavior.gap(entity, target) <= STRIKE_START_DISTANCE) {
            return EntityState.STOMPING;
        }
        if (isCastReady(entity, Spell.GLUWAX_COTTON_BUD_CATCH) && canCastAt(entity, target, CATCH_MIN_DISTANCE, CATCH_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Coup de Coton-tige: its waxy end splashing on the player it struck. */
    private void waxSplash(LivingEntity target) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        double y = target.getY() + target.getBbHeight() * 0.8;
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.HONEY_BLOCK.defaultBlockState()),
                target.getX(), y, target.getZ(), 8, target.getBbWidth() / 2, target.getBbHeight() / 6, target.getBbWidth() / 2, 0.02);
        world.sendParticles(ParticleTypes.FALLING_HONEY, target.getX(), y, target.getZ(), 3,
                target.getBbWidth() / 3, target.getBbHeight() / 8, target.getBbWidth() / 3, 0);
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
        // no damage: its Coup de Coton-tige hits instead
        boolean critical = this.rollCritical(Spell.GLUWAX_COTTON_BUD_CATCH);
        this.engage(player);
        player.addEffect(new MobEffectInstance(DofusEffectRegistry.MP_PARRY_LOSS, Spell.TURN_TICKS, critical ? 2 : 1), this);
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
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(STRIKE_TRIGGER, STRIKE_ANIM);
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.GLUWAX_DEATH;
    }
}
