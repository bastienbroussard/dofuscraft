package com.dofuscraft.mixin.client;

import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Mutable;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(AbstractContainerScreen.class)
public interface ContainerScreenAccessor {
    @Accessor("leftPos")
    int dofuscraft$getLeftPos();

    @Accessor("topPos")
    int dofuscraft$getTopPos();

    @Accessor("imageHeight")
    int dofuscraft$getImageHeight();

    @Mutable
    @Accessor("imageHeight")
    void dofuscraft$setImageHeight(int imageHeight);
}
