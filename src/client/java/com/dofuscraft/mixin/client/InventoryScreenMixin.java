package com.dofuscraft.mixin.client;

import com.dofuscraft.render.screen.CharacteristicsPanel;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(InventoryScreen.class)
public abstract class InventoryScreenMixin {
    /** Its height, its texture taller by the row of the weapon, the shield and the Dofus (see PlayerScreenHandlerMixin). */
    private static final int HEIGHT = 188;

    @Inject(at = @At("TAIL"), method = "<init>")
    private void dofuscraft$taller(Player player, CallbackInfo callback) {
        ((ContainerScreenAccessor) this).dofuscraft$setImageHeight(HEIGHT);
    }

    @Inject(at = @At("HEAD"), method = "extractLabels", cancellable = true)
    public void drawForeground(GuiGraphicsExtractor context, int mouseX, int mouseY, CallbackInfo callback) {
        callback.cancel();
    }

    // the characteristics at its left, where the recipe book was
    @Inject(at = @At("TAIL"), method = "extractBackground")
    private void dofuscraft$drawCharacteristics(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick, CallbackInfo callback) {
        var player = Minecraft.getInstance().player;
        if (player == null) {
            return;
        }
        var screen = (ContainerScreenAccessor) this;
        CharacteristicsPanel.draw(graphics, player, screen.dofuscraft$getLeftPos(), screen.dofuscraft$getTopPos(),
                screen.dofuscraft$getImageHeight(), mouseX, mouseY);
    }
}
