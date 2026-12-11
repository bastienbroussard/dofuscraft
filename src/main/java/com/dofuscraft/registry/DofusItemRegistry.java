package com.dofuscraft.registry;

import com.dofuscraft.*;
import com.dofuscraft.entity.spell.LashingArrowEntity;
import com.dofuscraft.entity.spell.RetreatArrowEntity;
import com.dofuscraft.spell.IopSpells;
import com.dofuscraft.spell.RogueSpells;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.XelorSpells;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.fabricmc.fabric.api.creativetab.v1.FabricCreativeModeTab;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

import static com.dofuscraft.Characteristic.*;
import static com.dofuscraft.DofusEquipmentType.*;

public class DofusItemRegistry {
    // the six piwi sets of Dofus 3 (sets 60, 61, 62, 70, 71, 72), their items with the levels and effects of Dofus and
    // the bonuses of the sets: for each color <color>_piwi_hat, _cape, _amulet, _ring, _belt, _sandals, and the feather
    // dropped by its piwi they are made of
    public static final List<String> PIWI_COLORS = List.of("red", "blue", "purple", "pink", "yellow", "green");
    public static final Map<String, ItemSet> PIWI_SETS = new LinkedHashMap<>();
    public static final Map<String, Map<DofusEquipmentType, DofusEquipmentItem>> PIWI_EQUIPMENT = new LinkedHashMap<>();
    public static final Map<String, Item> PIWI_FEATHERS = new LinkedHashMap<>();

