package com.dofuscraft.registry;

import com.dofuscraft.entity.ai.EntityState;
import net.minecraft.entity.data.TrackedDataHandler;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.network.codec.PacketCodecs;

public class DofusTrackedDataHandlerRegistry {
    public static final TrackedDataHandler<EntityState> STATE;

    static {
        STATE = TrackedDataHandler.create(PacketCodecs.indexed(i -> EntityState.values()[i], EntityState::ordinal));
        TrackedDataHandlerRegistry.register(STATE);
    }
}
