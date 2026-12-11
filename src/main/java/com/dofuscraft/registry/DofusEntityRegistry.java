package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ArachmutatedEntity;
import com.dofuscraft.entity.ArachnauseaEntity;
import com.dofuscraft.entity.BlackGobballEntity;
import com.dofuscraft.entity.BlueSnapperEntity;
import com.dofuscraft.entity.BoarEntity;
import com.dofuscraft.entity.BrownSnapperEntity;
import com.dofuscraft.entity.CountryGuardianEntity;
import com.dofuscraft.entity.CrooketEntity;
import com.dofuscraft.entity.DustmightEntity;
import com.dofuscraft.entity.GluwaxEntity;
import com.dofuscraft.entity.KickroachEntity;
import com.dofuscraft.entity.PyrasiteEntity;
import com.dofuscraft.entity.RoarcherEntity;
import com.dofuscraft.entity.SacaridEntity;
import com.dofuscraft.entity.ToothpickEntity;
import com.dofuscraft.entity.DemonicRoseEntity;
import com.dofuscraft.entity.EvilDandelionEntity;
import com.dofuscraft.entity.FamishedSunflowerEntity;
import com.dofuscraft.entity.ForestProjectileEntity;
import com.dofuscraft.entity.GobballEntity;
import com.dofuscraft.entity.GobballRockEntity;
import com.dofuscraft.entity.GobballWarChiefEntity;
import com.dofuscraft.entity.GobblyEntity;
import com.dofuscraft.entity.GreenSnapperEntity;
import com.dofuscraft.entity.GroundShockwaveEntity;
import com.dofuscraft.entity.KloonSnapperEntity;
import com.dofuscraft.entity.MiliboowolfEntity;
import com.dofuscraft.entity.PiwiEntity;
import com.dofuscraft.entity.PlantProjectileEntity;
import com.dofuscraft.entity.PrespicEntity;
import com.dofuscraft.entity.RoyalGobballEntity;
import com.dofuscraft.entity.ScarecroEntity;
import com.dofuscraft.entity.SlobberEntity;
import com.dofuscraft.entity.SlobberPuddleEntity;
import com.dofuscraft.entity.SnapperProjectileEntity;
import com.dofuscraft.entity.SpongeMobEntity;
import com.dofuscraft.entity.SquirrolEntity;
import com.dofuscraft.entity.WaveletEntity;
import com.dofuscraft.entity.WhiteSnapperEntity;
import com.dofuscraft.entity.WildSunflowerEntity;
import com.dofuscraft.entity.spell.BurningGlassEntity;
import com.dofuscraft.entity.spell.ConcentrationFistsEntity;
import com.dofuscraft.entity.spell.ForestSpellFxEntity;
import com.dofuscraft.entity.spell.VilinsektSpellFxEntity;
import com.dofuscraft.entity.spell.WaxGlyphEntity;
import com.dofuscraft.entity.spell.XelorSpellFxEntity;
import com.dofuscraft.entity.spell.HandEntity;
import com.dofuscraft.entity.spell.LashingArrowEntity;
import com.dofuscraft.entity.spell.PlantSpellFxEntity;
import com.dofuscraft.entity.spell.RogueSpellFxEntity;
import com.dofuscraft.entity.BombEntity;
import com.dofuscraft.entity.LanceEntity;
import com.dofuscraft.entity.MobProjectileEntity;
import com.dofuscraft.entity.SewerArachneeEntity;
import com.dofuscraft.entity.SickArachneeEntity;
import com.dofuscraft.entity.SickTofuEntity;
import com.dofuscraft.entity.AcrocatEntity;
import com.dofuscraft.entity.AminitaEntity;
import com.dofuscraft.entity.ChaferNoviceEntity;
import com.dofuscraft.entity.ChaferPikemanEntity;
import com.dofuscraft.entity.ChaferScoutEntity;
import com.dofuscraft.entity.ChaferSergeantEntity;
import com.dofuscraft.entity.ChaferSneakEntity;
import com.dofuscraft.entity.ChimericTofuEntity;
import com.dofuscraft.entity.CloudGobblyEntity;
import com.dofuscraft.entity.EtherealGobbalatorEntity;
import com.dofuscraft.entity.FragileRoseEntity;
import com.dofuscraft.entity.FrightenedDandelionEntity;
import com.dofuscraft.entity.IncarnamFireEntity;
import com.dofuscraft.entity.KardoribEntity;
import com.dofuscraft.entity.KardorimEntity;
import com.dofuscraft.entity.KardorimSkullEntity;
import com.dofuscraft.entity.LilGlootEntity;
import com.dofuscraft.entity.LittleGobballEntity;
import com.dofuscraft.entity.PliplopEntity;
import com.dofuscraft.entity.PurrsnikitEntity;
import com.dofuscraft.entity.SmallSunflowerEntity;
import com.dofuscraft.entity.SplatchFountainEntity;
import com.dofuscraft.entity.TigrimasEntity;
import com.dofuscraft.entity.StrubianKoleratEntity;
import com.dofuscraft.entity.StrubianMiliratEntity;
import com.dofuscraft.entity.StrubianRaemanEntity;
import com.dofuscraft.entity.StrubianSickratEntity;
import com.dofuscraft.entity.ThrownBombEntity;
import com.dofuscraft.entity.TinyArachneeEntity;
import com.dofuscraft.entity.UndergroundProjectileEntity;
import com.dofuscraft.entity.WebBallEntity;
import com.dofuscraft.entity.spell.PressureRocksEntity;
import com.dofuscraft.entity.spell.RetreatArrowEntity;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.entity.spell.ZoneMarkEntity;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;

import java.util.LinkedHashMap;
import java.util.Map;

public class DofusEntityRegistry {
    // mobs
    // a piwi per color, like in Dofus: dofuscraft:red_piwi...
    public static final Map<String, EntityType<PiwiEntity>> PIWIS = new LinkedHashMap<>();

    static {
        for (String color : DofusItemRegistry.PIWI_COLORS) {
            PIWIS.put(color, register(color + "_piwi", 0.75f, 0.75f, (type, world) -> new PiwiEntity(type, world, color), MobCategory.CREATURE));
        }
    }