    static {
        // Panoplie du Piou Rouge: Intelligence and Fire
        piwiSet("red", List.of(
                        List.of(effect(INTELLIGENCE, 10)),
                        List.of(effect(INTELLIGENCE, 20)),
                        List.of(effect(INTELLIGENCE, 30)),
                        List.of(effect(INTELLIGENCE, 30), effect(FIRE_DAMAGE, 3)),
                        List.of(effect(INTELLIGENCE, 30), effect(FIRE_DAMAGE, 3), effect(RANGE, 1))),
                piece(HAT, 12, effect(WISDOM, 7, 10), effect(FIRE_DAMAGE, 1)),
                piece(CLOAK, 8, effect(VITALITY, 16, 20), effect(SUMMON, 1)),
                piece(AMULET, 11, effect(INTELLIGENCE, 16, 20), effect(CRITICAL, 2, 3)),
                piece(RING, 10, effect(INTELLIGENCE, 16, 20), effect(VITALITY, 16, 20)),
                piece(BELT, 7, effect(VITALITY, 16, 20), effect(FIRE_DAMAGE, 1)),
                piece(BOOTS, 9, effect(INTELLIGENCE, 16, 20), effect(FIRE_DAMAGE, 1)));
        // Panoplie du Piou Bleu: Chance and Water
        piwiSet("blue", List.of(
                        List.of(effect(CHANCE, 10)),
                        List.of(effect(CHANCE, 20)),
                        List.of(effect(CHANCE, 30)),
                        List.of(effect(CHANCE, 30), effect(WATER_DAMAGE, 3)),
                        List.of(effect(CHANCE, 30), effect(WATER_DAMAGE, 3), effect(RANGE, 1))),
                piece(HAT, 11, effect(CHANCE, 16, 20), effect(CRITICAL, 2, 3)),
                piece(CLOAK, 7, effect(VITALITY, 16, 20), effect(WATER_DAMAGE, 1)),
                piece(AMULET, 10, effect(CHANCE, 16, 20), effect(VITALITY, 16, 20)),
                piece(RING, 9, effect(CHANCE, 16, 20), effect(WATER_DAMAGE, 1)),
                piece(BELT, 12, effect(WISDOM, 7, 10), effect(WATER_DAMAGE, 1)),
                piece(BOOTS, 8, effect(VITALITY, 16, 20), effect(SUMMON, 1)));
        // Panoplie du Piou Violet: Power and Initiative
        piwiSet("purple", List.of(
                        List.of(effect(POWER, 5)),
                        List.of(effect(POWER, 10)),
                        List.of(effect(POWER, 15)),
                        List.of(effect(POWER, 20)),
                        List.of(effect(POWER, 20), effect(RANGE, 1))),
                piece(HAT, 10, effect(POWER, 7, 10), effect(CRITICAL, 2, 3)),
                piece(CLOAK, 12, effect(VITALITY, 16, 20), effect(INITIATIVE, 31, 50)),
                piece(AMULET, 9, effect(VITALITY, 16, 20), effect(POWER, 7, 10)),
                piece(RING, 8, effect(POWER, 7, 10), effect(INITIATIVE, 31, 50)),
                piece(BELT, 11, effect(WISDOM, 7, 10), effect(INITIATIVE, 31, 50)),
                piece(BOOTS, 7, effect(VITALITY, 16, 20), effect(SUMMON, 1)));
        // Panoplie du Piou Rose: Vitality, Heals and Dodge
        piwiSet("pink", List.of(
                        List.of(effect(VITALITY, 20), effect(HEALS, 2)),
                        List.of(effect(VITALITY, 30), effect(HEALS, 4)),
                        List.of(effect(VITALITY, 40), effect(HEALS, 6)),
                        List.of(effect(VITALITY, 50), effect(HEALS, 8)),
                        List.of(effect(VITALITY, 50), effect(HEALS, 8), effect(RANGE, 1))),
                piece(HAT, 9, effect(CRITICAL, 2, 3), effect(DODGE, 1, 2)),
                piece(CLOAK, 11, effect(VITALITY, 21, 30), effect(HEALS, 4, 5)),
                piece(AMULET, 8, effect(VITALITY, 16, 20), effect(DODGE, 2, 3)),
                piece(RING, 7, effect(DODGE, 2, 3), effect(HEALS, 1)),
                piece(BELT, 10, effect(WISDOM, 7, 10), effect(HEALS, 1)),
                piece(BOOTS, 12, effect(VITALITY, 16, 20), effect(SUMMON, 1)));
        // Panoplie du Piou Jaune: Agility and Air
        piwiSet("yellow", List.of(
                        List.of(effect(AGILITY, 10)),
                        List.of(effect(AGILITY, 20)),
                        List.of(effect(AGILITY, 30)),
                        List.of(effect(AGILITY, 30), effect(AIR_DAMAGE, 3)),
                        List.of(effect(AGILITY, 30), effect(AIR_DAMAGE, 3), effect(RANGE, 1))),
                piece(HAT, 8, effect(VITALITY, 16, 20), effect(SUMMON, 1)),
                piece(CLOAK, 10, effect(AGILITY, 16, 20), effect(VITALITY, 16, 20)),
                piece(AMULET, 7, effect(VITALITY, 16, 20), effect(AIR_DAMAGE, 1)),
                piece(RING, 12, effect(WISDOM, 7, 10), effect(AIR_DAMAGE, 1)),
                piece(BELT, 9, effect(AGILITY, 16, 20), effect(AIR_DAMAGE, 1)),
                piece(BOOTS, 11, effect(AGILITY, 16, 20), effect(CRITICAL, 2, 3)));
        // Panoplie du Piou Vert: Strength and Earth
        piwiSet("green", List.of(
                        List.of(effect(STRENGTH, 10)),
                        List.of(effect(STRENGTH, 20)),
                        List.of(effect(STRENGTH, 30)),
                        List.of(effect(STRENGTH, 30), effect(EARTH_DAMAGE, 3)),
                        List.of(effect(STRENGTH, 30), effect(EARTH_DAMAGE, 3), effect(RANGE, 1))),
                piece(HAT, 7, effect(VITALITY, 16, 20), effect(EARTH_DAMAGE, 1)),
                piece(CLOAK, 9, effect(STRENGTH, 16, 20), effect(EARTH_DAMAGE, 1)),
                piece(AMULET, 12, effect(WISDOM, 7, 10), effect(EARTH_DAMAGE, 1)),
                piece(RING, 11, effect(STRENGTH, 16, 20), effect(CRITICAL, 2, 3)),
                piece(BELT, 8, effect(VITALITY, 16, 20), effect(SUMMON, 1)),
                piece(BOOTS, 10, effect(STRENGTH, 16, 20), effect(VITALITY, 16, 20)));
    }

