package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ai.EntityState;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricTrackedDataRegistry;
import net.minecraft.entity.data.TrackedDataHandler;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.util.Identifier;

public class DofusTrackedDataHandlerRegistry {
    public static final TrackedDataHandler<EntityState> STATE;

    static {
        STATE = TrackedDataHandler.create(PacketCodecs.indexed(i -> EntityState.values()[i], EntityState::ordinal));
        // by id: the ids of the handlers of the mods are synchronized with the clients
        FabricTrackedDataRegistry.register(Identifier.of(DofusCraft.MOD_ID, "entity_state"), STATE);
    }
}
