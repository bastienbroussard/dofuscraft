package com.dofuscraft.registry;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.RangedAttribute;

import java.util.EnumMap;
import java.util.Map;

public class DofusAttributeRegistry {
    // the characteristics can be negative (equipment with maluses), the action and movement points can't
    private static final double MIN_VALUE = -100_000;
    private static final double MAX_VALUE = 100_000;
    private static final double MAX_POINTS = 30;

    /**
     * The characteristics of the players, given to them by PlayerEntityMixin: dofuscraft:vitality,
     * dofuscraft:action_points (see ActionPoints)...
     */
    private static final Map<Characteristic, Holder<Attribute>> ATTRIBUTES = new EnumMap<>(Characteristic.class);

    static {
        for (Characteristic characteristic : Characteristic.values()) {
            boolean points = characteristic == Characteristic.ACTION_POINTS || characteristic == Characteristic.MOVEMENT_POINTS;
            double min = points ? 0 : MIN_VALUE;
            double max = points ? MAX_POINTS : MAX_VALUE;
            ATTRIBUTES.put(characteristic, Registry.registerForHolder(BuiltInRegistries.ATTRIBUTE,
                    Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, characteristic.getName()),
                    new RangedAttribute(characteristic.getTranslationKey(), characteristic.getDefaultValue(), min, max)
                            .setSyncable(true)));
        }
    }

    public static final Holder<Attribute> ACTION_POINTS = get(Characteristic.ACTION_POINTS);
    public static final Holder<Attribute> MOVEMENT_POINTS = get(Characteristic.MOVEMENT_POINTS);

    public static Holder<Attribute> get(Characteristic characteristic) {
        return ATTRIBUTES.get(characteristic);
    }

    /** Registers them, by loading this class. */
    public static void registerAll() {
    }
}
