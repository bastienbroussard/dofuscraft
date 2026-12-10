package com.dofuscraft.entity.spell;

import com.dofuscraft.entity.VilinsektEntity;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.network.protocol.game.ClientboundSetEntityDataPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The puddle of ear wax of the gluwax (Badigeonnage de Cérumen, its glyph 5285, FX 3066), on 2 cells around where it
 * smeared it, for 2 turns (made by tools/models/vilinsekt_spell_fx.py: spreading, its heart glowing, sinking away). The
 * players in it at the start of each of their turns lose 2 movement points and 10 dodge for a turn: here at
 * {@link #FIRST_HIT_TICKS}, then a turn later. Unlike Dofus, it does no damage (the gluwax hits with its cotton bud),
 * and the wax sticks, slowing the players walking in it. Never saved.
 */
public class WaxGlyphEntity extends SpellFxEntity implements ParticleScale.Sized {
    private static final RawAnimation SPREAD = RawAnimation.begin().thenPlay("animation.model.spawn").thenLoop("animation.model.idle");
    private static final RawAnimation FADE = RawAnimation.begin().thenPlay("animation.model.fade");
    public static final int LIFETIME_TICKS = 2 * Spell.TURN_TICKS;
    private static final int FADE_TICKS = 10;
    // spread then, as their turn starts: then a turn later
    private static final int FIRST_HIT_TICKS = 20;
    // how much slower the players walk in it, and how high above it they still stick
    private static final double STICKY = 0.45;
    private static final double HEIGHT = 0.5;
    private static final int WAX_COLOR = 0xD88A2A;
    // whether the players stick in it, known by their clients, which move them
    private static final EntityDataAccessor<Boolean> STICKS = SynchedEntityData.defineId(WaxGlyphEntity.class, EntityDataSerializers.BOOLEAN);

    // the radius of its model (tools/models/vilinsekt_spell_fx.py) in blocks, at the size 1: its radius is this times its
    // size, known by the clients too (they slow their player down themselves, the server can't)
    public static final double MODEL_RADIUS = 2.5;

    @Nullable
    private VilinsektEntity caster;
    // for how long the players don't stick in it yet, on the server
    private int looseTicks;

    public WaxGlyphEntity(EntityType<?> type, Level level) {
        super(type, level, LIFETIME_TICKS);
    }

    /** Smeared by the gluwax at this spot, on this many blocks around it. */
    public static void smear(ServerLevel level, VilinsektEntity caster, Vec3 at, double radius) {
        WaxGlyphEntity glyph = DofusEntityRegistry.WAX_GLYPH.create(level, EntitySpawnReason.TRIGGERED);
        if (glyph == null) {
            return;
        }
        glyph.caster = caster;
        glyph.setPos(at);
        glyph.setYRot(caster.getRandom().nextFloat() * 360f);
        glyph.setSize((float) (radius / MODEL_RADIUS));
        level.addFreshEntity(glyph);
    }

    /**
     * The player doesn't stick for that long in the puddles he is in: thrown by an insect, pulled by the cotton bud of
     * the gluwax that smeared it under him, the wax would stop him at once. His client knows it at once, before his
     * speed sent next.
     */
    public static void letGo(Player player, int ticks) {
        for (WaxGlyphEntity glyph : player.level().getEntitiesOfClass(WaxGlyphEntity.class, player.getBoundingBox().inflate(1),
                glyph -> glyph.playersInside().contains(player))) {
            glyph.looseTicks = ticks;
            glyph.entityData.set(STICKS, false);
            List<SynchedEntityData.DataValue<?>> data = glyph.entityData.getNonDefaultValues();
            if (player instanceof ServerPlayer thrown && data != null) {
                thrown.connection.send(new ClientboundSetEntityDataPacket(glyph.getId(), data));
            }
        }
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(STICKS, true);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> accessor) {
        super.onSyncedDataUpdated(accessor);
        if (STICKS.equals(accessor) && !this.entityData.get(STICKS)) {
            // what it made them stick for their next move forgotten: it would take their throw away
            for (Player player : this.playersInside()) {
                player.makeStuckInBlock(Blocks.HONEY_BLOCK.defaultBlockState(), Vec3.ZERO);
            }
        }
    }

    /** Its particles at the size of the insects that smear it. */
    @Override
    public float getScale() {
        return VilinsektEntity.SCALE;
    }

    @Override
    public void tick() {
        super.tick();
        List<Player> inside = this.playersInside();
        // stuck in the wax while they walk in it: on their client, which moves them
        if (this.entityData.get(STICKS)) {
            for (Player player : inside) {
                player.makeStuckInBlock(Blocks.HONEY_BLOCK.defaultBlockState(), new Vec3(STICKY, 1, STICKY));
            }
        }
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        if (this.looseTicks > 0 && --this.looseTicks == 0) {
            this.entityData.set(STICKS, true);
        }
        if (this.tickCount >= FIRST_HIT_TICKS && (this.tickCount - FIRST_HIT_TICKS) % Spell.TURN_TICKS == 0
                && this.tickCount < LIFETIME_TICKS - FADE_TICKS) {
            this.burn(world, inside);
        }
    }

    // the start of a turn of the players in it
    private void burn(ServerLevel world, List<Player> inside) {
        double radius = this.radius();
        world.sendParticles(new DustParticleOptions(WAX_COLOR, 1f), this.getX(), this.getY() + 0.05 * this.getSize(), this.getZ(),
                16, radius / 2, 0.02, radius / 2, 0);
        if (this.caster == null || !this.caster.isAlive()) {
            return;
        }
        for (Player player : inside) {
            Spell.Removal removal = Spell.GLUWAX_SMEARWAX_MP;
            PointsRemoval.takeOff(player, removal, removal.amount(), removal.amount(), this.caster);
            player.addEffect(new MobEffectInstance(DofusEffectRegistry.DODGE_LOSS, Spell.TURN_TICKS, 1), this.caster);
        }
    }

    private double radius() {
        return MODEL_RADIUS * this.getSize();
    }

    private List<Player> playersInside() {
        double height = HEIGHT * this.getSize();
        double radius = this.radius();
        return this.level().getEntitiesOfClass(Player.class,
                new AABB(this.position(), this.position()).inflate(radius, height, radius),
                player -> player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player)
                        && Math.hypot(player.getX() - this.getX(), player.getZ() - this.getZ()) <= radius
                        && player.getY() >= this.getY() - 0.1 * height);
    }

    @Override
    protected RawAnimation animation() {
        return SPREAD;
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        // spreads, glows, then sinks away at its end: the clients know its lifetime from its type
        controllers.add(new AnimationController<>("play", state -> state.setAndContinue(
                this.tickCount >= LIFETIME_TICKS - FADE_TICKS ? FADE : SPREAD)));
    }
}
