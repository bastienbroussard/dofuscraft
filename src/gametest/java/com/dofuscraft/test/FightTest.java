package com.dofuscraft.test;

import com.dofuscraft.PlayerLevel;
import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.client.sounds.SoundEventListener;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

/**
 * The fights in the open world (see Fights): a peaceful mob next to the player leaves it alone; hit, it gets it into a
 * fight, known by its client, which plays the jingle of a fight starting; out of the zone of the mob with no blow for
 * 10 seconds, the player lost it and the mob heals. Hitting a mob from afar starts a fight with the mobs of its zone,
 * not the others; its experience goes to the player of the fight when it dies. A player in creative mode is in no
 * fight, and a fight with no player ends.
 */
public class FightTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("gamemode survival @a");
            server.runCommand("kill @e[type=!player]");
            // the fights are about who takes part, not about surviving them; the mobs stay where they are put
            server.runCommand("effect give @a resistance infinite 4 true");
            context.waitTicks(5);

            // a peaceful gobball 8 blocks from the player leaves it alone
            server.runCommand("execute at @p run summon dofuscraft:gobball ~8 ~ ~ {Tags:[\"gobball\"]}");
            server.runCommand("effect give @e[tag=gobball] slowness infinite 255 true");
            context.waitTicks(30);
            check(failures, !inFight(server), "a peaceful gobball 8 blocks away got the player into a fight");

            // hit, it gets it into a fight: the jingle of a fight starting, the first one too
            List<Identifier> sounds = new CopyOnWriteArrayList<>();
            SoundEventListener listener = (sound, events, range) -> sounds.add(sound.getIdentifier());
            context.runOnClient(client -> client.getSoundManager().addListener(listener));
            server.runCommand("execute as @p run damage @e[tag=gobball,limit=1] 1 minecraft:player_attack by @s");
            context.waitTicks(30);
            context.runOnClient(client -> client.getSoundManager().removeListener(listener));
            check(failures, inFight(server), "the player isn't in a fight after hitting a gobball");
            check(failures, context.computeOnClient(client -> Fights.isInFight(client.player)),
                    "the client of the player doesn't know it is in a fight");
            check(failures, sounds.contains(DofusSoundEventRegistry.FIGHT_START.location()),
                    "no jingle as the fight starts, only " + sounds);
            context.takeScreenshot("fight_hud");

            // wounded, then left behind out of the zone (16 blocks): after 10 seconds with no blow, the player lost
            // it, and it heals
            server.runCommand("execute as @p run damage @e[tag=gobball,limit=1] 30 minecraft:player_attack by @s");
            server.runCommand("execute as @e[tag=gobball] at @s run tp @s ~16 ~ ~");
            context.waitTicks(2);
            float wounded = server.computeOnServer(minecraft -> mob(minecraft, "gobball").getHealth());
            context.waitTicks(Fights.BLOW_TICKS / 2);
            check(failures, inFight(server), "the player left the fight before 10 seconds with no blow");
            float during = server.computeOnServer(minecraft -> mob(minecraft, "gobball").getHealth());
            check(failures, during == wounded, "the gobball healed in its fight: " + wounded + " -> " + during);
            context.waitTicks(Fights.BLOW_TICKS / 2 + 20);
            check(failures, !inFight(server), "the player is still in a fight 10 seconds after the last blow, out of the zone");
            check(failures, server.computeOnServer(minecraft -> mob(minecraft, "gobball").getFight() == null),
                    "the gobball is still in a fight with no player");
            float healed = server.computeOnServer(minecraft -> mob(minecraft, "gobball").getHealth());
            LOGGER.info("[test] gobball: health {} wounded, {} after its fight", wounded, healed);
            check(failures, healed > wounded, "the gobball doesn't heal out of a fight: " + wounded + " -> " + healed);
            server.runCommand("kill @e[tag=gobball]");

            // a hit from 10 blocks on a piwi: the piwi 6 blocks from it joins the fight, the one 20 blocks from it doesn't
            server.runCommand("execute at @p run summon dofuscraft:red_piwi ~10 ~ ~ {Tags:[\"hit\"]}");
            server.runCommand("execute at @p run summon dofuscraft:red_piwi ~14 ~ ~4 {Tags:[\"near\"]}");
            server.runCommand("execute at @p run summon dofuscraft:red_piwi ~10 ~ ~-20 {Tags:[\"far\"]}");
            server.runCommand("effect give @e[type=dofuscraft:red_piwi] slowness infinite 255 true");
            context.waitTicks(5);
            long experience = server.computeOnServer(minecraft -> PlayerLevel.getExperience(player(minecraft)));
            server.runCommand("execute as @p run damage @e[tag=hit,limit=1] 1 minecraft:player_attack by @s");
            // the players in a fight are worked out every 5 ticks
            context.waitTicks(10);
            server.runOnServer(minecraft -> {
                Fight fight = mob(minecraft, "hit").getFight();
                check(failures, fight != null, "the piwi hit isn't in a fight");
                check(failures, fight != null && mob(minecraft, "near").getFight() == fight, "the piwi next to it didn't join its fight");
                check(failures, mob(minecraft, "far").getFight() == null, "the piwi 20 blocks away joined the fight");
                check(failures, mob(minecraft, "near").getValidAttackTarget() == player(minecraft),
                        "the piwi joining the fight didn't turn on the player");
            });
            check(failures, inFight(server), "the player who hit a piwi from afar isn't in a fight");

            // it dies: its experience to the player of its fight
            server.runCommand("execute as @p run damage @e[tag=hit,limit=1] 1000 minecraft:player_attack by @s");
            context.waitTicks(2);
            long gained = server.computeOnServer(minecraft -> PlayerLevel.getExperience(player(minecraft))) - experience;
            LOGGER.info("[test] piwi killed: +{} experience", gained);
            check(failures, gained > 0, "no experience for the piwi killed in a fight");
            check(failures, inFight(server), "the player left the fight with a piwi of it still alive in its zone");

            // in creative mode: no fight, and the fight with no player left ends
            server.runCommand("gamemode creative @a");
            context.waitTicks(10);
            check(failures, !inFight(server), "the player is in a fight in creative mode");
            check(failures, server.computeOnServer(minecraft -> mob(minecraft, "near").getFight() == null),
                    "the fight didn't end with no player left");
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("; ", failures));
        }
    }

    private static void check(List<String> failures, boolean ok, String failure) {
        if (!ok) {
            LOGGER.error("[test] {}", failure);
            failures.add(failure);
        }
    }

    private static boolean inFight(TestServerContext server) {
        return server.computeOnServer(minecraft -> Fights.isInFight(player(minecraft)));
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }

    /** The mob alive with this tag. */
    @Nullable
    private static DofusMobEntity mob(MinecraftServer minecraft, String tag) {
        for (Entity entity : minecraft.overworld().getAllEntities()) {
            if (entity instanceof DofusMobEntity mob && mob.isAlive() && mob.entityTags().contains(tag)) {
                return mob;
            }
        }
        return null;
    }
}
