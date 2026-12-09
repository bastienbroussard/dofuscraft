package com.dofuscraft.entity.spell;

import com.geckolib.animation.RawAnimation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * The effects of the spells of the Vilinsekts (the insects of the Cache de Kankreblath), like their FX in Dofus 3
 * (made by tools/models/vilinsekt_spell_fx.py, drawn by SpellFxRenderer), at the size of the tiny insects:
 * <ul>
 * <li>the impact of the toothpick of the roarcher (Tir de Cure-dent, FX 3065): flames and smoke bursting;</li>
 * <li>the cloud of the dustmight (Nuage de Poupoussière): grey-green dust puffing out all around it;</li>
 * <li>the green puff where the sacarid summons a dustmight (FX 20001);</li>
 * <li>the ring of the fists of the sacarid hitting the ground (Frappe Circulaire), spreading over its zone.</li>
 * </ul>
 * Only seen: the insects hit by their own ticks.
 */
public class VilinsektSpellFxEntity extends SpellFxEntity {
    private static final RawAnimation PLAY = RawAnimation.begin().thenPlay("animation.model.play");
    public static final int TOOTHPICK_BURST_LIFETIME_TICKS = 14;
    public static final int DUST_CLOUD_LIFETIME_TICKS = 20;
    public static final int SUMMON_PUFF_LIFETIME_TICKS = 16;
    public static final int SACARID_QUAKE_LIFETIME_TICKS = 12;

    public VilinsektSpellFxEntity(EntityType<?> type, Level level, int lifetimeTicks) {
        super(type, level, lifetimeTicks);
    }

    /** Plays this effect at this spot, turned this way (its front, -z of its model, facing it), this many times bigger. */
    public static void play(ServerLevel level, EntityType<VilinsektSpellFxEntity> type, Vec3 at, float yaw, float size) {
        // made by its type, with its lifetime (see DofusEntityRegistry)
        VilinsektSpellFxEntity fx = type.create(level, EntitySpawnReason.TRIGGERED);
        if (fx == null) {
            return;
        }
        fx.setPos(at);
        fx.setYRot(yaw);
        fx.setSize(size);
        level.addFreshEntity(fx);
    }

    @Override
    protected RawAnimation animation() {
        return PLAY;
    }
}
