package com.dofuscraft;

import com.dofuscraft.registry.DofusWoodRegistry;
import com.dofuscraft.wood.DofusWood;
import net.fabricmc.fabric.api.client.rendering.v1.BlockColorRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ModelLayerRegistry;
import net.minecraft.client.color.block.BlockTintSources;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.object.boat.BoatModel;
import net.minecraft.client.renderer.entity.BoatRenderer;

import java.util.List;

/** The woods of Dofus on the client: the color of their leaves, their boats. */
public class DofusWoodRendering {
    // the leaves textures are grey, like those of Minecraft, colored here with a constant color rather than the
    // foliage colormap of the biome. Their items have the same color in assets/dofuscraft/items/<wood>_leaves.json.
    // ARGB: without its alpha, the color would make the leaves invisible
    private static final int ASH_LEAVES = 0xFF6F9C3A;
    private static final int CHESTNUT_LEAVES = 0xFF45702E;

    public static void registerAll() {
        BlockColorRegistry.register(List.of(BlockTintSources.constant(ASH_LEAVES)), DofusWoodRegistry.ASH.leaves);
        BlockColorRegistry.register(List.of(BlockTintSources.constant(CHESTNUT_LEAVES)), DofusWoodRegistry.CHESTNUT.leaves);

        for (DofusWood wood : DofusWoodRegistry.WOODS) {
            // textures/entity/boat/<wood>.png and textures/entity/chest_boat/<wood>.png (BoatRenderer)
            ModelLayerLocation boat = new ModelLayerLocation(DofusWood.id("boat/" + wood.name), "main");
            ModelLayerLocation chestBoat = new ModelLayerLocation(DofusWood.id("chest_boat/" + wood.name), "main");
            ModelLayerRegistry.registerModelLayer(boat, BoatModel::createBoatModel);
            ModelLayerRegistry.registerModelLayer(chestBoat, BoatModel::createChestBoatModel);
            EntityRendererRegistry.register(wood.boat, context -> new BoatRenderer(context, boat));
            EntityRendererRegistry.register(wood.chestBoat, context -> new BoatRenderer(context, chestBoat));
        }
    }
}
