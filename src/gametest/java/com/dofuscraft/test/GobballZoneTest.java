package com.dofuscraft.test;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ProjectileArc;
import com.dofuscraft.entity.GobballRockEntity;
import com.dofuscraft.entity.SlobberEntity;
import com.dofuscraft.entity.SlobberPuddleEntity;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.spell.ActionPoints;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.Predicate;

/**
 * The mobs of the gobball zone (see GobblyEntity, BlackGobballEntity, GobballWarChiefEntity, RoyalGobballEntity), on a
 * flat floor around where the player starts, the mobs south of it:
 * <ul>
 * <li>they are all peaceful: a player next to them is left alone until it hits one, which gets it into a fight with
 * all of them;</li>
 * <li>the gobblies come at the player 11 blocks away and spit from 4 blocks: action points (white) or movement points (black)
 * taken off for a while, so many fewer available; a slobber landing on the ground leaves a puddle slobbering who steps
 * in it;</li>
 * <li>the black gobball digs a rock out of the ground and throws it, smaller than the one of the royal gobball; next
 * to the player, it bites it, then backs away and keeps its distance;</li>
 * <li>the slobbers and the rocks fly on the client with no position from the server, which would make them jump;</li>
 * <li>the charge of the war chief hits a player walking out of its way, not one sprinting out of it, and then stops on
 * the flat floor; it jumps a wall of 1 block on the way, and bumps into one of 2;</li>
 * <li>the charge of the royal gobball stops once past its target, and jumps a wall of 1 block too;</li>
 * <li>the rally of the war chief slows down the player next to it.</li>
 * </ul>
 */
