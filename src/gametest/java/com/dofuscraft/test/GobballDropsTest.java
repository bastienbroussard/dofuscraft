package com.dofuscraft.test;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.AABB;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The drops of the gobball family (their loot tables): each mob killed by a player drops its resources about as often
 * as in Dofus 3 (53 %, the gobball blood and the royal gobball's wool 8.8 %), and nothing else.
 */
public class GobballDropsTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");

    private record Drops(EntityType<? extends DofusMobEntity> mob, int kills, Map<Item, Double> chances) {
    }

    // enough kills for the drops at 8.8 % to show up
    private static final int KILLS = 150;
    private static final List<Drops> DROPS = List.of(
            new Drops(DofusEntityRegistry.GOBBALL, KILLS, Map.of(DofusItemRegistry.GOBBALL_WOOL, 0.53,
                    DofusItemRegistry.GOBBALL_BLOOD, 0.088)),
            new Drops(DofusEntityRegistry.WHITE_GOBBLY, KILLS, Map.of(DofusItemRegistry.GOBBLY_HORN, 0.53,
                    DofusItemRegistry.GOBBALL_BLOOD, 0.088)),
            new Drops(DofusEntityRegistry.BLACK_GOBBLY, KILLS, Map.of(DofusItemRegistry.BLACK_GOBBLY_WOOL, 0.53,
                    DofusItemRegistry.GOBBALL_BLOOD, 0.088)),
            new Drops(DofusEntityRegistry.GOBBALL_WAR_CHIEF, KILLS, Map.of(DofusItemRegistry.GOBBALL_WAR_CHIEF_WOOL, 0.53,
                    DofusItemRegistry.GOBBALL_BLOOD, 0.088)),
            new Drops(DofusEntityRegistry.BLACK_GOBBALL, KILLS, Map.of(DofusItemRegistry.BLACK_GOBBALL_LEATHER, 0.53,
                    DofusItemRegistry.GOBBALL_BLOOD, 0.088)),
            new Drops(DofusEntityRegistry.ROYAL_GOBBALL, KILLS, Map.of(DofusItemRegistry.ROYAL_GOBBALL_LEATHER, 0.53,
                    DofusItemRegistry.ROYAL_GOBBALL_WOOL, 0.088, DofusItemRegistry.GOBBALL_BLOOD, 0.088)));

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("kill @e[type=!player]");
            server.runOnServer(minecraft -> {
                ServerLevel level = minecraft.overworld();
                ServerPlayer player = player(minecraft);
                // out of the fights: a creative player kills them without getting into one
                player.setGameMode(GameType.CREATIVE);
                BlockPos at = player.blockPosition().offset(6, 0, 0);
                for (Drops drops : DROPS) {
                    this.kill(level, player, at, drops, failures);
                }
            });
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("\n", failures));
        }
    }

    /** Kills mobs of a kind one by one, the player hitting them, and checks what they drop. */
    private void kill(ServerLevel level, ServerPlayer player, BlockPos at, Drops drops, List<String> failures) {
        Map<Item, Integer> dropped = new HashMap<>();
        AABB around = new AABB(at).inflate(6);
        for (int i = 0; i < drops.kills(); i++) {
            DofusMobEntity mob = drops.mob().spawn(level, at, EntitySpawnReason.COMMAND);
            if (mob == null) {
                failures.add("no " + drops.mob() + " spawned");
                return;
            }
            mob.hurtServer(level, player.damageSources().playerAttack(player), 1.0e6F);
            if (mob.isAlive()) {
                failures.add("a " + drops.mob() + " survived the blow");
                mob.discard();
                return;
            }
            mob.discard();
            for (ItemEntity item : level.getEntitiesOfClass(ItemEntity.class, around)) {
                dropped.merge(item.getItem().getItem(), item.getItem().getCount(), Integer::sum);
                item.discard();
            }
        }
        for (Item item : dropped.keySet()) {
            if (!drops.chances().containsKey(item)) {
                failures.add(drops.mob() + " dropped " + item);
            }
        }
        drops.chances().forEach((item, chance) -> {
            int count = dropped.getOrDefault(item, 0);
            double rate = count / (double) drops.kills();
            // four standard deviations: a failure by bad luck is next to impossible
            double margin = 4 * Math.sqrt(chance * (1 - chance) / drops.kills());
            LOGGER.info("[test] {}: {} {} out of {} kills, {} % ({} % in Dofus)", drops.mob(), count, item,
                    drops.kills(), Math.round(rate * 100), String.format(Locale.ROOT, "%.1f", chance * 100));
            if (count == 0 || Math.abs(rate - chance) > margin) {
                failures.add(String.format(Locale.ROOT, "%s dropped %s %d times out of %d kills (%.0f %% expected)",
                        drops.mob(), item, count, drops.kills(), chance * 100));
            }
        });
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }
}
