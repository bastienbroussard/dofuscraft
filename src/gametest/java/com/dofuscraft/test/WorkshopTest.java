package com.dofuscraft.test;

import com.dofuscraft.mixin.client.ContainerScreenAccessor;
import com.dofuscraft.registry.DofusBlockRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.render.screen.WorkshopScreen;
import com.dofuscraft.workshop.WorkshopBlock;
import com.dofuscraft.workshop.WorkshopRecipe;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;

/**
 * The workshops of the jobs: their recipes reach the client, a real right click on the sewing machine opens its
 * screen, and real clicks on its buttons make gobball cloth from the inventory, once then as many times as it can.
 * The gobball set is assembled at the crafting table. Screenshots of the three workshops and of the screen.
 */
public class WorkshopTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    private static final List<WorkshopBlock> WORKSHOPS = List.of(DofusBlockRegistry.SEWING_MACHINE,
            DofusBlockRegistry.SHOEMAKER_WORKBENCH, DofusBlockRegistry.JEWELLER_WORKBENCH);

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        context.getInput().resizeWindow(1920, 1017);
        context.waitTicks(2);
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();

            // a flat ground east of the player, the three workshops on it facing them (west), the sewing machine ahead
            BlockPos origin = server.computeOnServer(minecraft -> {
                ServerLevel level = minecraft.overworld();
                ServerPlayer player = player(minecraft);
                player.setGameMode(GameType.CREATIVE);
                BlockPos at = player.blockPosition();
                for (BlockPos pos : BlockPos.betweenClosed(at.offset(-1, -1, -5), at.offset(9, 8, 5))) {
                    level.setBlock(pos, pos.getY() < at.getY() ? Blocks.GRASS_BLOCK.defaultBlockState()
                            : Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
                for (int i = 0; i < WORKSHOPS.size(); i++) {
                    level.setBlock(at.offset(4, 0, i == 0 ? 0 : i == 1 ? -2 : 2), WORKSHOPS.get(i).defaultBlockState()
                            .setValue(HorizontalDirectionalBlock.FACING, Direction.WEST), Block.UPDATE_ALL);
                }
                player.getInventory().clearContent();
                player.getInventory().add(new ItemStack(DofusItemRegistry.GOBBALL_WAR_CHIEF_WOOL, 5));
                player.getInventory().add(new ItemStack(DofusBlockRegistry.NETTLE, 4));
                return at;
            });

            // the recipes, on both sides
            for (WorkshopBlock workshop : WORKSHOPS) {
                int onServer = server.computeOnServer(minecraft -> WorkshopRecipe.of(minecraft.registryAccess(), workshop).size());
                int onClient = context.computeOnClient(client -> WorkshopRecipe.of(client.level.registryAccess(), workshop).size());
                LOGGER.info("[test] {}: {} recipes on the server, {} on the client", workshop, onServer, onClient);
                if (onServer == 0 || onClient != onServer) {
                    failures.add(workshop + " has " + onServer + " recipes on the server and " + onClient + " on the client");
                }
            }
            // the gobball set at the crafting table
            for (String piece : List.of("hat", "cape", "amulet", "ring", "belt", "boots")) {
                Identifier id = Identifier.fromNamespaceAndPath("dofuscraft", "gobball_" + piece);
                boolean found = server.computeOnServer(minecraft -> minecraft.getRecipeManager()
                        .byKey(ResourceKey.create(Registries.RECIPE, id)).isPresent());
                if (!found) {
                    failures.add("no recipe " + id);
                }
            }

            // the three workshops, seen from a step back
            server.runCommand("tp @p " + (origin.getX() + 0.5) + " " + (origin.getY() + 1) + " " + (origin.getZ() + 0.5) + " -90 25");
            context.waitTicks(20);
            singleplayer.getConnection().waitForChunksRender();
            context.takeScreenshot("workshops");

            // a right click on the sewing machine, 4 blocks ahead (the middle of its block at the height of the eyes)
            server.runCommand("tp @p " + (origin.getX() + 0.5) + " " + origin.getY() + " " + (origin.getZ() + 0.5) + " -90 15");
            context.waitTicks(10);
            context.getInput().pressKey(options -> options.keyUse);
            context.waitForScreen(WorkshopScreen.class);
            context.waitTicks(5);
            context.takeScreenshot("workshop_screen");

            // "Craft": 2 wool and 2 nettles of the 5 and 4 give 4 cloth
            clickButton(context, 116 + 26, 58 + 7);
            check(server, failures, "craft once", 4, 3, 2);
            // "All": the one more time the rest allows
            clickButton(context, 116 + 26, 75 + 7);
            check(server, failures, "craft all", 8, 1, 0);
            context.takeScreenshot("workshop_screen_crafted");
            context.getInput().pressKey(InputConstants.KEY_ESCAPE);
            context.waitForScreen(null);
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("\n", failures));
        }
    }

    /** A real click of the mouse there in the screen, from its top left corner. */
    private static void clickButton(ClientGameTestContext context, int x, int y) {
        double[] gui = context.computeOnClient(client -> {
            ContainerScreenAccessor screen = (ContainerScreenAccessor) client.gui.screen();
            return new double[]{screen.dofuscraft$getLeftPos() + x, screen.dofuscraft$getTopPos() + y};
        });
        int scale = context.computeOnClient(client -> client.getWindow().getGuiScale());
        context.getInput().setCursorPos(gui[0] * scale, gui[1] * scale);
        context.waitTick();
        context.getInput().pressMouse(InputConstants.MOUSE_BUTTON_LEFT);
        context.waitTicks(10);
    }

    private static void check(TestServerContext server, List<String> failures, String what, int cloth, int wool, int nettles) {
        int[] counts = server.computeOnServer(minecraft -> new int[]{
                count(minecraft, DofusItemRegistry.GOBBALL_CLOTH),
                count(minecraft, DofusItemRegistry.GOBBALL_WAR_CHIEF_WOOL),
                count(minecraft, DofusBlockRegistry.NETTLE.asItem())});
        LOGGER.info("[test] {}: {} cloth, {} wool, {} nettles", what, counts[0], counts[1], counts[2]);
        if (counts[0] != cloth || counts[1] != wool || counts[2] != nettles) {
            failures.add(what + " left " + counts[0] + " cloth, " + counts[1] + " wool, " + counts[2]
                    + " nettles, not " + cloth + ", " + wool + ", " + nettles);
        }
    }

    private static int count(MinecraftServer minecraft, Item item) {
        return player(minecraft).getInventory().countItem(item);
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }
}
