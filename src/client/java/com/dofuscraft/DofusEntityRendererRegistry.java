package com.dofuscraft;

import com.dofuscraft.entity.AcrocatEntity;
import com.dofuscraft.entity.AminitaEntity;
import com.dofuscraft.entity.ArachmutatedEntity;
import com.dofuscraft.entity.ChaferNoviceEntity;
import com.dofuscraft.entity.ChaferPikemanEntity;
import com.dofuscraft.entity.ChaferScoutEntity;
import com.dofuscraft.entity.ChaferSergeantEntity;
import com.dofuscraft.entity.ChaferSneakEntity;
import com.dofuscraft.entity.CloudGobblyEntity;
import com.dofuscraft.entity.EtherealGobbalatorEntity;
import com.dofuscraft.entity.FragileRoseEntity;
import com.dofuscraft.entity.FrightenedDandelionEntity;
import com.dofuscraft.entity.GreenSnapperEntity;
import com.dofuscraft.entity.IncarnamFireEntity;
import com.dofuscraft.entity.KardoribEntity;
import com.dofuscraft.entity.KardorimEntity;
import com.dofuscraft.entity.KardorimSkullEntity;
import com.dofuscraft.entity.LilGlootEntity;
import com.dofuscraft.entity.LittleGobballEntity;
import com.dofuscraft.entity.MiliboowolfEntity;
import com.dofuscraft.entity.PliplopEntity;
import com.dofuscraft.entity.PurrsnikitEntity;
import com.dofuscraft.entity.PyrasiteEntity;
import com.dofuscraft.entity.SmallSunflowerEntity;
import com.dofuscraft.entity.SplatchFountainEntity;
import com.dofuscraft.entity.TigrimasEntity;
import com.dofuscraft.render.entity.BombRenderer;
import com.dofuscraft.render.entity.ConcentrationFistsRenderer;
import com.dofuscraft.render.entity.DofusMobRenderer;
import com.dofuscraft.render.entity.GobballRockEntityRenderer;
import com.dofuscraft.render.entity.GroundShockwaveEntityRenderer;
import com.dofuscraft.render.entity.KickroachRenderer;
import com.dofuscraft.render.entity.MobProjectileRenderer;
import com.dofuscraft.render.entity.SlobberEntityRenderer;
import com.dofuscraft.render.entity.SlobberPuddleEntityRenderer;
import com.dofuscraft.render.entity.SpellArrowEntityRenderer;
import com.dofuscraft.render.entity.SpellFxRenderer;
import com.dofuscraft.render.entity.ToothpickRenderer;
import com.dofuscraft.render.entity.model.mob.DofusMobModel;
import com.dofuscraft.render.entity.model.mob.GobballEntityModel;
import com.dofuscraft.render.entity.model.mob.PiwiEntityModel;
import com.dofuscraft.render.entity.model.mob.RoyalGobballEntityModel;
import com.dofuscraft.render.entity.model.spell.HandEntityModel;
import com.geckolib.renderer.GeoEntityRenderer;
import com.geckolib.renderer.base.GeoRenderState;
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
        // the Xélor: the blocks of light of his teleportations rise over 3 blocks, not blinding who comes out of them; his
        // target seen through the cog in front of him
        EntityRendererRegistry.register(FROSTBITE_BOX, (context) -> new SpellFxRenderer<>(context, "frostbite_box", 3f, true).hiddenInside(0.7f));
        EntityRendererRegistry.register(TIME_JUMP, (context) -> new SpellFxRenderer<>(context, "time_jump", 3f, true).hiddenInside(0.7f));
        EntityRendererRegistry.register(SLOW_HOURGLASS, (context) -> new SpellFxRenderer<>(context, "slow_hourglass", 2f, true));
        EntityRendererRegistry.register(CLOCK_DIAL, (context) -> new SpellFxRenderer<>(context, "clock_dial", 2f, true).fadeOut(8));
        EntityRendererRegistry.register(PETRIFICATION_CRYSTALS, (context) -> new SpellFxRenderer<>(context, "petrification_crystals", 3f, true));
        EntityRendererRegistry.register(XELOR_GEAR, (context) -> new SpellFxRenderer<>(context, "xelor_gear", 1f, true).fadeOut(6).seeThrough(0.55f));
        EntityRendererRegistry.register(TELEFRAG_GEAR, (context) -> new SpellFxRenderer<>(context, "telefrag_gear", 1.75f, true).fadeOut(6));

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
        EntityRendererRegistry.register(BROWN_SNAPPER, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("brown_snapper")));
        EntityRendererRegistry.register(BLUE_SNAPPER, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("blue_snapper")));
        EntityRendererRegistry.register(WHITE_SNAPPER, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("white_snapper")));
        // its lure glows in the dark (textures/entity/mob/green_snapper_glowmask.png)
        EntityRendererRegistry.register(GREEN_SNAPPER, (context) -> new DofusMobRenderer<GreenSnapperEntity, EntityRenderState>(context,
                new DofusMobModel<>("green_snapper")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(KLOON_SNAPPER, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("kloon_snapper")));
        EntityRendererRegistry.register(SPONGE_MOB, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("sponge_mob")));
        EntityRendererRegistry.register(WILD_SUNFLOWER, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("wild_sunflower")));
        EntityRendererRegistry.register(DEMONIC_ROSE, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("demonic_rose")));
        EntityRendererRegistry.register(EVIL_DANDELION, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("evil_dandelion")));
        EntityRendererRegistry.register(SCARECRO, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("scarecro")));
        EntityRendererRegistry.register(COUNTRY_GUARDIAN, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("country_guardian")));
        EntityRendererRegistry.register(FAMISHED_SUNFLOWER, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("famished_sunflower")));
        // the Vilinsekts, drawn at their scale by GeckoLib (an eighth of their models in the world)
        EntityRendererRegistry.register(ROARCHER, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("roarcher")));
        // the flame of its match glows in the dark (textures/entity/mob/pyrasite_glowmask.png)
        EntityRendererRegistry.register(PYRASITE, (context) -> new DofusMobRenderer<PyrasiteEntity, EntityRenderState>(context,
                new DofusMobModel<>("pyrasite")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(CROOKET, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("crooket")));
        EntityRendererRegistry.register(SACARID, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("sacarid")));
        EntityRendererRegistry.register(GLUWAX, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("gluwax")));
        EntityRendererRegistry.register(DUSTMIGHT, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("dustmight")));
        EntityRendererRegistry.register(KICKROACH, KickroachRenderer::new);
        EntityRendererRegistry.register(TOOTHPICK, ToothpickRenderer::new);
        // the animals of the forest
        EntityRendererRegistry.register(PRESPIC, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("prespic")));
        EntityRendererRegistry.register(BOAR, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("boar")));
        // its eyes glow in the dark (textures/entity/mob/miliboowolf_glowmask.png)
        EntityRendererRegistry.register(MILIBOOWOLF, (context) -> new DofusMobRenderer<MiliboowolfEntity, EntityRenderState>(context,
                new DofusMobModel<>("miliboowolf")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(SQUIRROL, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("squirrol")));
        EntityRendererRegistry.register(PRESPIC_QUILL, (context) -> new MobProjectileRenderer<>(context, "prespic_quill", true));
        EntityRendererRegistry.register(ACORN, (context) -> new MobProjectileRenderer<>(context, "acorn", false));
        // the mobs of the undergrounds and of the sewers, and what they throw
        EntityRendererRegistry.register(SICK_TOFU, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("sick_tofu")));
        EntityRendererRegistry.register(SICK_ARACHNEE, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("sick_arachnee")));
        EntityRendererRegistry.register(ARACHNAUSEA, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("arachnausea")));
        // it bursts as it dies: it doesn't fall over
        EntityRendererRegistry.register(ARACHMUTATED, (context) -> new DofusMobRenderer<ArachmutatedEntity, EntityRenderState>(context,
                new DofusMobModel<>("arachmutated")) {
            @Override
            protected float getDeathMaxRotation(GeoRenderState renderState) {
                return 0;
            }
        });
        EntityRendererRegistry.register(STRUBIAN_MILIRAT, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("strubian_milirat")));
        EntityRendererRegistry.register(STRUBIAN_RAEMAN, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("strubian_raeman")));
        EntityRendererRegistry.register(STRUBIAN_SICKRAT, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("strubian_sickrat")));
        EntityRendererRegistry.register(STRUBIAN_KOLERAT, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("strubian_kolerat")));
        EntityRendererRegistry.register(SEWER_ARACHNEE, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("sewer_arachnee")));
        EntityRendererRegistry.register(TINY_ARACHNEE, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("tiny_arachnee")));
        EntityRendererRegistry.register(SNOT_GLOB, (context) -> new MobProjectileRenderer<>(context, "snot_glob", true));
        EntityRendererRegistry.register(WEB_BALL, (context) -> new MobProjectileRenderer<>(context, "web_ball", false));
        EntityRendererRegistry.register(DUST_GUST, (context) -> new MobProjectileRenderer<>(context, "dust_gust", true));
        EntityRendererRegistry.register(MILIRAT_LANCE, (context) -> new MobProjectileRenderer<>(context, "milirat_lance", false));
        EntityRendererRegistry.register(BROOD_FIREBALL, (context) -> new MobProjectileRenderer<>(context, "brood_fireball", true));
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
        // the effects of the spells of the mobs of the undergrounds and of the sewers, made by tools/models/undergrounds_spell_fx.py
        // and sewers_spell_fx.py (see UndergroundSpellFxEntity)
        EntityRendererRegistry.register(BEAK_SNAP, (context) -> new SpellFxRenderer<>(context, "beak_snap", 1.5f, true));
        EntityRendererRegistry.register(FEEBLE_FLIGHT, (context) -> new SpellFxRenderer<>(context, "feeble_flight", 2f, true));
        EntityRendererRegistry.register(SNOTTY_STOMP, (context) -> new SpellFxRenderer<>(context, "snotty_stomp", 2.7f, true));
        EntityRendererRegistry.register(SNOT_SPLASH, (context) -> new SpellFxRenderer<>(context, "snot_splash", 2f, true));
        EntityRendererRegistry.register(ACID_JET, (context) -> new SpellFxRenderer<>(context, "acid_jet", 3f, true));
        EntityRendererRegistry.register(DUST_WHIRL, (context) -> new SpellFxRenderer<>(context, "dust_whirl", 3.3f, true));
        EntityRendererRegistry.register(DREAD_FLASH, (context) -> new SpellFxRenderer<>(context, "dread_flash", 2.4f, true));
        EntityRendererRegistry.register(DREAD_GAZE, (context) -> new SpellFxRenderer<>(context, "dread_gaze", 1.6f, true));
        EntityRendererRegistry.register(SLIME_BURST, (context) -> new SpellFxRenderer<>(context, "slime_burst", 3f, true));
        EntityRendererRegistry.register(LANCE_IMPACT, (context) -> new SpellFxRenderer<>(context, "lance_impact", 1.4f, true));
        EntityRendererRegistry.register(POISONED_AIR, (context) -> new SpellFxRenderer<>(context, "poisoned_air", 3.5f, true));
        EntityRendererRegistry.register(ANCESTRAL_ROBLOCHON, (context) -> new SpellFxRenderer<>(context, "ancestral_roblochon", 8.5f, true));
        EntityRendererRegistry.register(EMMENTAL_RAIN, (context) -> new SpellFxRenderer<>(context, "emmental_rain", 3f, true));
        EntityRendererRegistry.register(EMMENTAL_WHEEL, (context) -> new SpellFxRenderer<>(context, "emmental_wheel", 2.5f, true));
        EntityRendererRegistry.register(RAEMAN_HALO, (context) -> new SpellFxRenderer<>(context, "raeman_halo", 1f, true));
        EntityRendererRegistry.register(NIBBLE_SNAP, (context) -> new SpellFxRenderer<>(context, "nibble_snap", 1f, true));
        EntityRendererRegistry.register(CHOMP_SNAP, (context) -> new SpellFxRenderer<>(context, "chomp_snap", 1.5f, true));
        EntityRendererRegistry.register(GIANT_MANDIBLES, (context) -> new SpellFxRenderer<>(context, "giant_mandibles", 2f, true));
        EntityRendererRegistry.register(BROOD_BURST, (context) -> new SpellFxRenderer<>(context, "brood_burst", 1.5f, true));
        EntityRendererRegistry.register(SPIDER_EGG, (context) -> new SpellFxRenderer<>(context, "spider_egg", 1.5f, true));
        EntityRendererRegistry.register(MORSTRUBIAN_SNAP, (context) -> new SpellFxRenderer<>(context, "morstrubian_snap", 1.5f, true));
        EntityRendererRegistry.register(HYPNOSIS_RINGS, (context) -> new SpellFxRenderer<>(context, "hypnosis_rings", 3.5f, true));
        EntityRendererRegistry.register(BURNING_COLUMN, (context) -> new SpellFxRenderer<>(context, "burning_column", 3.5f, true));
        EntityRendererRegistry.register(FIRE_WHIRL, (context) -> new SpellFxRenderer<>(context, "fire_whirl", 2f, true));
        // the mobs of Incarnam, the glow of their flames or of their eyes in their glowmask, the effects of their spells and
        // what they throw (tools/models/incarnam_*.py, kardorim.py)
        EntityRendererRegistry.register(HIGH_HEAT, (context) -> new DofusMobRenderer<IncarnamFireEntity, EntityRenderState>(context,
                new DofusMobModel<>("high_heat")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(BONFIRE, (context) -> new DofusMobRenderer<IncarnamFireEntity, EntityRenderState>(context,
                new DofusMobModel<>("bonfire")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(FIREBRAIN, (context) -> new DofusMobRenderer<IncarnamFireEntity, EntityRenderState>(context,
                new DofusMobModel<>("firebrain")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(WILL_O_THE_WISP, (context) -> new DofusMobRenderer<IncarnamFireEntity, EntityRenderState>(context,
                new DofusMobModel<>("will_o_the_wisp")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(LITTLE_GOBBALL, (context) -> new DofusMobRenderer<LittleGobballEntity, EntityRenderState>(context,
                new DofusMobModel<>("little_gobball")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(YOUNG_WHITE_GOBBLY, (context) -> new DofusMobRenderer<CloudGobblyEntity, EntityRenderState>(context,
                new DofusMobModel<>("young_white_gobbly")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(YOUNG_BLACK_GOBBLY, (context) -> new DofusMobRenderer<CloudGobblyEntity, EntityRenderState>(context,
                new DofusMobModel<>("young_black_gobbly")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(ETHEREAL_GOBBALATOR, (context) -> new DofusMobRenderer<EtherealGobbalatorEntity, EntityRenderState>(context,
                new DofusMobModel<>("ethereal_gobbalator")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(CHIMERIC_TOFU, (context) -> new DofusMobRenderer<>(context, new DofusMobModel<>("chimeric_tofu")));
        EntityRendererRegistry.register(FRIGHTENED_DANDELION, (context) -> new DofusMobRenderer<FrightenedDandelionEntity, EntityRenderState>(context,
                new DofusMobModel<>("frightened_dandelion")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(FRAGILE_ROSE, (context) -> new DofusMobRenderer<FragileRoseEntity, EntityRenderState>(context,
                new DofusMobModel<>("fragile_rose")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(SMALL_SUNFLOWER, (context) -> new DofusMobRenderer<SmallSunflowerEntity, EntityRenderState>(context,
                new DofusMobModel<>("small_sunflower")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(LIL_GLOOT, (context) -> new DofusMobRenderer<LilGlootEntity, EntityRenderState>(context,
                new DofusMobModel<>("lil_gloot")).translucent());
        EntityRendererRegistry.register(PLIPLOP, (context) -> new DofusMobRenderer<PliplopEntity, EntityRenderState>(context,
                new DofusMobModel<>("pliplop")).translucent());
        EntityRendererRegistry.register(SPLATCH_FOUNTAIN, (context) -> new DofusMobRenderer<SplatchFountainEntity, EntityRenderState>(context,
                new DofusMobModel<>("splatch_fountain")).translucent());
        EntityRendererRegistry.register(ACROCAT, (context) -> new DofusMobRenderer<AcrocatEntity, EntityRenderState>(context,
                new DofusMobModel<>("acrocat")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(TIGRIMAS, (context) -> new DofusMobRenderer<TigrimasEntity, EntityRenderState>(context,
                new DofusMobModel<>("tigrimas")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(PURRSNIKIT, (context) -> new DofusMobRenderer<PurrsnikitEntity, EntityRenderState>(context,
                new DofusMobModel<>("purrsnikit")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(AMINITA, (context) -> new DofusMobRenderer<AminitaEntity, EntityRenderState>(context,
                new DofusMobModel<>("aminita")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(CHAFER_NOVICE, (context) -> new DofusMobRenderer<ChaferNoviceEntity, EntityRenderState>(context,
                new DofusMobModel<>("chafer_novice")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(CHAFER_SNEAK, (context) -> new DofusMobRenderer<ChaferSneakEntity, EntityRenderState>(context,
                new DofusMobModel<>("chafer_sneak")).translucent().withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(CHAFER_SCOUT, (context) -> new DofusMobRenderer<ChaferScoutEntity, EntityRenderState>(context,
                new DofusMobModel<>("chafer_scout")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(CHAFER_PIKEMAN, (context) -> new DofusMobRenderer<ChaferPikemanEntity, EntityRenderState>(context,
                new DofusMobModel<>("chafer_pikeman")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(CHAFER_SERGEANT, (context) -> new DofusMobRenderer<ChaferSergeantEntity, EntityRenderState>(context,
                new DofusMobModel<>("chafer_sergeant")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(KARDORIB, (context) -> new DofusMobRenderer<KardoribEntity, EntityRenderState>(context,
                new DofusMobModel<>("kardorib")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(KARDORIM_SKULL, (context) -> new DofusMobRenderer<KardorimSkullEntity, EntityRenderState>(context,
                new DofusMobModel<>("kardorim_skull")).withRenderLayer(AutoGlowingGeoLayer::new));
        EntityRendererRegistry.register(LIGHT_BURN, (context) -> new SpellFxRenderer<>(context, "light_burn", 2.1f, true));
        EntityRendererRegistry.register(FIRE_SWIRL, (context) -> new SpellFxRenderer<>(context, "fire_swirl", 1.9f, true));
        EntityRendererRegistry.register(FIRE_SWIRL_LIME, (context) -> new SpellFxRenderer<>(context, "fire_swirl_lime", 1.9f, true));
        EntityRendererRegistry.register(HIGH_HEAT_BURST, (context) -> new SpellFxRenderer<>(context, "high_heat_burst", 2.3f, true));
        EntityRendererRegistry.register(CELESTIAL_RECOVERY, (context) -> new SpellFxRenderer<>(context, "celestial_recovery", 4.8f, true));
        EntityRendererRegistry.register(CELESTIAL_BREATH, (context) -> new SpellFxRenderer<>(context, "celestial_breath", 3.3f, true));
        EntityRendererRegistry.register(SPIRIT_GLYPH, (context) -> new SpellFxRenderer<>(context, "spirit_glyph", 3.8f, true));
        EntityRendererRegistry.register(PURR_COLUMN, (context) -> new SpellFxRenderer<>(context, "purr_column", 2.7f, true));
        EntityRendererRegistry.register(BELLY_SMASH, (context) -> new SpellFxRenderer<>(context, "belly_smash", 3.1f, true));
        EntityRendererRegistry.register(CAP_SMASH, (context) -> new SpellFxRenderer<>(context, "cap_smash", 1.9f, true));
        EntityRendererRegistry.register(SPORE_BURST, (context) -> new SpellFxRenderer<>(context, "spore_burst", 2.7f, true));
        EntityRendererRegistry.register(TONGUE_IMPACT, (context) -> new SpellFxRenderer<>(context, "tongue_impact", 1.6f, true));
        EntityRendererRegistry.register(WATER_SPLASH, (context) -> new SpellFxRenderer<>(context, "water_splash", 3.3f, true));
        EntityRendererRegistry.register(SPLOTCH, (context) -> new SpellFxRenderer<>(context, "splotch", 2.4f, true));
        EntityRendererRegistry.register(WATER_SPOUT, (context) -> new SpellFxRenderer<>(context, "water_spout", 3.1f, true));
        EntityRendererRegistry.register(BARBED_ROOT, (context) -> new SpellFxRenderer<>(context, "barbed_root", 2.7f, true));
        EntityRendererRegistry.register(SUNFLOWER_RING, (context) -> new SpellFxRenderer<>(context, "sunflower_ring", 2.4f, true));
        EntityRendererRegistry.register(POISON_DRIP, (context) -> new SpellFxRenderer<>(context, "poison_drip", 3.9f, true));
        EntityRendererRegistry.register(FURY_IMPACT, (context) -> new SpellFxRenderer<>(context, "fury_impact", 2.9f, true));
        EntityRendererRegistry.register(GOBBALL_BITE, (context) -> new SpellFxRenderer<>(context, "gobball_bite", 2.4f, true));
        EntityRendererRegistry.register(CHAFER_SLASH, (context) -> new SpellFxRenderer<>(context, "chafer_slash", 1.6f, true));
        EntityRendererRegistry.register(SERGEANT_SLASH, (context) -> new SpellFxRenderer<>(context, "sergeant_slash", 1.6f, true));
        EntityRendererRegistry.register(SPECTRAL_BURST, (context) -> new SpellFxRenderer<>(context, "spectral_burst", 2.1f, true));
        EntityRendererRegistry.register(FIRE_ARROW_BURST, (context) -> new SpellFxRenderer<>(context, "fire_arrow_burst", 2.6f, true));
        EntityRendererRegistry.register(CRITICAL_ARROWS, (context) -> new SpellFxRenderer<>(context, "critical_arrows", 4f, true));
        EntityRendererRegistry.register(PIKE_THRUST, (context) -> new SpellFxRenderer<>(context, "pike_thrust", 4.1f, true));
        EntityRendererRegistry.register(EUPHORIA, (context) -> new SpellFxRenderer<>(context, "euphoria", 3.5f, true));
        EntityRendererRegistry.register(EUPHORIA_WAVE, (context) -> new SpellFxRenderer<>(context, "euphoria_wave", 3.7f, true));
        EntityRendererRegistry.register(FRENZY_BLADES, (context) -> new SpellFxRenderer<>(context, "frenzy_blades", 1.8f, true));
        EntityRendererRegistry.register(SKEWERING, (context) -> new SpellFxRenderer<>(context, "skewering", 3.4f, true));
        EntityRendererRegistry.register(HEAD_CRACKER, (context) -> new SpellFxRenderer<>(context, "head_cracker", 4.2f, true));
        EntityRendererRegistry.register(BONE_AURA, (context) -> new SpellFxRenderer<>(context, "bone_aura", 4.1f, true));
        EntityRendererRegistry.register(BONE_CRACKING, (context) -> new SpellFxRenderer<>(context, "bone_cracking", 1.9f, true));
        EntityRendererRegistry.register(BONE_SPIKE, (context) -> new SpellFxRenderer<>(context, "bone_spike", 2.1f, true));
        EntityRendererRegistry.register(KARDORIB_CALL, (context) -> new SpellFxRenderer<>(context, "kardorib_call", 7.9f, true));
        EntityRendererRegistry.register(SKULL_GHOST, (context) -> new SpellFxRenderer<>(context, "skull_ghost", 4.4f, true));
        EntityRendererRegistry.register(HIGH_HEAT_BALL, (context) -> new MobProjectileRenderer<>(context, "high_heat_ball", true));
        EntityRendererRegistry.register(SPECTRAL_BREATH, (context) -> new MobProjectileRenderer<>(context, "spectral_breath", true));
        EntityRendererRegistry.register(CHAFER_ARROW, (context) -> new MobProjectileRenderer<>(context, "chafer_arrow", true));
        // he burns away where he stands: he doesn't fall over
        EntityRendererRegistry.register(KARDORIM, (context) -> new DofusMobRenderer<KardorimEntity, EntityRenderState>(context,
                new DofusMobModel<>("kardorim")) {
            @Override
            protected float getDeathMaxRotation(GeoRenderState renderState) {
                return 0;
            }
        }.withRenderLayer(AutoGlowingGeoLayer::new));
        // the zones their spells are about to strike, drawn by ZoneMarkRenderer
        EntityRendererRegistry.register(ZONE_MARK, NoopRenderer::new);
        // the ring of the Kankreblath in the air, made by tools/models/kickroach.py: its light drawn by SunbeamRenderer
        EntityRendererRegistry.register(BURNING_GLASS, (context) -> new SpellFxRenderer<>(context, "burning_glass", 3f, true));
        // its water is all particles, see WaveletEntity
        EntityRendererRegistry.register(WAVELET, NoopRenderer::new);
    }
}
