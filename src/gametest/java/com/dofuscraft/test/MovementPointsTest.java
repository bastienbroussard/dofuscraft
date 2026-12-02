package com.dofuscraft.test;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.fight.MovementPoints;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;

/**
 * The movement points (see MovementPoints), with the keys of a player: sprinting costs nothing out of a fight; in one,
 * the 3 points last 3 seconds of sprint, then the sprint stops and can't start again before a whole point came back,
 * which it does as soon as the player stops sprinting. The speed of a mob follows its movement points: a gobball runs
 * at 4.8 blocks per second and strolls at 40 % of it.
 */
public class MovementPointsTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("gamemode survival @a");
            server.runCommand("kill @e[type=!player]");
            server.runCommand("effect give @a resistance infinite 4 true");
            context.waitTicks(5);

            // out of a fight: 2 seconds of sprint cost nothing
            sprint(context, true);
            context.waitTicks(40);
            check(failures, sprinting(context), "the player doesn't sprint out of a fight");
            check(failures, available(server) == 3, "sprinting out of a fight spent movement points: " + available(server) + " left");
            sprint(context, false);
            context.waitTicks(5);

            // in a fight, by hitting a gobball that can't move: 3 points for 3 seconds of sprint
            server.runCommand("execute at @p run summon dofuscraft:gobball ~ ~ ~-4 {Tags:[\"gobball\"]}");
            server.runCommand("effect give @e[tag=gobball] slowness infinite 255 true");
            server.runCommand("execute as @p run damage @e[tag=gobball,limit=1] 1 minecraft:player_attack by @s");
            context.waitTicks(10);
            check(failures, server.computeOnServer(minecraft -> Fights.isInFight(player(minecraft))), "the player isn't in a fight");
            sprint(context, true);
            context.waitTicks(30);
            int halfway = available(server);
            LOGGER.info("[test] 1.5 seconds of sprint in a fight: {} movement points left", halfway);
            check(failures, sprinting(context), "the player doesn't sprint in a fight with movement points");
            check(failures, halfway >= 1 && halfway <= 2, "1.5 seconds of sprint left " + halfway + " of 3 movement points");
            // out of points after 3 seconds: no more sprint, key held
            context.waitTicks(40);
            check(failures, !sprinting(context), "the player still sprints with no movement point");
            check(failures, available(server) == 0, "the movement points aren't spent after 3.5 seconds of sprint: " + available(server));
            context.takeScreenshot("movement_points_spent");
            // coming back as soon as the sprint stops, the sprint again only with a whole point: 40 ticks with 3
            context.waitTicks(20);
            check(failures, !sprinting(context), "the player sprints again with less than a whole movement point");
            context.waitTicks(20);
            check(failures, sprinting(context), "the player doesn't sprint again with a whole movement point back");
            sprint(context, false);
            context.waitTicks(130);
            check(failures, available(server) == 3, "the movement points didn't all come back in 6 seconds: " + available(server));

            // the speed of a mob follows its movement points: 4 for the gobball, then 1, then none
            check(failures, server.computeOnServer(minecraft -> speed(minecraft) == MovementPoints.mobSpeed(4)),
                    "the speed of the gobball isn't the one of its 4 movement points");
            server.runCommand("attribute @e[tag=gobball,limit=1] dofuscraft:movement_points base set 1");
            context.waitTicks(2);
            check(failures, server.computeOnServer(minecraft -> speed(minecraft) == MovementPoints.mobSpeed(1)),
                    "the gobball didn't slow down with 1 movement point");
            server.runCommand("attribute @e[tag=gobball,limit=1] dofuscraft:movement_points base set 0");
            context.waitTicks(2);
            check(failures, server.computeOnServer(minecraft -> speed(minecraft) == 0), "the gobball can still move with no movement point");

            // how fast a gobball really goes: it runs at 1.2 blocks per second per movement point, 4.8, after a player
            // standing still in a fight with it, got into it without a blow (hit, it would fly back first)
            server.runCommand("kill @e[tag=gobball]");
            server.runCommand("execute at @p run summon dofuscraft:gobball ~ ~ ~11 {Tags:[\"gobball\"]}");
            server.runOnServer(minecraft -> Fights.engage(gobball(minecraft), player(minecraft)));
            context.waitTicks(15);
            double running = blocksPerSecond(context, server);
            LOGGER.info("[test] a gobball runs at {} blocks per second", running);
            check(failures, Math.abs(running - 4 * MovementPoints.MOB_BLOCKS_PER_SECOND) < 0.4,
                    "a gobball runs at " + running + " blocks per second instead of 4.8");
            // and strolls at 40 % of it, 1.92: a fresh one, before it wanders by itself, no player to see in creative
            server.runCommand("kill @e[tag=gobball]");
            server.runCommand("gamemode creative @a");
            server.runCommand("execute at @p run summon dofuscraft:gobball ~ ~ ~-6 {Tags:[\"gobball\"]}");
            context.waitTicks(2);
            server.runOnServer(minecraft -> {
                DofusMobEntity gobball = gobball(minecraft);
                gobball.getNavigation().moveTo(gobball.getX(), gobball.getY(), gobball.getZ() - 20, MovementPoints.gait(0.4));
            });
            context.waitTicks(10);
            double strolling = blocksPerSecond(context, server);
            LOGGER.info("[test] a gobball strolls at {} blocks per second", strolling);
            check(failures, Math.abs(strolling - 0.4 * 4 * MovementPoints.MOB_BLOCKS_PER_SECOND) < 0.2,
                    "a gobball strolls at " + strolling + " blocks per second instead of 1.92");
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("; ", failures));
        }
    }

    /** Holds or releases the keys to sprint forward. */
    private static void sprint(ClientGameTestContext context, boolean hold) {
        if (hold) {
            context.getInput().holdKey(options -> options.keyUp);
            context.getInput().holdKey(options -> options.keySprint);
        } else {
            context.getInput().releaseKey(options -> options.keySprint);
            context.getInput().releaseKey(options -> options.keyUp);
        }
    }

    private static boolean sprinting(ClientGameTestContext context) {
        return context.computeOnClient(client -> client.player.isSprinting());
    }

    private static int available(TestServerContext server) {
        return server.computeOnServer(minecraft -> MovementPoints.available(player(minecraft)));
    }

    private static void check(List<String> failures, boolean ok, String failure) {
        if (!ok) {
            LOGGER.error("[test] {}", failure);
            failures.add(failure);
        }
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }

    /** How far the gobball goes on the ground in a second. */
    private static double blocksPerSecond(ClientGameTestContext context, TestServerContext server) {
        Vec3 start = server.computeOnServer(minecraft -> gobball(minecraft).position());
        context.waitTicks(20);
        Vec3 end = server.computeOnServer(minecraft -> gobball(minecraft).position());
        return end.subtract(start).horizontalDistance();
    }

    /** The base movement speed of the gobball. */
    private static double speed(MinecraftServer minecraft) {
        DofusMobEntity gobball = gobball(minecraft);
        return gobball != null ? gobball.getAttribute(Attributes.MOVEMENT_SPEED).getBaseValue() : -1;
    }

    @Nullable
    private static DofusMobEntity gobball(MinecraftServer minecraft) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof DofusMobEntity mob && mob.isAlive() && mob.entityTags().contains("gobball")) {
                return mob;
            }
        }
        return null;
    }
}
