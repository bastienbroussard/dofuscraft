package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.SpawnEggItem;

import java.util.ArrayList;
import java.util.List;

import static com.dofuscraft.registry.DofusEntityRegistry.*;

/**
 * A spawn egg for each mob of Dofus, in the creative tab of the spawn eggs, emptied of those of Minecraft (see
 * VanillaMobs): by family, under their name in the language of the game, so that searching the creative inventory
 * finds them ("bouf" for the gobballs). Their textures are drawn by tools/textures/spawn_eggs.py. Not the entities that
 * aren't mobs (the rocks thrown, the petals, the effects of the spells): /summon still has them all.
 */
public final class DofusSpawnEggs {
    private static final List<Item> EGGS = new ArrayList<>();

    private DofusSpawnEggs() {
    }

    public static void registerAll() {
        PIWIS.forEach((color, piwi) -> egg(color + "_piwi", piwi));
        egg("gobball", GOBBALL);
        egg("white_gobbly", WHITE_GOBBLY);
        egg("black_gobbly", BLACK_GOBBLY);
        egg("black_gobball", BLACK_GOBBALL);
        egg("gobball_war_chief", GOBBALL_WAR_CHIEF);
        egg("royal_gobball", ROYAL_GOBBALL);
        egg("brown_snapper", BROWN_SNAPPER);
        egg("blue_snapper", BLUE_SNAPPER);
        egg("white_snapper", WHITE_SNAPPER);
        egg("green_snapper", GREEN_SNAPPER);
        egg("kloon_snapper", KLOON_SNAPPER);
        egg("sponge_mob", SPONGE_MOB);
        egg("wild_sunflower", WILD_SUNFLOWER);
        egg("demonic_rose", DEMONIC_ROSE);
        egg("evil_dandelion", EVIL_DANDELION);
        egg("scarecro", SCARECRO);
        egg("country_guardian", COUNTRY_GUARDIAN);
        egg("famished_sunflower", FAMISHED_SUNFLOWER);
        egg("roarcher", ROARCHER);
        egg("pyrasite", PYRASITE);
        egg("crooket", CROOKET);
        egg("sacarid", SACARID);
        egg("dustmight", DUSTMIGHT);
        egg("gluwax", GLUWAX);
        egg("kickroach", KICKROACH);
        egg("prespic", PRESPIC);
        egg("boar", BOAR);
        egg("miliboowolf", MILIBOOWOLF);
        egg("squirrol", SQUIRROL);
        egg("sick_tofu", SICK_TOFU);
        egg("sick_arachnee", SICK_ARACHNEE);
        egg("arachnausea", ARACHNAUSEA);
        egg("arachmutated", ARACHMUTATED);
        egg("strubian_milirat", STRUBIAN_MILIRAT);
        egg("strubian_raeman", STRUBIAN_RAEMAN);
        egg("strubian_sickrat", STRUBIAN_SICKRAT);
        egg("strubian_kolerat", STRUBIAN_KOLERAT);
        egg("sewer_arachnee", SEWER_ARACHNEE);
        egg("tiny_arachnee", TINY_ARACHNEE);
        egg("high_heat", HIGH_HEAT);
        egg("bonfire", BONFIRE);
        egg("firebrain", FIREBRAIN);
        egg("will_o_the_wisp", WILL_O_THE_WISP);
        egg("little_gobball", LITTLE_GOBBALL);
        egg("young_white_gobbly", YOUNG_WHITE_GOBBLY);
        egg("young_black_gobbly", YOUNG_BLACK_GOBBLY);
        egg("ethereal_gobbalator", ETHEREAL_GOBBALATOR);
        egg("chimeric_tofu", CHIMERIC_TOFU);
        egg("frightened_dandelion", FRIGHTENED_DANDELION);
        egg("fragile_rose", FRAGILE_ROSE);
        egg("small_sunflower", SMALL_SUNFLOWER);
        egg("lil_gloot", LIL_GLOOT);
        egg("pliplop", PLIPLOP);
        egg("splatch_fountain", SPLATCH_FOUNTAIN);
        egg("acrocat", ACROCAT);
        egg("tigrimas", TIGRIMAS);
        egg("purrsnikit", PURRSNIKIT);
        egg("aminita", AMINITA);
        egg("chafer_novice", CHAFER_NOVICE);
        egg("chafer_sneak", CHAFER_SNEAK);
        egg("chafer_scout", CHAFER_SCOUT);
        egg("chafer_pikeman", CHAFER_PIKEMAN);
        egg("chafer_sergeant", CHAFER_SERGEANT);
        egg("kardorib", KARDORIB);
        egg("kardorim", KARDORIM);
        CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.SPAWN_EGGS).register(entries -> EGGS.forEach(entries::accept));
    }

    private static void egg(String mob, EntityType<?> type) {
        ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, mob + "_spawn_egg"));
        EGGS.add(Registry.register(BuiltInRegistries.ITEM, key, new SpawnEggItem(new Item.Properties().setId(key).spawnEgg(type))));
    }
}
