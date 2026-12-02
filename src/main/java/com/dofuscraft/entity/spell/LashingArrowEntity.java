package com.dofuscraft.entity.spell;

import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * Flèche Cinglante (Lashing Arrow) of the Cra: a magic arrow that hurts what it hits and takes up to 2 of its movement
 * points off for a turn (see Spell.LASHING_ARROW), each kept or not by the parry of its victim (see PointsRemoval). A
 * mob is slowed down as much, a player can't sprint as long (see MovementPoints). Its looks, after the projectile and the impact of the spell in Dofus 3 (bones 8195 and 8167): a
 * lime trail, then a lime flash, a green ray going up, a swirl of smoke breaking into wisps, green orbs and
 * yellow streaks, and a net of green on the ground around its victim. Snowstorm effects in
 * snowstorm/spell/cra/lashing_arrow_*.json.
 */
public class LashingArrowEntity extends SpellArrowEntity {
    // two arrows on the same target add up, no more, like the 2 casts per target and per turn of the spell in Dofus
    private static final int MAX_ARROWS = 2;
    private static final String[] IMPACT_EFFECTS = {
            "lashing_arrow_flash", "lashing_arrow_ray", "lashing_arrow_smoke", "lashing_arrow_wisps", "lashing_arrow_orbs"
    };

    public LashingArrowEntity(EntityType<? extends LashingArrowEntity> type, Level world) {
        super(type, world, Spell.LASHING_ARROW);
    }

    /** Shot by an entity, where it looks, as hard as the bow was drawn (0.1 to 1). */
    public static LashingArrowEntity shoot(Level world, LivingEntity shooter, float pull, Spell.Rank rank) {
        return aim(new LashingArrowEntity(DofusEntityRegistry.LASHING_ARROW, world), shooter, pull, rank);
    }

    @Override
    protected String trail() {
        return "lashing_arrow_trail";
    }

    @Override
    protected String[] impactEffects() {
        return IMPACT_EFFECTS;
    }

    @Override
    protected SoundEvent impactSound() {
        return DofusSoundEventRegistry.LASHING_ARROW_IMPACT;
    }

    @Override
    protected void affect(ServerLevel world, LivingEntity victim, Vec3 direction) {
        Spell.Removal removal = this.getSpell().removal();
        PointsRemoval.takeOff(victim, removal, removal.amount(), MAX_ARROWS * removal.amount(), this.getOwner());
        // the net of the spell under its feet
        SnowstormParticleEffect.spawn(world, "lashing_arrow_net", victim.position(), victim, direction);
    }
}