    // spells
    // Xelor, Aiguille: 2 action points like in Dofus 3
    public static final Item SPELLITEM_HAND = register("hand", settings -> new SpellItem(settings, 2));
    // cast where he looks with the hand of his clock, their cost and damage from Dofus 3 (see XelorSpells)
    public static final Item SPELLITEM_FROSTBITE = register("frostbite", settings -> new AimedSpellItem(settings, Spell.FROSTBITE,
            XelorSpells::frostbiteAim, XelorSpells::frostbite, XelorSpells::frostbiteDetails, rank -> 0));
    public static final Item SPELLITEM_TELEPORTATION = register("teleportation", settings -> new AimedSpellItem(settings,
            Spell.TELEPORTATION, XelorSpells::teleportationAim, XelorSpells::teleportation, XelorSpells::teleportationDetails,
            XelorSpells::teleportationCooldown));
    public static final Item SPELLITEM_SLOW_DOWN = register("slow_down", settings -> new AimedSpellItem(settings, Spell.SLOW_DOWN,
            XelorSpells::slowDownAim, XelorSpells::slowDown, XelorSpells::slowDownDetails, rank -> 0));
    public static final Item SPELLITEM_PETRIFICATION = register("petrification", settings -> new AimedSpellItem(settings,
            Spell.PETRIFICATION, XelorSpells::petrificationAim, XelorSpells::petrification, XelorSpells::petrificationDetails, rank -> 0)
            .cost(XelorSpells::petrificationCost));
    // Cra: drawn and shot like a bow, its cost and damage from Dofus 3; green energy gathers on the head of the arrow
    // while drawing and bursts out of the bow when shot (Dofus 3: casting animation AnimAttaque919)
    public static final Item SPELLITEM_RETREAT_ARROW = register("retreat_arrow", settings -> new BowSpellItem(settings, RetreatArrowEntity::shoot,
            () -> DofusSoundEventRegistry.RETREAT_ARROW_DRAW, () -> DofusSoundEventRegistry.RETREAT_ARROW_SHOOT, Spell.RETREAT_ARROW,
            new BowSpellItem.Effects("retreat_arrow_drawing",
                    "retreat_arrow_shot_burst", "retreat_arrow_shot_wind", "retreat_arrow_shot_sparks"))
            .pushes(RetreatArrowEntity.CELLS));
    // lime energy instead (Dofus 3: AnimAttaque911)
    public static final Item SPELLITEM_LASHING_ARROW = register("lashing_arrow", settings -> new BowSpellItem(settings, LashingArrowEntity::shoot,
            () -> DofusSoundEventRegistry.LASHING_ARROW_DRAW, () -> DofusSoundEventRegistry.LASHING_ARROW_SHOOT, Spell.LASHING_ARROW,
            new BowSpellItem.Effects("lashing_arrow_drawing", "lashing_arrow_shot_burst", "lashing_arrow_shot_sparks")));
    // Iop: struck with his sword where he looks, their cost and damage from Dofus 3 (see IopSpells)
    public static final Item SPELLITEM_PRESSURE = register("pressure", settings -> new AimedSpellItem(settings, Spell.PRESSURE,
            IopSpells::pressureAim, IopSpells::pressure, IopSpells::pressureDetails, rank -> 0));
    public static final Item SPELLITEM_CONCENTRATION = register("concentration", settings -> new AimedSpellItem(settings,
            Spell.CONCENTRATION, IopSpells::concentrationAim, IopSpells::concentration, rank -> List.of(), rank -> 0));
    public static final Item SPELLITEM_JUMP = register("jump", settings -> new AimedSpellItem(settings, Spell.JUMP,
            IopSpells::jumpAim, IopSpells::jump, IopSpells::jumpDetails, IopSpells::jumpCooldown));
    // Rogue: cast where he looks with what he holds, a bomb, his detonator, his blunderbuss; their cost and damage from
    // Dofus 3 (see RogueSpells)
    public static final Item SPELLITEM_EXPLOBOMB = register("explobomb", settings -> new AimedSpellItem(settings, Spell.EXPLOBOMB,
            RogueSpells::explobombAim, RogueSpells::explobomb, RogueSpells::explobombDetails, rank -> 0)
            .cost(RogueSpells::explobombCost).refusal(RogueSpells::explobombRefusal));
    public static final Item SPELLITEM_DETONATOR = register("detonator", settings -> new AimedSpellItem(settings, Spell.DETONATOR,
            RogueSpells::detonatorAim, RogueSpells::detonator, RogueSpells::detonatorDetails, RogueSpells::detonatorCooldown).refund(1));
    public static final Item SPELLITEM_PULSAR = register("pulsar", settings -> new AimedSpellItem(settings, Spell.PULSAR,
            RogueSpells::pulsarAim, RogueSpells::pulsar, RogueSpells::pulsarDetails, rank -> 0));
    public static final Item SPELLITEM_KICK = register("kick", settings -> new AimedSpellItem(settings, Spell.KICK,
            RogueSpells::kickAim, RogueSpells::kick, RogueSpells::kickDetails, RogueSpells::kickCooldown));

