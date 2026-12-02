package com.dofuscraft;

import com.dofuscraft.render.entity.DofusMobRenderer;
import com.dofuscraft.render.entity.GobballRockEntityRenderer;
import com.dofuscraft.render.entity.GroundShockwaveEntityRenderer;
import com.dofuscraft.render.entity.SlobberEntityRenderer;
import com.dofuscraft.render.entity.SlobberPuddleEntityRenderer;
import com.dofuscraft.render.entity.SpellArrowEntityRenderer;
import com.dofuscraft.render.entity.TelegraphEntityRenderer;
import com.dofuscraft.render.entity.model.mob.DofusMobModel;
import com.dofuscraft.render.entity.model.mob.GobballEntityModel;
import com.dofuscraft.render.entity.model.mob.PiwiEntityModel;
import com.dofuscraft.render.entity.model.mob.RoyalGobballEntityModel;
import com.dofuscraft.render.entity.model.spell.HandEntityModel;
import com.geckolib.renderer.GeoEntityRenderer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;

import static com.dofuscraft.registry.DofusEntityRegistry.*;

public class DofusEntityRendererRegistry {
    // the royal gobball model is made at one texel per pixel and drawn bigger to fill its hitbox,
    // see tools/models/royal_gobball.py
    private static final float ROYAL_GOBBALL_SCALE = 1.25f;

    public static void registerAll() {
        // misc
        EntityRendererRegistry.register(TELEGRAPH, TelegraphEntityRenderer::new);

        // spells
        EntityRendererRegistry.register(HAND, (context) -> new GeoEntityRenderer<>(context, new HandEntityModel()));
        EntityRendererRegistry.register(RETREAT_ARROW, (context) -> new SpellArrowEntityRenderer<>(context, SpellArrowEntityRenderer.RETREAT_ARROW));
        EntityRendererRegistry.register(LASHING_ARROW, (context) -> new SpellArrowEntityRenderer<>(context, SpellArrowEntityRenderer.LASHING_ARROW));

        // mobs, with their name and health above them
        PIWIS.values().forEach(piwi -> EntityRendererRegistry.register(piwi, (context) -> new DofusMobRenderer<>(context, new PiwiEntityModel())));
        EntityRendererRegistry.register(ROYAL_GOBBALL, (context) -> new DofusMobRenderer<>(context, new RoyalGobballEntityModel())
                .withScale(ROYAL_GOBBALL_SCALE));
        EntityRendererRegistry.register(GOBBALL_ROCK, GobballRockEntityRenderer::new);
        EntityRendererRegistry.register(GOBBALL, (context) -> new DofusMobRenderer<>(context, new GobballEntityModel()));
        EntityRendererRegistry.register(GROUND_SHOCKWAVE, GroundShockwaveEntityRenderer::new);
        EntityRendererRegistry.register(BLACK_GOBBALL, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("black_gobball")));
        EntityRendererRegistry.register(GOBBALL_WAR_CHIEF, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("gobball_war_chief")));
        EntityRendererRegistry.register(WHITE_GOBBLY, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("white_gobbly")));
        EntityRendererRegistry.register(BLACK_GOBBLY, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("black_gobbly")));
        EntityRendererRegistry.register(SLOBBER, SlobberEntityRenderer::new);
        EntityRendererRegistry.register(SLOBBER_PUDDLE, SlobberPuddleEntityRenderer::new);
    }
}
