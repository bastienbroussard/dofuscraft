package com.dofuscraft.mixin.client;

import com.dofuscraft.DofusEquipmentSlot;
import com.dofuscraft.render.screen.WrappedSlot;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.Slot;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The slots of the Dofus equipment greyed out while it can't be changed, in a fight (see DofusEquipmentSlot#isLocked): in
 * the creative inventory too.
 */
@Environment(EnvType.CLIENT)
@Mixin(AbstractContainerScreen.class)
public abstract class AbstractContainerScreenMixin {
    /** The grey of the slots over them, what they hold showing through. */
    @Unique
    private static final int LOCKED = 0xB08B8B8B;

    @Shadow
    @Final
    protected AbstractContainerMenu menu;

    @Inject(method = "extractSlots", at = @At("TAIL"))
    private void dofuscraft$greyLockedEquipment(GuiGraphicsExtractor graphics, int mouseX, int mouseY, CallbackInfo callback) {
        for (Slot slot : this.menu.slots) {
            if (slot.isActive() && WrappedSlot.unwrap(slot) instanceof DofusEquipmentSlot equipment && equipment.isLocked()) {
                graphics.fill(slot.x, slot.y, slot.x + 16, slot.y + 16, LOCKED);
            }
        }
    }
}