    // resources (made with tools/items/dofus_items.py, their textures with tools/textures/gobball_drops.py)
    // the drops of the gobball family, items of Dofus 3 (see their mobs' loot tables)
    public static final Item GOBBALL_WOOL = register("gobball_wool", Item::new);
    public static final Item GOBBLY_HORN = register("gobbly_horn", Item::new);
    public static final Item BLACK_GOBBLY_WOOL = register("black_gobbly_wool", Item::new);
    public static final Item GOBBALL_WAR_CHIEF_WOOL = register("gobball_war_chief_wool", Item::new);
    public static final Item BLACK_GOBBALL_LEATHER = register("black_gobball_leather", Item::new);
    public static final Item ROYAL_GOBBALL_LEATHER = register("royal_gobball_leather", Item::new);
    public static final Item ROYAL_GOBBALL_WOOL = register("royal_gobball_wool", Item::new);
    // dropped by all of them
    public static final Item GOBBALL_BLOOD = register("gobball_blood", Item::new);
    // the materials of the gobball set, made in the job workshops (not there yet):
    // the Tissu (Tailleur, hat and cape) of gobball war chief wool and nettles,
    // the Feutre (Cordonnier, boots and belt) of gobball wool, black gobbly wool and chestnut wood,
    // the Corne moulée (Bijoutier, ring and amulet) of gobbly horns and ash wood
    public static final Item GOBBALL_CLOTH = register("gobball_cloth", Item::new);
    public static final Item GOBBALL_FELT = register("gobball_felt", Item::new);
    public static final Item MOLDED_GOBBLY_HORN = register("molded_gobbly_horn", Item::new);
    // the drops of the snappers, items of Dofus 3 too (their textures made with tools/textures/pichon_drops.py)
    public static final Item SUNTAN_LOTION = register("suntan_lotion", Item::new);
    public static final Item PRIZE_FIN = register("prize_fin", Item::new);
    public static final Item BEACH_TOWEL = register("beach_towel", Item::new);
    public static final Item MARINE_CONCH = register("marine_conch", Item::new);
    public static final Item GLACIAL_FLUID = register("glacial_fluid", Item::new);
    // dropped by all of them
    public static final Item SLIMY_SCALE = register("slimy_scale", Item::new);
    // dropped by Mob l'Éponge, their boss
    public static final Item SPONGE_MOB_SKIN = register("sponge_mob_skin", Item::new);
    // the drops of the plants of the fields, items of Dofus 3 too (textures: tools/textures/field_plant_drops.py)
    public static final Item WILD_SUNFLOWER_PETAL = register("wild_sunflower_petal", Item::new);
    public static final Item WILD_SUNFLOWER_LEAF = register("wild_sunflower_leaf", Item::new);
    public static final Item DEMONIC_ROSE_PETAL = register("demonic_rose_petal", Item::new);
    public static final Item DEMONIC_ROSE_SALIVA = register("demonic_rose_saliva", Item::new);
    public static final Item EVIL_DANDELION_FLOWER = register("evil_dandelion_flower", Item::new);
    public static final Item FERTILISER = register("fertiliser", Item::new);
    public static final Item SCARECRO_TONGUE = register("scarecro_tongue", Item::new);
    public static final Item ANCESTRAL_COTTON = register("ancestral_cotton", Item::new);
    public static final Item SUNFLOWER_SEED = register("sunflower_seed", Item::new);
    public static final Item WILD_GRASS = register("wild_grass", Item::new);
    public static final Item MAGIC_FAMISHED_SUNFLOWER_PETAL = register("magic_famished_sunflower_petal", Item::new);
    // the drops of the animals of the forest of Astrub, items of Dofus 3 too (textures: tools/textures/forest_drops.py)
    public static final Item PRESPIC_SPIKE = register("prespic_spike", Item::new);
    public static final Item DARIT_HAIR = register("darit_hair", Item::new);
    public static final Item BOAR_TUSK = register("boar_tusk", Item::new);
    public static final Item BOAR_FABRIC = register("boar_fabric", Item::new);
    public static final Item MILIBOOWOLF_HAIR = register("miliboowolf_hair", Item::new);
    public static final Item MILIBOOWOLF_SCALP = register("miliboowolf_scalp", Item::new);
    public static final Item HAZELNUT = register("hazelnut", Item::new);
    public static final Item SQUIRROL_FABRIC = register("squirrol_fabric", Item::new);
    // the drops of the mobs of the undergrounds and the sewers of Astrub, items of Dofus 3 too (textures:
    // tools/textures/undergrounds_drops.py)
    public static final Item TOFU_BEAK = register("tofu_beak", Item::new);
    public static final Item SICK_ARACHNEE_HAIRS = register("sick_arachnee_hairs", Item::new);
    public static final Item ARACHNAUSEA_INTESTINE = register("arachnausea_intestine", Item::new);
    public static final Item ARACHMUTATED_EYE = register("arachmutated_eye", Item::new);
    public static final Item SICKLY_SKIN = register("sickly_skin", Item::new);
    public static final Item RAT_FANG = register("rat_fang", Item::new);
    public static final Item STRUBIAN_MILIRAT_SLICES = register("strubian_milirat_slices", Item::new);
    public static final Item STRUBIAN_RAEMAN_WOOL = register("strubian_raeman_wool", Item::new);
    public static final Item STRUBIAN_RAEMAN_EYE = register("strubian_raeman_eye", Item::new);
    public static final Item STRUBIAN_SICKRAT_LEATHER = register("strubian_sickrat_leather", Item::new);
    public static final Item STRUBIAN_SICKRAT_MANE = register("strubian_sickrat_mane", Item::new);
    public static final Item ACORN = register("acorn", Item::new);
    public static final Item SEWER_ARACHNEE_LEG = register("sewer_arachnee_leg", Item::new);
    // the drops of the mobs of Incarnam, items of Dofus 3 too (textures: tools/textures/incarnam_drops.py)
    public static final Item INTERNAL_FIRE = register("internal_fire", Item::new);
    public static final Item ETERNAL_ASHES = register("eternal_ashes", Item::new);
    public static final Item CELESTIAL_WOOL = register("celestial_wool", Item::new);
    public static final Item GOBBALL_SLOBBER = register("gobball_slobber", Item::new);
    public static final Item CHIMERIC_FEATHER = register("chimeric_feather", Item::new);
    public static final Item TRANSLUCENT_PETAL = register("translucent_petal", Item::new);
    public static final Item MAGICAL_CURE = register("magical_cure", Item::new);
    public static final Item GLOOT_SKIN = register("gloot_skin", Item::new);
    public static final Item DRINKING_WATER = register("drinking_water", Item::new);
    public static final Item SPIRITABBY_TAIL = register("spiritabby_tail", Item::new);
    public static final Item AMINITA_VOLVA = register("aminita_volva", Item::new);
    public static final Item CHAFER_BONE = register("chafer_bone", Item::new);
    public static final Item INCARNAM_RELIC = register("incarnam_relic", Item::new);
    public static final Item KARDORIMS_SKULL = register("kardorims_skull", Item::new);

