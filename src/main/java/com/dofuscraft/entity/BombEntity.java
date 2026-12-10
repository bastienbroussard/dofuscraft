package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.RogueSpells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animatable.GeoEntity;
import net.minecraft.core.Holder;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;

/**
 * A bomb of the Rogue (Explobombe, monster 3112 of Dofus 3), thrown by his spell (ThrownBombEntity) where it lands: a
 * creature with its health points, more the higher the level of the Rogue, and its resistances, which stays where it is
 * until it explodes. Its Combo starts at I and goes up by II at every turn of the Rogue it lives through, by I each time
 * he throws another bomb at it or detonates it, up to XV: its explosion is that much stronger (see RogueSpells), and it
 * grows with it. Two of his bombs in a line make a wall of fire between them (BombWalls).
 * <p>
 * Killed by anything but a spell making it explode, it dies without exploding, like in Dofus. Nobody moves it by walking
 * into it. It is gone in a puff of smoke (see vanish) as its Rogue gets into a fight, so that he can't prepare it, as he
 * gets out of it, and with him (out of the world, dead, logged out); never saved.
 */
public class BombEntity extends Mob implements GeoEntity {
    private static final EntityDataAccessor<Integer> COMBO = SynchedEntityData.defineId(BombEntity.class, EntityDataSerializers.INT);
    // the Rogue, for the clients: his id in the world, -1 if none
    private static final EntityDataAccessor<Integer> OWNER = SynchedEntityData.defineId(BombEntity.class, EntityDataSerializers.INT);
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.model.idle");

    /** Its Combo, from I to XV. */
    public static final int MAX_COMBO = 15;
    // its Combo goes up by this much at every turn of the Rogue it lives through
    private static final int COMBO_PER_TURN = 2;
    // the bonus of its explosion at each Combo, in percent (spell 20500 of Dofus 3)
    private static final int[] COMBO_BONUS = {0, 20, 40, 60, 80, 100, 120, 140, 160, 190, 220, 250, 280, 320, 360};
    // drawn this much bigger at each Combo past I (+5 % of size in Dofus)
    private static final float GROWTH_PER_COMBO = 0.05f;
    // its health: like a summon of Dofus, more the higher the level of its Rogue
    private static final int BASE_HEALTH = 10;
    private static final int HEALTH_PER_LEVEL = 2;
    // its resistances, in percent, of monster 3112
    private static final int RESISTANCE = 10;
    private static final int FIRE_RESISTANCE = 30;

    /**
     * The bombs in each world, of both sides: to find the ones of a Rogue. By world, a bomb and its copy on the client
     * being equal (the same id: see Entity#equals).
     */
    private static final Map<Level, Set<BombEntity>> LIVE = new WeakHashMap<>();

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    @Nullable
    private UUID owner;
    // the rank of Explobombe it was thrown with
    private int rank = 1;
    // its Combo got from spells, besides the one of the turns
    private int extraCombo;
    // its shield of Botte, for that many more ticks
    private int shieldTicks;
    // lit by an explosion: explodes in that many ticks, with that bonus in percent (see RogueSpells#detonate)
    private int fuse = -1;
    private int chainBonus;

    public BombEntity(EntityType<? extends BombEntity> type, Level level) {
        super(type, level);
        this.setPersistenceRequired();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return DofusMobEntity.createDofusMobAttributes()
                .add(Attributes.MAX_HEALTH, BASE_HEALTH)
                .add(Attributes.MOVEMENT_SPEED, 0)
                // it stays where it is when hit: only the pushes of the spells move it
                .add(Attributes.KNOCKBACK_RESISTANCE, 1);
    }

