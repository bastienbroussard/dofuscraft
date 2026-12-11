package com.dofuscraft.entity.spell;

import com.geckolib.animation.RawAnimation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * The effects of the spells of the animals of the forest (see ForestMobEntity), after those of Dofus 3, made by
 * tools/models/forest_spell_fx.py: each plays its animation once, then is gone.
 */
public class ForestSpellFxEntity extends SpellFxEntity {
    private static final RawAnimation PLAY = RawAnimation.begin().thenPlay("animation.model.play");
    // Moquerie where it hits, Cache-cache around the prespic
    public static final int MOCKERY_BURST_LIFETIME_TICKS = 14;
    public static final int HIDE_BURST_LIFETIME_TICKS = 14;
    // Perce-vessie on what it pushes, Charge Forcée around the boar
    public static final int TUSK_BLOW_LIFETIME_TICKS = 14;
    public static final int RAGE_RING_LIFETIME_TICKS = 16;
    // Déboyautage where it strikes, Flair out of the mouth of the miliboowolf and over the mobs it gives its points to
    public static final int POUND_QUAKE_LIFETIME_TICKS = 16;
    public static final int HOWL_BREATH_LIFETIME_TICKS = 26;
    public static final int SCENT_GHOST_LIFETIME_TICKS = 30;
    // Taie de Gland where it lands, Rafale Venteuse in front of the squirrol
    public static final int ACORN_IMPACT_LIFETIME_TICKS = 16;
    public static final int GUST_CRESCENT_LIFETIME_TICKS = 14;

    public ForestSpellFxEntity(EntityType<?> type, Level level, int lifetimeTicks) {
        super(type, level, lifetimeTicks);
    }

    /** Plays this effect at this spot, turned this way (its front, -z of its model, facing it). */
    public static void play(ServerLevel level, EntityType<ForestSpellFxEntity> type, Vec3 at, float yaw) {
        play(level, type, at, yaw, 1);
    }

    /** The same, that many times its size. */
    public static void play(ServerLevel level, EntityType<ForestSpellFxEntity> type, Vec3 at, float yaw, float size) {
        // made by its type, with its lifetime (see DofusEntityRegistry)
        ForestSpellFxEntity fx = type.create(level, EntitySpawnReason.TRIGGERED);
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
