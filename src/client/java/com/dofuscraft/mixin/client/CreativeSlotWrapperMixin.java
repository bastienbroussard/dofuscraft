package com.dofuscraft.mixin.client;

import com.dofuscraft.render.screen.WrappedSlot;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.world.Container;
import net.minecraft.world.inventory.Slot;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;

/** The slots of the inventory in the creative inventory: not lit up under the mouse when the slot behind them isn't. */
@Environment(EnvType.CLIENT)
@Mixin(targets = "net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen$SlotWrapper")
public abstract class CreativeSlotWrapperMixin extends Slot implements WrappedSlot {
    @Shadow
    @Final
    private Slot target;

    private CreativeSlotWrapperMixin(Container container, int slot, int x, int y) {
        super(container, slot, x, y);
    }

    @Override
    public Slot dofuscraft$getTarget() {
        return this.target;
    }

    @Override
    public boolean isHighlightable() {
        return this.target.isHighlightable();
    }
}
