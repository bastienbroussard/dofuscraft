package com.dofuscraft;

import com.dofuscraft.entity.GreenSnapperEntity;
import com.dofuscraft.entity.MiliboowolfEntity;
import com.dofuscraft.entity.PyrasiteEntity;
import com.dofuscraft.render.entity.BombRenderer;
import com.dofuscraft.render.entity.ConcentrationFistsRenderer;
import com.dofuscraft.render.entity.DofusMobRenderer;
import com.dofuscraft.render.entity.ForestProjectileRenderer;
import com.dofuscraft.render.entity.GobballRockEntityRenderer;
import com.dofuscraft.render.entity.GroundShockwaveEntityRenderer;
import com.dofuscraft.render.entity.KickroachRenderer;
import com.dofuscraft.render.entity.SlobberEntityRenderer;
import com.dofuscraft.render.entity.SlobberPuddleEntityRenderer;
import com.dofuscraft.render.entity.SpellArrowEntityRenderer;
import com.dofuscraft.render.entity.SpellFxRenderer;
import com.dofuscraft.render.entity.ToothpickRenderer;
import com.dofuscraft.render.entity.model.mob.DofusMobModel;
import com.dofuscraft.render.entity.model.mob.MobModels;
import com.dofuscraft.render.entity.model.mob.GobballEntityModel;
import com.dofuscraft.render.entity.model.mob.PiwiEntityModel;
import com.dofuscraft.render.entity.model.mob.RoyalGobballEntityModel;
import com.dofuscraft.render.entity.model.spell.HandEntityModel;
import com.geckolib.renderer.GeoEntityRenderer;
import com.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.client.renderer.entity.ThrownItemRenderer;
import net.minecraft.client.renderer.entity.state.EntityRenderState;

import static com.dofuscraft.registry.DofusEntityRegistry.*;

public class DofusEntityRendererRegistry {
    // the royal gobball model is made at one texel per pixel and drawn bigger to fill its hitbox,
    // see tools/models/royal_gobball.py
    private static final float ROYAL_GOBBALL_SCALE = 1.25f;

