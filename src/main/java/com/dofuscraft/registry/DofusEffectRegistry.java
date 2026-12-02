package com.dofuscraft.registry;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

/**
 * The states of Dofus shown as effects of Minecraft, with their icon (textures/mob_effect, made by
 * tools/textures/points_loss_icons.py).
 */
public final class DofusEffectRegistry {
    /**
     * Action points taken off by a spell, like for a turn of Dofus: one per level of the effect (amplifier 1 for 2
     * points). They stay locked at the end of the bar while it lasts, see ActionPoints#locked.
     */
    public static final Holder<MobEffect> ACTION_POINTS_LOSS = register("action_points_loss", new PointsLossEffect(0x3FA2F2));
    /** Movement points taken off by a spell, the same way, see MovementPoints#locked. */
    public static final Holder<MobEffect> MOVEMENT_POINTS_LOSS = register("movement_points_loss", new PointsLossEffect(0x5EC23C));

    private DofusEffectRegistry() {
    }

    /** Registers the effects, by loading this class. */
    public static void registerAll() {
    }

    /** How many points an effect taking points off takes off the entity now: 0 without it. */
    public static int pointsTakenOff(LivingEntity entity, Holder<MobEffect> effect) {
        MobEffectInstance instance = entity.getEffect(effect);
        return instance != null ? instance.getAmplifier() + 1 : 0;
    }

    /** The effect taking off these points: action or movement points. */
    public static Holder<MobEffect> lossOf(Characteristic points) {
        return switch (points) {
            case ACTION_POINTS -> ACTION_POINTS_LOSS;
            case MOVEMENT_POINTS -> MOVEMENT_POINTS_LOSS;
            default -> throw new IllegalArgumentException("no effect takes off " + points.getName());
        };
    }

    private static Holder<MobEffect> register(String name, MobEffect effect) {
        return Registry.registerForHolder(BuiltInRegistries.MOB_EFFECT, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name), effect);
    }

    /** An effect doing nothing by itself: the points take it into account. */
    private static final class PointsLossEffect extends MobEffect {
        private PointsLossEffect(int color) {
            super(MobEffectCategory.HARMFUL, color);
        }
    }
}
