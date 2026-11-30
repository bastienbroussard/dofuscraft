package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ai.EntityState;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricTrackedDataRegistry;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.syncher.EntityDataSerializer;
import net.minecraft.resources.Identifier;

public class DofusTrackedDataHandlerRegistry {
    public static final EntityDataSerializer<EntityState> STATE;

    static {
        STATE = EntityDataSerializer.forValueType(ByteBufCodecs.idMapper(i -> EntityState.values()[i], EntityState::ordinal));
        // by id: the ids of the handlers of the mods are synchronized with the clients
        FabricTrackedDataRegistry.register(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "entity_state"), STATE);
    }
}
