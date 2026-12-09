package com.dofuscraft;

import com.dofuscraft.registry.DofusWoodRegistry;
import com.dofuscraft.wood.DofusBamboo;
import com.dofuscraft.wood.DofusWood;
import net.fabricmc.fabric.api.client.rendering.v1.BlockColorRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ModelLayerRegistry;
import net.minecraft.client.color.block.BlockTintSources;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.object.boat.BoatModel;
import net.minecraft.client.model.object.boat.RaftModel;
import net.minecraft.client.renderer.entity.BoatRenderer;
import net.minecraft.client.renderer.entity.RaftRenderer;

import java.util.List;

/** The woods of Dofus on the client: the color of their leaves, their boats, the rafts of the bamboos. */
public class DofusWoodRendering {
    public static void registerAll() {
        for (DofusWood wood : DofusWoodRegistry.WOODS) {
            // the leaves textures are grey, like those of Minecraft, colored here with a constant color rather than
            // the foliage colormap of the biome (white for those drawn in their colors). Their items have the same
            // color in assets/dofuscraft/items/<wood>_leaves.json. ARGB: without its alpha, the color would make the
            // leaves invisible
            BlockColorRegistry.register(List.of(BlockTintSources.constant(0xFF000000 | wood.leafColor)), wood.leaves);

            // textures/entity/boat/<wood>.png and textures/entity/chest_boat/<wood>.png (BoatRenderer)
            ModelLayerLocation boat = new ModelLayerLocation(DofusWood.id("boat/" + wood.name), "main");
            ModelLayerLocation chestBoat = new ModelLayerLocation(DofusWood.id("chest_boat/" + wood.name), "main");
            ModelLayerRegistry.registerModelLayer(boat, BoatModel::createBoatModel);
            ModelLayerRegistry.registerModelLayer(chestBoat, BoatModel::createChestBoatModel);
            EntityRendererRegistry.register(wood.boat, context -> new BoatRenderer(context, boat));
            EntityRendererRegistry.register(wood.chestBoat, context -> new BoatRenderer(context, chestBoat));
        }
        for (DofusBamboo bamboo : DofusWoodRegistry.BAMBOOS) {
            // textures/entity/boat/<bamboo>.png and textures/entity/chest_boat/<bamboo>.png (RaftRenderer)
            ModelLayerLocation raft = new ModelLayerLocation(DofusWood.id("boat/" + bamboo.name), "main");
            ModelLayerLocation chestRaft = new ModelLayerLocation(DofusWood.id("chest_boat/" + bamboo.name), "main");
            ModelLayerRegistry.registerModelLayer(raft, RaftModel::createRaftModel);
            ModelLayerRegistry.registerModelLayer(chestRaft, RaftModel::createChestRaftModel);
            EntityRendererRegistry.register(bamboo.raft, context -> new RaftRenderer(context, raft));
            EntityRendererRegistry.register(bamboo.chestRaft, context -> new RaftRenderer(context, chestRaft));
        }
    }
}
