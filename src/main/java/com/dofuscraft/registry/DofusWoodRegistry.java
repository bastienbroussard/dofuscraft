package com.dofuscraft.registry;

import com.dofuscraft.wood.DofusBamboo;
import com.dofuscraft.wood.DofusWood;
import com.dofuscraft.wood.HornbeamFeature;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.registry.FlammableBlockRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.util.random.Weighted;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityTypes;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.material.MapColor;

import java.util.List;

/**
 * The woods of Dofus, in place of those of Minecraft (VanillaWood): the trees of the Bûcheron of Dofus, from the ash
 * (Frêne, level 1, the common wood of Dofus as the oak is Minecraft's) to the aspen and the mahaquany (Tremble and
 * Aquajou, level 200), in the order of their level. The Bambou of Dofus is Minecraft's bamboo; the dark and holy
 * bamboos (Bambou Sombre 170, Bambou Sacré 190) are DofusBamboo, growing in clumps in the bamboo jungle (and the dark
 * one in the jungle, the holy one in the cherry grove): biome tags dofuscraft:has_&lt;bamboo&gt;, placed features
 * dofuscraft:&lt;bamboo&gt;_patch, made by tools/blocks/bamboos.py.
 * <p>
 * Each wood grows its trees (worldgen features dofuscraft:&lt;tree&gt;, made by tools/blocks/woods.py), but the elm:
 * the biggest tree, it only grows as a giant, from 4 saplings. The hornbeam is the figure of its tree in Dofus
 * (HornbeamFeature). Their colors come from the icon of their wood and their tree in Dofus 3
 * (dofus-tools/ressources/bois).
 */
public class DofusWoodRegistry {
    // the color of leaves drawn in their own colors (maple, cherry…): white leaves them as they are
    private static final int DRAWN = 0xFFFFFF;

    /** Frêne, 1: pale wood, straight tree, sometimes branching. */
    public static final DofusWood ASH = new DofusWood("ash", MapColor.WOOD, MapColor.PODZOL, 0x6F9C3A,
            List.of(new Weighted<>("ash", 9), new Weighted<>("fancy_ash", 1)), null);
    /** Châtaignier, 20: warm brown wood, dark bark, short and broad. */
    public static final DofusWood CHESTNUT = new DofusWood("chestnut", MapColor.COLOR_BROWN, MapColor.TERRACOTTA_BROWN,
            0x45702E, List.of(new Weighted<>("chestnut", 1)), null);
    /** Noyer, 40: reddish brown wood, slender tree. */
    public static final DofusWood WALNUT = new DofusWood("walnut", MapColor.DIRT, MapColor.COLOR_BROWN, 0x5E9E34,
            List.of(new Weighted<>("walnut", 1)), null);
    /** Chêne, 60: golden wood, olive bark, a broad crown. */
    public static final DofusWood OAK = new DofusWood("oak", MapColor.WOOD, MapColor.TERRACOTTA_BROWN, 0x8FA040,
            List.of(new Weighted<>("oak", 1)), null);
    /** Bombu, 70: pale olive wood, thin twisting trunk hung with vines. */
    public static final DofusWood BOMBU = new DofusWood("bombu", MapColor.TERRACOTTA_YELLOW, MapColor.TERRACOTTA_GREEN,
            0x5C9A32, List.of(new Weighted<>("bombu", 1)), null);
    /** Érable, 80: orange-red wood, leaves orange, red and yellow. */
    public static final DofusWood MAPLE = new DofusWood("maple", MapColor.COLOR_ORANGE, MapColor.TERRACOTTA_RED, DRAWN,
            List.of(new Weighted<>("maple", 1)), null);
    /** Oliviolet, 90: olive wood, purple bark and leaves. */
    public static final DofusWood OLIVIOLET = new DofusWood("oliviolet", MapColor.TERRACOTTA_LIGHT_GREEN,
            MapColor.TERRACOTTA_PURPLE, DRAWN, List.of(new Weighted<>("oliviolet", 1)), null);
    /** Pin, 90: grey-tan wood, black scaly bark, dark needles. */
    public static final DofusWood PINE = new DofusWood("pine", MapColor.TERRACOTTA_LIGHT_GRAY, MapColor.COLOR_BLACK,
            0x3E6A5E, List.of(new Weighted<>("pine", 1)), null);
    /** If, 100: pale sage wood, a dense bush of fern-like leaves. */
    public static final DofusWood YEW = new DofusWood("yew", MapColor.SAND, MapColor.TERRACOTTA_GREEN, 0x4E8C2C,
            List.of(new Weighted<>("yew", 1)), null);
    /** Merisier, 120: red wood, pink blossoms. */
    public static final DofusWood CHERRY = new DofusWood("cherry", MapColor.COLOR_RED, MapColor.NETHER, DRAWN,
            List.of(new Weighted<>("cherry", 1)), null);
    /** Noisetier, 130: yellow wood, a bush of several stems with orange leaves. */
    public static final DofusWood HAZEL = new DofusWood("hazel", MapColor.COLOR_YELLOW, MapColor.TERRACOTTA_BROWN, DRAWN,
            List.of(new Weighted<>("hazel", 1)), null);
    /** Ébène, 140: almost black wood, twisted trunk, few leaves. */
    public static final DofusWood EBONY = new DofusWood("ebony", MapColor.TERRACOTTA_BLACK, MapColor.COLOR_BLACK,
            0x9CC444, List.of(new Weighted<>("ebony", 1)), null);
    /** Kaliptus, 150: brown wood, a tall trunk in segments, big leaves and pink flowers. */
    public static final DofusWood KALIPTUS = new DofusWood("kaliptus", MapColor.DIRT, MapColor.SAND, DRAWN,
            List.of(new Weighted<>("kaliptus", 1)), null);
    /** Charme, 160: pink wood, grey-brown trunk, small lime leaves; a figure bent over, its arms hanging, antlers on
     * its head holding up the leaves (HornbeamFeature). */
    public static final DofusWood HORNBEAM = new DofusWood("hornbeam", MapColor.COLOR_MAGENTA, MapColor.TERRACOTTA_GRAY,
            0xA4B83C, List.of(new Weighted<>("hornbeam", 1)), null);
    /** Orme, 180: orange-brown wood, mossy bark; the biggest tree, only a giant, from 4 saplings (none from one). */
    public static final DofusWood ELM = new DofusWood("elm", MapColor.TERRACOTTA_ORANGE, MapColor.PODZOL, 0x5FA036,
            List.of(), "giant_elm");
    /** Tremble, 200: pale wood, white bark with dark marks, purple leaves. */
    public static final DofusWood ASPEN = new DofusWood("aspen", MapColor.COLOR_LIGHT_GRAY, MapColor.QUARTZ, 0xB85AAA,
            List.of(new Weighted<>("aspen", 1)), null);
    /** Aquajou, 200: a coral of the sea, peach and pink, hollow. */
    public static final DofusWood MAHAQUANY = new DofusWood("mahaquany", MapColor.TERRACOTTA_WHITE,
            MapColor.TERRACOTTA_PINK, DRAWN, List.of(new Weighted<>("mahaquany", 1)), null);

