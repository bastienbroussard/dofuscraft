package com.dofuscraft.entity.spell;

import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.PushDamage;
import com.dofuscraft.spell.Spell;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * Flèche de Recul (Retreat Arrow) of the Cra: a magic arrow that hurts what it hits and pushes it back. Its looks: the
 * trail, the flash, the gust and the push are Snowstorm effects in snowstorm/spell/cra/, after the projectile and the
 * impact of the spell in Dofus 3 (bones 8201 and 8183).
 */
public class RetreatArrowEntity extends SpellArrowEntity {
    // its damage is the one of the spell in Dofus (see Spell.RETREAT_ARROW), how far it pushes back doesn't depend on
    // how hard the bow was drawn: 2 cells, about 2 blocks at this speed
    private static final double PUSH = 0.42;
    private static final double PUSH_UP = 0.3;
    // the cells it pushes back in Dofus, for its push damage (see PushDamage)
    public static final int CELLS = 2;
    private static final ShockwaveParticleEffect IMPACT_SHOCKWAVE = new ShockwaveParticleEffect(1.6f, 0.6f, 8, 0.2f, 1, 0);
    // what bursts where it lands, all blown the way it flew (Dofus 3 impact 8183): a flash, glowing rings, wind
    // crescents, streaks of wind, and green orbs with a few leaves
    private static final String[] IMPACT_EFFECTS = {
            "retreat_arrow_flash", "retreat_arrow_ring", "retreat_arrow_wind", "retreat_arrow_gust", "retreat_arrow_orbs"
    };

    public RetreatArrowEntity(EntityType<? extends RetreatArrowEntity> type, Level world) {
        super(type, world, Spell.RETREAT_ARROW);
    }

    /** Shot by an entity, where it looks, as hard as the bow was drawn (0.1 to 1). */
    public static RetreatArrowEntity shoot(Level world, LivingEntity shooter, float pull, Spell.Rank rank) {
        return aim(new RetreatArrowEntity(DofusEntityRegistry.RETREAT_ARROW, world), shooter, pull, rank);
    }

    @Override
    protected String trail() {
        return "retreat_arrow_trail";
    }

    @Override
    protected String[] impactEffects() {
        return IMPACT_EFFECTS;
    }

    @Override
    protected SoundEvent impactSound() {
        return DofusSoundEventRegistry.RETREAT_ARROW_IMPACT;
    }

    @Override
    protected void impact(ServerLevel world, Vec3 at) {
        // the air pushed away, as far around as the arrow is big (its rings are in blocks, not shrunk with the particles)
        ShockwaveParticleEffect wave = new ShockwaveParticleEffect(IMPACT_SHOCKWAVE.radius() * this.getScale(), IMPACT_SHOCKWAVE.strength(),
                IMPACT_SHOCKWAVE.duration(), IMPACT_SHOCKWAVE.shake(), IMPACT_SHOCKWAVE.waves(), IMPACT_SHOCKWAVE.interval());
        world.sendParticles(wave, at.x, at.y, at.z, 1, 0, 0, 0, 0);
    }

    @Override
    protected void affect(ServerLevel world, LivingEntity victim, Vec3 direction) {
        // pushed back the way the arrow flew
        Vec3 push = new Vec3(direction.x, 0, direction.z);
        push = push.lengthSqr() > 1e-4 ? push.normalize() : Vec3.ZERO;
        // nothing for what resists it all, like a mob charging: its own speed goes on; as far as the arrow is big
        double strength = (1 - Mth.clamp(victim.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1)) * this.getScale();
        if (strength > 0) {
            victim.setDeltaMovement(push.x * PUSH * strength, Math.max(victim.getDeltaMovement().y, PUSH_UP * strength), push.z * PUSH * strength);
            victim.needsSync = true;
            victim.syncVelocity = true;
            PushDamage.thrown(victim, this.getOwner() instanceof LivingEntity caster ? caster : null, CELLS * strength / this.getScale());
        }
        // wind streaming off it while it slides back
        SnowstormParticleEffect.spawn(world, "retreat_arrow_push", victim.position(), victim, push.lengthSqr() > 0 ? push : direction);
    }
}
