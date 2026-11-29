package com.dofuscraft;

import com.dofuscraft.render.entity.TelegraphEntityRenderer;
import com.dofuscraft.render.entity.model.mob.PiwiEntityModel;
import com.dofuscraft.render.entity.model.mob.RoyalGobballEntityModel;
import com.dofuscraft.render.entity.model.spell.HandEntityModel;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

import static com.dofuscraft.registry.DofusEntityRegistry.*;

public class DofusEntityRendererRegistry {
    public static void registerAll() {
        // misc
        EntityRendererRegistry.register(TELEGRAPH, TelegraphEntityRenderer::new);

        // spells
        EntityRendererRegistry.register(HAND, (context) -> new GeoEntityRenderer<>(context, new HandEntityModel()));

        // mobs
        EntityRendererRegistry.register(PIWI, (context) -> new GeoEntityRenderer<>(context, new PiwiEntityModel()));
        EntityRendererRegistry.register(ROYAL_GOBBALL, (context) -> new GeoEntityRenderer<>(context, new RoyalGobballEntityModel()));
    }
}
