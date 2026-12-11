package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.HealthRegeneration;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.entity.ai.DofusEntityBrain;
import com.dofuscraft.entity.ai.EntityEvent;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.registry.DofusAttributeRegistry;
import com.dofuscraft.registry.DofusTrackedDataHandlerRegistry;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;

/**
 * A mob of Dofus: its AI is a brain going from a behavior to the next (see DofusEntityBrain), and it has the
 * characteristics of Dofus (see Characteristic), action points to cast its spells and movement points for its speed.
 * A monster of Dofus gets one of its grades at random when it appears ({@link #getGrades}, or {grade:3} when
 * summoned): its level, shown above it, its health, characteristics and resistances, and the experience it gives
 * when killed.
 * <p>
 * It fights the players in fights (see Fights): its targets are the players of its fight, and it gets its health back
 * once out of one.
 */
public abstract class DofusMobEntity extends PathfinderMob {
    public static final EntityDataAccessor<EntityState> STATE;
    // the level of its grade, for the clients: 0 without one
    public static final EntityDataAccessor<Integer> LEVEL;
    private static final String GRADE = "grade";
    private static final String ENTERED = "entered";
    // nothing pushes it back while it charges, see updateSteadiness
    private static final AttributeModifier CHARGING_STEADINESS = new AttributeModifier(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "charging"), 1, AttributeModifier.Operation.ADD_VALUE);

    protected final DofusEntityBrain brain = new DofusEntityBrain(this);
    private final List<EntityEvent> events = new ArrayList<>();
    // from 1, 0 before it gets one
    private int grade;
    // it made its entrance (spawnState) already: saved, it doesn't make it again when loaded
    private boolean entered;
    @Nullable
    private Fight fight;
    // hit by a spell, it stops where it is for this long, then not again for that long, whatever hits it: no flurry of
    // blows can nail it to the spot
    private static final int FLINCH_TICKS = 8;
    private static final int FLINCH_REST_TICKS = 12;
    private long flinchedAt = -FLINCH_TICKS - FLINCH_REST_TICKS;
    // the movement points its speed was worked out for, see updateSpeed
    private double speedPoints = -1;
    private float speedScale = -1;
    // a boss: its health at the top of the screens, see getBossBarColor
    @Nullable
    private ServerBossEvent bossBar;

    protected DofusMobEntity(EntityType<? extends DofusMobEntity> entityType, Level world) {
        super(entityType, world);

        if (!world.isClientSide()) {
            this.initBrain();
        }
    }

    /** The attributes of a mob with the characteristics of Dofus, its action points included. */
    public static AttributeSupplier.Builder createDofusMobAttributes() {
        AttributeSupplier.Builder attributes = createMobAttributes();
        for (Characteristic characteristic : Characteristic.values()) {
            attributes.add(characteristic.getAttribute());
        }
        return attributes;
    }

    /** The grades it can have, as in Dofus: none for a mob that isn't a monster of Dofus. */
    protected List<MobGrade> getGrades() {
        return List.of();
    }

    /** A variant of its texture for the clients, e.g. the color of a piwi, or null. */
    @Nullable
    public String getTextureVariant() {
        return null;
    }

    /** The level of its grade, 0 without one. */
    public int getDofusLevel() {
        return this.entityData.get(LEVEL);
    }

    /** Its grade, from 1; 0 before it gets one. */
    public int getGrade() {
        return this.grade;
    }

    /** Gives it a grade, from 1, with all its health. */
    public void setGrade(int grade) {
        List<MobGrade> grades = this.getGrades();
        if (grades.isEmpty()) {
            return;
        }
        this.grade = Mth.clamp(grade, 1, grades.size());
        MobGrade values = grades.get(this.grade - 1);
        values.apply(this);
        this.entityData.set(LEVEL, values.level());
        this.setHealth(this.getMaxHealth());
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        if (this.grade > 0) {
            output.putInt(GRADE, this.grade);
        }
        output.putBoolean(ENTERED, true);
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        this.entered = input.getBooleanOr(ENTERED, false);
        int grade = input.getIntOr(GRADE, 0);
        List<MobGrade> grades = this.getGrades();
        if (grade > 0 && !grades.isEmpty()) {
            MobGrade values = grades.get(Mth.clamp(grade, 1, grades.size()) - 1);
            if (values.isApplied(this)) {
                // saved with it: its health too, its values brought up to the ones of its grade now (the parries of
                // the points, added later)
                this.grade = Mth.clamp(grade, 1, grades.size());
                values.apply(this);
                this.entityData.set(LEVEL, values.level());
            } else {
                // summoned with {grade:3}
                this.setGrade(grade);
            }
        }
    }

    @Override
    public void tick() {
        super.tick();

        // handle ai
        if (!this.level().isClientSide()) {
            // a grade at random when it appears, or when loaded from before it had one
            if (this.grade == 0 && !this.getGrades().isEmpty()) {
                this.setGrade(1 + this.random.nextInt(this.getGrades().size()));
            }
            this.updateSpeed();
            this.enterOnce();
            this.brain.tick();
            // after the brain, which may have just started or ended a charge
            this.updateSteadiness();
            this.updateBossBar();
            // its wounds heal out of a fight, like the ones of the players
            if (this.fight == null && this.isAlive() && this.tickCount % HealthRegeneration.INTERVAL_TICKS == 0) {
                HealthRegeneration.heal(this);
            }
        }

        // handle events
        if (!this.level().isClientSide()) {
            var triggeredEvents = new ArrayList<EntityEvent>();

            // a copy: an event can plan another one
            for (var event : List.copyOf(this.events)) {
                event.increment();
                if (event.shouldBeTriggered()) {
                    event.getCallback().run();
                    triggeredEvents.add(event);
                }
            }

            this.events.removeAll(triggeredEvents);
        }
    }

    /**
     * Its entrance as it appears (summoned, or out of the ground of its dungeon room): the state it starts in, e.g. the
     * roar of the royal gobball, its behavior then going on to its target (see enterOnce). IDLING, the default, for none.
     */
    protected EntityState spawnState() {
        return EntityState.IDLING;
    }

    /**
     * Its entrance, on its first tick in the world, whichever way it got there: summoned (with data or not), or out of
     * the ground of its dungeon room, already turned on a player (its target waits for the end of its entrance).
     */
    private void enterOnce() {
        if (this.entered) {
            return;
        }
        this.entered = true;
        EntityState entrance = this.spawnState();
        if (entrance != EntityState.IDLING && this.brain.hasBehavior(entrance)) {
            this.entityData.set(STATE, entrance);
        }
    }

    /**
     * A boss: it has a big red health bar at the top of the screens of the players of its fight, as the bosses of
     * Minecraft have (then no label over it, see MobLabels). False for the other mobs.
     */
    public boolean isBoss() {
        return false;
    }

    /**
     * Its boss bar follows its name, level and health, shown to the players of its fight only: not to the ones of the
     * other rooms of its dungeon, nor anymore once it is dead.
     */
    private void updateBossBar() {
        if (!this.isBoss()) {
            return;
        }
        Component name = this.getDofusLevel() > 0
                ? Component.translatable("dofuscraft.mob.name_level", this.getName(), this.getDofusLevel())
                : this.getName();
        if (this.bossBar == null) {
            this.bossBar = new ServerBossEvent(this.getUUID(), name, BossEvent.BossBarColor.RED, BossEvent.BossBarOverlay.PROGRESS);
        } else {
            // sent only when changed
            this.bossBar.setName(name);
        }
        this.bossBar.setProgress(Mth.clamp(this.getHealth() / this.getMaxHealth(), 0.0F, 1.0F));
        List<ServerPlayer> shown = this.fight != null && this.isAlive() ? this.fight.participants() : List.of();
        for (ServerPlayer player : List.copyOf(this.bossBar.getPlayers())) {
            if (!shown.contains(player)) {
                this.bossBar.removePlayer(player);
            }
        }
        shown.forEach(this.bossBar::addPlayer);
    }

    @Override
    public void onRemoval(RemovalReason reason) {
        super.onRemoval(reason);
        if (this.bossBar != null) {
            this.bossBar.removeAllPlayers();
        }
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(STATE, EntityState.IDLING);
        builder.define(LEVEL, 0);
    }

    protected void initBrain() {
        // nothing
    }

    public DofusEntityBrain getDofusBrain() {
        return this.brain;
    }

    public void setDelayedEvent(int ticks, Runnable callback) {
        this.events.add(new EntityEvent(ticks, callback));
    }

    /**
     * Nothing pushes it back while it charges (the gobball war chief, the royal gobball): its knockback resistance is
     * full then, back to its own after. Out of its charge, the pushes of the spells, like the Flèche de Recul, move it.
     */
    private void updateSteadiness() {
        // without creating its attribute for nothing: a mob saves the ones created
        boolean charging = this.entityData.get(STATE) == EntityState.CHARGING;
        if (charging == this.getAttributes().hasModifier(Attributes.KNOCKBACK_RESISTANCE, CHARGING_STEADINESS.id())) {
            return;
        }
        AttributeInstance resistance = this.getAttribute(Attributes.KNOCKBACK_RESISTANCE);
        if (resistance == null) {
            return;
        }
        if (charging) {
            resistance.addTransientModifier(CHARGING_STEADINESS);
        } else {
            resistance.removeModifier(CHARGING_STEADINESS.id());
        }
    }

    /**
     * Its speed follows its movement points, the same for all the mobs (see MovementPoints#mobSpeed): a mob losing
     * some, taken off by a spell for a while (MovementPoints#locked), slows down at once, and stops with none. A tiny
     * mob (see Miniature) covers as many cells at its size: its speed times the root of its scale, a mob moving as fast
     * as the square of its speed.
     */
    private void updateSpeed() {
        double points = this.getAttributeValue(DofusAttributeRegistry.MOVEMENT_POINTS) - MovementPoints.locked(this);
        float scale = this.getScale();
        if (points != this.speedPoints || scale != this.speedScale) {
            this.speedPoints = points;
            this.speedScale = scale;
            this.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(MovementPoints.mobSpeed(points) * Math.sqrt(scale));
        }
    }

    /**
     * Hit by a spell: it stops walking for a moment, in place of being knocked back. What it is doing goes on (a blow it
     * already started lands), and nothing stops a charge nor a leap, which have their own speed.
     */
    public void flinch() {
        long now = this.level().getGameTime();
        if (now - this.flinchedAt >= FLINCH_TICKS + FLINCH_REST_TICKS) {
            this.flinchedAt = now;
        }
    }

    @Override
    public void travel(Vec3 input) {
        super.travel(this.level().getGameTime() - this.flinchedAt < FLINCH_TICKS ? Vec3.ZERO : input);
    }

    /** Turns the whole mob, body and head, to this yaw in degrees. */
    public void setFacing(float yaw) {
        this.setYRot(yaw);
        this.setYBodyRot(yaw);
        this.setYHeadRot(yaw);
    }

    /** The yaw in degrees of a horizontal direction, the opposite of {@code Vec3.directionFromRotation(0, yaw)}. */
    public static float yawOf(Vec3 direction) {
        return (float) Math.toDegrees(Math.atan2(direction.z, direction.x)) - 90f;
    }

    public static float yawTowards(Vec3 from, Vec3 to) {
        return yawOf(to.subtract(from));
    }

    /**
     * The attack target in memory, as long as it can still be attacked: a player of its fight, wherever it is (see
     * Fight#hasParticipant). Otherwise it is forgotten and this returns null.
     */
    @Nullable
    public LivingEntity getValidAttackTarget() {
        if (this.brain.getMemory(MemoryCell.ATTACK_TARGET) instanceof Player target
                && this.fight != null && this.fight.hasParticipant(target)) {
            return target;
        }
        this.brain.setMemory(MemoryCell.ATTACK_TARGET, null);
        return null;
    }

    /** Its fight, null out of one. */
    @Nullable
    public Fight getFight() {
        return this.fight;
    }

    /** Only for Fight, which keeps its mobs. */
    public void setFight(@Nullable Fight fight) {
        this.fight = fight;
    }

    /**
     * It joined the fight another mob of its zone started: it turns on the closest player of the fight, unless it
     * already has a target. Other AIs may pick another way.
     */
    public void onFightJoined() {
        if (this.fight == null || this.getValidAttackTarget() != null) {
            return;
        }
        Player closest = this.fight.closestParticipant(this);
        if (closest != null) {
            this.attack(closest);
        }
    }

    /**
     * Its fight ended, no player left in it: it forgets its target, and its AI goes back to exploring once done with
     * what it is doing (its behaviors see that it has no target anymore).
     */
    public void onFightLeft() {
        this.brain.setMemory(MemoryCell.ATTACK_TARGET, null);
    }

    /**
     * Turns on this player of its fight, unless it already has a target: it runs at it if it was idle and has a
     * behavior for that (APPROACHING). Mobs that can't fight back (no APPROACHING) keep doing what they do, their AI
     * finding the player of its fight by itself.
     */
    protected void attack(Player player) {
        if (this.getValidAttackTarget() != null) {
            return;
        }
        this.brain.setMemory(MemoryCell.ATTACK_TARGET, player);
        if (this.entityData.get(STATE) == EntityState.IDLING && this.brain.hasBehavior(EntityState.APPROACHING)) {
            this.entityData.set(STATE, EntityState.APPROACHING);
        }
    }

    /**
     * Called to the attack by a chief of its fight (see GobballWarChiefEntity): it turns on this player of its fight,
     * even if it had another target, and runs at it if it was idle. Its other behaviors go on, with the new target.
     */
    public void rallyTo(Player player) {
        if (this.fight == null || !this.fight.hasParticipant(player)) {
            return;
        }
        this.brain.setMemory(MemoryCell.ATTACK_TARGET, player);
        EntityState state = this.entityData.get(STATE);
        if ((state == EntityState.IDLING || state == EntityState.WAITING) && this.brain.hasBehavior(EntityState.APPROACHING)) {
            this.entityData.set(STATE, EntityState.APPROACHING);
        }
    }

    /** Whether winning against it gives the experience of its grade. */
    protected boolean givesExperience() {
        return true;
    }

    /**
     * Like in Dofus, the experience of its grade goes to the players who won: the ones of its fight as it dies, shared
     * by the formulas of Dofus for a group (see PlayerLevel). None out of a fight. It leaves its fight.
     */
    @Override
    public void die(DamageSource source) {
        boolean dying = !this.isRemoved() && !this.dead;
        List<ServerPlayer> winners = dying && this.fight != null ? this.fight.participants() : List.of();
        super.die(source);
        if (!dying) {
            return;
        }
        Fights.leave(this);
        if (this.grade > 0 && !winners.isEmpty() && this.givesExperience()) {
            MobGrade grade = this.getGrades().get(this.grade - 1);
            PlayerLevel.winFight(winners, grade.level(), grade.experience());
        }
    }

    /**
     * Whether an attack of a mob hurting all there is in its way or around it (a charge, a wave...) hits this: the
     * players, their bombs, the other creatures, but never the other mobs of Dofus, on its side as in Dofus.
     */
    public static boolean canHit(@Nullable Entity attacker, Entity victim) {
        return victim != attacker && victim.isAlive() && !(victim instanceof DofusMobEntity)
                && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(victim);
    }

    /** Never hurt by another mob of Dofus, whatever its attack; their heals and their buffs are no damage. */
    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        if (source.getEntity() instanceof DofusMobEntity attacker && attacker != this) {
            return false;
        }
        // hit by a player (an arrow from afar too): it gets into a fight with it, and turns on it if it had no target
        if (source.getEntity() instanceof ServerPlayer player && Fights.canFight(player) && this.isAlive()) {
            Fights.engage(this, player);
            this.attack(player);
        }

        float healthBefore = this.getHealth();
        boolean hurt = super.hurtServer(world, source, amount);
        DamageNumberPayload.healthLost(this, healthBefore);
        return hurt;
    }

    static {
        STATE = SynchedEntityData.defineId(DofusMobEntity.class, DofusTrackedDataHandlerRegistry.STATE);
        LEVEL = SynchedEntityData.defineId(DofusMobEntity.class, EntityDataSerializers.INT);
    }
}