    public static void registerAll() {
        // spells
        EntityRendererRegistry.register(HAND, (context) -> new GeoEntityRenderer<>(context, new HandEntityModel()));
        EntityRendererRegistry.register(CONCENTRATION_FISTS, ConcentrationFistsRenderer::new);
        // the light out of the rocks of Pression rises up to 2.5 blocks
        EntityRendererRegistry.register(PRESSURE_ROCKS, (context) -> new SpellFxRenderer<>(context, "pressure_rocks", 2.5f, true));
        EntityRendererRegistry.register(RETREAT_ARROW, (context) -> new SpellArrowEntityRenderer<>(context, SpellArrowEntityRenderer.RETREAT_ARROW));
        EntityRendererRegistry.register(LASHING_ARROW, (context) -> new SpellArrowEntityRenderer<>(context, SpellArrowEntityRenderer.LASHING_ARROW));
        // the Rogue: his bombs, thrown and on the ground, the explosion of a bomb, the ring of its flames 2 blocks wide
        // (and more as it spreads), the dome of Pulsar, the gust of Botte flying 2.5 blocks out
        EntityRendererRegistry.register(ROGUE_BOMB, BombRenderer::bomb);
        EntityRendererRegistry.register(THROWN_BOMB, BombRenderer::thrown);
        EntityRendererRegistry.register(EXPLOBOMB_EXPLOSION, (context) -> new SpellFxRenderer<>(context, "explobomb_explosion", 2.5f, true).fadeOut(9));
        EntityRendererRegistry.register(PULSAR_BURST, (context) -> new SpellFxRenderer<>(context, "pulsar_burst", 1.6f, true));
        EntityRendererRegistry.register(KICK_GUST, (context) -> new SpellFxRenderer<>(context, "kick_gust", 3.5f, true).fadeOut(8));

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
        EntityRendererRegistry.register(BROWN_SNAPPER, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("brown_snapper", false)));
        EntityRendererRegistry.register(BLUE_SNAPPER, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("blue_snapper", false)));
        EntityRendererRegistry.register(WHITE_SNAPPER, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("white_snapper", false)));
        // its lure glows in the dark (textures/entity/mob/green_snapper_glowmask.png)
        EntityRendererRegistry.register(GREEN_SNAPPER, (context) -> new DofusMobRenderer<GreenSnapperEntity, EntityRenderState>(context,
                MobModels.inTwoVersions("green_snapper", false)).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(KLOON_SNAPPER, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("kloon_snapper", false)));
        EntityRendererRegistry.register(SPONGE_MOB, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("sponge_mob", false)));
        EntityRendererRegistry.register(WILD_SUNFLOWER, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("wild_sunflower", false)));
        EntityRendererRegistry.register(DEMONIC_ROSE, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("demonic_rose", false)));
        EntityRendererRegistry.register(EVIL_DANDELION, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("evil_dandelion", false)));
        EntityRendererRegistry.register(SCARECRO, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("scarecro", false)));
        EntityRendererRegistry.register(COUNTRY_GUARDIAN, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("country_guardian", false)));
        EntityRendererRegistry.register(FAMISHED_SUNFLOWER, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("famished_sunflower", false)));
        // the Vilinsekts, drawn at their scale by GeckoLib (an eighth of their models in the world)
        EntityRendererRegistry.register(ROARCHER, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("roarcher", false)));
        // the flame of its match glows in the dark (textures/entity/mob/pyrasite_glowmask.png)
        EntityRendererRegistry.register(PYRASITE, (context) -> new DofusMobRenderer<PyrasiteEntity, EntityRenderState>(context,
                MobModels.inTwoVersions("pyrasite", false)).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(CROOKET, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("crooket", false)));
        EntityRendererRegistry.register(SACARID, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("sacarid", false)));
        EntityRendererRegistry.register(GLUWAX, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("gluwax", false)));
        EntityRendererRegistry.register(DUSTMIGHT, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("dustmight", false)));
        EntityRendererRegistry.register(KICKROACH, KickroachRenderer::new);
        EntityRendererRegistry.register(TOOTHPICK, ToothpickRenderer::new);
        // the animals of the forest, their simple models shown first (see MobModels)
        EntityRendererRegistry.register(PRESPIC, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("prespic", true)));
        EntityRendererRegistry.register(BOAR, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("boar", true)));
        // its eyes glow in the dark (textures/entity/mob/miliboowolf_glowmask.png)
        EntityRendererRegistry.register(MILIBOOWOLF, (context) -> new DofusMobRenderer<MiliboowolfEntity, EntityRenderState>(context,
                MobModels.inTwoVersions("miliboowolf", true)).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(SQUIRROL, (context) -> new DofusMobRenderer<>(context, MobModels.inTwoVersions("squirrol", true)));
        EntityRendererRegistry.register(PRESPIC_QUILL, (context) -> new ForestProjectileRenderer(context, "prespic_quill", true));
        EntityRendererRegistry.register(ACORN, (context) -> new ForestProjectileRenderer(context, "acorn", false));
        // the sand and the cream they throw, drawn as the items they are (see SnapperProjectileEntity#getDefaultItem)
        EntityRendererRegistry.register(BURNING_SAND, ThrownItemRenderer::new);
        EntityRendererRegistry.register(JOKE, ThrownItemRenderer::new);
        // what the plants throw, drawn as items too (see PlantProjectileEntity#getDefaultItem)
        EntityRendererRegistry.register(WILD_POLLEN, ThrownItemRenderer::new);
        EntityRendererRegistry.register(POISONED_PETAL, ThrownItemRenderer::new);
        EntityRendererRegistry.register(WEED_KILLER, ThrownItemRenderer::new);
        // the grass and the root they make grow under their targets (see PlantSpellFxEntity)
        EntityRendererRegistry.register(SAVAGE_GRASS, (context) -> new SpellFxRenderer<>(context, "savage_grass", 1.5f, false));
        EntityRendererRegistry.register(PIVOTING_ROOT, (context) -> new SpellFxRenderer<>(context, "pivoting_root", 2.5f, false));
        // the effects of the spells of the Vilinsekts, made by tools/models/vilinsekt_spell_fx.py (see VilinsektSpellFxEntity)
        EntityRendererRegistry.register(TOOTHPICK_BURST, (context) -> new SpellFxRenderer<>(context, "toothpick_burst", 1f, true));
        EntityRendererRegistry.register(DUST_CLOUD, (context) -> new SpellFxRenderer<>(context, "dust_cloud", 2f, false));
        EntityRendererRegistry.register(SUMMON_PUFF, (context) -> new SpellFxRenderer<>(context, "summon_puff", 1f, true));
        EntityRendererRegistry.register(SACARID_QUAKE, (context) -> new SpellFxRenderer<>(context, "sacarid_quake", 2.5f, true));
        EntityRendererRegistry.register(WAX_GLYPH, (context) -> new SpellFxRenderer<>(context, "wax_glyph", 2.5f, true));
        // the effects of the spells of the animals of the forest, made by tools/models/forest_spell_fx.py (see ForestSpellFxEntity)
        EntityRendererRegistry.register(MOCKERY_BURST, (context) -> new SpellFxRenderer<>(context, "mockery_burst", 1.5f, true));
        EntityRendererRegistry.register(HIDE_BURST, (context) -> new SpellFxRenderer<>(context, "hide_burst", 2f, true));
        EntityRendererRegistry.register(TUSK_BLOW, (context) -> new SpellFxRenderer<>(context, "tusk_blow", 3f, true));
        EntityRendererRegistry.register(RAGE_RING, (context) -> new SpellFxRenderer<>(context, "rage_ring", 2f, true));
        EntityRendererRegistry.register(POUND_QUAKE, (context) -> new SpellFxRenderer<>(context, "pound_quake", 2.5f, true));
        EntityRendererRegistry.register(HOWL_BREATH, (context) -> new SpellFxRenderer<>(context, "howl_breath", 2.5f, true));
        EntityRendererRegistry.register(SCENT_GHOST, (context) -> new SpellFxRenderer<>(context, "scent_ghost", 1.5f, true));
        EntityRendererRegistry.register(ACORN_IMPACT, (context) -> new SpellFxRenderer<>(context, "acorn_impact", 1.5f, true));
        EntityRendererRegistry.register(GUST_CRESCENT, (context) -> new SpellFxRenderer<>(context, "gust_crescent", 5f, true));
        // the ring of the Kankreblath in the air, made by tools/models/kickroach.py: its light drawn by SunbeamRenderer
        EntityRendererRegistry.register(BURNING_GLASS, (context) -> new SpellFxRenderer<>(context, "burning_glass", 3f, true));
        // its water is all particles, see WaveletEntity
        EntityRendererRegistry.register(WAVELET, NoopRenderer::new);
    }
}
