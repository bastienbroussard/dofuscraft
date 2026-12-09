package com.dofuscraft.entity.spell;

import com.dofuscraft.Miniature;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.IopSpells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.RawAnimation;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The two fists of rock of Concentration (IopSpells#concentration), like the FX of Dofus 3: they form on both sides
 * of the creature the Iop aims at, following it, or above the ground he aims at, and close on it HIT_TICKS later
 * (IopSpells#concentrationHit), then crumble where they closed. Drawn by the clients with their animation (made by
 * tools/models/concentration_fists.py, see ConcentrationFistsRenderer): as far apart as the creature is wide, bigger
 * for a big one.
 */
public class ConcentrationFistsEntity extends SpellFxEntity {
    // how wide the creature between them is (0 for none)
    private static final EntityDataAccessor<Float> WIDTH = SynchedEntityData.defineId(ConcentrationFistsEntity.class,
            EntityDataSerializers.FLOAT);

    private static final RawAnimation STRIKE = RawAnimation.begin().thenPlay("animation.model.strike");
    /** They close at 0.80 s in their animation, on the shock of their sound. */
    public static final int HIT_TICKS = 16;
    // they have crumbled by 1.22 s
    private static final int LIFETIME_TICKS = 25;
    // drawn bigger for a creature taller than this, at most this many times
    private static final float CREATURE_HEIGHT = 1.6f;
    private static final float MAX_SIZE = 2.5f;
    // their middle this high above the ground with no creature between them
    private static final double EMPTY_HEIGHT = 0.5;

    // on the server only
    @Nullable
    private Player caster;
    @Nullable
    private LivingEntity target;
    @Nullable
    private Spell.Rank rank;
    // under them, at the feet of the target followed
    private Vec3 spot = Vec3.ZERO;

    public ConcentrationFistsEntity(EntityType<?> type, Level level) {
        super(type, level, LIFETIME_TICKS);
    }

    /**
     * Fists closing on the target, following it (at its mid-height, as wide apart as it), or else above the spot, turned
     * to face the caster. As small as the caster (Miniature#scale), bigger for a creature taller than the ones of his
     * size.
     */
    public ConcentrationFistsEntity(Level level, Player caster, @Nullable LivingEntity target, Vec3 spot, Spell.Rank rank) {
        this(DofusEntityRegistry.CONCENTRATION_FISTS, level);
        this.caster = caster;
        this.target = target;
        this.rank = rank;
        this.spot = spot;
        float scale = Miniature.scale(caster);
        if (target != null) {
            this.entityData.set(WIDTH, target.getBbWidth());
            this.setSize(Mth.clamp(target.getBbHeight() / (CREATURE_HEIGHT * scale), 1f, MAX_SIZE) * scale);
        } else {
            this.setSize(scale);
        }
        this.setPos(spot.x, spot.y + EMPTY_HEIGHT * scale, spot.z);
        this.follow();
        // their line across the way from the caster to them
        this.setYRot((float) (Mth.atan2(this.spot.z - caster.getZ(), this.spot.x - caster.getX()) * Mth.RAD_TO_DEG) - 90f);
    }

    @Override
    protected RawAnimation animation() {
        return STRIKE;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(WIDTH, 0f);
    }

    /** How wide the creature they were cast on was: 0 for none. */
    public float getCreatureWidth() {
        return this.entityData.get(WIDTH);
    }

    @Override
    public void tick() {
        super.tick();
        if (!(this.level() instanceof ServerLevel level) || this.caster == null || this.rank == null) {
            return;
        }
        if (this.tickCount <= HIT_TICKS) {
            this.follow();
        }
        if (this.tickCount == HIT_TICKS) {
            IopSpells.concentrationHit(level, this.caster, this.stillThere(this.target) ? this.target : null, this.spot,
                    this.position(), this.rank);
        }
    }

    // around the target at its mid-height while it is there; left where it was last if it is gone
    private void follow() {
        if (this.stillThere(this.target)) {
            this.spot = this.target.position();
            this.setPos(this.spot.x, this.spot.y + this.target.getBbHeight() / 2, this.spot.z);
        }
    }
}
