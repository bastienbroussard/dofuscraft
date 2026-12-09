package com.dofuscraft.entity.spell;

import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.IopSpells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.RawAnimation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The earth bursting under the target of Pression (IopSpells#pressure), like the FX 8008 of Dofus 3: nothing until the
 * SHOT of the Iop, SHOT_TICKS after the cast, as he plants his sword in the ground, then the earth bursts there
 * (IopSpells#pressureHit), blocks of rock out of the ground, a column of light rising out of them and breaking into a
 * spike, then the rocks sinking back; drops of magma thrown around meanwhile (IopSpells#pressureRocks). It follows the
 * creature aimed at until it bursts, then stays; on the ground aimed at, it hits whoever stands there then. Made by
 * tools/models/pressure.py.
 */
public class PressureRocksEntity extends SpellFxEntity {
    private static final RawAnimation PLAY = RawAnimation.begin().thenPlay("animation.model.play");
    /** The earth bursts at 0.40 s, the SHOT of the Iop in Dofus. */
    public static final int SHOT_TICKS = 8;
    // sunk back by 0.85 s after it
    private static final int LIFETIME_TICKS = SHOT_TICKS + 18;

    // on the server only
    @Nullable
    private Player caster;
    @Nullable
    private LivingEntity target;
    @Nullable
    private Spell.Rank rank;

    public PressureRocksEntity(EntityType<?> type, Level level) {
        super(type, level, LIFETIME_TICKS);
    }

    /** The earth to burst under the target, wherever it goes until then, or else on the spot; size times bigger. */
    public PressureRocksEntity(Level level, Player caster, @Nullable LivingEntity target, Vec3 spot, float size, Spell.Rank rank) {
        this(DofusEntityRegistry.PRESSURE_ROCKS, level);
        this.caster = caster;
        this.target = target;
        this.rank = rank;
        this.setPos(target != null ? target.position() : spot);
        this.setSize(size);
    }

    @Override
    protected RawAnimation animation() {
        return PLAY;
    }

    @Override
    public void tick() {
        super.tick();
        if (!(this.level() instanceof ServerLevel level) || this.caster == null || this.rank == null) {
            return;
        }
        boolean following = this.stillThere(this.target);
        if (this.tickCount <= SHOT_TICKS && following) {
            this.setPos(this.target.position());
        }
        if (this.tickCount == SHOT_TICKS) {
            IopSpells.pressureHit(level, this.caster, following ? this.target : null, this.position(), this.getSize(), this.rank);
        } else if (this.tickCount > SHOT_TICKS) {
            IopSpells.pressureRocks(level, this.caster, this.position(), this.getSize(), this.tickCount - SHOT_TICKS);
        }
    }
}
