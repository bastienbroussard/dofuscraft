package com.dofuscraft.entity.spell;

import com.geckolib.animation.RawAnimation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * The effects of the spells of the Rogue on the ground, like their FX in Dofus 3 (made by tools/models/rogue.py, drawn
 * by SpellFxRenderer):
 * <ul>
 * <li>the explosion of a bomb (FX 8301 and 8302): fire bursting up, a ring of flames spreading as far as it hits;</li>
 * <li>Pulsar (FX 8324): a dome of fire, collapsing into puffs of smoke;</li>
 * <li>Botte (FX 8290): crescents of wind flying out along the cross of its pushes, each bulging the way it goes.</li>
 * </ul>
 * The ring of the explosion and the wind fade out at their end (SpellFxRenderer#fadeOut).
 * Only seen: the spells hit as they are cast (RogueSpells).
 */
public class RogueSpellFxEntity extends SpellFxEntity {
    private static final RawAnimation PLAY = RawAnimation.begin().thenPlay("animation.model.play");
    public static final int EXPLOSION_LIFETIME_TICKS = 20;
    public static final int PULSAR_LIFETIME_TICKS = 16;
    public static final int KICK_LIFETIME_TICKS = 15;

    public RogueSpellFxEntity(EntityType<?> type, Level level, int lifetimeTicks) {
        super(type, level, lifetimeTicks);
    }

    /** Plays this effect on the ground at this spot, this many times bigger. */
    public static void play(ServerLevel level, EntityType<RogueSpellFxEntity> type, Vec3 at, float size) {
        // made by its type, with its lifetime (see DofusEntityRegistry)
        RogueSpellFxEntity fx = type.create(level, EntitySpawnReason.TRIGGERED);
        if (fx == null) {
            return;
        }
        fx.setPos(at);
        fx.setSize(size);
        level.addFreshEntity(fx);
    }

    @Override
    protected RawAnimation animation() {
        return PLAY;
    }
}
