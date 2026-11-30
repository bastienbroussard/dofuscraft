package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.RangedAttribute;

public class DofusAttributeRegistry {
    /**
     * The action points (PA) of the players, spent to cast spells: 6 by default, more with equipment. Given to the
     * players by PlayerEntityMixin, see ActionPoints.
     */
    public static final Holder<Attribute> ACTION_POINTS = Registry.registerForHolder(BuiltInRegistries.ATTRIBUTE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "action_points"),
            new RangedAttribute("attribute.name.dofuscraft.action_points", 6, 0, 30).setSyncable(true));

    /** Registers them, by loading this class. */
    public static void registerAll() {
    }
}