    // the gobball set of Dofus 3 (Panoplie du Bouftou, level 20, item set 1), its 8 items with the effects of Dofus (the
    // pods of the belt do nothing yet)
    public static final ItemSet GOBBALL_SET = new ItemSet("gobball", List.of(
            List.of(effect(STRENGTH, 5), effect(INTELLIGENCE, 5), effect(VITALITY, 5)),
            List.of(effect(STRENGTH, 10), effect(INTELLIGENCE, 10), effect(VITALITY, 10)),
            List.of(effect(STRENGTH, 10), effect(INTELLIGENCE, 10), effect(VITALITY, 10),
                    effect(NEUTRAL_DAMAGE, 1), effect(EARTH_DAMAGE, 1), effect(FIRE_DAMAGE, 1)),
            List.of(effect(STRENGTH, 20), effect(INTELLIGENCE, 20), effect(VITALITY, 20),
                    effect(NEUTRAL_DAMAGE, 2), effect(EARTH_DAMAGE, 2), effect(FIRE_DAMAGE, 2)),
            List.of(effect(STRENGTH, 30), effect(INTELLIGENCE, 30), effect(VITALITY, 30),
                    effect(NEUTRAL_DAMAGE, 3), effect(EARTH_DAMAGE, 3), effect(FIRE_DAMAGE, 3)),
            List.of(effect(STRENGTH, 30), effect(INTELLIGENCE, 30), effect(VITALITY, 30),
                    effect(NEUTRAL_DAMAGE, 3), effect(EARTH_DAMAGE, 3), effect(FIRE_DAMAGE, 3), effect(ACTION_POINTS, 1)),
            List.of(effect(STRENGTH, 50), effect(INTELLIGENCE, 50), effect(VITALITY, 50),
                    effect(NEUTRAL_DAMAGE, 5), effect(EARTH_DAMAGE, 5), effect(FIRE_DAMAGE, 5), effect(ACTION_POINTS, 1))));
    // Coiffe du Bouftou, Cape Bouffante, Amulette du Bouftou, Anneau de Bouze le Clerc, Ceinture du Bouftou, Boufbottes,
    // Marteau du Bouftou (item 2416, held in one hand: the shield goes with it) and Bouclier du Bouftou (18666)
    public static final DofusEquipmentItem GOBBALL_HAT = equipment("gobball_hat", GOBBALL_SET,
            piece(HAT, 20, effect(STRENGTH, 16, 20), effect(INTELLIGENCE, 16, 20)));
    public static final DofusEquipmentItem GOBBALL_CAPE = equipment("gobball_cape", GOBBALL_SET,
            piece(CLOAK, 20, effect(INITIATIVE, 151, 200), effect(VITALITY, 36, 40)));
    public static final DofusEquipmentItem GOBBALL_AMULET = equipment("gobball_amulet", GOBBALL_SET,
            piece(AMULET, 20, effect(VITALITY, 11, 15), effect(STRENGTH, 11, 15), effect(INTELLIGENCE, 11, 15)));
    public static final DofusEquipmentItem GOBBALL_RING = equipment("gobball_ring", GOBBALL_SET,
            piece(RING, 20, effect(VITALITY, 21, 30), effect(INITIATIVE, 71, 100)));
    public static final DofusEquipmentItem GOBBALL_BELT = equipment("gobball_belt", GOBBALL_SET,
            piece(BELT, 20, effect(PODS, 401, 500), effect(INTELLIGENCE, 11, 15), effect(STRENGTH, 11, 15)));
    public static final DofusEquipmentItem GOBBALL_BOOTS = equipment("gobball_boots", GOBBALL_SET,
            piece(BOOTS, 20, effect(POWER, 11, 15), effect(VITALITY, 16, 20)));
    public static final DofusEquipmentItem GOBBALL_HAMMER = register("gobball_hammer", settings -> new HammerItem(settings, 20,
            List.of(effect(VITALITY, 16, 20), effect(SUMMON, 1)), List.of(Spell.GOBBALL_HAMMER, Spell.GOBBALL_HAMMER_EARTH)))
            .inSet(GOBBALL_SET);
    public static final DofusEquipmentItem GOBBALL_SHIELD = equipment("gobball_shield", GOBBALL_SET,
            piece(SHIELD, 20, effect(POWER, 6, 10), effect(VITALITY, 16, 20)));
    /** Baguette Rikiki (item 15990): worn as a weapon, it makes its player tiny (see Miniature). */
    public static final DofusEquipmentItem RIKIKI_WAND = register("rikiki_wand", RikikiWandItem::new);