    public static final List<DofusWood> WOODS = List.of(ASH, CHESTNUT, WALNUT, OAK, BOMBU, MAPLE, OLIVIOLET, PINE, YEW,
            CHERRY, HAZEL, EBONY, KALIPTUS, HORNBEAM, ELM, ASPEN, MAHAQUANY);

    /** Bambou Sombre, 170: dark red stalks, orange leaves, olive brown wood. */
    public static final DofusBamboo DARK_BAMBOO = new DofusBamboo("dark_bamboo", MapColor.TERRACOTTA_GREEN, MapColor.CRIMSON_STEM);
    /** Bambou Sacré, 190: cream stalks, light green leaves, golden wood. */
    public static final DofusBamboo HOLY_BAMBOO = new DofusBamboo("holy_bamboo", MapColor.GOLD, MapColor.SAND);

    public static final List<DofusBamboo> BAMBOOS = List.of(DARK_BAMBOO, HOLY_BAMBOO);

    public static void registerAll() {
        // the woods are registered when this class loads; the figure of the hornbeam is a feature of its own
        Registry.register(BuiltInRegistries.FEATURE_TYPE, DofusWood.id("hornbeam"), HornbeamFeature.CODEC);
        // their blocks burn like the oak's (FireBlock.bootStrap)
        FlammableBlockRegistry flammable = FlammableBlockRegistry.getDefaultInstance();
        for (DofusWood wood : WOODS) {
            for (var block : List.of(wood.planks, wood.slab, wood.fenceGate, wood.fence, wood.stairs)) {
                flammable.add(block, 5, 20);
            }
            for (var block : List.of(wood.log, wood.strippedLog, wood.strippedWood, wood.wood)) {
                flammable.add(block, 5, 5);
            }
            flammable.add(wood.leaves, 30, 60);
            flammable.add(wood.shelf, 30, 20);

            // the block entities of the signs and shelves accept them
            BlockEntityTypes.SIGN.addValidBlock(wood.sign);
            BlockEntityTypes.SIGN.addValidBlock(wood.wallSign);
            BlockEntityTypes.HANGING_SIGN.addValidBlock(wood.hangingSign);
            BlockEntityTypes.HANGING_SIGN.addValidBlock(wood.wallHangingSign);
            BlockEntityTypes.SHELF.addValidBlock(wood.shelf);
        }
        for (DofusBamboo bamboo : BAMBOOS) {
            // as the bamboo's (FireBlock.bootStrap)
            flammable.add(bamboo.stalk, 60, 60);
            for (Block block : List.of(bamboo.block, bamboo.strippedBlock)) {
                flammable.add(block, 5, 5);
            }
            for (Block block : List.of(bamboo.planks, bamboo.mosaic, bamboo.slab, bamboo.mosaicSlab, bamboo.fenceGate,
                    bamboo.fence, bamboo.stairs, bamboo.mosaicStairs)) {
                flammable.add(block, 5, 20);
            }
            flammable.add(bamboo.shelf, 30, 20);
            BlockEntityTypes.SIGN.addValidBlock(bamboo.sign);
            BlockEntityTypes.SIGN.addValidBlock(bamboo.wallSign);
            BlockEntityTypes.HANGING_SIGN.addValidBlock(bamboo.hangingSign);
            BlockEntityTypes.HANGING_SIGN.addValidBlock(bamboo.wallHangingSign);
            BlockEntityTypes.SHELF.addValidBlock(bamboo.shelf);

            // its clumps, in the biomes of dofuscraft:has_<bamboo>
            BiomeModifications.addFeature(
                    BiomeSelectors.tag(TagKey.create(Registries.BIOME, DofusWood.id("has_" + bamboo.name))),
                    GenerationStep.Decoration.VEGETAL_DECORATION,
                    ResourceKey.create(Registries.PLACED_FEATURE, DofusWood.id(bamboo.name + "_patch")));
        }
        // in the creative inventory, they take the place of the woods of Minecraft, the bamboos follow Minecraft's
        // (VanillaWood)
    }
}
