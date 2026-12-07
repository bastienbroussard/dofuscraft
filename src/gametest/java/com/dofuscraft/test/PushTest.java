package com.dofuscraft.test;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.spell.RetreatArrowEntity;
import com.dofuscraft.spell.Spell;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * The pushes of the spells move the royal gobball and the gobball war chief, except while they charge (see
 * DofusMobEntity#updateSteadiness). The player, on a flat floor, shoots Flèches de Recul south, the way they push:
 * <ul>
 * <li>at a royal gobball standing 7 blocks away: it is pushed back;</li>
 * <li>at a war chief charging at the player: its charge goes on, the arrow doesn't push it back;</li>
 * <li>at the same war chief once its charge is over: it is pushed back.</li>
 * </ul>
 */
public class PushTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    private static final int ARROW_TICKS = 20;
    // a Flèche de Recul pushes about 3 blocks
    private static final double PUSHED = 1.5;

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            // the mobs leave a player in creative alone, and their charges go through it
            server.runCommand("gamemode creative @a");
            server.runCommand("kill @e[type=!player]");
            server.runCommand("time set noon");
            BlockPos start = server.computeOnServer(minecraft -> player(minecraft).blockPosition());
            int x = start.getX(), y = start.getY(), z = start.getZ();
            command(server, "fill %d %d %d %d %d %d minecraft:smooth_stone", x - 6, y - 1, z - 3, x + 6, y - 1, z + 24);
            command(server, "fill %d %d %d %d %d %d minecraft:air", x - 6, y, z - 3, x + 6, y + 6, z + 24);
            command(server, "tp @p %.2f %d %.2f 0 0", x + 0.5, y, z + 0.5);

            // the royal gobball standing: pushed back
            command(server, "summon dofuscraft:royal_gobball %.2f %d %.2f {Tags:[\"royal\"],Rotation:[180f,0f]}", x + 0.5, y, z + 7.5);
            context.waitTicks(20);
            double resistance = server.computeOnServer(minecraft -> mob(minecraft, "royal").getAttributeValue(Attributes.KNOCKBACK_RESISTANCE));
            check(failures, resistance == 0, "the royal gobball resists the pushes by " + resistance);
            double before = server.computeOnServer(minecraft -> mob(minecraft, "royal").getZ());
            shoot(context, server, "royal");
            context.waitTicks(10);
            double after = server.computeOnServer(minecraft -> mob(minecraft, "royal").getZ());
            LOGGER.info("[test] the royal gobball standing, hit by a retreat arrow: pushed back {} blocks", fmt(after - before));
            check(failures, after - before > PUSHED, "a retreat arrow pushed the royal gobball back only " + fmt(after - before) + " blocks");
            server.runOnServer(minecraft -> mob(minecraft, "royal").discard());

            // the war chief charging at the player, the arrow flying against it: its charge goes on
            command(server, "summon dofuscraft:gobball_war_chief %.2f %d %.2f {Tags:[\"chief\"],Rotation:[180f,0f]}", x + 0.5, y, z + 9.5);
            context.waitTicks(20);
            server.runOnServer(minecraft -> {
                DofusMobEntity chief = mob(minecraft, "chief");
                // north, at the player, without a target: straight on until it runs out
                chief.setYRot(180);
                chief.getEntityData().set(DofusMobEntity.STATE, EntityState.CHARGING);
            });
            context.waitTicks(2);
            double charging = server.computeOnServer(minecraft -> mob(minecraft, "chief").getAttributeValue(Attributes.KNOCKBACK_RESISTANCE));
            check(failures, charging == 1, "the war chief charging resists the pushes by " + charging + " instead of 1");
            shoot(context, server, "chief");
            EntityState state = server.computeOnServer(minecraft -> mob(minecraft, "chief").getEntityData().get(DofusMobEntity.STATE));
            double hit = server.computeOnServer(minecraft -> mob(minecraft, "chief").getZ());
            double furthest = hit;
            for (int tick = 0; tick < 3; tick++) {
                context.waitTick();
                furthest = Math.max(furthest, server.computeOnServer(minecraft -> mob(minecraft, "chief").getZ()));
            }
            double went = server.computeOnServer(minecraft -> mob(minecraft, "chief").getZ()) - hit;
            LOGGER.info("[test] the war chief charging ({} when the arrow landed), hit by a retreat arrow: went {} blocks on, pushed back {}",
                    state, fmt(-went), fmt(furthest - hit));
            check(failures, state == EntityState.CHARGING, "the arrow didn't land while the war chief charged: " + state);
            check(failures, furthest - hit < 0.05, "a retreat arrow pushed the war chief back " + fmt(furthest - hit) + " blocks while it charged");
            check(failures, went < -0.3, "the charge of the war chief stopped when hit by a retreat arrow: it went " + fmt(-went) + " blocks on");

            // its charge over: pushed back again
            context.waitTicks(30);
            EntityState over = server.computeOnServer(minecraft -> mob(minecraft, "chief").getEntityData().get(DofusMobEntity.STATE));
            double resting = server.computeOnServer(minecraft -> mob(minecraft, "chief").getAttributeValue(Attributes.KNOCKBACK_RESISTANCE));
            check(failures, over != EntityState.CHARGING, "the war chief still charges 30 ticks later");
            check(failures, resting == 0, "the war chief resists the pushes by " + resting + " after its charge");
            before = server.computeOnServer(minecraft -> mob(minecraft, "chief").getZ());
            shoot(context, server, "chief");
            context.waitTicks(10);
            after = server.computeOnServer(minecraft -> mob(minecraft, "chief").getZ());
            LOGGER.info("[test] the war chief after its charge ({}), hit by a retreat arrow: pushed back {} blocks", over, fmt(after - before));
            check(failures, after - before > PUSHED, "a retreat arrow pushed the war chief back only " + fmt(after - before) + " blocks after its charge");
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("; ", failures));
        }
    }

    /** The player shoots a fully drawn retreat arrow at the middle of the mob, and it lands. */
    private static void shoot(ClientGameTestContext context, TestServerContext server, String tag) {
        server.runOnServer(minecraft -> {
            ServerPlayer player = player(minecraft);
            ServerLevel world = player.level();
            player.lookAt(EntityAnchorArgument.Anchor.EYES, mob(minecraft, tag).getBoundingBox().getCenter());
            world.addFreshEntity(RetreatArrowEntity.shoot(world, player, 1, Spell.RETREAT_ARROW.ranks().getFirst()));
        });
        for (int tick = 0; tick < ARROW_TICKS && server.computeOnServer(PushTest::flying); tick++) {
            context.waitTick();
        }
    }

    private static boolean flying(MinecraftServer minecraft) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof RetreatArrowEntity) {
                return true;
            }
        }
        return false;
    }

    private static void check(List<String> failures, boolean ok, String failure) {
        if (!ok) {
            LOGGER.error("[test] {}", failure);
            failures.add(failure);
        }
    }

    private static String fmt(double blocks) {
        return String.format(Locale.ROOT, "%.2f", blocks);
    }

    private static void command(TestServerContext server, String format, Object... args) {
        server.runCommand(String.format(Locale.ROOT, format, args));
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }

    private static DofusMobEntity mob(MinecraftServer minecraft, String tag) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof DofusMobEntity mob && mob.isAlive() && mob.entityTags().contains(tag)) {
                return mob;
            }
        }
        throw new IllegalStateException("no mob tagged " + tag);
    }
}