    /** The tab of the creative inventory with the spells of the classes. */
    public static final ResourceKey<CreativeModeTab> CLASS_SPELLS_TAB = ResourceKey.create(Registries.CREATIVE_MODE_TAB,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "class_spells"));
    /**
     * The spells of the classes, by class in the order of Dofus (Xélor, Iop, Crâ, Roublard), and in each class in the
     * order of its spells in Dofus 3.
     */
    private static final List<Item> CLASS_SPELLS = List.of(
            SPELLITEM_HAND, SPELLITEM_FROSTBITE, SPELLITEM_TELEPORTATION, SPELLITEM_SLOW_DOWN, SPELLITEM_PETRIFICATION,
            SPELLITEM_PRESSURE, SPELLITEM_JUMP, SPELLITEM_CONCENTRATION,
            SPELLITEM_RETREAT_ARROW, SPELLITEM_LASHING_ARROW,
            SPELLITEM_EXPLOBOMB, SPELLITEM_DETONATOR, SPELLITEM_PULSAR, SPELLITEM_KICK);

    /** Registers the items, which happens when this class loads: called by the common initializer. */
    public static void registerAll() {
        Registry.register(BuiltInRegistries.CREATIVE_MODE_TAB, CLASS_SPELLS_TAB, FabricCreativeModeTab.builder()
                .title(Component.translatable("itemGroup.dofuscraft.class_spells"))
                .icon(() -> new ItemStack(SPELLITEM_PRESSURE))
                .displayItems((parameters, output) -> CLASS_SPELLS.forEach(output::accept))
                .build());
        CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.INGREDIENTS).register(entries -> {
            entries.accept(GOBBALL_WOOL);
            entries.accept(GOBBLY_HORN);
            entries.accept(BLACK_GOBBLY_WOOL);
            entries.accept(GOBBALL_WAR_CHIEF_WOOL);
            entries.accept(BLACK_GOBBALL_LEATHER);
            entries.accept(ROYAL_GOBBALL_LEATHER);
            entries.accept(ROYAL_GOBBALL_WOOL);
            entries.accept(GOBBALL_BLOOD);
            entries.accept(GOBBALL_CLOTH);
            entries.accept(GOBBALL_FELT);
            entries.accept(MOLDED_GOBBLY_HORN);
            entries.accept(SUNTAN_LOTION);
            entries.accept(PRIZE_FIN);
            entries.accept(BEACH_TOWEL);
            entries.accept(MARINE_CONCH);
            entries.accept(GLACIAL_FLUID);
            entries.accept(SLIMY_SCALE);
            entries.accept(SPONGE_MOB_SKIN);
            entries.accept(WILD_SUNFLOWER_PETAL);
            entries.accept(WILD_SUNFLOWER_LEAF);
            entries.accept(DEMONIC_ROSE_PETAL);
            entries.accept(DEMONIC_ROSE_SALIVA);
            entries.accept(EVIL_DANDELION_FLOWER);
            entries.accept(FERTILISER);
            entries.accept(SCARECRO_TONGUE);
            entries.accept(ANCESTRAL_COTTON);
            entries.accept(SUNFLOWER_SEED);
            entries.accept(WILD_GRASS);
            entries.accept(MAGIC_FAMISHED_SUNFLOWER_PETAL);
            entries.accept(PRESPIC_SPIKE);
            entries.accept(DARIT_HAIR);
            entries.accept(BOAR_TUSK);
            entries.accept(BOAR_FABRIC);
            entries.accept(MILIBOOWOLF_HAIR);
            entries.accept(MILIBOOWOLF_SCALP);
            entries.accept(HAZELNUT);
            entries.accept(SQUIRROL_FABRIC);
            entries.accept(TOFU_BEAK);
            entries.accept(SICK_ARACHNEE_HAIRS);
            entries.accept(ARACHNAUSEA_INTESTINE);
            entries.accept(ARACHMUTATED_EYE);
            entries.accept(SICKLY_SKIN);
            entries.accept(RAT_FANG);
            entries.accept(STRUBIAN_MILIRAT_SLICES);
            entries.accept(STRUBIAN_RAEMAN_WOOL);
            entries.accept(STRUBIAN_RAEMAN_EYE);
            entries.accept(STRUBIAN_SICKRAT_LEATHER);
            entries.accept(STRUBIAN_SICKRAT_MANE);
            entries.accept(ACORN);
            entries.accept(SEWER_ARACHNEE_LEG);
            entries.accept(INTERNAL_FIRE);
            entries.accept(ETERNAL_ASHES);
            entries.accept(CELESTIAL_WOOL);
            entries.accept(GOBBALL_SLOBBER);
            entries.accept(CHIMERIC_FEATHER);
            entries.accept(TRANSLUCENT_PETAL);
            entries.accept(MAGICAL_CURE);
            entries.accept(GLOOT_SKIN);
            entries.accept(DRINKING_WATER);
            entries.accept(SPIRITABBY_TAIL);
            entries.accept(AMINITA_VOLVA);
            entries.accept(CHAFER_BONE);
            entries.accept(INCARNAM_RELIC);
            entries.accept(KARDORIMS_SKULL);
        });
        CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.COMBAT).register(entries -> {
            for (DofusEquipmentItem item : GOBBALL_SET.getItems()) {
                entries.accept(item);
            }
            entries.accept(RIKIKI_WAND);
        });
    }

    private record Piece(DofusEquipmentType type, int level, List<EquipmentEffect> effects) {
    }

    private static Piece piece(DofusEquipmentType type, int level, EquipmentEffect... effects) {
        return new Piece(type, level, List.of(effects));
    }

    private static EquipmentEffect effect(Characteristic characteristic, int min, int max) {
        return new EquipmentEffect(characteristic, min, max);
    }

    private static EquipmentEffect effect(Characteristic characteristic, int value) {
        return new EquipmentEffect(characteristic, value, value);
    }

    /** A piece of equipment of a set. */
    private static DofusEquipmentItem equipment(String name, ItemSet set, Piece piece) {
        return register(name, settings -> new DofusEquipmentItem(settings, piece.type(), piece.level(), piece.effects(),
                SoundEvents.ARMOR_EQUIP_LEATHER).inSet(set));
    }

    /** The items of a set of a color of piwi, and its feather. */
    private static void piwiSet(String color, List<List<EquipmentEffect>> bonuses, Piece... pieces) {
        ItemSet set = new ItemSet(color + "_piwi", bonuses);
        PIWI_SETS.put(color, set);
        Map<DofusEquipmentType, DofusEquipmentItem> items = new EnumMap<>(DofusEquipmentType.class);
        for (Piece piece : pieces) {
            String name = color + "_piwi_" + switch (piece.type()) {
                case HAT -> "hat";
                case CLOAK -> "cape";
                case AMULET -> "amulet";
                case RING -> "ring";
                case BELT -> "belt";
                case BOOTS -> "sandals";
                default -> throw new IllegalArgumentException("no piwi " + piece.type().getName());
            };
            items.put(piece.type(), register(name, settings -> new DofusEquipmentItem(settings, piece.type(), piece.level(),
                    piece.effects(), SoundEvents.ARMOR_EQUIP_LEATHER).inSet(set)));
        }
        PIWI_EQUIPMENT.put(color, items);
        PIWI_FEATHERS.put(color, register(color + "_piwi_feather", Item::new));
    }

    // the settings given to an item know its id, which it needs from its constructor on
    private static <T extends Item> T register(String name, Function<Item.Properties, T> factory) {
        ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name));
        return Registry.register(BuiltInRegistries.ITEM, key, factory.apply(new Item.Properties().setId(key)));
    }
}
