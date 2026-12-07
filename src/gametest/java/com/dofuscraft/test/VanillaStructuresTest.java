package com.dofuscraft.test;

import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.levelgen.feature.NoOpFeature;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;

/**
 * No structure of Minecraft is generated (tools/worldgen/vanilla_structures.py): in a default world, no dimension has
 * a structure set left to place, neither the overworld (villages, strongholds…) nor the Nether nor the End. Nor its
 * decorations built like small structures (tools/worldgen/vanilla_decorations.py): their placed features place
 * nothing.
 */
public class VanillaStructuresTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    private static final List<String> DECORATIONS = List.of("desert_well", "fossil_upper", "fossil_lower",
            "monster_room", "monster_room_deep", "amethyst_geode", "iceberg_packed", "iceberg_blue", "blue_ice");

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        try (TestSingleplayerContext singleplayer = context.worldBuilder().setUseConsistentSettings(false)
                .adjustSettings(state -> state.setSeed("dofuscraft")).create()) {
            singleplayer.getConnection().waitForChunksRender();
            singleplayer.getServer().runOnServer(minecraft -> {
                for (ServerLevel level : minecraft.getAllLevels()) {
                    List<String> sets = level.getChunkSource().getGeneratorState().possibleStructureSets().stream()
                            .map(set -> set.unwrapKey().map(key -> key.identifier().toString()).orElse("?")).toList();
                    LOGGER.info("[test] structure sets of {}: {}", level.dimension().identifier(), sets);
                    if (!sets.isEmpty()) {
                        failures.add(level.dimension().identifier() + " generates the structures " + sets);
                    }
                }

                var placedFeatures = minecraft.registryAccess().lookupOrThrow(Registries.PLACED_FEATURE);
                for (String decoration : DECORATIONS) {
                    PlacedFeature placed = placedFeatures.getValue(Identifier.withDefaultNamespace(decoration));
                    if (placed == null || !(placed.feature().value() instanceof NoOpFeature) || !placed.placement().isEmpty()) {
                        failures.add("the decoration " + decoration + " is still placed");
                    }
                }
            });
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("\n", failures));
        }
    }
}
