package com.dofuscraft.entity.spell;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import com.geckolib.animation.RawAnimation;

/**
 * The effects of the spells of the Xélor, like their FX in Dofus 3 (made by tools/models/xelor_spell_fx.py, drawn by
 * SpellFxRenderer):
 * <ul>
 * <li>Gelure (FX 8133 and 8134): blocks of light closing around its target, which is gone as they shatter and rise;</li>
 * <li>Ralentissement (FX 8105): an hourglass over the head of its target, turning over, then shattering too;</li>
 * <li>Pétrification (FX 8127 and 8128): crystals growing out of the ground around its target, then bursting;</li>
 * <li>a teleportation (FX 8854): the blocks of light left by who was there, and who comes;</li>
 * <li>the cog in front of the Xélor as he casts (AnimAttaque503), the dial under him or his target (AnimAttaque507);</li>
 * <li>a Téléfrag: a golden cog around those who swapped their places, like its icon.</li>
 * </ul>
 * They strike SHOT_TICKS after they start, and what they follow is followed until then, or all along.
 */
public class XelorSpellFxEntity extends SpellFxEntity {
    private static final RawAnimation PLAY = RawAnimation.begin().thenPlay("animation.model.play");
    /** When the spells strike, in ticks from the start of their effects: at the peak of their sounds too. */
    public static final int SHOT_TICKS = 12;
    public static final int FROSTBITE_BOX_TICKS = 28;
    public static final int TIME_JUMP_TICKS = 14;
    public static final int SLOW_HOURGLASS_TICKS = 36;
    public static final int CLOCK_DIAL_TICKS = 30;
    public static final int PETRIFICATION_CRYSTALS_TICKS = 28;
    public static final int XELOR_GEAR_TICKS = 22;
    public static final int TELEFRAG_GEAR_TICKS = 20;

    /** What the spell does as its effect strikes: on the creature it followed, null if there was none or it is gone. */
    @FunctionalInterface
    public interface Shot {
        void hit(ServerLevel level, @Nullable LivingEntity creature, Vec3 at);
    }

    // on the server only: the creature it follows until that tick, that high over its feet
    @Nullable
    private LivingEntity followed;
    private int followTicks;
    private double height;
    @Nullable
    private Shot shot;

    public XelorSpellFxEntity(EntityType<?> type, Level level, int lifetimeTicks) {
        super(type, level, lifetimeTicks);
    }

    /** Plays this effect at this spot, turned this way, this many times bigger. */
    public static void play(ServerLevel level, EntityType<XelorSpellFxEntity> type, Vec3 at, float yaw, float size) {
        XelorSpellFxEntity fx = make(level, type, at, yaw, size);
        if (fx != null) {
            level.addFreshEntity(fx);
        }
    }

    /** Plays this effect on the creature, that high over its feet, going along with it. */
    public static void playOn(ServerLevel level, EntityType<XelorSpellFxEntity> type, LivingEntity creature, double height, float size) {
        XelorSpellFxEntity fx = make(level, type, creature.position().add(0, height, 0), 0, size);
        if (fx != null) {
            fx.followed = creature;
            fx.followTicks = fx.getLifetimeTicks();
            fx.height = height;
            level.addFreshEntity(fx);
        }
    }

    /**
     * Plays this effect on the creature aimed at, that high over its feet, following it until it strikes (all along if
     * it stays on it), or else at the spot: the spell does its work as it strikes.
     */
    public static void strike(ServerLevel level, EntityType<XelorSpellFxEntity> type, @Nullable LivingEntity creature, Vec3 spot,
                              double height, boolean stays, float yaw, float size, Shot shot) {
        XelorSpellFxEntity fx = make(level, type, spot.add(0, height, 0), yaw, size);
        if (fx == null) {
            return;
        }
        fx.followed = creature;
        fx.followTicks = stays ? fx.getLifetimeTicks() : SHOT_TICKS;
        fx.height = height;
        fx.shot = shot;
        level.addFreshEntity(fx);
    }

    // made by its type, with its lifetime (see DofusEntityRegistry)
    @Nullable
    private static XelorSpellFxEntity make(ServerLevel level, EntityType<XelorSpellFxEntity> type, Vec3 at, float yaw, float size) {
        XelorSpellFxEntity fx = type.create(level, EntitySpawnReason.TRIGGERED);
        if (fx != null) {
            fx.setPos(at);
            fx.setYRot(yaw);
            fx.setSize(size);
        }
        return fx;
    }

    @Override
    public void tick() {
        super.tick();
        if (!(this.level() instanceof ServerLevel level)) {
            return;
        }
        boolean there = this.stillThere(this.followed);
        if (there && this.tickCount <= this.followTicks) {
            this.setPos(this.followed.getX(), this.followed.getY() + this.height, this.followed.getZ());
        }
        if (this.shot != null && this.tickCount == SHOT_TICKS) {
            this.shot.hit(level, there ? this.followed : null, this.position().subtract(0, this.height, 0));
        }
    }

    @Override
    protected RawAnimation animation() {
        return PLAY;
    }
}