public class GobballZoneTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");

    // where the player starts, on the floor of the arena
    private int ox, oy, oz;

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        context.getInput().resizeWindow(1920, 1017);
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("gamemode creative @a");
            server.runCommand("kill @e[type=!player]");
            server.runCommand("time set noon");
            server.runCommand("weather clear");
            BlockPos start = server.computeOnServer(minecraft -> player(minecraft).blockPosition());
            this.ox = start.getX();
            this.oy = start.getY();
            this.oz = start.getZ();
            // a flat floor with nothing above it, the charges going north at the player
            this.command(server, "fill %d %d %d %d %d %d minecraft:smooth_stone", this.ox - 16, this.oy - 1, this.oz - 8,
                    this.ox + 16, this.oy - 1, this.oz + 30);
            this.command(server, "fill %d %d %d %d %d %d minecraft:air", this.ox - 16, this.oy, this.oz - 8, this.ox + 16,
                    this.oy + 6, this.oz + 30);
            context.waitTicks(5);

            this.showMobs(context, server);
            this.peaceful(context, server, failures);
            this.pointsLost(context, server, failures);
            this.spits(context, server, failures);
            this.puddle(context, server, failures);
            this.rockThrow(context, server, failures);
            this.blackGobballKeepsAway(context, server, failures);
            this.chiefChargeDodged(context, server, failures, false);
            this.chiefChargeDodged(context, server, failures, true);
            this.chiefChargeWall(context, server, failures, 1);
            this.chiefChargeWall(context, server, failures, 2);
            this.royalChargeStops(context, server, failures);
            this.royalChargeWall(context, server, failures);
            this.rally(context, server, failures);
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("; ", failures));
        }
    }

    /** The four new mobs side by side in front of the player, for the screenshot. */
    private void showMobs(ClientGameTestContext context, TestServerContext server) {
        this.reset(context, server, true, 0);
        String[][] mobs = {{"white_gobbly", "-3.5"}, {"black_gobbly", "-1.6"}, {"black_gobball", "0.5"}, {"gobball_war_chief", "3"}};
        for (String[] mob : mobs) {
            this.command(server, "summon dofuscraft:%s %.2f %d %.2f {Tags:[\"shown\"],Rotation:[180f,0f]}", mob[0],
                    this.ox + 0.5 + Double.parseDouble(mob[1]), this.oy, this.oz + 5.5);
        }
        server.runCommand("effect give @e[tag=shown] slowness infinite 255 true");
        context.waitTicks(40);
        context.takeScreenshot("gobball_zone_mobs");
        server.runOnServer(minecraft -> {
            for (Entity entity : minecraft.overworld().getAllEntities()) {
                if (entity instanceof DofusMobEntity mob && mob.entityTags().contains("shown")) {
                    LOGGER.info("[test] {}: {} health, {} action points, {} movement points", mob.getType().toShortString(),
                            mob.getMaxHealth(), ActionPoints.max(mob), MovementPoints.max(mob));
                }
            }
        });
    }

    /**
     * The six mobs of the zone around the player in survival mode: none gets it into a fight. Hitting one gets it into
     * a fight with all of them.
     */
    private void peaceful(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        String[][] mobs = {{"gobball", "5.5", "0.5"}, {"royal_gobball", "-6.5", "0.5"}, {"black_gobball", "0.5", "6.5"},
                {"gobball_war_chief", "0.5", "-5.5"}, {"white_gobbly", "4.5", "4.5"}, {"black_gobbly", "-3.5", "4.5"}};
        for (String[] mob : mobs) {
            this.command(server, "summon dofuscraft:%s %.2f %d %.2f {Tags:[\"peaceful\",\"%s\"]}", mob[0],
                    this.ox + Double.parseDouble(mob[1]), this.oy, this.oz + Double.parseDouble(mob[2]), mob[0]);
        }
        context.waitTicks(60);
        server.runOnServer(minecraft -> {
            check(failures, !Fights.isInFight(player(minecraft)), "a mob of the gobball zone got the player next to it into a fight");
            for (String[] mob : mobs) {
                DofusMobEntity entity = (DofusMobEntity) find(minecraft, mob[0]);
                check(failures, entity != null && entity.getFight() == null && entity.getValidAttackTarget() == null,
                        "the " + mob[0] + " went for the player next to it");
            }
        });

        server.runCommand("execute as @p run damage @e[tag=gobball,limit=1] 1 minecraft:player_attack by @s");
        context.waitTicks(10);
        server.runOnServer(minecraft -> {
            check(failures, Fights.isInFight(player(minecraft)), "the player hitting a gobball isn't in a fight");
            Fight fight = ((DofusMobEntity) find(minecraft, "gobball")).getFight();
            for (String[] mob : mobs) {
                DofusMobEntity entity = (DofusMobEntity) find(minecraft, mob[0]);
                check(failures, fight != null && entity != null && entity.getFight() == fight,
                        "the " + mob[0] + " didn't join the fight of the gobball hit next to it");
            }
        });
    }

    /** Points taken off: as many fewer available, the HUD hatching them. */
    private void pointsLost(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        server.runCommand("effect give @p dofuscraft:action_points_loss 30 1");
        server.runCommand("effect give @p dofuscraft:movement_points_loss 30 2");
        context.waitTicks(5);
        server.runOnServer(minecraft -> {
            ServerPlayer player = player(minecraft);
            int ap = ActionPoints.max(player), mp = MovementPoints.max(player);
            LOGGER.info("[test] 2 action points and 3 movement points lost: {}/{} action points, {}/{} movement points available",
                    ActionPoints.available(player), ap, MovementPoints.available(player), mp);
            check(failures, ActionPoints.locked(player) == 2, "2 action points taken off lock " + ActionPoints.locked(player));
            check(failures, ActionPoints.available(player) == ap - 2,
                    "2 action points taken off leave " + ActionPoints.available(player) + " of " + ap);
            check(failures, MovementPoints.locked(player) == Math.min(3, mp), "3 movement points taken off lock " + MovementPoints.locked(player));
            check(failures, MovementPoints.available(player) == Math.max(0, mp - 3),
                    "3 movement points taken off leave " + MovementPoints.available(player) + " of " + mp);
        });
        context.takeScreenshot("gobball_zone_points_lost");
        // their frames under the icons of the other effects, a good one and a bad one
        server.runCommand("effect give @p minecraft:haste 30");
        server.runCommand("effect give @p minecraft:mining_fatigue 30");
        context.waitTicks(2);
        context.takeScreenshot("gobball_zone_points_lost_with_others");
        server.runCommand("effect clear @p minecraft:haste");
        server.runCommand("effect clear @p minecraft:mining_fatigue");
        server.runCommand("effect clear @p dofuscraft:action_points_loss");
        server.runCommand("effect clear @p dofuscraft:movement_points_loss");
        context.waitTicks(2);
        check(failures, server.computeOnServer(minecraft -> ActionPoints.locked(player(minecraft)) == 0),
                "action points still locked once the effect is gone");
    }

    /** Each gobbly, 11 blocks from the player, comes just in range of its slobber to spit at it. */
    private void spits(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        for (boolean black : new boolean[]{false, true}) {
            this.reset(context, server, false, 0);
            String name = black ? "black_gobbly" : "white_gobbly";
            var effect = black ? DofusEffectRegistry.MOVEMENT_POINTS_LOSS : DofusEffectRegistry.ACTION_POINTS_LOSS;
            this.command(server, "summon dofuscraft:%s %.2f %d %.2f {Tags:[\"gobbly\"],Rotation:[180f,0f]}", name,
                    this.ox + 0.5, this.oy, this.oz + 11.5);
            // a reduction well above the parry of the player: it keeps each point 10 % of the time only (see
            // PointsRemoval), and the next slobber will do if it kept them all
            this.command(server, "attribute @e[tag=gobbly,limit=1] dofuscraft:ap_reduction base set 100");
            this.command(server, "attribute @e[tag=gobbly,limit=1] dofuscraft:mp_reduction base set 100");
            this.engage(server, "gobbly");
            if (waitUntil(context, server, minecraft -> slobber(minecraft) != null, 160) >= 0) {
                double distance = server.computeOnServer(minecraft -> find(minecraft, "gobbly").distanceTo(player(minecraft)));
                LOGGER.info("[test] {} spat from {} blocks", name, String.format(Locale.ROOT, "%.2f", distance));
                check(failures, distance > 2.5 && distance < 4.5, "the " + name + " spat from " + distance + " blocks");
                int id = server.computeOnServer(minecraft -> slobber(minecraft).getId());
                // it flies less than 10 ticks from there
                context.waitTicks(2);
                context.takeScreenshot("gobball_zone_spit_" + name);
                boolean green = context.computeOnClient(client -> client.level.getEntity(id) instanceof SlobberEntity slobber && slobber.isGreen());
                check(failures, green == black, "the client sees the slobber of the " + name + (green ? " green" : " orange"));
                int updates = positionUpdates(context, id, 60);
                LOGGER.info("[test] slobber of the {}: {} positions sent in flight", name, updates);
                check(failures, updates == 0, "the client got " + updates + " positions of the slobber of the " + name
                        + " in flight (-1: never saw it), which make it jump");
            }
            int waited = waitUntil(context, server, minecraft -> player(minecraft).hasEffect(effect), 160);
            LOGGER.info("[test] {}: slobbered after {} ticks", name, waited);
            check(failures, waited >= 0, "the " + name + " didn't slobber the player in 8 seconds");
            if (waited >= 0) {
                // 2 points, 3 on a critical hit, but the player may keep some
                int points = server.computeOnServer(minecraft -> player(minecraft).getEffect(effect).getAmplifier() + 1);
                check(failures, points >= 1 && points <= 3, "the slobber of the " + name + " took " + points + " points off");
                context.takeScreenshot("gobball_zone_slobbered_" + name);
            }
        }
    }

    /** A slobber landing beside the player: a puddle, which slobbers the player stepping in it. */
    private void puddle(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        // spat by an armor stand, which won't spit again
        this.command(server, "summon minecraft:armor_stand %.2f %d %.2f {Tags:[\"spitter\"]}", this.ox + 0.5, this.oy, this.oz + 6.5);
        context.waitTicks(2);
        // in front of the player, a little to its left
        Vec3 aim = new Vec3(this.ox + 2, this.oy, this.oz + 3.5);
        server.runOnServer(minecraft -> {
            ServerLevel world = minecraft.overworld();
            LivingEntity spitter = (LivingEntity) find(minecraft, "spitter");
            Vec3 from = spitter.position().add(0, 0.6, 0);
            ProjectileArc.launch(new SlobberEntity(world, spitter, from, false), SlobberEntity.launchVelocity(from, aim, 14));
        });
        int landed = waitUntil(context, server, minecraft -> puddle(minecraft) != null, 40);
        check(failures, landed >= 0, "no puddle where the slobber landed");
        check(failures, !server.computeOnServer(minecraft -> player(minecraft).hasEffect(DofusEffectRegistry.ACTION_POINTS_LOSS)),
                "the slobber missing the player slobbered it");
        if (landed < 0) {
            return;
        }
        context.waitTicks(SlobberPuddleEntity.SPREAD_TICKS);
        context.takeScreenshot("gobball_zone_puddle");
        Vec3 at = server.computeOnServer(minecraft -> puddle(minecraft).position());
        this.command(server, "tp @p %.2f %.2f %.2f", at.x, at.y, at.z);
        // slobbered, whether it kept its points or not: spat by an armor stand, with no reduction, it keeps each one
        // time in two
        int slobbered = waitUntil(context, server, minecraft -> puddle(minecraft) != null
                && puddle(minecraft).hasSlobbered(player(minecraft)), 5);
        check(failures, slobbered >= 0, "stepping in the puddle didn't slobber the player");
    }

    /** The black gobball 9 blocks away throws a rock at the player, smaller than the one of the royal gobball. */
    private void rockThrow(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        this.command(server, "summon dofuscraft:black_gobball %.2f %d %.2f {Tags:[\"black_gobball\"],Rotation:[180f,0f]}",
                this.ox + 0.5, this.oy, this.oz + 9.5);
        this.engage(server, "black_gobball");
        int throwing = waitUntil(context, server, minecraft -> state(minecraft, "black_gobball") == EntityState.THROWING_ROCK, 160);
        check(failures, throwing >= 0, "the black gobball didn't throw a rock in 8 seconds");
        if (throwing < 0) {
            return;
        }
        int thrown = waitUntil(context, server, minecraft -> rock(minecraft) != null, 40);
        check(failures, thrown >= 0, "the black gobball throwing a rock threw none");
        if (thrown >= 0) {
            int id = server.computeOnServer(minecraft -> rock(minecraft).getId());
            float scale = server.computeOnServer(minecraft -> rock(minecraft).getScale());
            check(failures, scale < 1, "the rock of the black gobball is as big as the one of the royal gobball: " + scale);
            context.waitTicks(4);
            context.takeScreenshot("gobball_zone_black_gobball_rock");
            float seen = context.computeOnClient(client -> client.level.getEntity(id) instanceof GobballRockEntity rock ? rock.getScale() : -1f);
            check(failures, seen == scale, "the client sees the rock of the black gobball at the scale " + seen + " instead of " + scale);
            int updates = positionUpdates(context, id, 60);
            LOGGER.info("[test] rock of the black gobball: {} positions sent in flight", updates);
            check(failures, updates == 0, "the client got " + updates + " positions of the rock of the black gobball in flight"
                    + " (-1: never saw it), which make it jump");
        }
    }

    /**
     * The black gobball next to the player standing still: it bites it once, then backs away and keeps its distance,
     * throwing its rocks from there, never coming back to bite.
     */
    private void blackGobballKeepsAway(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        // its rocks and its bite don't push the player away: the black gobball is the one moving
        server.runCommand("attribute @p minecraft:knockback_resistance base set 1");
        this.command(server, "summon dofuscraft:black_gobball %.2f %d %.2f {Tags:[\"black_gobball\"],Rotation:[180f,0f]}",
                this.ox + 0.5, this.oy, this.oz + 1.6);
        this.engage(server, "black_gobball");
        int biting = waitUntil(context, server, minecraft -> state(minecraft, "black_gobball") == EntityState.ATTACKING, 20);
        check(failures, biting >= 0, "the black gobball didn't bite the player next to it");
        // a bite lasts 16 ticks: a second one right after it, still next to the player, would last 16 more
        int bitten = waitUntil(context, server, minecraft -> state(minecraft, "black_gobball") != EntityState.ATTACKING, 40);
        check(failures, bitten >= 0 && bitten <= 20, "the black gobball bit the player for " + bitten + " ticks, more than once");
        double nearest = Double.MAX_VALUE;
        boolean bitAgain = false;
        for (int tick = 0; tick < 120; tick++) {
            double distance = server.computeOnServer(minecraft -> find(minecraft, "black_gobball").distanceTo(player(minecraft)));
            bitAgain |= server.computeOnServer(minecraft -> state(minecraft, "black_gobball")) == EntityState.ATTACKING;
            if (tick == 40) {
                context.takeScreenshot("gobball_zone_black_gobball_away");
            }
            if (tick >= 60) {
                nearest = Math.min(nearest, distance);
            }
            context.waitTick();
        }
        LOGGER.info("[test] black gobball after biting the player: {} blocks away at least, from 3 to 6 seconds after",
                String.format(Locale.ROOT, "%.2f", nearest));
        check(failures, !bitAgain, "the black gobball came back to bite the player standing still");
        check(failures, nearest >= 3, "the black gobball stays " + nearest + " blocks from the player after biting it");
    }

    /**
     * The war chief charging the player from 11 blocks, the player going across its way as soon as it starts: walking,
     * it is hit; sprinting, it gets out of the way. Either way the charge stops on the flat floor.
     */
    private void chiefChargeDodged(ClientGameTestContext context, TestServerContext server, List<String> failures, boolean sprint) {
        String how = sprint ? "sprinting" : "walking";
        // facing east, across the way of the charge
        this.reset(context, server, false, -90);
        this.command(server, "summon dofuscraft:gobball_war_chief %.2f %d %.2f {Tags:[\"chief\"],Rotation:[180f,0f]}",
                this.ox + 0.5, this.oy, this.oz + 11.5);
        this.engage(server, "chief");
        int started = waitUntil(context, server, minecraft -> state(minecraft, "chief") == EntityState.CHARGING, 80);
        check(failures, started >= 0, "the war chief didn't charge the " + how + " player 11 blocks away");
        if (started < 0) {
            return;
        }
        server.runOnServer(minecraft -> player(minecraft).setLastHurtByMob(null));
        context.getInput().holdKey(options -> options.keyUp);
        if (sprint) {
            context.getInput().holdKey(options -> options.keySprint);
        }
        int charged = waitUntil(context, server, minecraft -> state(minecraft, "chief") != EntityState.CHARGING, 80);
        if (sprint) {
            context.getInput().releaseKey(options -> options.keySprint);
        }
        context.getInput().releaseKey(options -> options.keyUp);
        boolean hit = server.computeOnServer(minecraft -> {
            LivingEntity attacker = player(minecraft).getLastHurtByMob();
            return attacker != null && attacker.entityTags().contains("chief");
        });
        double sideways = server.computeOnServer(minecraft -> player(minecraft).getX() - (this.ox + 0.5));
        LOGGER.info("[test] war chief charging a {} player: {} after {} ticks, the player {} blocks aside", how,
                hit ? "hit" : "missed", charged, String.format(Locale.ROOT, "%.2f", sideways));
        check(failures, hit != sprint, sprint ? "the war chief hit the player sprinting out of its way"
                : "the war chief missed the player walking out of its way");
        check(failures, charged >= 0, "the charge of the war chief didn't stop on a flat floor in 4 seconds");
        if (charged >= 0) {
            // stopped running: no faster than its run
            context.waitTicks(10);
            double speed = server.computeOnServer(minecraft -> find(minecraft, "chief").getDeltaMovement().horizontalDistance());
            check(failures, speed < 0.3, "the war chief still rushes on after its charge: " + speed + " blocks per tick");
        }
    }

    /** A wall across the way of a charge of the war chief, built as it starts: jumped if 1 block high, bumped into if 2. */
    private void chiefChargeWall(ClientGameTestContext context, TestServerContext server, List<String> failures, int height) {
        this.reset(context, server, false, 0);
        this.command(server, "summon dofuscraft:gobball_war_chief %.2f %d %.2f {Tags:[\"chief\"],Rotation:[180f,0f]}",
                this.ox + 0.5, this.oy, this.oz + 11.5);
        this.engage(server, "chief");
        int started = waitUntil(context, server, minecraft -> state(minecraft, "chief") == EntityState.CHARGING, 80);
        check(failures, started >= 0, "the war chief didn't charge the player before the wall of " + height);
        if (started < 0) {
            return;
        }
        int wall = this.oz + 6;
        this.command(server, "fill %d %d %d %d %d %d minecraft:smooth_stone", this.ox - 4, this.oy, wall, this.ox + 4,
                this.oy + height - 1, wall);
        boolean[] stunned = {false};
        boolean[] crossed = {false};
        for (int tick = 0; tick < 40; tick++) {
            server.runOnServer(minecraft -> {
                DofusMobEntity chief = (DofusMobEntity) find(minecraft, "chief");
                stunned[0] |= chief.getEntityData().get(DofusMobEntity.STATE) == EntityState.STUNNED;
                crossed[0] |= chief.getZ() < wall - 0.5;
            });
            if (tick == 8) {
                context.takeScreenshot("gobball_zone_chief_wall_" + height);
            }
            context.waitTick();
        }
        LOGGER.info("[test] war chief charging at a wall of {}: {}, {}", height, crossed[0] ? "crossed it" : "didn't cross it",
                stunned[0] ? "bumped into it" : "didn't bump into it");
        if (height == 1) {
            check(failures, crossed[0] && !stunned[0], "the war chief didn't jump the wall of 1 block in its way");
        } else {
            check(failures, stunned[0] && !crossed[0], "the war chief didn't bump into the wall of 2 blocks in its way");
        }
        this.command(server, "fill %d %d %d %d %d %d minecraft:air", this.ox - 4, this.oy, wall, this.ox + 4, this.oy + 1, wall);
    }

    /** The royal gobball charging the player, who goes behind it: it runs on a moment, then stops. */
    private void royalChargeStops(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        if (!this.royalCharges(context, server, failures, "past its target")) {
            return;
        }
        // once it started: the charge sets off towards where its target is on its first tick
        context.waitTicks(2);
        this.command(server, "tp @p %.2f %d %.2f 0 0", this.ox + 0.5, this.oy, this.oz + 26.5);
        int stopped = waitUntil(context, server, minecraft -> state(minecraft, "royal") != EntityState.CHARGING, 20);
        LOGGER.info("[test] royal gobball past its target: stopped after {} ticks", stopped);
        check(failures, stopped >= 0, "the royal gobball didn't stop its charge a second after missing its target");
    }

    /** A wall of 1 block across the way of a charge of the royal gobball, built as it starts: it jumps it. */
    private void royalChargeWall(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        if (!this.royalCharges(context, server, failures, "at a wall")) {
            return;
        }
        int wall = this.oz + 8;
        this.command(server, "fill %d %d %d %d %d %d minecraft:smooth_stone", this.ox - 5, this.oy, wall, this.ox + 5, this.oy, wall);
        boolean[] stunned = {false};
        boolean[] crossed = {false};
        for (int tick = 0; tick < 30; tick++) {
            server.runOnServer(minecraft -> {
                DofusMobEntity royal = (DofusMobEntity) find(minecraft, "royal");
                stunned[0] |= royal.getEntityData().get(DofusMobEntity.STATE) == EntityState.STUNNED;
                crossed[0] |= royal.getZ() < wall - 0.5;
            });
            if (tick == 6) {
                context.takeScreenshot("gobball_zone_royal_wall");
            }
            context.waitTick();
        }
        LOGGER.info("[test] royal gobball charging at a wall of 1: {}, {}", crossed[0] ? "crossed it" : "didn't cross it",
                stunned[0] ? "bumped into it" : "didn't bump into it");
        check(failures, crossed[0] && !stunned[0], "the royal gobball didn't jump the wall of 1 block in its way");
        this.command(server, "fill %d %d %d %d %d %d minecraft:air", this.ox - 5, this.oy, wall, this.ox + 5, this.oy, wall);
    }

    /**
     * A royal gobball 14 blocks south of the player, made to charge it once it turned on it in their fight. True once
     * it charges.
     */
    private boolean royalCharges(ClientGameTestContext context, TestServerContext server, List<String> failures, String what) {
        this.reset(context, server, false, 0);
        this.command(server, "summon dofuscraft:royal_gobball %.2f %d %.2f {Tags:[\"royal\"],Rotation:[180f,0f]}",
                this.ox + 0.5, this.oy, this.oz + 14.5);
        this.engage(server, "royal");
        // once it has roared
        int spotted = waitUntil(context, server, minecraft -> ((DofusMobEntity) find(minecraft, "royal")).getValidAttackTarget() != null, 160);
        check(failures, spotted >= 0, "the royal gobball in a fight with the player 14 blocks away didn't turn on it");
        if (spotted < 0) {
            return false;
        }
        // its attacks are drawn at random: the charge it is
        server.runOnServer(minecraft -> ((DofusMobEntity) find(minecraft, "royal")).getEntityData()
                .set(DofusMobEntity.STATE, EntityState.PREPARING_CHARGE));
        int started = waitUntil(context, server, minecraft -> state(minecraft, "royal") == EntityState.CHARGING, 60);
        check(failures, started >= 0, "the royal gobball made to charge " + what + " didn't");
        return started >= 0;
    }

    /** The war chief next to the player, a gobball fighting with it: its rally slows the player down. */
    private void rally(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        this.command(server, "summon dofuscraft:gobball %.2f %d %.2f {Tags:[\"ally\"],Rotation:[180f,0f]}",
                this.ox + 4.5, this.oy, this.oz + 5.5);
        server.runCommand("effect give @e[tag=ally] slowness infinite 255 true");
        this.command(server, "summon dofuscraft:gobball_war_chief %.2f %d %.2f {Tags:[\"chief\"],Rotation:[180f,0f]}",
                this.ox + 0.5, this.oy, this.oz + 3.0);
        // the gobball next to it joins their fight
        this.engage(server, "chief");
        // looking up a little, to see the arrow falling on it
        this.command(server, "tp @p %.2f %d %.2f 0 -8", this.ox + 0.5, this.oy, this.oz + 0.5);
        int rallying = waitUntil(context, server, minecraft -> state(minecraft, "chief") == EntityState.RALLYING, 60);
        check(failures, rallying >= 0, "the war chief with an ally didn't rally");
        if (rallying < 0) {
            return;
        }
        context.waitTicks(4);
        context.takeScreenshot("gobball_zone_rally_arrow");
        int slowed = waitUntil(context, server, minecraft -> player(minecraft).hasEffect(MobEffects.SLOWNESS), 20);
        check(failures, slowed >= 0, "the rally of the war chief didn't slow down the player next to it");
        context.waitTicks(3);
        context.takeScreenshot("gobball_zone_rally_strike");
    }

    /**
     * No mob left, the player on its starting block facing the way given (0: south, towards the mobs; -90: east), in
     * creative mode or in survival mode unhurt by anything.
     */
    private void reset(ClientGameTestContext context, TestServerContext server, boolean creative, float yaw) {
        // out of sight first, and seen there by the client: the damage of their death would float where it sees them
        server.runCommand("execute as @e[type=!player] at @s run tp @s ~ ~-60 ~");
        context.waitTicks(5);
        server.runCommand("kill @e[type=!player]");
        server.runCommand("effect clear @a");
        server.runCommand("attribute @p minecraft:knockback_resistance base set 0");
        server.runCommand(creative ? "gamemode creative @a" : "gamemode survival @a");
        server.runCommand("effect give @a resistance infinite 4 true");
        this.command(server, "tp @p %.2f %d %.2f %.1f 15", this.ox + 0.5, this.oy, this.oz + 0.5, yaw);
    }

    private void command(TestServerContext server, String format, Object... args) {
        server.runCommand(String.format(Locale.ROOT, format, args));
    }

    /** Gets the player into a fight with the mob with this tag, as hitting it would, without the blow. */
    private void engage(TestServerContext server, String tag) {
        server.runOnServer(minecraft -> Fights.engage((DofusMobEntity) find(minecraft, tag), player(minecraft)));
    }

    /**
     * Follows on the client the entity with this id until it is gone, at most `timeout` ticks: how many times it got a
     * position from the server meanwhile, -1 if the client never had it.
     */
    private static int positionUpdates(ClientGameTestContext context, int id, int timeout) {
        Vec3 base = null;
        int updates = 0;
        for (int tick = 0; tick < timeout; tick++) {
            // the last position the client got from the server
            Vec3 sent = context.computeOnClient(client -> {
                Entity entity = client.level.getEntity(id);
                return entity != null ? entity.getPositionCodec().getBase() : null;
            });
            if (sent == null) {
                if (base != null) {
                    break;
                }
            } else if (base == null) {
                base = sent;
            } else if (!sent.equals(base)) {
                updates++;
                base = sent;
            }
            context.waitTick();
        }
        return base == null ? -1 : updates;
    }

    /** Waits until the condition holds on the server, at most `timeout` ticks: the ticks waited, or -1. */
    private static int waitUntil(ClientGameTestContext context, TestServerContext server, Predicate<MinecraftServer> condition,
                                 int timeout) {
        for (int ticks = 0; ticks <= timeout; ticks++) {
            if (server.computeOnServer(condition::test)) {
                return ticks;
            }
            context.waitTick();
        }
        return -1;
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

    /** The entity alive with this tag. */
    @Nullable
    private static Entity find(MinecraftServer minecraft, String tag) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity.isAlive() && entity.entityTags().contains(tag)) {
                return entity;
            }
        }
        return null;
    }

    @Nullable
    private static EntityState state(MinecraftServer minecraft, String tag) {
        return find(minecraft, tag) instanceof DofusMobEntity mob ? mob.getEntityData().get(DofusMobEntity.STATE) : null;
    }

    @Nullable
    private static SlobberEntity slobber(MinecraftServer minecraft) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof SlobberEntity slobber) {
                return slobber;
            }
        }
        return null;
    }

    @Nullable
    private static SlobberPuddleEntity puddle(MinecraftServer minecraft) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof SlobberPuddleEntity puddle) {
                return puddle;
            }
        }
        return null;
    }

    @Nullable
    private static GobballRockEntity rock(MinecraftServer minecraft) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof GobballRockEntity rock) {
                return rock;
            }
        }
        return null;
    }
}
