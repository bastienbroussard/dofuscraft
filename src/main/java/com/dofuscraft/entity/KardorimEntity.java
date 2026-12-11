package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.TimedBehavior;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Kardorim (monster 4051 of Dofus 3), the boss of his crypt, level 8 to 12: the lord of the chafers, in heavy armour, with
 * a horned helmet, a round shield and an enormous sword (tools/models/kardorim.py). He comes out of a heap of bones and
 * armour as he appears (animation.model.spawn).
 * <p>
 * Casse-crâne, his sword on who stands in front of him; Craquement d'Os, a movement point more for him and his group;
 * Appel de Kardorib, a Kardorib out of the ground, two at once at most; and, not in Dofus, his Sillon d'Os: his sword
 * opens the ground, bones springing up in a line to his target.
 * <p>
 * His mechanic, not in Dofus: he loses his head. At two thirds, then at a third of his health, he falls to pieces, and
 * nothing can hurt that heap; his skull hops away (KardorimSkullEntity). Caught in time, it leaves him stunned, the spells
 * doing 30 % more to him; not caught, he rises healed, bones bursting in rings all around him and a Kardorib at his side.
 */
public class KardorimEntity extends ChaferEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(10, 890, 140, 7, 50, 50, 50, 50, 50, 10, -15, 20, -10, 5, 6, 5),
            new MobGrade(10, 1100, 150, 7, 50, 50, 50, 50, 50, 10, -15, 20, -10, 5, 6, 5),
            new MobGrade(10, 1300, 170, 7, 50, 50, 50, 50, 50, 10, -15, 20, -10, 5, 6, 5),
            new MobGrade(10, 1500, 190, 7, 50, 50, 50, 50, 50, 10, -15, 20, -10, 5, 6, 5),
            new MobGrade(10, 1796, 200, 7, 50, 50, 50, 50, 50, 10, -15, 20, -10, 5, 6, 5));
    private static final int MOVEMENT_POINTS = 4;

    private static final RawAnimation SUMMON_ANIM = RawAnimation.begin().thenPlay("animation.model.summon");
    private static final RawAnimation DEATH_ANIM = RawAnimation.begin().thenPlayAndHold("animation.model.death");
    private static final RawAnimation COLLAPSE_ANIM = RawAnimation.begin().thenPlayAndHold("animation.model.collapse");
    private static final RawAnimation SCATTERED_ANIM = RawAnimation.begin().thenLoop("animation.model.scattered");
    private static final RawAnimation RISE_ANIM = RawAnimation.begin().thenPlayAndHold("animation.model.rise");
    private static final RawAnimation STUNNED_ANIM = RawAnimation.begin().thenLoop("animation.model.stunned");
    private static final String SUMMON_TRIGGER = "summon";
    private static final String DEATH_TRIGGER = "death";

    // Casse-crâne: animation.model.attack strikes the ground at 0.8 s, that far in front of him at most, its zone shown
    // as he raises his sword
    private static final double SMASH_START_GAP = 1.2;
    private static final double SWORD_DISTANCE = 2.2;
    private static final int SMASH_TICKS = 28;
    private static final int SMASH_RELEASE_TICK = 18;
    private static final double SMASH_RADIUS = 2;
    private static final double SMASH_KNOCKBACK = 1.5;
    // twice a turn
    private static final int SMASH_COOLDOWN = Spell.TURN_TICKS / 2;
    // Sillon d'Os: the same blow, every 2 turns; bones spring up from there in a line, one after the other
    private static final double FURROW_MIN_DISTANCE = 3.5;
    private static final double FURROW_MAX_DISTANCE = 12;
    private static final int FURROW_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final int FURROW_SPIKES = 9;
    private static final double SPIKE_SPACING = 1.25;
    private static final int SPIKE_DELAY_TICKS = 2;
    private static final double SPIKE_RADIUS = 0.9;
    // Craquement d'Os, every 3 turns, not in the first: animation.model.cast shakes harder and harder, flames climbing
    // around him, then he bursts open at 1.15 s; 2 cells around
    private static final int CRACK_TICKS = 37;
    private static final int CRACK_RELEASE_TICK = 25;
    private static final int AURA_TICK = 2;
    private static final int CRACK_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final double CRACK_RADIUS = 5;
    private static final int CRACK_BOOST_TICKS = Spell.TURN_TICKS;
    // Appel de Kardorib, every 6 turns: animation.model.summon raises his sword to the sky at 0.5 s
    private static final int SUMMON_TICKS = 24;
    private static final int SUMMON_RELEASE_TICK = 12;
    private static final int CALL_LIGHT_TICK = 5;
    private static final int SUMMON_COOLDOWN = 6 * Spell.TURN_TICKS;
    private static final double SUMMON_DISTANCE = 2.2;
    private static final int MAX_KARDORIBS = 2;

    // his head lost (see the class): falling, animation.model.collapse, his skull off at 0.45 s; his skull away, that long
    // to catch it; rising, animation.model.rise, his skull back at 1.1 s; then stunned. A few ticks more than each
    // animation, for the one before to blend into it
    private static final int FALLS = 2;
    private static final int COLLAPSE_TICKS = 23;
    private static final int SKULL_OFF_TICK = 12;
    private static final int CHASE_TICKS = 240;
    private static final int RISE_TICKS = 35;
    private static final int SKULL_BACK_TICK = 24;
    private static final int STUNNED_TICKS = 80;
    private static final int STUNNED_DAMAGE_PERCENT = 30;
    private static final int SKULL_BLOWS = 3;
    // where his skull comes off, its feet, in front of him and above the ground
    private static final double SKULL_DISTANCE = 1;
    private static final double SKULL_HEIGHT = 2.2;
    private static final double SKULL_JUMP = 0.35;
    private static final float REST_HEAL = 0.15f;
    // the rings of bones bursting around him when his skull isn't caught: how far, how many, one ring after the other
    private static final double[] RING_RADII = {3, 6, 9};
    private static final int[] RING_SPIKES = {8, 14, 20};
    private static final int RING_WARNING_TICKS = 24;
    private static final int RING_DELAY_TICKS = 8;
    private static final EntityDimensions HEAP = EntityDimensions.scalable(1.4f, 0.7f);

    // animation.model.spawn, 4.5 s
    private static final int ENTER_TICKS = 92;
    // animation.model.death, 1.6 s, the ghost of his skull rising out of him
    private static final int DEATH_TICKS = 34;
    private static final int GHOST_TICK = 5;

    private static final String FALLEN = "fallen";

    // how many times he already lost his head in this fight
    private int fallen;
    @Nullable
    private KardorimSkullEntity skull;
    private boolean skullCaught;
    private final List<KardoribEntity> kardoribs = new ArrayList<>();

    public KardorimEntity(EntityType<? extends KardorimEntity> entityType, Level world) {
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
    public boolean isBoss() {
        return true;
    }

    @Override
    protected EntityState spawnState() {
        return EntityState.ENTERING;
    }

    @Override
    protected List<Spell> heldBack() {
        return List.of(Spell.KARDORIM_BONE_CRACKING);
    }

    @Override
    protected void initBrain() {
        Cue smashCue = Cue.of(DofusSoundEventRegistry.KARDORIM_SMASH, DofusSoundEventRegistry.KARDORIM_SMASH_VOICE, 0);
        CastAtTargetBehavior smash = cast(ATTACK_TRIGGER, SMASH_TICKS, SMASH_RELEASE_TICK, Spell.KARDORIM_HEAD_CRACKER,
                SMASH_COOLDOWN, smashCue,
                (KardorimEntity kardorim, LivingEntity target) -> kardorim.aim(target, SWORD_DISTANCE, SMASH_RADIUS, SMASH_RELEASE_TICK),
                (KardorimEntity kardorim, LivingEntity target) -> kardorim.smash());
        CastAtTargetBehavior furrow = cast(ATTACK_TRIGGER, SMASH_TICKS, SMASH_RELEASE_TICK, Spell.KARDORIM_BONE_FURROW, FURROW_COOLDOWN,
                smashCue,
                (KardorimEntity kardorim, LivingEntity target) -> kardorim.furrow(target),
                (KardorimEntity kardorim, LivingEntity target) -> kardorim.swordHits(kardorim.onGround(kardorim.ahead(SWORD_DISTANCE))));
        CastAtTargetBehavior cracking = cast(CAST_TRIGGER, CRACK_TICKS, CRACK_RELEASE_TICK, Spell.KARDORIM_BONE_CRACKING, CRACK_COOLDOWN,
                Cue.of(DofusSoundEventRegistry.KARDORIM_CRACK, DofusSoundEventRegistry.KARDORIM_CRACK_VOICE, 0),
                (KardorimEntity kardorim, LivingEntity target) ->
                        kardorim.later(AURA_TICK, () -> kardorim.playEffect(DofusEntityRegistry.BONE_AURA, kardorim.position())),
                (KardorimEntity kardorim, LivingEntity target) -> kardorim.quicken());
        CastAtTargetBehavior call = cast(SUMMON_TRIGGER, SUMMON_TICKS, SUMMON_RELEASE_TICK, Spell.KARDORIM_KARDORIB_CALL, SUMMON_COOLDOWN,
                Cue.of(DofusSoundEventRegistry.KARDORIM_CALL, DofusSoundEventRegistry.KARDORIM_CALL_VOICE, 0),
                (KardorimEntity kardorim, LivingEntity target) ->
                        kardorim.playEffectAhead(DofusEntityRegistry.KARDORIB_CALL, 0, 0, CALL_LIGHT_TICK),
                (KardorimEntity kardorim, LivingEntity target) -> kardorim.callKardorib());
        this.brain.setBehaviors(
                lookForTarget(),
                chase(KardorimEntity::choose),
                // he strikes where he aimed as he raised his sword
                Pair.of(EntityState.ATTACKING, smash.lockAim(SMASH_RELEASE_TICK)),
                Pair.of(EntityState.STOMPING, furrow.lockAim(SMASH_RELEASE_TICK)),
                Pair.of(EntityState.CASTING, cracking),
                Pair.of(EntityState.SUMMONING, call),
                Pair.of(EntityState.ENTERING, new TimedBehavior(ENTER_TICKS, (entity, tick) -> ((KardorimEntity) entity).enter(tick))
                        .onStop(FieldPlantEntity::backToTarget)),
                Pair.of(EntityState.COLLAPSING, new TimedBehavior(COLLAPSE_TICKS, (entity, tick) -> ((KardorimEntity) entity).collapse(tick))
                        .onStop(entity -> setState(entity, EntityState.SCATTERED))),
                Pair.of(EntityState.SCATTERED, new TimedBehavior(CHASE_TICKS, (entity, tick) -> ((KardorimEntity) entity).waitForSkull())
                        .onStop(entity -> setState(entity, EntityState.RISING))),
                Pair.of(EntityState.RISING, new TimedBehavior(RISE_TICKS, (entity, tick) -> ((KardorimEntity) entity).rise(tick))
                        .onStop(entity -> ((KardorimEntity) entity).risen())),
                Pair.of(EntityState.STUNNED, new TimedBehavior(STUNNED_TICKS).onStop(FieldPlantEntity::backToTarget))
        );
    }

    /** A Kardorib first, his bones cracked when they can be, his sword on who is at his feet, his furrow on the others. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        KardorimEntity kardorim = (KardorimEntity) entity;
        kardorim.kardoribs.removeIf(kardorib -> !kardorib.isAlive());
        if (isCastReady(entity, Spell.KARDORIM_KARDORIB_CALL) && kardorim.kardoribs.size() < MAX_KARDORIBS) {
            return EntityState.SUMMONING;
        }
        if (isCastReady(entity, Spell.KARDORIM_BONE_CRACKING)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.KARDORIM_HEAD_CRACKER) && ChaseBehavior.gap(entity, target) <= SMASH_START_GAP
                && Math.abs(target.getY() - entity.getY()) < 2) {
            return EntityState.ATTACKING;
        }
        return isCastReady(entity, Spell.KARDORIM_BONE_FURROW) && canCastAt(entity, target, FURROW_MIN_DISTANCE, FURROW_MAX_DISTANCE)
                ? EntityState.STOMPING : null;
    }

    // --- his spells -------------------------------------------------------------------------------------------------

    private void smash() {
        Vec3 at = this.aimedSpot();
        if (at == null) {
            return;
        }
        this.swordHits(at);
        for (Player player : this.playersAround(at, SMASH_RADIUS)) {
            this.hit(player, Spell.KARDORIM_HEAD_CRACKER);
            this.knock(player, player.position().subtract(this.position()), SMASH_KNOCKBACK);
        }
    }

    private void swordHits(Vec3 at) {
        this.playEffect(DofusEntityRegistry.HEAD_CRACKER, at);
        this.groundDebris(at, 20, 0.5);
    }

    /** Sillon d'Os: the line shown as he raises his sword, its bones springing up once it hits the ground. */
    private void furrow(LivingEntity target) {
        this.setFacing(yawTowards(this.position(), target.position()));
        Set<Player> struck = new HashSet<>();
        for (int k = 0; k < FURROW_SPIKES; k++) {
            this.spike(this.onGround(this.ahead(SWORD_DISTANCE + 0.6 + k * SPIKE_SPACING)), SMASH_RELEASE_TICK + k * SPIKE_DELAY_TICKS, struck);
        }
    }

    /** A bone springing out of the ground there in that many ticks, its place shown until then: one hit for each player. */
    private void spike(Vec3 at, int ticks, Set<Player> struck) {
        this.markZone(at, SPIKE_RADIUS, ticks);
        this.later(ticks, () -> {
            this.playEffect(DofusEntityRegistry.BONE_SPIKE, at, this.random.nextFloat() * 360);
            this.bones(at, 5, 0.2);
            this.playSoundAt(at, DofusSoundEventRegistry.INCARNAM_BONE_CRACKING, 0.5f, 1f);
            for (Player player : this.playersAround(at, SPIKE_RADIUS)) {
                if (struck.add(player)) {
                    this.hit(player, Spell.KARDORIM_BONE_FURROW);
                }
            }
        });
    }

    private void quicken() {
        this.playSoundAt(this.position(), DofusSoundEventRegistry.INCARNAM_BONE_CRACKING, 1f, 1f);
        this.strengthen(DofusEffectRegistry.MOVEMENT_POINTS_BOOST, CRACK_BOOST_TICKS, 0, CRACK_RADIUS, DofusEntityRegistry.BONE_CRACKING);
    }

    private void callKardorib() {
        Vec3 at = this.onGround(this.ahead(SUMMON_DISTANCE));
        KardoribEntity kardorib = this.summon(DofusEntityRegistry.KARDORIB, at);
        if (kardorib != null) {
            this.kardoribs.add(kardorib);
        }
    }

    /** Splinters of bone flying from there. */
    private void bones(Vec3 at, int amount, double spread) {
        this.debris(Blocks.BONE_BLOCK.defaultBlockState(), at, amount, spread);
    }

    // --- his head lost ----------------------------------------------------------------------------------------------

    private static boolean isHeap(EntityState state) {
        return state == EntityState.COLLAPSING || state == EntityState.SCATTERED || state == EntityState.RISING;
    }

    /** Whether he is low enough to lose his head once more. */
    private boolean isBreaking() {
        return this.fallen < FALLS && this.getHealth() <= this.getMaxHealth() * (FALLS - this.fallen) / (FALLS + 1f);
    }

    /** Nothing hurts him while he is a heap of bones, nor as he comes out of the ground. */
    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        EntityState state = this.entityData.get(STATE);
        if (source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return super.hurtServer(world, source, amount);
        }
        if (isHeap(state) || state == EntityState.ENTERING) {
            if (isHeap(state) && source.getEntity() instanceof ServerPlayer player) {
                this.playSoundAt(this.position(), DofusSoundEventRegistry.CHAFER_HURT, 0.6f, 1.2f);
                player.sendOverlayMessage(Component.translatable("dofuscraft.kardorim.heap"));
            }
            return false;
        }
        boolean hurt = super.hurtServer(world, source, amount);
        if (hurt && this.isAlive() && this.getFight() != null && this.isBreaking()) {
            // a blow big enough for both falls: he loses his head once only
            while (this.isBreaking()) {
                this.fallen++;
            }
            this.skull = null;
            this.skullCaught = false;
            this.stopTriggeredAnim(ATTACK_CONTROLLER, null);
            setState(this, EntityState.COLLAPSING);
        }
        return hurt;
    }

    private void collapse(int tick) {
        if (tick == 1) {
            this.playSoundAt(this.position(), DofusSoundEventRegistry.KARDORIM_DEATH_VOICE, 1.2f, 1f);
            Fight fight = this.getFight();
            if (fight != null) {
                fight.participants().forEach(player -> player.sendOverlayMessage(
                        Component.translatable("dofuscraft.kardorim.head_lost").withStyle(ChatFormatting.GOLD)));
            }
        }
        if (tick == 6 || tick == 11 || tick == 15) {
            this.playSoundAt(this.position(), DofusSoundEventRegistry.CHAFER_DEATH, 1f, 0.6f + 0.02f * tick);
            this.bones(this.position(), 16, 0.6);
        }
        if (tick == SKULL_OFF_TICK) {
            this.throwSkull();
        }
    }

    /** His skull off, jumping to a side: more blows to catch it for more players. */
    private void throwSkull() {
        Vec3 away = Vec3.directionFromRotation(0, this.getYRot() + (this.random.nextBoolean() ? 90 : -90));
        this.skull = this.summon(DofusEntityRegistry.KARDORIM_SKULL, this.ahead(SKULL_DISTANCE).add(0, SKULL_HEIGHT, 0));
        if (this.skull != null) {
            Fight fight = this.getFight();
            this.skull.setBlows(SKULL_BLOWS + Math.max(0, fight != null ? fight.participants().size() - 1 : 0));
            this.skull.setDeltaMovement(away.x * SKULL_JUMP, SKULL_JUMP, away.z * SKULL_JUMP);
        }
        this.playSoundAt(this.position(), DofusSoundEventRegistry.KARDORIM_HURT_VOICE, 1.2f, 1.3f);
    }

    /** Each tick his skull is away: up again as soon as it is caught, or when nobody is left to catch it. */
    private void waitForSkull() {
        if (this.skull == null || !this.skull.isAlive()) {
            this.skullCaught = true;
        }
        if (this.skullCaught || this.getFight() == null) {
            setState(this, EntityState.RISING);
        }
    }

    /** His skull just took its last blow. */
    void skullCaught() {
        this.skullCaught = true;
    }

    private void rise(int tick) {
        if (tick == 1) {
            this.playSoundAt(this.position(), DofusSoundEventRegistry.KARDORIM_TWIRL, 1f, 0.9f);
        }
        if (tick % 6 == 0) {
            this.playSoundAt(this.position(), DofusSoundEventRegistry.KARDORIM_STEP, 1f, 0.8f + 0.01f * tick);
            this.bones(this.position(), 8, 0.6);
        }
        if (tick == SKULL_BACK_TICK && this.skull != null && this.skull.isAlive()) {
            this.skull.vanish();
            this.playSoundAt(this.position(), DofusSoundEventRegistry.KARDORIM_CALL_VOICE, 1.2f, 1f);
        }
    }

    /** On his feet again: stunned if they caught his skull, else rested, the ground bursting around him. */
    private void risen() {
        this.skull = null;
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        if (this.getFight() == null) {
            backToTarget(this);
        } else if (this.skullCaught) {
            this.addEffect(new MobEffectInstance(DofusEffectRegistry.DAMAGE_TAKEN, STUNNED_TICKS, STUNNED_DAMAGE_PERCENT - 1), this);
            this.playSoundAt(this.position(), DofusSoundEventRegistry.KARDORIM_HURT_VOICE, 1.2f, 0.9f);
            world.sendParticles(ParticleTypes.CRIT, this.getX(), this.getY() + 2.8, this.getZ(), 20, 0.4, 0.2, 0.4, 0.1);
            setState(this, EntityState.STUNNED);
        } else {
            this.heal(this.getMaxHealth() * REST_HEAL);
            world.sendParticles(ParticleTypes.HEART, this.getX(), this.getY() + 2.9, this.getZ(), 6, 0.5, 0.2, 0.5, 0);
            this.burst();
            this.callKardorib();
            backToTarget(this);
        }
    }

    /** Rings of bones springing up all around him, the closest first, each shown a second before. */
    private void burst() {
        playSound(this, DofusSoundEventRegistry.KARDORIM_CRACK_VOICE, 1.2f, 1f);
        Set<Player> struck = new HashSet<>();
        for (int ring = 0; ring < RING_RADII.length; ring++) {
            double turn = this.random.nextDouble() * Math.PI * 2;
            for (int k = 0; k < RING_SPIKES[ring]; k++) {
                double angle = turn + Math.PI * 2 * k / RING_SPIKES[ring];
                Vec3 at = this.position().add(Math.cos(angle) * RING_RADII[ring], 0, Math.sin(angle) * RING_RADII[ring]);
                this.spike(this.onGround(at), RING_WARNING_TICKS + ring * RING_DELAY_TICKS, struck);
            }
        }
    }

    @Override
    public void tick() {
        super.tick();
        // rested, his fight over: the next one from the start
        if (this.fallen > 0 && this.getFight() == null && this.serverLevel() != null && this.getHealth() >= this.getMaxHealth()) {
            this.fallen = 0;
        }
    }

    // as low as his bones while he is a heap
    @Override
    protected EntityDimensions getDefaultDimensions(Pose pose) {
        // also called before its data is there
        return this.entityData != null && isHeap(this.entityData.get(STATE)) ? HEAP : super.getDefaultDimensions(pose);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> data) {
        super.onSyncedDataUpdated(data);
        if (STATE.equals(data)) {
            this.refreshDimensions();
        }
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        output.putInt(FALLEN, this.fallen);
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        this.fallen = input.getIntOr(FALLEN, 0);
    }

    // --- his entrance and his death ---------------------------------------------------------------------------------

    /**
     * animation.model.spawn: a heap of bones shivers, his legs get up, his rib cage, his arms; his hand finds his skull,
     * puts it on backwards, turns it the right way; then he raises his sword and roars.
     */
    private void enter(int tick) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 at = this.position();
        switch (tick) {
            case 1, 5, 9, 13 -> {
                this.playSoundAt(at, DofusSoundEventRegistry.CHAFER_STEP, 1f, 0.6f + 0.03f * tick);
                this.bones(at, 5, 0.5);
            }
            case 16 -> {
                this.playSoundAt(at, DofusSoundEventRegistry.CHAFER_DEATH, 1f, 0.8f);
                this.playSoundAt(at, DofusSoundEventRegistry.KARDORIM_STEP, 1.2f, 0.8f);
                this.bones(at, 20, 0.5);
            }
            case 28 -> {
                this.playSoundAt(at, DofusSoundEventRegistry.KARDORIM_STEP, 1.2f, 0.9f);
                this.bones(at.add(0, 1.3, 0), 14, 0.4);
            }
            case 40, 46 -> {
                this.playSoundAt(at, DofusSoundEventRegistry.KARDORIM_STEP, 1.2f, 0.6f + 0.01f * tick);
                this.bones(at.add(0, 1.6, 0), 8, 0.6);
            }
            case 52 -> this.playSoundAt(at, DofusSoundEventRegistry.CHAFER_STEP, 1f, 0.8f);
            // on backwards, then turned with a crack
            case 60 -> this.playSoundAt(at, DofusSoundEventRegistry.KARDORIM_STEP, 1.2f, 1.3f);
            case 66 -> {
                this.playSoundAt(at, DofusSoundEventRegistry.CHAFER_HURT, 1.2f, 1f);
                this.bones(at.add(0, 2.4, 0), 8, 0.2);
            }
            case 74 -> {
                playSound(this, DofusSoundEventRegistry.KARDORIM_CALL, 1.2f, 1f);
                playSound(this, DofusSoundEventRegistry.KARDORIM_CRACK_VOICE, 1.5f, 1f);
                this.playEffect(DofusEntityRegistry.KARDORIB_CALL, at);
            }
            default -> {
            }
        }
    }

    @Override
    public void die(DamageSource source) {
        boolean dying = !this.isRemoved() && !this.dead;
        super.die(source);
        if (dying) {
            setState(this, EntityState.IDLING);
            this.triggerAnim(ATTACK_CONTROLLER, DEATH_TRIGGER);
        }
    }

    /** The death of every mob, as long as his own: he burns away on the spot, the ghost of his skull rising. */
    @Override
    protected void tickDeath() {
        this.deathTime++;
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        if (this.deathTime == GHOST_TICK) {
            this.playEffect(DofusEntityRegistry.SKULL_GHOST, this.position());
        }
        if (this.deathTime >= DEATH_TICKS && !this.isRemoved()) {
            this.remove(RemovalReason.KILLED);
        }
    }

    // --- animations and sounds --------------------------------------------------------------------------------------

    @Override
    @Nullable
    protected RawAnimation stateAnimation(EntityState state) {
        return switch (state) {
            case COLLAPSING -> COLLAPSE_ANIM;
            case SCATTERED -> SCATTERED_ANIM;
            case RISING -> RISE_ANIM;
            case STUNNED -> STUNNED_ANIM;
            default -> super.stateAnimation(state);
        };
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(SUMMON_TRIGGER, SUMMON_ANIM).triggerableAnim(DEATH_TRIGGER, DEATH_ANIM);
    }

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.KARDORIM_STEP;
    }

    @Override
    @Nullable
    protected SoundEvent getAmbientSound() {
        return isHeap(this.entityData.get(STATE)) ? null : DofusSoundEventRegistry.KARDORIM_TWIRL;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 240;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.CHAFER_PIKEMAN_HURT;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.KARDORIM_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.KARDORIM_DEATH;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.KARDORIM_DEATH_VOICE;
    }
}