    /**
     * Thrown by this Rogue with this rank of Explobombe, that many times its normal size (the one of the Rogue as he
     * threw it, see Miniature#scale): its health and resistances, its size.
     */
    public void setUp(Player owner, int rank, float scale) {
        this.owner = owner.getUUID();
        this.entityData.set(OWNER, owner.getId());
        this.rank = rank;
        set(this.getAttribute(Attributes.MAX_HEALTH), BASE_HEALTH + HEALTH_PER_LEVEL * PlayerLevel.getLevel(owner));
        for (Characteristic resistance : List.of(Characteristic.NEUTRAL_RESISTANCE, Characteristic.EARTH_RESISTANCE,
                Characteristic.WATER_RESISTANCE, Characteristic.AIR_RESISTANCE)) {
            set(this.getAttribute(resistance.getAttribute()), RESISTANCE);
        }
        set(this.getAttribute(Characteristic.FIRE_RESISTANCE.getAttribute()), FIRE_RESISTANCE);
        this.setHealth(this.getMaxHealth());
        if (scale != 1) {
            // as small as its Rogue, like him with the Baguette Rikiki: its box and its model (the scale is sent to the
            // clients), its fall and the height it steps up when pushed, an eighth as much for a tiny one
            for (Holder<Attribute> shrunk : List.of(Attributes.SCALE, Attributes.GRAVITY, Attributes.STEP_HEIGHT,
                    Attributes.SAFE_FALL_DISTANCE)) {
                AttributeInstance attribute = this.getAttribute(shrunk);
                set(attribute, attribute != null ? attribute.getBaseValue() * scale : 0);
            }
            AttributeInstance fallDamage = this.getAttribute(Attributes.FALL_DAMAGE_MULTIPLIER);
            set(fallDamage, fallDamage != null ? fallDamage.getBaseValue() / scale : 0);
            this.refreshDimensions();
        }
    }

    private static void set(@Nullable AttributeInstance attribute, double value) {
        if (attribute != null) {
            attribute.setBaseValue(value);
        }
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(COMBO, 1);
        builder.define(OWNER, -1);
    }

    /** The bombs of this Rogue in his world, on this side. */
    public static List<BombEntity> of(Player owner) {
        List<BombEntity> bombs = new ArrayList<>();
        for (BombEntity bomb : LIVE.getOrDefault(owner.level(), Set.of())) {
            if (bomb.isOwnedBy(owner) && bomb.isAlive() && !bomb.isRemoved()) {
                bombs.add(bomb);
            }
        }
        return bombs;
    }

    /** The bombs in this world, on its side. */
    public static List<BombEntity> in(Level level) {
        List<BombEntity> bombs = new ArrayList<>();
        for (BombEntity bomb : LIVE.getOrDefault(level, Set.of())) {
            if (bomb.isAlive() && !bomb.isRemoved()) {
                bombs.add(bomb);
            }
        }
        return bombs;
    }

    public boolean isOwnedBy(Entity entity) {
        return this.level().isClientSide() ? this.entityData.get(OWNER) == entity.getId() : entity.getUUID().equals(this.owner);
    }

    /** The id of its Rogue in the world, the same on both sides: to tell the bombs of each apart. */
    public int ownerId() {
        return this.entityData.get(OWNER);
    }

    /** Its Rogue, on the server; null if he isn't in its world. */
    @Nullable
    public Player getOwner() {
        return this.owner != null ? this.level().getPlayerByUUID(this.owner) : null;
    }

    /** The rank of Explobombe it was thrown with. */
    public int rank() {
        return this.rank;
    }

    public int getCombo() {
        return this.entityData.get(COMBO);
    }

    /** The bonus of its explosion, in percent, at its Combo. */
    public int comboBonus() {
        return COMBO_BONUS[Mth.clamp(this.getCombo(), 1, MAX_COMBO) - 1];
    }

    /** How much bigger it is drawn, at its Combo. */
    public float growth() {
        return 1 + GROWTH_PER_COMBO * (Mth.clamp(this.getCombo(), 1, MAX_COMBO) - 1);
    }

    /** It gets that much more Combo (a bomb thrown at it, Détonateur). */
    public void addCombo(int combo) {
        this.extraCombo += combo;
        this.updateCombo();
    }

    private void updateCombo() {
        int combo = Math.min(MAX_COMBO, 1 + this.extraCombo + COMBO_PER_TURN * (this.tickCount / Spell.TURN_TICKS));
        if (combo != this.getCombo()) {
            this.entityData.set(COMBO, combo);
        }
    }

