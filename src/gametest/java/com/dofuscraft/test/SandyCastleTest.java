package com.dofuscraft.test;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.registry.DofusBlockRegistry;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.Predicate;

/**
 * The Château Ensablé of tools/structures/sandy_castle.py, placed by its function (data/dofuscraft/function) by a
 * player standing in front of where its gate goes, looking east: its four templates load, its rooms are where they
 * should be (the doors at both ends of the stairs, the water of the moats, the doors of the pineapple, the well and
 * the window of the way out over the sea), nothing falls nor flows once it is placed, and the function turns it when
 * the player looks to another side, even where the chunks it needs were not loaded. Screenshots castle_* from the sea,
 * from the land, of the gate, of each room, of stairs and of the way out.
 */
public class SandyCastleTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    private static final String[] TILES = {"nord_est", "nord_ouest", "sud_est", "sud_ouest"};
    // the castle's own coordinates (those of sandy_castle.py): x where the player who places it looks, z toward the sea
    // on their right, y = 0 the sand under their feet; they stand at ANCHOR_X, 1, ANCHOR_Z (ANCHOR of sandy_castle.py)
    private static final int ANCHOR_X = -49, ANCHOR_Z = -4;
    // the castle seen from far: from x -47 to 37, z -37 to 37, y -4 to 37
    private static final int REACH = 50;

    // where the castle's x = z = 0 and y = 0 are in the world (placed by a player looking east: not turned)
    private int cx, cy, cz;

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        context.getInput().resizeWindow(1920, 1017);
        // no chunk fading in, half see-through, in the shots (given back to the next tests)
        double fadeIn = context.computeOnClient(client -> client.options.chunkSectionFadeInTime().get());
        context.runOnClient(client -> client.options.chunkSectionFadeInTime().set(0.0));
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("gamemode spectator @a");
            server.runCommand("time set noon");
            server.runCommand("weather clear");
            BlockPos start = server.computeOnServer(minecraft -> minecraft.getPlayerList().getPlayers().getFirst().blockPosition());
            // the castle where its chunks are loaded around the player, its sea wall where they start; higher than the
            // flat ground: its foundations go 3 blocks under its sand
            this.cx = start.getX();
            this.cy = start.getY() + 11;
            this.cz = start.getZ() - 33;

            for (String tile : TILES) {
                Identifier id = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "chateau_ensable/" + tile);
                boolean loads = server.computeOnServer(minecraft -> minecraft.getStructureTemplateManager().get(id).isPresent());
                check(failures, loads, "the template " + id + " does not load");
            }

            this.beach(server);
            server.runCommand("kill @e[type=!player]");
            // the player in front of where the gate goes, looking east, at it
            this.command(server, "tp @a %d.5 %d %d.5 -90 0", this.cx + ANCHOR_X, this.cy + 1, this.cz + ANCHOR_Z);
            context.waitTicks(5);
            server.runCommand("execute as @p at @p run function dofuscraft:chateau_ensable");
            // it is placed two seconds later, once its chunks are loaded
            context.waitTicks(50);
            this.placedWhole(server, failures, "looking east");
            this.landmarks(server, failures);

            // a few seconds later: no sand fallen, no water run out of its moats
            int water = server.computeOnServer(minecraft -> this.count(minecraft, state -> state.is(Blocks.WATER)));
            int sand = server.computeOnServer(minecraft -> this.count(minecraft, state -> state.is(Blocks.SAND)));
            context.waitTicks(100);
            int waterAfter = server.computeOnServer(minecraft -> this.count(minecraft, state -> state.is(Blocks.WATER)));
            int sandAfter = server.computeOnServer(minecraft -> this.count(minecraft, state -> state.is(Blocks.SAND)));
            int falling = server.computeOnServer(minecraft -> minecraft.overworld().getEntities(EntityTypes.FALLING_BLOCK,
                    AABB.encapsulatingFullBlocks(this.at(-REACH, -10, -REACH), this.at(REACH, 50, REACH)), e -> true).size());
            LOGGER.info("[test] the castle: {} water and {} sand blocks, {} and {} after 100 ticks, {} falling", water, sand,
                    waterAfter, sandAfter, falling);
            check(failures, water > 300 && water == waterAfter, String.format(Locale.ROOT,
                    "the water of the castle went from %d to %d blocks", water, waterAfter));
            check(failures, sand > 2000 && sand == sandAfter && falling == 0, String.format(Locale.ROOT,
                    "the sand of the castle went from %d to %d blocks, %d falling", sand, sandAfter, falling));

            this.screenshots(context, singleplayer, server);
            this.turned(context, singleplayer, server, failures);
        } finally {
            context.runOnClient(client -> client.options.chunkSectionFadeInTime().set(fadeIn));
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("; ", failures));
        }
    }

    /** Sand around the castle (on sandstone, so that it holds), the sea south of its sea wall, nothing above. */
    private void beach(TestServerContext server) {
        // (fill does up to 32768 blocks, in the chunks loaded 5 chunks around the player)
        int x1 = this.cx - 60, x2 = this.cx + 50, z1 = this.cz - 47, z2 = this.cz + 108, sea = this.cz + 34;
        for (int x = x1; x <= x2; x += 4) {
            this.command(server, "fill %d %d %d %d %d %d minecraft:sandstone", x, this.cy - 6, z1, x + 3, this.cy - 2, z2);
            this.command(server, "fill %d %d %d %d %d %d minecraft:sand", x, this.cy - 1, z1, x + 3, this.cy, z2);
            this.command(server, "fill %d %d %d %d %d %d minecraft:air", x, this.cy + 1, z1, x + 3, this.cy + 49, z2);
            this.command(server, "fill %d %d %d %d %d %d minecraft:water", x, this.cy - 4, sea, x + 3, this.cy, z2);
        }
    }

    /** The function placed its four templates, then let go of the chunks it loaded for them and of its marker. */
    private void placedWhole(TestServerContext server, List<String> failures, String when) {
        Identifier storage = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "chateau_ensable");
        CompoundTag placed = server.computeOnServer(minecraft -> minecraft.getCommandStorage().get(storage)
                .getCompoundOrEmpty("placed").copy());
        for (String tile : TILES) {
            check(failures, placed.getByteOr(tile, (byte) 0) == 1, when + ": the template " + tile + " was not placed");
        }
        boolean released = server.computeOnServer(minecraft -> minecraft.overworld().getForceLoadedChunks().isEmpty());
        check(failures, released, when + ": chunks are still force loaded");
        int markers = server.computeOnServer(minecraft -> minecraft.overworld().getEntities(EntityTypes.MARKER,
                entity -> entity.entityTags().contains("dofuscraft.chateau_ensable")).size());
        check(failures, markers == 0, when + ": " + markers + " markers left");
    }

    /** Each room has what makes it, where sandy_castle.py puts it. */
    private void landmarks(TestServerContext server, List<String> failures) {
        this.expect(server, failures, "the gate of the gatehouse", -40, 1, -4, BlockState::isAir);
        // the dungeon is in place: the entrances of its rooms open, their exits sealed (the stairs between two rooms
        // are a passage, the exit of the room under them at its bottom, the entrance of the next one at its top)
        this.expect(server, failures, "the gate of the courtyard", -31, 1, -4, BlockState::isAir);
        this.expect(server, failures, "the bottom of the stairs to the passage (room 2)", -4, 1, -23, SandyCastleTest::sealed);
        this.expect(server, failures, "the top of the stairs to the passage (room 2)", 5, 7, -23, BlockState::isAir);
        this.expect(server, failures, "a step of the stairs to the passage", 0, 3, -23, state -> state.is(Blocks.SANDSTONE_STAIRS));
        this.expect(server, failures, "the bottom of the stairs to the gorge (room 3)", 23, 7, -4, SandyCastleTest::sealed);
        this.expect(server, failures, "the bottom of the stairs to the pineapple's room (4)", 4, 13, 23, SandyCastleTest::sealed);
        this.expect(server, failures, "the moat around the pineapple", -24, 18, 17, state -> state.is(Blocks.WATER));
        this.expect(server, failures, "the door of the pineapple", -18, 19, 13, SandyCastleTest::sealed);
        this.expect(server, failures, "the door of the pineapple onto the balcony", -14, 25, 14, BlockState::isAir);
        this.expect(server, failures, "the lid of the well", 13, 24, 13, SandyCastleTest::sealed);
        this.expect(server, failures, "the floor of the balcony", 0, 24, 0, state -> state.is(Blocks.SAND));
        this.expect(server, failures, "a moat of the balcony", 0, 24, 11, state -> state.is(Blocks.WATER));
        this.expect(server, failures, "the pool at the bottom of the well", 13, 8, 13, state -> state.is(Blocks.WATER));
        this.expect(server, failures, "the window of the way out", -32, 9, 16, BlockState::isAir);
        this.expect(server, failures, "the sea under it", -34, 0, 16, state -> state.is(Blocks.WATER));
        this.expect(server, failures, "an invisible wall over the walls", -31, 8, -20, state -> state.is(Blocks.BARRIER));
    }

    private static boolean sealed(BlockState state) {
        return state.is(DofusBlockRegistry.SAND_SEAL);
    }

    private void expect(TestServerContext server, List<String> failures, String what, int x, int y, int z,
                        Predicate<BlockState> expected) {
        BlockPos pos = this.at(x, y, z);
        BlockState state = server.computeOnServer(minecraft -> minecraft.overworld().getBlockState(pos));
        check(failures, expected.test(state), String.format(Locale.ROOT, "%s (%d %d %d): %s", what, x, y, z, state));
    }

    /** The blocks of the castle that are so. */
    private int count(MinecraftServer minecraft, Predicate<BlockState> predicate) {
        ServerLevel level = minecraft.overworld();
        int count = 0;
        for (BlockPos pos : BlockPos.betweenClosed(this.at(-47, -4, -37), this.at(37, 37, 32))) {
            if (predicate.test(level.getBlockState(pos))) {
                count++;
            }
        }
        return count;
    }

    private void screenshots(ClientGameTestContext context, TestSingleplayerContext singleplayer, TestServerContext server) {
        // F1
        context.getInput().pressKey(options -> options.keyToggleGui);
        this.shoot(context, singleplayer, server, "castle_gate", -68, 7, -4, -38, 5, -4);
        this.shoot(context, singleplayer, server, "castle_courtyard", -23, 6, -1, -23, 3, -30);
        this.shoot(context, singleplayer, server, "castle_stairs", -6.5, 2.6, -22.5, 5.5, 7, -22.5);
        this.shoot(context, singleplayer, server, "castle_passage", 7, 12, -23, 30, 9, -23);
        this.shoot(context, singleplayer, server, "castle_gorge", 23, 16, 7, 22, 12, 30);
        // (the pineapple's blocks are centred on -16.5, 17.5)
        this.shoot(context, singleplayer, server, "castle_pineapple", -5, 32, 30, -16.5, 23, 17.5);
        this.shoot(context, singleplayer, server, "castle_pineapple_stairs", -14.4, 26.6, 15.7, -17, 20, 19.5);
        this.shoot(context, singleplayer, server, "castle_balcony", 0, 36, -19, 0, 25, 6);
        this.shoot(context, singleplayer, server, "castle_exit", -52, 6, 16.5, -32, 9, 16.5);
        // from far: the test client sees 5 chunks away, in the fog from 60 blocks; 8 chunks away, it never says all of
        // them are rendered in time, so a few seconds are given to them
        int distance = context.computeOnClient(client -> client.options.renderDistance().get());
        context.runOnClient(client -> client.options.renderDistance().set(8));
        this.aim(server, 30, 37, 85, -5, 16, 0);
        context.waitTicks(300);
        context.takeScreenshot("castle_sea");
        this.aim(server, 66, 36, -74, 0, 8, 0);
        context.waitTicks(200);
        context.takeScreenshot("castle_land");
        // as a player standing on the balcony sees the sea, over the rooms under it
        this.aim(server, -6, 25, 2, 8, 12, 90);
        context.waitTicks(200);
        context.takeScreenshot("castle_balcony_sea");
        context.runOnClient(client -> client.options.renderDistance().set(distance));
        context.getInput().pressKey(options -> options.keyToggleGui);
    }

    /** The player (a spectator) at x, y, z of the castle looking at tx, ty, tz, then a screenshot. */
    private void shoot(ClientGameTestContext context, TestSingleplayerContext singleplayer, TestServerContext server, String name,
                       double x, double y, double z, double tx, double ty, double tz) {
        this.aim(server, x, y, z, tx, ty, tz);
        // the castle changed whole chunks: they take a while to be built again for the view
        singleplayer.getConnection().waitForChunksRender();
        context.waitTicks(40);
        singleplayer.getConnection().waitForChunksRender();
        context.takeScreenshot(name);
    }

    private void aim(TestServerContext server, double x, double y, double z, double tx, double ty, double tz) {
        double dx = tx - x, dy = ty - y, dz = tz - z;
        double yaw = Math.toDegrees(Math.atan2(-dx, dz));
        double pitch = -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
        this.command(server, "tp @a %.2f %.2f %.2f %.1f %.1f", this.cx + x, this.cy + y, this.cz + z, yaw, pitch);
    }

    /** With the player looking west, the castle is built west of them, turned around. */
    private void turned(ClientGameTestContext context, TestSingleplayerContext singleplayer, TestServerContext server,
                        List<String> failures) {
        int px = this.cx + 300, pz = this.cz;
        this.command(server, "tp @a %d.5 %d %d.5 90 0", px, this.cy + 1, pz);
        context.waitTicks(5);
        // right away, before the chunks around are loaded: the function loads them and places it two seconds later
        server.runCommand("execute as @p at @p run function dofuscraft:chateau_ensable");
        context.waitTicks(50);
        this.placedWhole(server, failures, "turned");
        // turned around: the castle's x, z from where the player stands become -x, -z
        BlockPos moat = new BlockPos(px - (0 - ANCHOR_X), this.cy + 24, pz - (11 - ANCHOR_Z));
        BlockPos window = new BlockPos(px - (-32 - ANCHOR_X), this.cy + 9, pz - (16 - ANCHOR_Z));
        BlockState moatState = server.computeOnServer(minecraft -> minecraft.overworld().getBlockState(moat));
        BlockState windowState = server.computeOnServer(minecraft -> minecraft.overworld().getBlockState(window));
        check(failures, moatState.is(Blocks.WATER), "turned, a moat of the balcony: " + moatState);
        check(failures, windowState.isAir(), "turned, the window of the way out: " + windowState);
    }

    /** A block of the castle placed looking east (not turned). */
    private BlockPos at(int x, int y, int z) {
        return new BlockPos(this.cx + x, this.cy + y, this.cz + z);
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
}