    public static final EntityType<GobballEntity> GOBBALL = register("gobball", 0.9f, 1f, GobballEntity::new, MobCategory.MONSTER);
    // the gobblies, the same mob told apart by its type (see GobblyEntity#isBlack)
    public static final EntityType<GobblyEntity> WHITE_GOBBLY = register("white_gobbly", 0.75f, 0.85f, GobblyEntity::new, MobCategory.MONSTER);
    public static final EntityType<GobblyEntity> BLACK_GOBBLY = register("black_gobbly", 0.75f, 0.85f, GobblyEntity::new, MobCategory.MONSTER);
    // the size of a gobball, its horns standing above its box
    public static final EntityType<BlackGobballEntity> BLACK_GOBBALL = register("black_gobball", 0.9f, 1f, BlackGobballEntity::new, MobCategory.MONSTER);
    public static final EntityType<GobballWarChiefEntity> GOBBALL_WAR_CHIEF = register("gobball_war_chief", 1.25f, 1.4f, GobballWarChiefEntity::new, MobCategory.MONSTER);
    // the slobber the gobblies spit, flown by the clients from the packet spawning it with no update (see
    // ProjectileArc#launch), and the puddle it leaves: never saved
    public static final EntityType<SlobberEntity> SLOBBER = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "slobber"),
            EntityType.Builder.<SlobberEntity>of(SlobberEntity::new, MobCategory.MISC)
                    .sized(0.3f, 0.3f)
                    .clientTrackingRange(4)
                    .noUpdateInterval()
                    .noSave()
                    .build(key("slobber")));
    public static final EntityType<SlobberPuddleEntity> SLOBBER_PUDDLE = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "slobber_puddle"),
            EntityType.Builder.<SlobberPuddleEntity>of(SlobberPuddleEntity::new, MobCategory.MISC)
                    .sized(SlobberPuddleEntity.RADIUS * 2, 0.25f)
                    .clientTrackingRange(8)
                    .noSave()
                    .fireImmune()
                    .build(key("slobber_puddle")));
    // its model is drawn 1.25 times bigger: about 2 blocks wide and 2.4 tall without the horns and the crown
    public static final EntityType<RoyalGobballEntity> ROYAL_GOBBALL = register("royal_gobball", 2f, 2.4f, RoyalGobballEntity::new, MobCategory.MONSTER);
    // the clod of earth it throws, flown by the clients from the packet spawning it with no update (see
    // ProjectileArc#launch)
    public static final EntityType<GobballRockEntity> GOBBALL_ROCK = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "gobball_rock"),
            EntityType.Builder.<GobballRockEntity>of(GobballRockEntity::new, MobCategory.MISC)
                    .sized(0.9f, 0.9f)
                    .clientTrackingRange(4)
                    .noUpdateInterval()
                    .noSave()
                    .build(key("gobball_rock")));
    // the shockwave its stomp sends along the ground: lives a few seconds, never saved
    public static final EntityType<GroundShockwaveEntity> GROUND_SHOCKWAVE = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "ground_shockwave"),
            EntityType.Builder.<GroundShockwaveEntity>of(GroundShockwaveEntity::new, MobCategory.MISC)
                    .sized(1f, 0.5f)
                    .clientTrackingRange(8)
                    .noSave()
                    .fireImmune()
                    .build(key("ground_shockwave")));
    // the snappers, amphibious (see SnapperEntity), about as wide as their round body; the white one is a bit bigger
    public static final EntityType<BrownSnapperEntity> BROWN_SNAPPER = register("brown_snapper", 0.8f, 0.9f, BrownSnapperEntity::new, MobCategory.MONSTER);
    public static final EntityType<BlueSnapperEntity> BLUE_SNAPPER = register("blue_snapper", 0.8f, 0.9f, BlueSnapperEntity::new, MobCategory.MONSTER);
    public static final EntityType<WhiteSnapperEntity> WHITE_SNAPPER = register("white_snapper", 0.9f, 0.95f, WhiteSnapperEntity::new, MobCategory.MONSTER);
    public static final EntityType<GreenSnapperEntity> GREEN_SNAPPER = register("green_snapper", 0.85f, 0.9f, GreenSnapperEntity::new, MobCategory.MONSTER);
    public static final EntityType<KloonSnapperEntity> KLOON_SNAPPER = register("kloon_snapper", 0.9f, 0.95f, KloonSnapperEntity::new, MobCategory.MONSTER);
    // their boss, a sponge standing up: its body, not its bucket and its spade
    public static final EntityType<SpongeMobEntity> SPONGE_MOB = register("sponge_mob", 0.95f, 1.5f, SpongeMobEntity::new, MobCategory.MONSTER);
    // the plants of the fields, about as wide as their body, their petals and leaves out; their boss is a big sunflower
    public static final EntityType<WildSunflowerEntity> WILD_SUNFLOWER = register("wild_sunflower", 0.8f, 1.2f, WildSunflowerEntity::new, MobCategory.MONSTER);
    public static final EntityType<DemonicRoseEntity> DEMONIC_ROSE = register("demonic_rose", 0.7f, 1.25f, DemonicRoseEntity::new, MobCategory.MONSTER);
    public static final EntityType<EvilDandelionEntity> EVIL_DANDELION = register("evil_dandelion", 0.9f, 1.1f, EvilDandelionEntity::new, MobCategory.MONSTER);
    public static final EntityType<ScarecroEntity> SCARECRO = register("scarecro", 0.6f, 1.45f, ScarecroEntity::new, MobCategory.MONSTER);
    public static final EntityType<CountryGuardianEntity> COUNTRY_GUARDIAN = register("country_guardian", 0.65f, 1.15f, CountryGuardianEntity::new, MobCategory.MONSTER);
    public static final EntityType<FamishedSunflowerEntity> FAMISHED_SUNFLOWER = register("famished_sunflower", 1.3f, 2.4f, FamishedSunflowerEntity::new, MobCategory.MONSTER);
    // the Vilinsekts of the Cache de Kankreblath: sized as a tiny player sees them, an eighth of it in the world (their
    // scale attribute, see VilinsektEntity)
    public static final EntityType<RoarcherEntity> ROARCHER = register("roarcher", 0.9f, 1.4f, RoarcherEntity::new, MobCategory.MONSTER);
    public static final EntityType<PyrasiteEntity> PYRASITE = register("pyrasite", 0.9f, 1.25f, PyrasiteEntity::new, MobCategory.MONSTER);
    public static final EntityType<CrooketEntity> CROOKET = register("crooket", 1f, 1.5f, CrooketEntity::new, MobCategory.MONSTER);
    public static final EntityType<SacaridEntity> SACARID = register("sacarid", 1.3f, 1.8f, SacaridEntity::new, MobCategory.MONSTER);
    public static final EntityType<GluwaxEntity> GLUWAX = register("gluwax", 1.1f, 1.55f, GluwaxEntity::new, MobCategory.MONSTER);
    public static final EntityType<DustmightEntity> DUSTMIGHT = register("dustmight", 0.85f, 0.65f, DustmightEntity::new, MobCategory.MONSTER);
    public static final EntityType<KickroachEntity> KICKROACH = register("kickroach", 1.6f * KickroachEntity.SIZE, 2.2f * KickroachEntity.SIZE,
            KickroachEntity::new, MobCategory.MONSTER);
    // the animals of the forest of Astrub, level 22 to 30 (see ForestMobEntity)
    public static final EntityType<PrespicEntity> PRESPIC = register("prespic", 0.75f, 0.9f, PrespicEntity::new, MobCategory.MONSTER);
    public static final EntityType<BoarEntity> BOAR = register("boar", 1.1f, 1.15f, BoarEntity::new, MobCategory.MONSTER);
    public static final EntityType<MiliboowolfEntity> MILIBOOWOLF = register("miliboowolf", 1.2f, 2f, MiliboowolfEntity::new, MobCategory.MONSTER);
    public static final EntityType<SquirrolEntity> SQUIRROL = register("squirrol", 0.6f, 0.8f, SquirrolEntity::new, MobCategory.MONSTER);
    // the mobs of the undergrounds of Astrub, then of its sewers, and what they summon
    public static final EntityType<SickTofuEntity> SICK_TOFU = register("sick_tofu", 0.8f, 1.0f, SickTofuEntity::new, MobCategory.MONSTER);
    public static final EntityType<SickArachneeEntity> SICK_ARACHNEE = register("sick_arachnee", 0.9f, 0.9f, SickArachneeEntity::new, MobCategory.MONSTER);
    public static final EntityType<ArachnauseaEntity> ARACHNAUSEA = register("arachnausea", 0.9f, 0.9f, ArachnauseaEntity::new, MobCategory.MONSTER);
    public static final EntityType<ArachmutatedEntity> ARACHMUTATED = register("arachmutated", 0.9f, 1.05f, ArachmutatedEntity::new, MobCategory.MONSTER);
    public static final EntityType<StrubianMiliratEntity> STRUBIAN_MILIRAT = register("strubian_milirat", 0.9f, 1.6f, StrubianMiliratEntity::new, MobCategory.MONSTER);
    public static final EntityType<StrubianRaemanEntity> STRUBIAN_RAEMAN = register("strubian_raeman", 0.9f, 1.6f, StrubianRaemanEntity::new, MobCategory.MONSTER);
    public static final EntityType<StrubianSickratEntity> STRUBIAN_SICKRAT = register("strubian_sickrat", 0.9f, 1.0f, StrubianSickratEntity::new, MobCategory.MONSTER);
    public static final EntityType<StrubianKoleratEntity> STRUBIAN_KOLERAT = register("strubian_kolerat", 0.8f, 1.2f, StrubianKoleratEntity::new, MobCategory.MONSTER);
    public static final EntityType<SewerArachneeEntity> SEWER_ARACHNEE = register("sewer_arachnee", 1.0f, 1.0f, SewerArachneeEntity::new, MobCategory.MONSTER);
    public static final EntityType<TinyArachneeEntity> TINY_ARACHNEE = register("tiny_arachnee", 0.6f, 0.6f, TinyArachneeEntity::new, MobCategory.MONSTER);
    // the mobs of Incarnam, level 1 to 12 (see IncarnamMobEntity), Kardorim and what he summons
    public static final EntityType<IncarnamFireEntity> HIGH_HEAT = fire("high_heat", 0.6f, 0.8f);
    public static final EntityType<IncarnamFireEntity> BONFIRE = fire("bonfire", 0.6f, 1.0f);
    public static final EntityType<IncarnamFireEntity> FIREBRAIN = fire("firebrain", 0.6f, 1.1f);
    public static final EntityType<IncarnamFireEntity> WILL_O_THE_WISP = fire("will_o_the_wisp", 0.6f, 1.0f);
    public static final EntityType<LittleGobballEntity> LITTLE_GOBBALL = register("little_gobball", 0.9f, 1.0f, LittleGobballEntity::new, MobCategory.MONSTER);
    public static final EntityType<CloudGobblyEntity> YOUNG_WHITE_GOBBLY = register("young_white_gobbly", 0.65f, 0.75f, CloudGobblyEntity::new, MobCategory.MONSTER);
    public static final EntityType<CloudGobblyEntity> YOUNG_BLACK_GOBBLY = register("young_black_gobbly", 0.65f, 0.75f, CloudGobblyEntity::new, MobCategory.MONSTER);
    public static final EntityType<EtherealGobbalatorEntity> ETHEREAL_GOBBALATOR = register("ethereal_gobbalator", 1.2f, 1.35f, EtherealGobbalatorEntity::new, MobCategory.MONSTER);
    public static final EntityType<ChimericTofuEntity> CHIMERIC_TOFU = register("chimeric_tofu", 0.7f, 0.8f, ChimericTofuEntity::new, MobCategory.MONSTER);
    public static final EntityType<FrightenedDandelionEntity> FRIGHTENED_DANDELION = register("frightened_dandelion", 0.65f, 1.0f, FrightenedDandelionEntity::new, MobCategory.MONSTER);
    public static final EntityType<FragileRoseEntity> FRAGILE_ROSE = register("fragile_rose", 0.7f, 1.0f, FragileRoseEntity::new, MobCategory.MONSTER);
    public static final EntityType<SmallSunflowerEntity> SMALL_SUNFLOWER = register("small_sunflower", 0.75f, 1.3f, SmallSunflowerEntity::new, MobCategory.MONSTER);
    public static final EntityType<LilGlootEntity> LIL_GLOOT = register("lil_gloot", 0.7f, 0.55f, LilGlootEntity::new, MobCategory.MONSTER);
    public static final EntityType<PliplopEntity> PLIPLOP = register("pliplop", 0.9f, 0.8f, PliplopEntity::new, MobCategory.MONSTER);
    public static final EntityType<SplatchFountainEntity> SPLATCH_FOUNTAIN = register("splatch_fountain", 1.1f, 1.5f, SplatchFountainEntity::new, MobCategory.MONSTER);
    public static final EntityType<AcrocatEntity> ACROCAT = register("acrocat", 0.7f, 1.9f, AcrocatEntity::new, MobCategory.MONSTER);
    public static final EntityType<TigrimasEntity> TIGRIMAS = register("tigrimas", 0.9f, 1.6f, TigrimasEntity::new, MobCategory.MONSTER);
    public static final EntityType<PurrsnikitEntity> PURRSNIKIT = register("purrsnikit", 1.4f, 1.7f, PurrsnikitEntity::new, MobCategory.MONSTER);
    public static final EntityType<AminitaEntity> AMINITA = register("aminita", 0.9f, 1.3f, AminitaEntity::new, MobCategory.MONSTER);
    public static final EntityType<ChaferNoviceEntity> CHAFER_NOVICE = register("chafer_novice", 0.7f, 1.8f, ChaferNoviceEntity::new, MobCategory.MONSTER);
    public static final EntityType<ChaferSneakEntity> CHAFER_SNEAK = register("chafer_sneak", 0.7f, 1.8f, ChaferSneakEntity::new, MobCategory.MONSTER);
    public static final EntityType<ChaferScoutEntity> CHAFER_SCOUT = register("chafer_scout", 0.7f, 1.8f, ChaferScoutEntity::new, MobCategory.MONSTER);
    public static final EntityType<ChaferPikemanEntity> CHAFER_PIKEMAN = register("chafer_pikeman", 0.8f, 1.7f, ChaferPikemanEntity::new, MobCategory.MONSTER);
    public static final EntityType<ChaferSergeantEntity> CHAFER_SERGEANT = register("chafer_sergeant", 0.8f, 1.9f, ChaferSergeantEntity::new, MobCategory.MONSTER);
    public static final EntityType<KardoribEntity> KARDORIB = register("kardorib", 1.2f, 1.3f, KardoribEntity::new, MobCategory.MONSTER);
    public static final EntityType<KardorimEntity> KARDORIM = register("kardorim", 1.4f, 2.6f, KardorimEntity::new, MobCategory.MONSTER);
    public static final EntityType<KardorimSkullEntity> KARDORIM_SKULL = register("kardorim_skull", 0.9f, 0.9f, KardorimSkullEntity::new, MobCategory.MONSTER);
    // the burning sand of the brown snapper and the joke of the kloon one, flown by the clients from the packet spawning
    // them with no update (see ProjectileArc#launch)
    public static final EntityType<SnapperProjectileEntity> BURNING_SAND = snapperProjectile("burning_sand");
    public static final EntityType<SnapperProjectileEntity> JOKE = snapperProjectile("joke");
    // what the plants of the fields throw, flown the same way (see PlantProjectileEntity)
    public static final EntityType<PlantProjectileEntity> WILD_POLLEN = plantProjectile("wild_pollen");
    public static final EntityType<PlantProjectileEntity> POISONED_PETAL = plantProjectile("poisoned_petal");
    public static final EntityType<PlantProjectileEntity> WEED_KILLER = plantProjectile("weed_killer");
    // the wave of the blue snapper, staying where it was cast (the clients draw it): lives a couple of seconds, never saved
    public static final EntityType<WaveletEntity> WAVELET = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "wavelet"),
            EntityType.Builder.<WaveletEntity>of(WaveletEntity::new, MobCategory.MISC)
                    .sized(0.5f, 0.25f)
                    .clientTrackingRange(8)
                    .noSave()
                    .fireImmune()
                    .build(key("wavelet")));

    // spells
    public static final EntityType<HandEntity> HAND = register("hand", 1f, 1f, HandEntity::new, MobCategory.MISC);
    // the fists of rock of Concentration of the Iop, and the rocks and the light of his Pression bursting out of the
    // ground, on the creature he aims at (following it until they strike) or on the ground: live a second or so, never
    // saved
    public static final EntityType<ConcentrationFistsEntity> CONCENTRATION_FISTS = spellFx("concentration_fists",
            ConcentrationFistsEntity::new);
    public static final EntityType<PressureRocksEntity> PRESSURE_ROCKS = spellFx("pressure_rocks", PressureRocksEntity::new);
    // the effects of the spells of the plants of the fields on the ground (see PlantSpellFxEntity)
    public static final EntityType<PlantSpellFxEntity> SAVAGE_GRASS = spellFx("savage_grass",
            (type, level) -> new PlantSpellFxEntity(type, level, PlantSpellFxEntity.SAVAGE_GRASS_LIFETIME_TICKS));
    public static final EntityType<PlantSpellFxEntity> PIVOTING_ROOT = spellFx("pivoting_root",
            (type, level) -> new PlantSpellFxEntity(type, level, PlantSpellFxEntity.PIVOTING_ROOT_LIFETIME_TICKS));
    // the effects of the spells of the Rogue on the ground (see RogueSpellFxEntity)
    public static final EntityType<RogueSpellFxEntity> EXPLOBOMB_EXPLOSION = spellFx("explobomb_explosion",
            (type, level) -> new RogueSpellFxEntity(type, level, RogueSpellFxEntity.EXPLOSION_LIFETIME_TICKS));
    public static final EntityType<RogueSpellFxEntity> PULSAR_BURST = spellFx("pulsar_burst",
            (type, level) -> new RogueSpellFxEntity(type, level, RogueSpellFxEntity.PULSAR_LIFETIME_TICKS));
    public static final EntityType<RogueSpellFxEntity> KICK_GUST = spellFx("kick_gust",
            (type, level) -> new RogueSpellFxEntity(type, level, RogueSpellFxEntity.KICK_LIFETIME_TICKS));
    // the effects of the spells of the Xélor (see XelorSpellFxEntity)
    public static final EntityType<XelorSpellFxEntity> FROSTBITE_BOX = xelorFx("frostbite_box", XelorSpellFxEntity.FROSTBITE_BOX_TICKS);
    public static final EntityType<XelorSpellFxEntity> TIME_JUMP = xelorFx("time_jump", XelorSpellFxEntity.TIME_JUMP_TICKS);
    public static final EntityType<XelorSpellFxEntity> SLOW_HOURGLASS = xelorFx("slow_hourglass", XelorSpellFxEntity.SLOW_HOURGLASS_TICKS);
    public static final EntityType<XelorSpellFxEntity> CLOCK_DIAL = xelorFx("clock_dial", XelorSpellFxEntity.CLOCK_DIAL_TICKS);
    public static final EntityType<XelorSpellFxEntity> PETRIFICATION_CRYSTALS = xelorFx("petrification_crystals",
            XelorSpellFxEntity.PETRIFICATION_CRYSTALS_TICKS);
    public static final EntityType<XelorSpellFxEntity> XELOR_GEAR = xelorFx("xelor_gear", XelorSpellFxEntity.XELOR_GEAR_TICKS);
    public static final EntityType<XelorSpellFxEntity> TELEFRAG_GEAR = xelorFx("telefrag_gear", XelorSpellFxEntity.TELEFRAG_GEAR_TICKS);
    // the effects of the spells of the Vilinsekts on the ground (see VilinsektSpellFxEntity), and the puddle of wax of
    // the gluwax, staying 2 turns (see WaxGlyphEntity)
    public static final EntityType<VilinsektSpellFxEntity> TOOTHPICK_BURST = spellFx("toothpick_burst",
            (type, level) -> new VilinsektSpellFxEntity(type, level, VilinsektSpellFxEntity.TOOTHPICK_BURST_LIFETIME_TICKS));
    public static final EntityType<VilinsektSpellFxEntity> DUST_CLOUD = spellFx("dust_cloud",
            (type, level) -> new VilinsektSpellFxEntity(type, level, VilinsektSpellFxEntity.DUST_CLOUD_LIFETIME_TICKS));
    public static final EntityType<VilinsektSpellFxEntity> SUMMON_PUFF = spellFx("summon_puff",
            (type, level) -> new VilinsektSpellFxEntity(type, level, VilinsektSpellFxEntity.SUMMON_PUFF_LIFETIME_TICKS));
    public static final EntityType<VilinsektSpellFxEntity> SACARID_QUAKE = spellFx("sacarid_quake",
            (type, level) -> new VilinsektSpellFxEntity(type, level, VilinsektSpellFxEntity.SACARID_QUAKE_LIFETIME_TICKS));
    public static final EntityType<WaxGlyphEntity> WAX_GLYPH = spellFx("wax_glyph", WaxGlyphEntity::new);
    // the ring of the Kankreblath over its target, following him on each side by itself: its position is never sent
    public static final EntityType<BurningGlassEntity> BURNING_GLASS = spellFx("burning_glass", BurningGlassEntity::new, Integer.MAX_VALUE);
    // the toothpick of the roarcher, flown by the clients from the packet spawning it like the clods of the gobballs
    public static final EntityType<ToothpickEntity> TOOTHPICK = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "toothpick"),
            EntityType.Builder.<ToothpickEntity>of(ToothpickEntity::new, MobCategory.MISC)
                    .sized(0.05f, 0.05f)
                    .clientTrackingRange(4)
                    .noUpdateInterval()
                    .noSave()
                    .build(key("toothpick")));
    // the effects of their spells (see ForestSpellFxEntity)
    public static final EntityType<ForestSpellFxEntity> MOCKERY_BURST = spellFx("mockery_burst",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.MOCKERY_BURST_LIFETIME_TICKS));
    public static final EntityType<ForestSpellFxEntity> HIDE_BURST = spellFx("hide_burst",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.HIDE_BURST_LIFETIME_TICKS));
    public static final EntityType<ForestSpellFxEntity> TUSK_BLOW = spellFx("tusk_blow",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.TUSK_BLOW_LIFETIME_TICKS));
    public static final EntityType<ForestSpellFxEntity> RAGE_RING = spellFx("rage_ring",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.RAGE_RING_LIFETIME_TICKS));
    public static final EntityType<ForestSpellFxEntity> POUND_QUAKE = spellFx("pound_quake",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.POUND_QUAKE_LIFETIME_TICKS));
    public static final EntityType<ForestSpellFxEntity> HOWL_BREATH = spellFx("howl_breath",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.HOWL_BREATH_LIFETIME_TICKS));
    public static final EntityType<ForestSpellFxEntity> SCENT_GHOST = spellFx("scent_ghost",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.SCENT_GHOST_LIFETIME_TICKS));
    public static final EntityType<ForestSpellFxEntity> ACORN_IMPACT = spellFx("acorn_impact",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.ACORN_IMPACT_LIFETIME_TICKS));
    public static final EntityType<ForestSpellFxEntity> GUST_CRESCENT = spellFx("gust_crescent",
            (type, level) -> new ForestSpellFxEntity(type, level, ForestSpellFxEntity.GUST_CRESCENT_LIFETIME_TICKS));
    // the quill of the prespic and the acorn of the squirrol, flown the same way (see ForestProjectileEntity)
    public static final EntityType<ForestProjectileEntity> PRESPIC_QUILL = mobProjectile("prespic_quill", 0.2f, ForestProjectileEntity::new);
    public static final EntityType<ForestProjectileEntity> ACORN = mobProjectile("acorn", 0.3f, ForestProjectileEntity::new);
    // the mobs of the undergrounds and of the sewers: what they throw (see UndergroundProjectileEntity)
    public static final EntityType<UndergroundProjectileEntity> SNOT_GLOB = mobProjectile("snot_glob", 0.4f, UndergroundProjectileEntity::lobbed);
    public static final EntityType<WebBallEntity> WEB_BALL = mobProjectile("web_ball", 0.35f, WebBallEntity::new);
    // 16 blocks at its speed (see ArachmutatedEntity)
    public static final EntityType<UndergroundProjectileEntity> DUST_GUST = mobProjectile("dust_gust", 0.5f, UndergroundProjectileEntity.straight(24));
    public static final EntityType<LanceEntity> MILIRAT_LANCE = mobProjectile("milirat_lance", 0.3f, LanceEntity::new);
    public static final EntityType<UndergroundProjectileEntity> BROOD_FIREBALL = mobProjectile("brood_fireball", 0.45f, UndergroundProjectileEntity::lobbed);
    // the mobs of Incarnam: what they throw, straight ones as far as their spells go
    public static final EntityType<UndergroundProjectileEntity> HIGH_HEAT_BALL = mobProjectile("high_heat_ball", 0.4f, UndergroundProjectileEntity::lobbed);
    public static final EntityType<UndergroundProjectileEntity> SPECTRAL_BREATH = mobProjectile("spectral_breath", 0.4f, UndergroundProjectileEntity.straight(24));
    public static final EntityType<UndergroundProjectileEntity> CHAFER_ARROW = mobProjectile("chafer_arrow", 0.25f, UndergroundProjectileEntity.straight(24));
    // where their spells are about to strike, and the effects of those
    public static final EntityType<ZoneMarkEntity> ZONE_MARK = spellFx("zone_mark", ZoneMarkEntity::new, Integer.MAX_VALUE);
    public static final EntityType<UndergroundSpellFxEntity> BEAK_SNAP = undergroundFx("beak_snap", UndergroundSpellFxEntity.BEAK_SNAP_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> FEEBLE_FLIGHT = undergroundFx("feeble_flight", UndergroundSpellFxEntity.FEEBLE_FLIGHT_TICKS, true);
    public static final EntityType<UndergroundSpellFxEntity> SNOTTY_STOMP = undergroundFx("snotty_stomp", UndergroundSpellFxEntity.SNOTTY_STOMP_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SNOT_SPLASH = undergroundFx("snot_splash", UndergroundSpellFxEntity.SNOT_SPLASH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> ACID_JET = undergroundFx("acid_jet", UndergroundSpellFxEntity.ACID_JET_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> DUST_WHIRL = undergroundFx("dust_whirl", UndergroundSpellFxEntity.DUST_WHIRL_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> DREAD_FLASH = undergroundFx("dread_flash", UndergroundSpellFxEntity.DREAD_FLASH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> DREAD_GAZE = undergroundFx("dread_gaze", UndergroundSpellFxEntity.DREAD_GAZE_TICKS, true);
    public static final EntityType<UndergroundSpellFxEntity> SLIME_BURST = undergroundFx("slime_burst", UndergroundSpellFxEntity.SLIME_BURST_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> LANCE_IMPACT = undergroundFx("lance_impact", UndergroundSpellFxEntity.LANCE_IMPACT_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> POISONED_AIR = undergroundFx("poisoned_air", UndergroundSpellFxEntity.POISONED_AIR_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> ANCESTRAL_ROBLOCHON = undergroundFx("ancestral_roblochon", UndergroundSpellFxEntity.ANCESTRAL_ROBLOCHON_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> EMMENTAL_RAIN = undergroundFx("emmental_rain", UndergroundSpellFxEntity.EMMENTAL_RAIN_TICKS, true);
    public static final EntityType<UndergroundSpellFxEntity> EMMENTAL_WHEEL = undergroundFx("emmental_wheel", UndergroundSpellFxEntity.EMMENTAL_WHEEL_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> RAEMAN_HALO = undergroundFx("raeman_halo", UndergroundSpellFxEntity.RAEMAN_HALO_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> NIBBLE_SNAP = undergroundFx("nibble_snap", UndergroundSpellFxEntity.NIBBLE_SNAP_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> CHOMP_SNAP = undergroundFx("chomp_snap", UndergroundSpellFxEntity.CHOMP_SNAP_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> GIANT_MANDIBLES = undergroundFx("giant_mandibles", UndergroundSpellFxEntity.GIANT_MANDIBLES_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> BROOD_BURST = undergroundFx("brood_burst", UndergroundSpellFxEntity.BROOD_BURST_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SPIDER_EGG = undergroundFx("spider_egg", UndergroundSpellFxEntity.SPIDER_EGG_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> MORSTRUBIAN_SNAP = undergroundFx("morstrubian_snap", UndergroundSpellFxEntity.MORSTRUBIAN_SNAP_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> HYPNOSIS_RINGS = undergroundFx("hypnosis_rings", UndergroundSpellFxEntity.HYPNOSIS_RINGS_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> BURNING_COLUMN = undergroundFx("burning_column", UndergroundSpellFxEntity.BURNING_COLUMN_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> FIRE_WHIRL = undergroundFx("fire_whirl", UndergroundSpellFxEntity.FIRE_WHIRL_TICKS, false);
    // those of the mobs of Incarnam
    public static final EntityType<UndergroundSpellFxEntity> LIGHT_BURN = undergroundFx("light_burn", UndergroundSpellFxEntity.LIGHT_BURN_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> FIRE_SWIRL = undergroundFx("fire_swirl", UndergroundSpellFxEntity.FIRE_SWIRL_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> FIRE_SWIRL_LIME = undergroundFx("fire_swirl_lime", UndergroundSpellFxEntity.FIRE_SWIRL_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> HIGH_HEAT_BURST = undergroundFx("high_heat_burst", UndergroundSpellFxEntity.HIGH_HEAT_BURST_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> CELESTIAL_RECOVERY = undergroundFx("celestial_recovery", UndergroundSpellFxEntity.CELESTIAL_RECOVERY_TICKS, true);
    public static final EntityType<UndergroundSpellFxEntity> CELESTIAL_BREATH = undergroundFx("celestial_breath", UndergroundSpellFxEntity.CELESTIAL_BREATH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SPIRIT_GLYPH = undergroundFx("spirit_glyph", UndergroundSpellFxEntity.SPIRIT_GLYPH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> PURR_COLUMN = undergroundFx("purr_column", UndergroundSpellFxEntity.PURR_COLUMN_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> BELLY_SMASH = undergroundFx("belly_smash", UndergroundSpellFxEntity.BELLY_SMASH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> CAP_SMASH = undergroundFx("cap_smash", UndergroundSpellFxEntity.CAP_SMASH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SPORE_BURST = undergroundFx("spore_burst", UndergroundSpellFxEntity.SPORE_BURST_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> TONGUE_IMPACT = undergroundFx("tongue_impact", UndergroundSpellFxEntity.TONGUE_IMPACT_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> WATER_SPLASH = undergroundFx("water_splash", UndergroundSpellFxEntity.WATER_SPLASH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SPLOTCH = undergroundFx("splotch", UndergroundSpellFxEntity.SPLOTCH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> WATER_SPOUT = undergroundFx("water_spout", UndergroundSpellFxEntity.WATER_SPOUT_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> BARBED_ROOT = undergroundFx("barbed_root", UndergroundSpellFxEntity.BARBED_ROOT_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SUNFLOWER_RING = undergroundFx("sunflower_ring", UndergroundSpellFxEntity.SUNFLOWER_RING_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> POISON_DRIP = undergroundFx("poison_drip", UndergroundSpellFxEntity.POISON_DRIP_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> FURY_IMPACT = undergroundFx("fury_impact", UndergroundSpellFxEntity.FURY_IMPACT_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> GOBBALL_BITE = undergroundFx("gobball_bite", UndergroundSpellFxEntity.GOBBALL_BITE_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> CHAFER_SLASH = undergroundFx("chafer_slash", UndergroundSpellFxEntity.CHAFER_SLASH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SERGEANT_SLASH = undergroundFx("sergeant_slash", UndergroundSpellFxEntity.CHAFER_SLASH_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SPECTRAL_BURST = undergroundFx("spectral_burst", UndergroundSpellFxEntity.SPECTRAL_BURST_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> FIRE_ARROW_BURST = undergroundFx("fire_arrow_burst", UndergroundSpellFxEntity.FIRE_ARROW_BURST_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> CRITICAL_ARROWS = undergroundFx("critical_arrows", UndergroundSpellFxEntity.CRITICAL_ARROWS_TICKS, true);
    public static final EntityType<UndergroundSpellFxEntity> PIKE_THRUST = undergroundFx("pike_thrust", UndergroundSpellFxEntity.PIKE_THRUST_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> EUPHORIA = undergroundFx("euphoria", UndergroundSpellFxEntity.EUPHORIA_TICKS, true);
    public static final EntityType<UndergroundSpellFxEntity> EUPHORIA_WAVE = undergroundFx("euphoria_wave", UndergroundSpellFxEntity.EUPHORIA_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> FRENZY_BLADES = undergroundFx("frenzy_blades", UndergroundSpellFxEntity.FRENZY_BLADES_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SKEWERING = undergroundFx("skewering", UndergroundSpellFxEntity.SKEWERING_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> HEAD_CRACKER = undergroundFx("head_cracker", UndergroundSpellFxEntity.HEAD_CRACKER_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> BONE_AURA = undergroundFx("bone_aura", UndergroundSpellFxEntity.BONE_AURA_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> BONE_CRACKING = undergroundFx("bone_cracking", UndergroundSpellFxEntity.BONE_CRACKING_TICKS, true);
    public static final EntityType<UndergroundSpellFxEntity> BONE_SPIKE = undergroundFx("bone_spike", UndergroundSpellFxEntity.BONE_SPIKE_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> KARDORIB_CALL = undergroundFx("kardorib_call", UndergroundSpellFxEntity.KARDORIB_CALL_TICKS, false);
    public static final EntityType<UndergroundSpellFxEntity> SKULL_GHOST = undergroundFx("skull_ghost", UndergroundSpellFxEntity.SKULL_GHOST_TICKS, false);
    // a bomb of the Rogue: a creature of his, never saved, its place sent every tick (pushed by his spells)
    public static final EntityType<BombEntity> ROGUE_BOMB = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "rogue_bomb"),
            EntityType.Builder.<BombEntity>of(BombEntity::new, MobCategory.MISC)
                    .sized(0.65f, 0.7f)
                    .clientTrackingRange(10)
                    .updateInterval(1)
                    .noSave()
                    .fireImmune()
                    .build(key("rogue_bomb")));
    // the bomb thrown by the Rogue, flown by the clients from the packet spawning it like the clods of the gobballs
    public static final EntityType<ThrownBombEntity> THROWN_BOMB = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "thrown_bomb"),
            EntityType.Builder.<ThrownBombEntity>of(ThrownBombEntity::new, MobCategory.MISC)
                    .sized(0.4f, 0.4f)
                    .clientTrackingRange(4)
                    .noUpdateInterval()
                    .noSave()
                    .build(key("thrown_bomb")));
    // the arrow of the Flèche de Recul, tracked like the vanilla arrows: the client moves it between updates
    public static final EntityType<RetreatArrowEntity> RETREAT_ARROW = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "retreat_arrow"),
            EntityType.Builder.<RetreatArrowEntity>of(RetreatArrowEntity::new, MobCategory.MISC)
                    .sized(0.5f, 0.5f)
                    .clientTrackingRange(4)
                    .updateInterval(20)
                    .noSave()
                    .build(key("retreat_arrow")));
    // the arrow of the Flèche Cinglante, the same way
    public static final EntityType<LashingArrowEntity> LASHING_ARROW = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "lashing_arrow"),
            EntityType.Builder.<LashingArrowEntity>of(LashingArrowEntity::new, MobCategory.MISC)
                    .sized(0.5f, 0.5f)
                    .clientTrackingRange(4)
                    .updateInterval(20)
                    .noSave()
                    .build(key("lashing_arrow")));

    /**
     * Called by the common initializer: attributes must also exist on a dedicated server.
     */
    public static void registerAttributes() {
        PIWIS.values().forEach(piwi -> FabricDefaultAttributeRegistry.register(piwi, PiwiEntity.createPiwiAttributes()));
        FabricDefaultAttributeRegistry.register(ROYAL_GOBBALL, RoyalGobballEntity.createRoyalGobballAttributes());
        FabricDefaultAttributeRegistry.register(GOBBALL, GobballEntity.createGobballAttributes());
        FabricDefaultAttributeRegistry.register(WHITE_GOBBLY, GobblyEntity.createGobblyAttributes());
        FabricDefaultAttributeRegistry.register(BLACK_GOBBLY, GobblyEntity.createGobblyAttributes());
        FabricDefaultAttributeRegistry.register(BLACK_GOBBALL, BlackGobballEntity.createBlackGobballAttributes());
        FabricDefaultAttributeRegistry.register(GOBBALL_WAR_CHIEF, GobballWarChiefEntity.createGobballWarChiefAttributes());
        FabricDefaultAttributeRegistry.register(BROWN_SNAPPER, BrownSnapperEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(BLUE_SNAPPER, BlueSnapperEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(WHITE_SNAPPER, WhiteSnapperEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(GREEN_SNAPPER, GreenSnapperEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(KLOON_SNAPPER, KloonSnapperEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SPONGE_MOB, SpongeMobEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(ROGUE_BOMB, BombEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(WILD_SUNFLOWER, WildSunflowerEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(DEMONIC_ROSE, DemonicRoseEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(EVIL_DANDELION, EvilDandelionEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SCARECRO, ScarecroEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(COUNTRY_GUARDIAN, CountryGuardianEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(FAMISHED_SUNFLOWER, FamishedSunflowerEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(ROARCHER, RoarcherEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(PYRASITE, PyrasiteEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(CROOKET, CrooketEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SACARID, SacaridEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(GLUWAX, GluwaxEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(DUSTMIGHT, DustmightEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(KICKROACH, KickroachEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(PRESPIC, PrespicEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(BOAR, BoarEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(MILIBOOWOLF, MiliboowolfEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SQUIRROL, SquirrolEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SICK_TOFU, SickTofuEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SICK_ARACHNEE, SickArachneeEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(ARACHNAUSEA, ArachnauseaEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(ARACHMUTATED, ArachmutatedEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(STRUBIAN_MILIRAT, StrubianMiliratEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(STRUBIAN_RAEMAN, StrubianRaemanEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(STRUBIAN_SICKRAT, StrubianSickratEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(STRUBIAN_KOLERAT, StrubianKoleratEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SEWER_ARACHNEE, SewerArachneeEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(TINY_ARACHNEE, TinyArachneeEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(HIGH_HEAT, IncarnamFireEntity.createAttributes(IncarnamFireEntity.Kind.HIGH_HEAT));
        FabricDefaultAttributeRegistry.register(BONFIRE, IncarnamFireEntity.createAttributes(IncarnamFireEntity.Kind.BONFIRE));
        FabricDefaultAttributeRegistry.register(FIREBRAIN, IncarnamFireEntity.createAttributes(IncarnamFireEntity.Kind.FIREBRAIN));
        FabricDefaultAttributeRegistry.register(WILL_O_THE_WISP, IncarnamFireEntity.createAttributes(IncarnamFireEntity.Kind.WILL_O_THE_WISP));
        FabricDefaultAttributeRegistry.register(LITTLE_GOBBALL, LittleGobballEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(YOUNG_WHITE_GOBBLY, CloudGobblyEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(YOUNG_BLACK_GOBBLY, CloudGobblyEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(ETHEREAL_GOBBALATOR, EtherealGobbalatorEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(CHIMERIC_TOFU, ChimericTofuEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(FRIGHTENED_DANDELION, FrightenedDandelionEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(FRAGILE_ROSE, FragileRoseEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SMALL_SUNFLOWER, SmallSunflowerEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(LIL_GLOOT, LilGlootEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(PLIPLOP, PliplopEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(SPLATCH_FOUNTAIN, SplatchFountainEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(ACROCAT, AcrocatEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(TIGRIMAS, TigrimasEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(PURRSNIKIT, PurrsnikitEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(AMINITA, AminitaEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(CHAFER_NOVICE, ChaferNoviceEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(CHAFER_SNEAK, ChaferSneakEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(CHAFER_SCOUT, ChaferScoutEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(CHAFER_PIKEMAN, ChaferPikemanEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(CHAFER_SERGEANT, ChaferSergeantEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(KARDORIB, KardoribEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(KARDORIM, KardorimEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(KARDORIM_SKULL, KardorimSkullEntity.createAttributes());
    }

    private static <E extends Entity> EntityType<E> register(
            String name, float width, float height, EntityType.EntityFactory<E> entityType, MobCategory spawnGroup) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name),
                EntityType.Builder.of(entityType, spawnGroup)
                        .sized(width, height)
                        .build(key(name)));
    }

    // a living fire of Incarnam: no fire nor lava hurts it
    private static EntityType<IncarnamFireEntity> fire(String name, float width, float height) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name),
                EntityType.Builder.<IncarnamFireEntity>of(IncarnamFireEntity::new, MobCategory.MONSTER)
                        .sized(width, height)
                        .fireImmune()
                        .build(key(name)));
    }

    private static <E extends MobProjectileEntity> EntityType<E> mobProjectile(String name, float size, EntityType.EntityFactory<E> factory) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name),
                EntityType.Builder.of(factory, MobCategory.MISC)
                        .sized(size, size)
                        .clientTrackingRange(4)
                        .noUpdateInterval()
                        .noSave()
                        .build(key(name)));
    }

    // the effect of a spell (see SpellFxEntity), its place sent every tick: some follow a creature for a while
    private static <E extends Entity> EntityType<E> spellFx(String name, EntityType.EntityFactory<E> factory) {
        return spellFx(name, factory, 1);
    }

    // the effect of a spell of the mobs of the undergrounds: following a creature, the clients move it themselves
    private static EntityType<UndergroundSpellFxEntity> undergroundFx(String name, int lifetimeTicks, boolean following) {
        return spellFx(name, (type, level) -> new UndergroundSpellFxEntity(type, level, lifetimeTicks), following ? Integer.MAX_VALUE : 1);
    }

    private static EntityType<XelorSpellFxEntity> xelorFx(String name, int lifetimeTicks) {
        return spellFx(name, (type, level) -> new XelorSpellFxEntity(type, level, lifetimeTicks));
    }

    // its position sent to the clients every updateInterval ticks
    private static <E extends Entity> EntityType<E> spellFx(String name, EntityType.EntityFactory<E> factory, int updateInterval) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name),
                EntityType.Builder.of(factory, MobCategory.MISC)
                        .sized(1f, 1f)
                        .clientTrackingRange(8)
                        .updateInterval(updateInterval)
                        .noSave()
                        .fireImmune()
                        .build(key(name)));
    }

    private static EntityType<PlantProjectileEntity> plantProjectile(String name) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name),
                EntityType.Builder.<PlantProjectileEntity>of(PlantProjectileEntity::new, MobCategory.MISC)
                        .sized(0.25f, 0.25f)
                        .clientTrackingRange(4)
                        .noUpdateInterval()
                        .noSave()
                        .build(key(name)));
    }

    private static EntityType<SnapperProjectileEntity> snapperProjectile(String name) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name),
                EntityType.Builder.<SnapperProjectileEntity>of(SnapperProjectileEntity::new, MobCategory.MISC)
                        .sized(0.25f, 0.25f)
                        .clientTrackingRange(4)
                        .noUpdateInterval()
                        .noSave()
                        .build(key(name)));
    }

    private static ResourceKey<EntityType<?>> key(String name) {
        return ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name));
    }
}
