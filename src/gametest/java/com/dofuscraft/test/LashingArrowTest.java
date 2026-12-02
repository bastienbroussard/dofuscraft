package com.dofuscraft.test;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.spell.LashingArrowEntity;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.render.effect.DamageNumbers;
import com.dofuscraft.spell.Spell;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * The Flèche Cinglante (see LashingArrowEntity), shot by the player at a gobball 6 blocks south of it, on a flat floor.
 * First the roll of the points taken off (see PointsRemoval): its chance, the parry of the gobball from its grade, and
 * how many points come off on average, with a seeded random. Then in the world, the player having 1000 wisdom (each
 * point taken off 90 % of the time): it hurts the gobball and takes up to 2 of its 4 movement points off for a turn, so
 * it goes at the speed of the ones left; the damage pops out above it, then the points, not at once; arrows add up to
 * 4 points, no more, and no number pops out when none came off; once the turn is over its speed comes back.
 * Screenshots: the damage, the damage and the points, the net on the ground.
 */
public class LashingArrowTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    private static final int ARROW_TICKS = 20;
    private static final int ROLLS = 4000;

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        roll(failures);
        context.getInput().resizeWindow(1920, 1017);
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("gamemode creative @a");
            server.runCommand("kill @e[type=!player]");
            server.runCommand("time set noon");
            server.runCommand("weather clear");
            BlockPos start = server.computeOnServer(minecraft -> player(minecraft).blockPosition());
            int x = start.getX(), y = start.getY(), z = start.getZ();
            command(server, "fill %d %d %d %d %d %d minecraft:smooth_stone", x - 8, y - 1, z - 4, x + 8, y - 1, z + 14);
            command(server, "fill %d %d %d %d %d %d minecraft:air", x - 8, y, z - 4, x + 8, y + 6, z + 14);
            // looking at the middle of the gobball, the spell in hand
            command(server, "tp @p %.2f %d %.2f 0 9", x + 0.5, y, z + 0.5);
            server.runCommand("give @p dofuscraft:lashing_arrow");
            server.runCommand("attribute @p dofuscraft:wisdom base set 1000");
            command(server, "summon dofuscraft:gobball %.2f %d %.2f {Tags:[\"gobball\"],Rotation:[180f,0f]}", x + 0.5, y, z + 6.5);
            // it can't come at the player once hit: its speed is read on the base of the attribute, which slowness leaves
            server.runCommand("effect give @e[tag=gobball] slowness infinite 255 true");
            context.waitTicks(20);

            check(failures, context.computeOnClient(client -> Language.getInstance().has("item.dofuscraft.lashing_arrow")
                    && Language.getInstance().has("dofuscraft.spell.removal")
                    && Language.getInstance().has("dofuscraft.points_lost.movement_points")), "the names of the spell aren't translated");
            check(failures, speed(server) == MovementPoints.mobSpeed(4), "the gobball doesn't go at the speed of its 4 movement points");
            // a gobball of Dofus 3: a parry of the movement points of 5, plus a point per 10 wisdom
            int[] parry = server.computeOnServer(minecraft -> new int[]{PointsRemoval.parry(gobball(minecraft), Characteristic.MOVEMENT_POINTS),
                    Characteristic.WISDOM.getValue(gobball(minecraft))});
            LOGGER.info("[test] the gobball has {} wisdom and parries the movement points with {}", parry[1], parry[0]);
            check(failures, parry[0] == parry[1] / 10 + 5, "the gobball parries the movement points with " + parry[0]);
            int reduction = server.computeOnServer(minecraft -> PointsRemoval.reduction(player(minecraft), Characteristic.MOVEMENT_POINTS));
            check(failures, reduction == 100, "the player with 1000 wisdom has a reduction of " + reduction);
            float health = server.computeOnServer(minecraft -> gobball(minecraft).getHealth());

            // the first arrow: hurt, up to 2 points off, the damage popping out before them
            shoot(context, server);
            context.waitTicks(2);
            context.takeScreenshot("lashing_arrow_damage");
            List<String> damageOnly = context.computeOnClient(client -> DamageNumbers.shown());
            int locked = locked(server);
            String points = context.computeOnClient(client -> Component.translatable("dofuscraft.points_lost.movement_points", locked).getString());
            context.waitTicks(8);
            context.takeScreenshot("lashing_arrow_points");
            List<String> both = context.computeOnClient(client -> DamageNumbers.shown());
            LOGGER.info("[test] the first lashing arrow took {} movement points off, numbers shown: {} then {}", locked, damageOnly, both);
            check(failures, damageOnly.size() == 1 && damageOnly.getFirst().matches("-\\d+"),
                    "the damage didn't pop out alone first: " + damageOnly);
            if (locked > 0) {
                check(failures, both.size() == 2 && both.get(1).equals(points),
                        "the " + points + " didn't pop out after the damage: " + both);
            } else {
                check(failures, both.size() == 1, "a number popped out with no point taken off: " + both);
            }
            context.waitTicks(9);
            context.takeScreenshot("lashing_arrow_net");
            float hurt = server.computeOnServer(minecraft -> gobball(minecraft).getHealth());
            check(failures, hurt < health, "the lashing arrow didn't hurt the gobball");
            check(failures, locked <= 2, "the first lashing arrow took " + locked + " movement points off, more than 2");
            check(failures, speed(server) == MovementPoints.mobSpeed(4 - locked),
                    "the gobball doesn't go at the speed of the " + (4 - locked) + " movement points it has left");
            if (locked > 0) {
                int duration = server.computeOnServer(LashingArrowTest::duration);
                check(failures, duration > Spell.TURN_TICKS - 40 && duration <= Spell.TURN_TICKS,
                        "the movement points are off for " + duration + " ticks instead of a turn");
            }

            // more arrows: up to 4 points, it stops; neither killed nor knocked out of reach by them
            server.runCommand("effect give @e[tag=gobball] resistance infinite 4 true");
            command(server, "tp @e[tag=gobball] %.2f %d %.2f", x + 0.5, y, z + 6.5);
            server.runCommand("attribute @e[tag=gobball,limit=1] minecraft:knockback_resistance base set 1");
            for (int arrow = 2; arrow <= 6 && locked(server) < 4; arrow++) {
                shoot(context, server);
                context.waitTicks(2);
                LOGGER.info("[test] after {} lashing arrows: {} movement points off", arrow, locked(server));
            }
            check(failures, locked(server) == 4, "6 lashing arrows took " + locked(server) + " movement points off instead of 4");
            check(failures, speed(server) == 0, "the gobball can still move with its 4 movement points taken off");
            // one more: no more points, nor any number of them
            context.waitTicks(30);
            shoot(context, server);
            context.waitTicks(12);
            List<String> after = context.computeOnClient(client -> DamageNumbers.shown());
            check(failures, locked(server) == 4, "one more lashing arrow took " + locked(server) + " movement points off instead of 4");
            check(failures, after.stream().allMatch(text -> text.matches("-\\d+")), "points popped out with none taken off: " + after);

            // the turn over, its speed comes back
            context.waitTicks(Spell.TURN_TICKS + 5);
            check(failures, locked(server) == 0, "the movement points are still off after a turn: " + locked(server));
            check(failures, speed(server) == MovementPoints.mobSpeed(4), "the gobball didn't get its speed back after a turn");
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("; ", failures));
        }
    }

    /**
     * The chance of a point and the points taken off on average, the random seeded: as many reduction as parry, half of
     * the points at first, then less as the target loses them; a reduction far below the parry, 10 % of them; far above,
     * 90 %.
     */
    private static void roll(List<String> failures) {
        check(failures, PointsRemoval.chance(12, 12, 4, 4) == 0.5, "as much reduction as parry: not one chance in two");
        check(failures, PointsRemoval.chance(12, 12, 2, 4) == 0.25, "half the points lost: not half the chance");
        check(failures, PointsRemoval.chance(1, 12, 4, 4) == 0.1, "a reduction far below the parry: not 10 %");
        check(failures, PointsRemoval.chance(100, 1, 4, 4) == 0.9, "a reduction far above the parry: not 90 %");
        check(failures, PointsRemoval.chance(0, -5, 3, 3) == 0.5, "no reduction nor parry don't count as 1");
        // 2 points of 4: 1/2, then 3/8 after one lost or 1/2 again, so 0.9375 on average
        double even = average(12, 12, 2);
        // 10 % each
        double low = average(1, 12, 2);
        LOGGER.info("[test] 2 points off on average: {} with as much reduction as parry, {} with a reduction far below it",
                even, low);
        check(failures, Math.abs(even - 0.9375) < 0.05, "as much reduction as parry: " + even + " points off on average instead of 0.94");
        check(failures, Math.abs(low - 0.2) < 0.03, "a reduction far below the parry: " + low + " points off on average instead of 0.2");
        check(failures, PointsRemoval.roll(100, 1, 0, 4, 2, RandomSource.create(1)) == 0, "points taken off a target with none left");
    }

    private static double average(int reduction, int parry, int amount) {
        RandomSource random = RandomSource.create(42);
        int lost = 0;
        for (int i = 0; i < ROLLS; i++) {
            lost += PointsRemoval.roll(reduction, parry, 4, 4, amount, random);
        }
        return lost / (double) ROLLS;
    }

    /**
     * The player shoots a fully drawn lashing arrow where it looks, and it lands: the speed of the gobball changes on its
     * next tick.
     */
    private static void shoot(ClientGameTestContext context, TestServerContext server) {
        server.runOnServer(minecraft -> {
            ServerPlayer player = player(minecraft);
            ServerLevel world = player.level();
            world.addFreshEntity(LashingArrowEntity.shoot(world, player, 1, Spell.LASHING_ARROW.ranks().getFirst()));
        });
        for (int tick = 0; tick < ARROW_TICKS && server.computeOnServer(LashingArrowTest::flying); tick++) {
            context.waitTick();
        }
    }

    private static boolean flying(MinecraftServer minecraft) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof LashingArrowEntity) {
                return true;
            }
        }
        return false;
    }

    private static int locked(TestServerContext server) {
        return server.computeOnServer(minecraft -> MovementPoints.locked(gobball(minecraft)));
    }

    /** How long the movement points of the gobball are still off, in ticks, -1 if they aren't. */
    private static int duration(MinecraftServer minecraft) {
        MobEffectInstance effect = gobball(minecraft).getEffect(DofusEffectRegistry.MOVEMENT_POINTS_LOSS);
        return effect != null ? effect.getDuration() : -1;
    }

    /** The base movement speed of the gobball. */
    private static double speed(TestServerContext server) {
        return server.computeOnServer(minecraft -> gobball(minecraft).getAttribute(Attributes.MOVEMENT_SPEED).getBaseValue());
    }

    private static void check(List<String> failures, boolean ok, String failure) {
        if (!ok) {
            LOGGER.error("[test] {}", failure);
            failures.add(failure);
        }
    }

    private static void command(TestServerContext server, String format, Object... args) {
        server.runCommand(String.format(Locale.ROOT, format, args));
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }

    private static DofusMobEntity gobball(MinecraftServer minecraft) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof DofusMobEntity mob && mob.isAlive() && mob.entityTags().contains("gobball")) {
                return mob;
            }
        }
        throw new IllegalStateException("no gobball");
    }
}
