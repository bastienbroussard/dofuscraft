package com.dofuscraft.test;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.KloonSnapperEntity;
import com.dofuscraft.entity.SnapperProjectileEntity;
import com.dofuscraft.entity.SpongeMobEntity;
import com.dofuscraft.entity.WaveletEntity;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BurrowBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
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
import net.minecraft.stats.Stats;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The snappers (Pichons): their drops (55 % their resource, 9.24 % the slimy scale), how they live in the water (never
 * drowning, swimming to their target and out onto the bank), and their spells: the Vaguelette bursting in a T where
 * it ends, sent by the blue one; the Sel Marin and the burning sand of the brown one; the white one swimming under the
 * ground, out of reach, to come out next to its target; the Klounerie of the kloon one sending damage back. Their boss,
 * Mob l'Éponge: its Dégraissage stealing life, its Régénération Spontanée, its Rinçage shortening the effects of the
 * player, and its Essorage, soaping the player on the ground, not the one in the water. The player resists all damage:
 * it counts as resisted (Stats.DAMAGE_RESISTED), which tells it was hit.
 */
public class SnapperTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");

    private record Drops(EntityType<? extends DofusMobEntity> mob, Item resource) {
    }

    private static final int KILLS = 150;
    private static final double RESOURCE_CHANCE = 0.55;
    private static final double SCALE_CHANCE = 0.0924;
    private static final List<Drops> DROPS = List.of(
            new Drops(DofusEntityRegistry.BROWN_SNAPPER, DofusItemRegistry.SUNTAN_LOTION),
            new Drops(DofusEntityRegistry.BLUE_SNAPPER, DofusItemRegistry.PRIZE_FIN),
            new Drops(DofusEntityRegistry.WHITE_SNAPPER, DofusItemRegistry.BEACH_TOWEL),
            new Drops(DofusEntityRegistry.GREEN_SNAPPER, DofusItemRegistry.MARINE_CONCH),
            new Drops(DofusEntityRegistry.KLOON_SNAPPER, DofusItemRegistry.GLACIAL_FLUID),
            new Drops(DofusEntityRegistry.SPONGE_MOB, DofusItemRegistry.SPONGE_MOB_SKIN));

    // where the player starts, on the floor of the arena; the pool on its west side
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
            // a flat floor with nothing above it, and a pool 3 blocks deep, 7 wide, from 6 to 12 blocks west (x+)
            this.command(server, "fill %d %d %d %d %d %d minecraft:smooth_stone", this.ox - 12, this.oy - 5, this.oz - 10,
                    this.ox + 14, this.oy - 1, this.oz + 16);
            this.command(server, "fill %d %d %d %d %d %d minecraft:air", this.ox - 12, this.oy, this.oz - 10, this.ox + 14,
                    this.oy + 6, this.oz + 16);
            this.command(server, "fill %d %d %d %d %d %d minecraft:water", this.ox + 6, this.oy - 3, this.oz - 2, this.ox + 12,
                    this.oy - 1, this.oz + 12);
            context.waitTicks(5);

            this.showSnappers(context, server);
            this.drops(context, server, failures);
            this.noDrowning(context, server, failures);
            this.swimToTarget(context, server, failures);
            this.waveletZone(context, server, failures);
            this.blueSendsWavelet(context, server, failures);
            this.brownSaltAndSand(context, server, failures);
            this.whiteSwimsUnderGround(context, server, failures);
            this.kloonAntiks(context, server, failures);
            this.spongeDegreasing(context, server, failures);
            this.spongeHealsAndRinses(context, server, failures);
            this.spongeWringsOut(context, server, failures, false);
            this.spongeWringsOut(context, server, failures, true);
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("; ", failures));
        }
    }

    /** The five side by side in front of the player, their boss behind them, for the screenshot. */
    private void showSnappers(ClientGameTestContext context, TestServerContext server) {
        this.reset(context, server, true, 0);
        String[] names = {"brown_snapper", "blue_snapper", "white_snapper", "green_snapper", "kloon_snapper"};
        for (int i = 0; i < names.length; i++) {
            this.command(server, "summon dofuscraft:%s %.2f %d %.2f {Tags:[\"shown\"],Rotation:[180f,0f]}", names[i],
                    this.ox + 0.5 + (i - 2) * 1.6, this.oy, this.oz + 4.5);
        }
        this.command(server, "summon dofuscraft:sponge_mob %.2f %d %.2f {Tags:[\"shown\"],Rotation:[180f,0f]}", this.ox + 0.5, this.oy,
                this.oz + 7.5);
        server.runCommand("effect give @e[tag=shown] slowness infinite 255 true");
        context.waitTicks(40);
        context.takeScreenshot("snappers");
    }

    /** Killed by a player, each one drops its resource about as often as in Dofus, the slimy scale too, nothing else. */
    private void drops(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, true, 0);
        server.runOnServer(minecraft -> {
            ServerLevel level = minecraft.overworld();
            ServerPlayer player = player(minecraft);
            BlockPos at = new BlockPos(this.ox - 6, this.oy, this.oz + 6);
            AABB around = new AABB(at).inflate(6);
            for (Drops drops : DROPS) {
                Map<Item, Integer> dropped = new HashMap<>();
                for (int i = 0; i < KILLS; i++) {
                    DofusMobEntity mob = drops.mob().spawn(level, at, EntitySpawnReason.COMMAND);
                    if (mob == null) {
                        failures.add("no " + drops.mob() + " spawned");
                        return;
                    }
                    mob.hurtServer(level, player.damageSources().playerAttack(player), 1.0e6F);
                    mob.discard();
                    for (ItemEntity item : level.getEntitiesOfClass(ItemEntity.class, around)) {
                        dropped.merge(item.getItem().getItem(), item.getItem().getCount(), Integer::sum);
                        item.discard();
                    }
                }
                for (Item item : dropped.keySet()) {
                    check(failures, item == drops.resource() || item == DofusItemRegistry.SLIMY_SCALE, drops.mob() + " dropped " + item);
                }
                checkRate(failures, drops.mob(), drops.resource(), dropped.getOrDefault(drops.resource(), 0), RESOURCE_CHANCE);
                checkRate(failures, drops.mob(), DofusItemRegistry.SLIMY_SCALE, dropped.getOrDefault(DofusItemRegistry.SLIMY_SCALE, 0),
                        SCALE_CHANCE);
            }
        });
    }

    private static void checkRate(List<String> failures, EntityType<?> mob, Item item, int count, double chance) {
        double rate = count / (double) KILLS;
        // four standard deviations: a failure by bad luck is next to impossible
        double margin = 4 * Math.sqrt(chance * (1 - chance) / KILLS);
        LOGGER.info("[test] {}: {} {} out of {} kills, {} % ({} % in Dofus)", mob, count, item, KILLS, Math.round(rate * 100),
                String.format(Locale.ROOT, "%.1f", chance * 100));
        check(failures, count > 0 && Math.abs(rate - chance) <= margin, String.format(Locale.ROOT,
                "%s dropped %s %d times out of %d kills (%.1f %% expected)", mob, item, count, KILLS, chance * 100));
    }

    /** At the bottom of the pool for longer than a player holds its breath (15 s), it never loses air nor health. */
    private void noDrowning(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        // far from the player: it strolls, no target
        this.command(server, "summon dofuscraft:brown_snapper %.2f %d %.2f {Tags:[\"diver\"]}", this.ox + 9.5, this.oy - 3, this.oz + 10.5);
        context.waitTicks(5);
        boolean underwater = server.computeOnServer(minecraft -> {
            DofusMobEntity diver = mob(minecraft, "diver");
            return diver != null && diver.isUnderWater();
        });
        check(failures, underwater, "the brown snapper isn't under water at the bottom of the pool");
        context.waitTicks(340);
        server.runOnServer(minecraft -> {
            DofusMobEntity diver = mob(minecraft, "diver");
            check(failures, diver != null, "the brown snapper died in the water");
            if (diver != null) {
                LOGGER.info("[test] after 17 s in the pool: health {}/{}, air {}/{}, in the water {}", diver.getHealth(),
                        diver.getMaxHealth(), diver.getAirSupply(), diver.getMaxAirSupply(), diver.isInWater());
                check(failures, diver.getHealth() >= diver.getMaxHealth(), "the brown snapper lost health in the water: "
                        + diver.getHealth() + "/" + diver.getMaxHealth());
                check(failures, diver.getAirSupply() >= diver.getMaxAirSupply(), "the brown snapper ran out of air: " + diver.getAirSupply());
            }
        });
    }

    /** The green one, in the pool, swims to the player standing on the bank, gets out of the water and strikes it. */
    private void swimToTarget(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        this.command(server, "tp @p %.2f %d %.2f -90 15", this.ox + 4.5, this.oy, this.oz + 4.5);
        this.command(server, "summon dofuscraft:green_snapper %.2f %d %.2f {Tags:[\"swimmer\"]}", this.ox + 9.5, this.oy - 2, this.oz + 4.5);
        context.waitTicks(3);
        int resisted = resisted(server);
        boolean inWater = server.computeOnServer(minecraft -> {
            DofusMobEntity swimmer = mob(minecraft, "swimmer");
            return swimmer != null && swimmer.isInWater();
        });
        check(failures, inWater, "the green snapper isn't in the pool");
        boolean reached = false;
        for (int tick = 0; tick < 160 && !reached; tick += 5) {
            context.waitTicks(5);
            reached = server.computeOnServer(minecraft -> {
                DofusMobEntity swimmer = mob(minecraft, "swimmer");
                return swimmer != null && !swimmer.isInWater() && swimmer.distanceTo(player(minecraft)) < 2;
            });
        }
        check(failures, reached, "the green snapper didn't swim out of the pool to the player: " + this.where(server, "swimmer"));
        context.waitTicks(40);
        check(failures, resisted(server) > resisted, "the green snapper out of the pool didn't strike the player");
    }

    /**
     * Waves sent at the player standing still: it is hit by the one ending on it and by the one ending 2 blocks beside
     * it (the cell on the side of the T), not by the one ending 3.5 blocks beside it nor by the one ending 2.5 blocks
     * short of it.
     */
    private void waveletZone(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 180);
        // the caster of the waves, far away: its characteristics only
        this.command(server, "summon dofuscraft:blue_snapper %.2f %d %.2f {Tags:[\"caster\"]}", this.ox - 10.5, this.oy, this.oz + 15.5);
        server.runCommand("effect give @e[tag=caster] slowness infinite 255 true");
        context.waitTicks(5);
        double[][] waves = {{0, 0, 1}, {2, 0, 1}, {3.5, 0, 0}, {0, -2.5, 0}};
        for (double[] wave : waves) {
            int before = resisted(server);
            server.runOnServer(minecraft -> {
                ServerLevel level = minecraft.overworld();
                Vec3 to = new Vec3(this.ox + 0.5 + wave[0], this.oy, this.oz + 0.5 + wave[1]);
                Vec3 from = new Vec3(to.x, this.oy, this.oz - 5.5);
                level.addFreshEntity(new WaveletEntity(level, mob(minecraft, "caster"), from, to));
            });
            context.waitTicks(16);
            if (wave[0] == 0 && wave[1] == 0) {
                context.takeScreenshot("snapper_wavelet");
            }
            context.waitTicks(20);
            boolean hit = resisted(server) > before;
            String details = server.computeOnServer(minecraft -> {
                ServerPlayer player = player(minecraft);
                var source = player.getLastDamageSource();
                return String.format(Locale.ROOT, "player at %.2f %.2f %.2f, last damage %s from %s", player.getX() - this.ox,
                        player.getY() - this.oy, player.getZ() - this.oz, source == null ? "none" : source.getMsgId(),
                        source == null ? "-" : source.getEntity());
            });
            LOGGER.info("[test] wave ending {} blocks beside and {} along the player: hit {} ({} resisted, {})", wave[0], wave[1], hit,
                    (resisted(server) - before) / 10.0, details);
            check(failures, hit == (wave[2] == 1), String.format(Locale.ROOT, "the wave ending %.1f blocks beside and %.1f along the player %s it",
                    wave[0], wave[1], hit ? "hit" : "missed"));
        }
    }

    /** The blue one, 5.5 blocks from the player, sends a wave at it, which hits it. */
    private void blueSendsWavelet(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        int before = resisted(server);
        this.command(server, "summon dofuscraft:blue_snapper %.2f %d %.2f {Tags:[\"blue\"],Rotation:[180f,0f]}", this.ox + 0.5, this.oy,
                this.oz + 6.0);
        boolean sent = false;
        for (int tick = 0; tick < 100 && !sent; tick += 2) {
            context.waitTicks(2);
            sent = server.computeOnServer(minecraft -> !minecraft.overworld().getEntities(DofusEntityRegistry.WAVELET, wave -> true).isEmpty());
        }
        check(failures, sent, "the blue snapper sent no wave at the player 5.5 blocks away");
        context.waitTicks(40);
        check(failures, resisted(server) > before, "the wave of the blue snapper didn't hit the player standing still");
    }

    /**
     * The brown one, 3.5 blocks from the player: its Sel Marin takes Intelligence off it, then it throws burning sand at
     * it, which hits it.
     */
    private void brownSaltAndSand(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        this.command(server, "summon dofuscraft:brown_snapper %.2f %d %.2f {Tags:[\"brown\"],Rotation:[180f,0f]}", this.ox + 0.5, this.oy,
                this.oz + 4.0);
        boolean salted = false;
        for (int tick = 0; tick < 80 && !salted; tick += 2) {
            context.waitTicks(2);
            salted = server.computeOnServer(minecraft -> player(minecraft).hasEffect(DofusEffectRegistry.INTELLIGENCE_LOSS));
        }
        check(failures, salted, "the Sel Marin of the brown snapper 3.5 blocks away took no Intelligence off the player");
        int before = resisted(server);
        boolean thrown = false;
        for (int tick = 0; tick < 120 && !thrown; tick += 2) {
            context.waitTicks(2);
            thrown = server.computeOnServer(minecraft -> !minecraft.overworld()
                    .getEntities(DofusEntityRegistry.BURNING_SAND, sand -> true).isEmpty());
        }
        check(failures, thrown, "the brown snapper threw no burning sand");
        context.waitTicks(30);
        check(failures, resisted(server) > before, "the burning sand didn't hit the player standing still");
    }

    /**
     * The white one, 5.5 blocks from the player: it dives into the ground, out of reach under it, and comes out next to
     * the player, taking Agility off it.
     */
    private void whiteSwimsUnderGround(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        this.command(server, "summon dofuscraft:white_snapper %.2f %d %.2f {Tags:[\"white\"],Rotation:[180f,0f]}", this.ox + 0.5, this.oy,
                this.oz + 6.0);
        boolean hidden = false, untouched = false, shot = false;
        for (int tick = 0; tick < 80 && !hidden; tick++) {
            context.waitTick();
            hidden = server.computeOnServer(minecraft -> {
                DofusMobEntity white = mob(minecraft, "white");
                return white != null && BurrowBehavior.isHidden(white);
            });
        }
        check(failures, hidden, "the white snapper 5.5 blocks away didn't go under the ground");
        if (hidden) {
            untouched = server.computeOnServer(minecraft -> {
                DofusMobEntity white = mob(minecraft, "white");
                ServerPlayer player = player(minecraft);
                float health = white.getHealth();
                white.hurtServer(minecraft.overworld(), player.damageSources().playerAttack(player), 10);
                return white.getHealth() == health;
            });
            check(failures, untouched, "the white snapper under the ground was hurt");
            context.waitTicks(6);
            context.takeScreenshot("snapper_white_under_ground");
            shot = true;
        }
        boolean out = false;
        for (int tick = 0; tick < 120 && !out; tick++) {
            context.waitTick();
            out = server.computeOnServer(minecraft -> {
                DofusMobEntity white = mob(minecraft, "white");
                return white != null && !BurrowBehavior.isHidden(white);
            });
        }
        check(failures, out, "the white snapper never came out of the ground");
        context.waitTicks(15);
        server.runOnServer(minecraft -> {
            DofusMobEntity white = mob(minecraft, "white");
            double distance = white != null ? white.distanceTo(player(minecraft)) : -1;
            LOGGER.info("[test] the white snapper came out {} blocks from the player", String.format(Locale.ROOT, "%.2f", distance));
            check(failures, white != null && distance < 2.5, "the white snapper came out " + distance + " blocks from the player");
            check(failures, player(minecraft).hasEffect(DofusEffectRegistry.AGILITY_LOSS), "the Nage Terrestre took no Agility off the player");
        });
        if (!shot) {
            context.takeScreenshot("snapper_white_under_ground");
        }
    }

    /** The kloon one casts its Klounerie a turn after it saw the player: the player hitting it then takes damage back. */
    private void kloonAntiks(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        this.command(server, "summon dofuscraft:kloon_snapper %.2f %d %.2f {Tags:[\"kloon\"],Rotation:[180f,0f]}", this.ox + 0.5, this.oy,
                this.oz + 4.0);
        boolean antiks = false;
        for (int tick = 0; tick < 220 && !antiks; tick += 2) {
            context.waitTicks(2);
            antiks = server.computeOnServer(minecraft -> mob(minecraft, "kloon") instanceof KloonSnapperEntity kloon && kloon.hasAntiks());
        }
        check(failures, antiks, "the kloon snapper didn't cast its Klounerie");
        if (!antiks) {
            return;
        }
        context.takeScreenshot("snapper_kloon_antiks");
        int sentBack = server.computeOnServer(minecraft -> {
            ServerPlayer player = player(minecraft);
            DofusMobEntity kloon = mob(minecraft, "kloon");
            int before = player.getStats().getValue(Stats.CUSTOM.get(Stats.DAMAGE_RESISTED));
            kloon.hurtServer(minecraft.overworld(), player.damageSources().playerAttack(player), 2);
            return player.getStats().getValue(Stats.CUSTOM.get(Stats.DAMAGE_RESISTED)) - before;
        });
        LOGGER.info("[test] the Klounerie sent back {} damage", sentBack / 10.0);
        check(failures, sentBack >= 150, "the Klounerie sent back " + sentBack / 10.0 + " damage, not 16 or 24");
        // its projectiles in flight could hit the next test
        server.runOnServer(minecraft -> minecraft.overworld().getEntities(DofusEntityRegistry.JOKE, joke -> true)
                .forEach(SnapperProjectileEntity::discard));
    }

    /**
     * Mob l'Éponge, a bit hurt, runs at the player 2 blocks away and slams its spade: the soapy water hits the player
     * and heals it by half of the damage.
     */
    private void spongeDegreasing(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        int before = resisted(server);
        this.command(server, "summon dofuscraft:sponge_mob %.2f %d %.2f {Tags:[\"sponge\"],Rotation:[180f,0f]}", this.ox + 0.5, this.oy,
                this.oz + 3.0);
        context.waitTicks(2);
        // hurt, not enough for its Régénération
        float health = server.computeOnServer(minecraft -> {
            DofusMobEntity sponge = mob(minecraft, "sponge");
            sponge.setHealth(sponge.getMaxHealth() * 0.85f);
            return sponge.getHealth();
        });
        boolean hit = false;
        for (int tick = 0; tick < 100 && !hit; tick += 2) {
            context.waitTicks(2);
            hit = resisted(server) > before;
        }
        check(failures, hit, "the Dégraissage of Mob l'Éponge didn't hit the player next to it");
        context.waitTicks(2);
        float healed = server.computeOnServer(minecraft -> mob(minecraft, "sponge").getHealth()) - health;
        LOGGER.info("[test] the Dégraissage hit the player for {} and healed Mob l'Éponge by {}", (resisted(server) - before) / 10.0, healed);
        check(failures, healed > 5, "the Dégraissage healed Mob l'Éponge by " + healed);
    }

    /**
     * Mob l'Éponge, half dead, 3 blocks from the player who has an effect for 30 seconds: its Régénération Spontanée heals
     * it right away, its Rinçage a turn later takes 2 turns off the effect.
     */
    private void spongeHealsAndRinses(ClientGameTestContext context, TestServerContext server, List<String> failures) {
        this.reset(context, server, false, 0);
        server.runCommand("effect give @p speed 30 0");
        this.command(server, "summon dofuscraft:sponge_mob %.2f %d %.2f {Tags:[\"sponge\"],Rotation:[180f,0f]}", this.ox + 0.5, this.oy,
                this.oz + 3.5);
        server.runCommand("effect give @e[tag=sponge] slowness infinite 255 true");
        context.waitTicks(2);
        float health = server.computeOnServer(minecraft -> {
            DofusMobEntity sponge = mob(minecraft, "sponge");
            sponge.setHealth(sponge.getMaxHealth() * 0.5f);
            return sponge.getHealth();
        });
        boolean healed = false;
        for (int tick = 0; tick < 80 && !healed; tick += 2) {
            context.waitTicks(2);
            healed = server.computeOnServer(minecraft -> mob(minecraft, "sponge").getHealth()) > health + 40;
        }
        check(failures, healed, "the Régénération Spontanée didn't heal Mob l'Éponge: " + health + " -> "
                + server.computeOnServer(minecraft -> mob(minecraft, "sponge").getHealth()));
        long start = server.computeOnServer(minecraft -> minecraft.overworld().getGameTime());
        boolean rinsed = false;
        for (int tick = 0; tick < 200 && !rinsed; tick += 2) {
            context.waitTicks(2);
            rinsed = server.computeOnServer(minecraft -> {
                MobEffectInstance speed = player(minecraft).getEffect(MobEffects.SPEED);
                long elapsed = minecraft.overworld().getGameTime() - start;
                // 600 ticks at first, minus the time gone by: 2 turns (240 ticks) shorter once rinsed
                return speed == null || speed.getDuration() < 600 - elapsed - 200;
            });
        }
        check(failures, rinsed, "the Rinçage of Mob l'Éponge didn't shorten the effect of the player");
    }

    /**
     * Mob l'Éponge, 5 blocks from the player, soaks up water then wrings itself out 2 turns into its fight. The player
     * standing on the ground is hit and soaped, until it gets into the water; the one in the pool is spared. Wrung out, it
     * takes more damage.
     */
    private void spongeWringsOut(ClientGameTestContext context, TestServerContext server, List<String> failures, boolean inWater) {
        this.reset(context, server, false, 0);
        if (inWater) {
            server.runCommand("effect give @p water_breathing infinite 0 true");
            this.command(server, "tp @p %.2f %d %.2f 90 15", this.ox + 9.5, this.oy - 3, this.oz + 4.5);
        }
        // far enough not to be struck, in reach of its Essorage
        this.command(server, "summon dofuscraft:sponge_mob %.2f %d %.2f {Tags:[\"sponge\"],Rotation:[%df,0f]}",
                inWater ? this.ox + 4.5 : this.ox + 0.5, this.oy, inWater ? this.oz + 4.5 : this.oz + 5.5, inWater ? -90 : 180);
        server.runCommand("effect give @e[tag=sponge] slowness infinite 255 true");
        boolean soaking = false;
        for (int tick = 0; tick < 300 && !soaking; tick += 2) {
            context.waitTicks(2);
            soaking = server.computeOnServer(minecraft -> mob(minecraft, "sponge") instanceof DofusMobEntity sponge
                    && sponge.getEntityData().get(DofusMobEntity.STATE) == EntityState.SOAKING);
        }
        check(failures, soaking, "Mob l'Éponge didn't start soaking up water in its fight");
        if (!soaking) {
            return;
        }
        int before = resisted(server);
        context.waitTicks(50);
        if (!inWater) {
            context.takeScreenshot("sponge_mob_soaking");
        }
        boolean dried = false;
        for (int tick = 0; tick < 40 && !dried; tick += 2) {
            context.waitTicks(2);
            dried = server.computeOnServer(minecraft -> mob(minecraft, "sponge") instanceof SpongeMobEntity sponge && sponge.isDried());
        }
        check(failures, dried, "Mob l'Éponge didn't wring itself out after soaking up water");
        context.waitTicks(4);
        boolean soaped = server.computeOnServer(minecraft -> player(minecraft).hasEffect(DofusEffectRegistry.SOAPED));
        boolean hit = resisted(server) > before;
        LOGGER.info("[test] the Essorage, the player {}: hit {} ({} resisted), soaped {}", inWater ? "in the water" : "on the ground", hit,
                (resisted(server) - before) / 10.0, soaped);
        if (inWater) {
            check(failures, !hit && !soaped, "the Essorage hit the player in the water");
            return;
        }
        check(failures, hit && soaped, "the Essorage didn't hit and soap the player on the ground");
        context.takeScreenshot("sponge_mob_wrung_out");
        float lost = server.computeOnServer(minecraft -> {
            DofusMobEntity sponge = mob(minecraft, "sponge");
            ServerPlayer player = player(minecraft);
            float health = sponge.getHealth();
            sponge.hurtServer(minecraft.overworld(), player.damageSources().playerAttack(player), 10);
            return health - sponge.getHealth();
        });
        LOGGER.info("[test] wrung out, Mob l'Éponge lost {} for a hit of 10", lost);
        check(failures, lost > 11, "wrung out, Mob l'Éponge lost " + lost + " for a hit of 10");
        // rinsed off in the pool
        this.command(server, "tp @p %.2f %d %.2f", this.ox + 9.5, this.oy - 1, this.oz + 4.5);
        context.waitTicks(10);
        check(failures, !server.computeOnServer(minecraft -> player(minecraft).hasEffect(DofusEffectRegistry.SOAPED)),
                "the player in the water is still soaped");
    }

    // --- helpers ----------------------------------------------------------------------------------------------------

    private void reset(ClientGameTestContext context, TestServerContext server, boolean creative, float yaw) {
        // out of sight first, and seen there by the client: the damage of their death would float where it sees them
        server.runCommand("execute as @e[type=!player] at @s run tp @s ~ ~-60 ~");
        context.waitTicks(5);
        server.runCommand("kill @e[type=!player]");
        server.runCommand("effect clear @a");
        server.runCommand(creative ? "gamemode creative @a" : "gamemode survival @a");
        // the player is hit, not hurt: what it resists tells it was hit
        server.runCommand("effect give @a resistance infinite 4 true");
        server.runCommand("effect give @a saturation infinite 0 true");
        this.command(server, "tp @p %.2f %d %.2f %.1f 15", this.ox + 0.5, this.oy, this.oz + 0.5, yaw);
        context.waitTicks(5);
    }

    private String where(TestServerContext server, String tag) {
        return server.computeOnServer(minecraft -> {
            DofusMobEntity mob = mob(minecraft, tag);
            return mob == null ? "gone" : String.format(Locale.ROOT, "at %.1f %.1f %.1f, %.1f blocks from the player, in the water %s",
                    mob.getX() - this.ox, mob.getY() - this.oy, mob.getZ() - this.oz, mob.distanceTo(player(minecraft)), mob.isInWater());
        });
    }

    /** The damage the player resisted so far, in tenths. */
    private static int resisted(TestServerContext server) {
        return server.computeOnServer(minecraft -> player(minecraft).getStats().getValue(Stats.CUSTOM.get(Stats.DAMAGE_RESISTED)));
    }

    private void command(TestServerContext server, String format, Object... args) {
        server.runCommand(String.format(Locale.ROOT, format, args));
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