    /** Lit by an explosion: it explodes in that many ticks, with that bonus in percent. Once. */
    public void light(int ticks, int bonus) {
        if (this.fuse < 0) {
            this.fuse = Math.max(ticks, 0);
            this.chainBonus = bonus;
        }
    }

    /** About to explode, lit already. */
    public boolean isLit() {
        return this.fuse >= 0;
    }

    /** Gone at once in a puff of smoke, without exploding. */
    public void vanish() {
        if (this.level() instanceof ServerLevel level && !this.isRemoved()) {
            float scale = this.getScale();
            level.sendParticles(ParticleTypes.POOF, this.getX(), this.getY() + 0.4 * scale, this.getZ(), 12, 0.25 * scale, 0.25 * scale,
                    0.25 * scale, 0.02);
            level.sendParticles(ParticleTypes.LARGE_SMOKE, this.getX(), this.getY() + 0.5 * scale, this.getZ(), 4, 0.2 * scale,
                    0.2 * scale, 0.2 * scale, 0.01);
            this.discard();
        }
    }

    // the bodies walking into it, the explosions: only the spells of the Rogue move it (see RogueSpells)
    @Override
    public void push(double x, double y, double z) {
    }

    /** A shield of that many points for that many ticks (Botte), replacing the one it had. */
    public void shield(float points, int ticks) {
        set(this.getAttribute(Attributes.MAX_ABSORPTION), points);
        this.setAbsorptionAmount(points);
        this.shieldTicks = ticks;
    }

    @Override
    public void tick() {
        super.tick();
        LIVE.computeIfAbsent(this.level(), level -> Collections.newSetFromMap(new WeakHashMap<>())).add(this);
        if (this.level().isClientSide()) {
            // its fuse burning
            if (this.random.nextInt(4) == 0) {
                Vec3 tip = this.fuseTip();
                this.level().addParticle(ParticleTypes.SMALL_FLAME, tip.x, tip.y, tip.z, 0, 0.01, 0);
            }
            return;
        }
        Player owner = this.getOwner();
        if (owner == null || !owner.isAlive()) {
            this.vanish();
            return;
        }
        this.updateCombo();
        if (this.shieldTicks > 0 && --this.shieldTicks == 0) {
            this.setAbsorptionAmount(0);
        }
        if (this.fuse > 0) {
            this.fuse--;
        } else if (this.fuse == 0) {
            this.fuse = -1;
            RogueSpells.blast((ServerLevel) this.level(), owner, this.rank, this.position(), this.chainBonus, this.getScale());
            this.discard();
        }
    }

    /** Where the tip of its fuse is, about. */
    private Vec3 fuseTip() {
        return this.position().add(0, 1.2 * this.growth() * this.getScale(), 0);
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
        float healthBefore = this.getHealth();
        boolean hurt = super.hurtServer(level, source, amount);
        DamageNumberPayload.healthLost(this, healthBefore);
        return hurt;
    }

    // killed: gone at once, without exploding
    @Override
    protected void tickDeath() {
        this.vanish();
    }

    @Override
    protected @Nullable SoundEvent getHurtSound(DamageSource source) {
        return switch (this.random.nextInt(3)) {
            case 0 -> DofusSoundEventRegistry.BOMB_HIT_1;
            case 1 -> DofusSoundEventRegistry.BOMB_HIT_2;
            default -> DofusSoundEventRegistry.BOMB_HIT_3;
        };
    }

    @Override
    protected @Nullable SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.BOMB_DEATH;
    }

    @Override
    public SoundSource getSoundSource() {
        return SoundSource.PLAYERS;
    }

    @Override
    public boolean shouldDropExperience() {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }

    @Override
    public void onRemoval(RemovalReason reason) {
        super.onRemoval(reason);
        Set<BombEntity> live = LIVE.get(this.level());
        if (live != null) {
            live.remove(this);
        }
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>("idle", state -> state.setAndContinue(IDLE)));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
