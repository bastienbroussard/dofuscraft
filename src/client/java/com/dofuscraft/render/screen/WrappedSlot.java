package com.dofuscraft.render.screen;

import net.minecraft.world.inventory.Slot;

/** A slot of the creative inventory standing for one of the inventory of the player (see CreativeSlotWrapperMixin). */
public interface WrappedSlot {
    Slot dofuscraft$getTarget();

    /** The slot of the inventory of the player behind this one, or this one. */
    static Slot unwrap(Slot slot) {
        return slot instanceof WrappedSlot wrapped ? wrapped.dofuscraft$getTarget() : slot;
    }
}
