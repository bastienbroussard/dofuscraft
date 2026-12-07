package com.dofuscraft.test;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.VanillaMobs;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.attribute.EnvironmentAttributes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.biome.MobSpawnSettings;
import net.minecraft.world.phys.AABB;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Stream;

/**
 * No mobs of Minecraft in the world, those of the mod and the other entities of Minecraft staying (VanillaMobs):
 * <ul>
 * <li>no biome spawns any, there or where the player stands;</li>
 * <li>a cow, a zombie or a villager spawned (as by a spawn egg) doesn't get into the level, nor one generated with a
 * chunk, when a gobball and an armor stand do;</li>
 * <li>one found in the level despawns at its first tick;</li>
 * <li>the sheep pen of a village is placed without its sheep;</li>
 * <li>a gobball wool makes a block of white wool, a recipe learnt by picking up a gobball wool.</li>
 * </ul>
 */
public class VanillaMobsTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    private static final ResourceKey<Recipe<?>> WOOL = ResourceKey.create(Registries.RECIPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "white_wool_from_gobball_wool"));
    private static final List<EntityType<?>> KEPT_OUT = List.of(EntityTypes.COW, EntityTypes.ZOMBIE, EntityTypes.VILLAGER);
    private static final List<EntityType<?>> LET_IN = List.of(DofusEntityRegistry.GOBBALL, EntityTypes.ARMOR_STAND);

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("kill @e[type=!player]");
            BlockPos penAt = server.computeOnServer(minecraft -> {
                ServerLevel level = minecraft.overworld();
                ServerPlayer player = player(minecraft);
                // out of the fights with the gobball
                player.setGameMode(GameType.CREATIVE);

                // the spawns of the biomes, as NaturalSpawner reads them
                Set<String> vanillaSpawns = new TreeSet<>();
                int[] spawns = {0};
                minecraft.registryAccess().lookupOrThrow(Registries.BIOME).listElements().forEach(biome -> {
                    MobSpawnSettings settings = biome.value().getAttributes().applyModifier(
                            EnvironmentAttributes.NATURAL_MOB_SPAWNS, EnvironmentAttributes.NATURAL_MOB_SPAWNS.defaultValue());
                    for (MobCategory category : MobCategory.values()) {
                        settings.getMobsToSpawn(category).unwrap().forEach(spawn -> {
                            spawns[0]++;
                            if (isOfMinecraft(spawn.value().type())) {
                                vanillaSpawns.add(biome.key().identifier().getPath() + " " + typeName(spawn.value().type()));
                            }
                        });
                    }
                });
                LOGGER.info("[test] spawns of the biomes left: {}, of Minecraft mobs: {}", spawns[0], vanillaSpawns.size());
                if (!vanillaSpawns.isEmpty()) {
                    failures.add("biomes spawn mobs of Minecraft: " + vanillaSpawns.stream().limit(10).toList());
                }
                MobSpawnSettings here = level.environmentAttributes().getValue(EnvironmentAttributes.NATURAL_MOB_SPAWNS,
                        player.blockPosition());
                for (MobCategory category : MobCategory.values()) {
                    here.getMobsToSpawn(category).unwrap().forEach(spawn -> {
                        if (isOfMinecraft(spawn.value().type())) {
                            failures.add(typeName(spawn.value().type()) + " spawns where the player stands");
                        }
                    });
                }

                // spawned, as by a spawn egg
                BlockPos spawnedAt = player.blockPosition().offset(6, 0, 0);
                for (EntityType<?> type : KEPT_OUT) {
                    type.spawn(level, spawnedAt, EntitySpawnReason.SPAWN_ITEM_USE);
                }
                for (EntityType<?> type : LET_IN) {
                    type.spawn(level, spawnedAt, EntitySpawnReason.SPAWN_ITEM_USE);
                }
                this.check(level, new AABB(spawnedAt).inflate(3), "spawned", failures);

                // generated with a chunk
                BlockPos generatedAt = player.blockPosition().offset(-6, 0, 0);
                List<Entity> generated = new ArrayList<>();
                for (EntityType<?> type : Stream.concat(KEPT_OUT.stream(), LET_IN.stream()).toList()) {
                    Entity entity = type.create(level, EntitySpawnReason.STRUCTURE);
                    entity.setPos(generatedAt.getX() + 0.5, generatedAt.getY(), generatedAt.getZ() + 0.5);
                    generated.add(entity);
                }
                level.addWorldGenChunkEntities(generated.stream());
                this.check(level, new AABB(generatedAt).inflate(3), "generated with a chunk", failures);

                // found in the level, saved there before: it despawns at its first tick
                Mob cow = EntityTypes.COW.create(level, EntitySpawnReason.LOAD);
                cow.setPos(player.getX(), player.getY(), player.getZ());
                cow.checkDespawn();
                if (!cow.isRemoved()) {
                    failures.add("a cow found in the level does not despawn");
                }
                return player.blockPosition().offset(0, 0, 8);
            });

            // the sheep pen of a village
            server.runCommand("place template minecraft:village/common/animals/sheep_1 " + penAt.getX() + " "
                    + penAt.getY() + " " + penAt.getZ());
            server.runOnServer(minecraft -> {
                ServerLevel level = minecraft.overworld();
                List<Mob> penned = level.getEntitiesOfClass(Mob.class, new AABB(penAt).inflate(12), VanillaMobs::isKeptOut);
                if (!penned.isEmpty()) {
                    failures.add("the sheep pen of a village got " + penned);
                }

                // the wool
                CraftingInput input = CraftingInput.of(1, 1, List.of(new ItemStack(DofusItemRegistry.GOBBALL_WOOL)));
                ItemStack made = minecraft.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, input, level)
                        .map(recipe -> recipe.value().assemble(input)).orElse(ItemStack.EMPTY);
                if (!BuiltInRegistries.ITEM.getKey(made.getItem()).equals(Identifier.withDefaultNamespace("white_wool"))
                        || made.getCount() != 1) {
                    failures.add("a gobball wool makes " + made + " instead of a block of white wool");
                }
                ServerPlayer player = player(minecraft);
                player.setGameMode(GameType.SURVIVAL);
                if (player.getRecipeBook().contains(WOOL)) {
                    failures.add("the recipe of the white wool is known before picking up a gobball wool");
                }
                player.getInventory().add(new ItemStack(DofusItemRegistry.GOBBALL_WOOL));
            });
            context.waitTicks(5);
            server.runOnServer(minecraft -> {
                if (!player(minecraft).getRecipeBook().contains(WOOL)) {
                    failures.add("picking up a gobball wool does not unlock the recipe of the white wool");
                }
            });
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("\n", failures));
        }
    }

    /** Checks that the entities kept out are not around, and those let in are. */
    private void check(ServerLevel level, AABB around, String how, List<String> failures) {
        for (EntityType<?> type : KEPT_OUT) {
            if (!level.getEntities(type, around, entity -> true).isEmpty()) {
                failures.add("a " + typeName(type) + " " + how + " got into the level");
            }
        }
        for (EntityType<?> type : LET_IN) {
            if (level.getEntities(type, around, entity -> true).isEmpty()) {
                failures.add("a " + typeName(type) + " " + how + " did not get into the level");
            }
        }
    }

    private static boolean isOfMinecraft(EntityType<?> type) {
        return BuiltInRegistries.ENTITY_TYPE.getKey(type).getNamespace().equals("minecraft");
    }

    private static String typeName(EntityType<?> type) {
        return BuiltInRegistries.ENTITY_TYPE.getKey(type).toString();
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }
}
