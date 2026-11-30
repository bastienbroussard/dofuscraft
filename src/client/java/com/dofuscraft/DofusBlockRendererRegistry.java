package com.dofuscraft;

import net.fabricmc.fabric.api.client.rendering.v1.BlockColorRegistry;
import net.minecraft.client.color.block.BlockTintSources;
import net.minecraft.world.level.block.Block;

import java.util.List;

import static com.dofuscraft.registry.DofusBlockRegistry.*;

public class DofusBlockRendererRegistry {
    // colors multiplied with the vanilla textures these blocks use, like the game does for grass and leaves. Their items
    // are tinted by their model definition: the same color in assets/dofuscraft/items/<block>.json
    private static final int PLASTER_COLOR = 0xF2E6CC;

    public static void registerAll() {
        tint(PLASTER, PLASTER_COLOR);
    }

    private static void tint(Block block, int color) {
        BlockColorRegistry.register(List.of(BlockTintSources.constant(color)), block);
    }
}
