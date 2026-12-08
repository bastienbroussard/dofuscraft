package com.dofuscraft.entity.spell;

import com.geckolib.animation.RawAnimation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * The effect of a spell of a plant of the fields on the ground, like its FX in Dofus 3 (made by
 * tools/models/plant_spell_fx.py, drawn by SpellFxRenderer):
 * <ul>
 * <li>the savage grass of the evil dandelion (Herbe Sauvage, FX 109): curly blades of grass sprouting around its target,
 * all leaping up at its SHOT;</li>
 * <li>the pivoting root of the wild sunflower (Racine Pivotante, FX 21002): a root rising out of the ground under its
 * target, whipping forward (where it is turned) at its SHOT.</li>
 * </ul>
 * Only seen: the plant hits by its own ticks, at the SHOT (EvilDandelionEntity#savageGrass,
 * WildSunflowerEntity#pivotingRoot).
 */
public class PlantSpellFxEntity extends SpellFxEntity {
    private static final RawAnimation PLAY = RawAnimation.begin().thenPlay("animation.model.play");
    /** The grass leaps up at 0.65 s (the frame 19 of the FX 109 at 30 fps), gone by 1.5 s. */
    public static final int SAVAGE_GRASS_SHOT_TICKS = 13;
    public static final int SAVAGE_GRASS_LIFETIME_TICKS = 30;
    /** The root whips at 0.6 s, sunk back by 1.25 s. */
    public static final int PIVOTING_ROOT_SHOT_TICKS = 12;
    public static final int PIVOTING_ROOT_LIFETIME_TICKS = 25;

    public PlantSpellFxEntity(EntityType<?> type, Level level, int lifetimeTicks) {
        super(type, level, lifetimeTicks);
    }

    /** Plays this effect on the ground at this spot, turned this way (its front, -z of its model, facing it). */
    public static void play(ServerLevel level, EntityType<PlantSpellFxEntity> type, Vec3 at, float yaw) {
        // made by its type, with its lifetime (see DofusEntityRegistry)
        PlantSpellFxEntity fx = type.create(level, EntitySpawnReason.TRIGGERED);
        if (fx == null) {
            return;
        }
        fx.setPos(at);
        fx.setYRot(yaw);
        level.addFreshEntity(fx);
    }

    @Override
    protected RawAnimation animation() {
        return PLAY;
    }
}
