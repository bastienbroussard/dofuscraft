package com.dofuscraft.spell;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.registry.DofusEffectRegistry;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

import java.util.Collections;
import java.util.Iterator;
import java.util.Set;
import java.util.WeakHashMap;

/**
 * The Érosion of Dofus (DofusEffectRegistry#EROSION): while it lasts, a part of the life its entity loses is lost for
 * good, its maximum life lowered by as much, so that no heal gives it back; all of it comes back when the effect ends.
 * Not saved: a world loaded again gives it back at once.
 */
public final class Erosion {
    private static final Identifier MODIFIER = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "erosion");
    // at least this much maximum life left
    private static final double MIN_MAX_HEALTH = 1;

    // the entities with a lowered maximum life, to give it back when their effect is gone
    private static final Set<LivingEntity> ERODED = Collections.newSetFromMap(new WeakHashMap<>());

    private Erosion() {
    }

    public static void register() {
        ServerLivingEntityEvents.AFTER_DAMAGE.register((entity, source, baseDamageTaken, damageTaken, blocked) -> {
            MobEffectInstance erosion = entity.getEffect(DofusEffectRegistry.EROSION);
            if (erosion != null && damageTaken > 0 && entity.isAlive()) {
                erode(entity, damageTaken * DofusEffectRegistry.percentOf(erosion) / 100.0);
            }
        });
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            Iterator<LivingEntity> eroded = ERODED.iterator();
            while (eroded.hasNext()) {
                LivingEntity entity = eroded.next();
                if (entity.isRemoved() || !entity.hasEffect(DofusEffectRegistry.EROSION)) {
                    AttributeInstance maxHealth = entity.getAttribute(Attributes.MAX_HEALTH);
                    if (maxHealth != null) {
                        maxHealth.removeModifier(MODIFIER);
                    }
                    eroded.remove();
                }
            }
        });
    }

    /** Takes this much life off the maximum of the entity, on top of what it already lost. */
    private static void erode(LivingEntity entity, double life) {
        AttributeInstance maxHealth = entity.getAttribute(Attributes.MAX_HEALTH);
        if (maxHealth == null) {
            return;
        }
        AttributeModifier current = maxHealth.getModifier(MODIFIER);
        double before = current != null ? -current.amount() : 0;
        double uneroded = maxHealth.getValue() + before;
        double eroded = Math.min(before + life, uneroded - MIN_MAX_HEALTH);
        if (eroded <= before) {
            return;
        }
        maxHealth.addOrUpdateTransientModifier(new AttributeModifier(MODIFIER, -eroded, AttributeModifier.Operation.ADD_VALUE));
        ERODED.add(entity);
    }
}
