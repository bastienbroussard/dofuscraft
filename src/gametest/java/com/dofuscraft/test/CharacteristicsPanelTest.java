package com.dofuscraft.test;

import com.dofuscraft.Characteristic;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.mixin.client.ContainerScreenAccessor;
import com.dofuscraft.registry.DofusWoodRegistry;
import com.dofuscraft.render.screen.CharacteristicsPanel;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.client.gui.screens.DeathScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;

/**
 * A click on a "+" of the characteristics panel buys a point of its characteristic with the capital: with the left
 * button of SDL (1, where GLFW had 0), after opening the inventory with its key, and again after a death. A click on
 * the reset below them gives back all the capital spent. The crafting grid of the inventory makes things: a click on
 * its result takes them.
 */
public class CharacteristicsPanelTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        // a maximized window on a 1920 x 1080 screen: room for the panel at the left of the inventory
        context.getInput().resizeWindow(1920, 1017);
        context.waitTicks(2);
        try (TestSingleplayerContext singleplayer = context.worldBuilder().create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("gamemode survival @a");
            // the level 7: 30 points of capital
            server.runCommand("xp add @a 7500");
            context.waitTicks(10);

            openInventory(context);
            context.takeScreenshot("characteristics_panel");
            // the reduction of the action points, the first cell of the last row at the right: 23 of wisdom and 2 of
            // equipment, 4 in all
            server.runCommand("attribute @p dofuscraft:wisdom base set 23");
            server.runCommand("attribute @p dofuscraft:ap_reduction base set 2");
            context.waitTicks(5);
            moveTo(context, 56 + 4, CharacteristicsPanel.BLOCKS_Y + 6 * CharacteristicsPanel.ROW + 1 + 1);
            context.takeScreenshot("characteristics_reduction");
            server.runCommand("attribute @p dofuscraft:wisdom base set 0");
            server.runCommand("attribute @p dofuscraft:ap_reduction base set 0");
            click(context, server, failures, Characteristic.VITALITY, 0);
            click(context, server, failures, Characteristic.WISDOM, 5);
            click(context, server, failures, Characteristic.STRENGTH, 1);
            context.getInput().pressKey(InputConstants.KEY_ESCAPE);
            context.waitTicks(5);

            // after a death, on the new player
            server.runCommand("kill @a");
            context.waitForScreen(DeathScreen.class);
            context.waitTicks(25);
            context.clickScreenButton("deathScreen.respawn");
            context.waitForScreen(null);
            context.waitTicks(10);
            openInventory(context);
            click(context, server, failures, Characteristic.AGILITY, 4);

            // the reset under the "+": every point bought taken back, all their capital given back
            int spent = server.computeOnServer(minecraft -> PlayerLevel.spentCapital(player(minecraft)));
            int capital = server.computeOnServer(minecraft -> PlayerLevel.capital(player(minecraft)));
            moveTo(context, CharacteristicsPanel.RESET_Y);
            context.takeScreenshot("characteristics_reset");
            context.getInput().pressMouse(InputConstants.MOUSE_BUTTON_LEFT);
            context.waitTicks(10);
            int spentAfter = server.computeOnServer(minecraft -> PlayerLevel.spentCapital(player(minecraft)));
            int capitalAfter = server.computeOnServer(minecraft -> PlayerLevel.capital(player(minecraft)));
            LOGGER.info("[test] reset: capital spent {} -> {}, capital {} -> {}", spent, spentAfter, capital, capitalAfter);
            if (spent == 0 || spentAfter != 0 || capitalAfter != capital + spent) {
                failures.add("the reset left " + spentAfter + " of the " + spent + " points of capital spent, capital " + capital + " -> " + capitalAfter);
            }

            // the crafting grid of the inventory: a log of ash in it, its 4 planks taken from the result with a click
            server.runOnServer(minecraft -> player(minecraft).inventoryMenu.getSlot(InventoryMenu.CRAFT_SLOT_START)
                    .set(new ItemStack(DofusWoodRegistry.ASH.log)));
            context.waitTicks(5);
            context.takeScreenshot("inventory_crafting");
            moveToSlot(context, InventoryMenu.RESULT_SLOT);
            context.getInput().pressMouse(InputConstants.MOUSE_BUTTON_LEFT);
            context.waitTicks(5);
            ItemStack carried = server.computeOnServer(minecraft -> player(minecraft).inventoryMenu.getCarried().copy());
            LOGGER.info("[test] crafting in the inventory: {}", carried);
            if (!carried.is(DofusWoodRegistry.ASH.planks.asItem()) || carried.getCount() != 4) {
                failures.add("the crafting grid of the inventory gave " + carried + ", not 4 planks of ash");
            }
            context.getInput().pressKey(InputConstants.KEY_ESCAPE);
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("; ", failures));
        }
    }

    /** With the key, like a player. */
    private static void openInventory(ClientGameTestContext context) {
        context.getInput().pressKey(options -> options.keyInventory);
        context.waitForScreen(InventoryScreen.class);
        context.waitTicks(5);
    }

    /** A real click of the mouse on the "+" of a main characteristic, on this row of the panel. */
    private static void click(ClientGameTestContext context, TestServerContext server, List<String> failures,
                              Characteristic characteristic, int row) {
        int before = base(server, characteristic);
        int capital = context.computeOnClient(client -> PlayerLevel.capital(client.player));
        moveTo(context, CharacteristicsPanel.BLOCKS_Y + row * CharacteristicsPanel.ROW + 1 + 1);
        context.getInput().pressMouse(InputConstants.MOUSE_BUTTON_LEFT);
        context.waitTicks(10);
        int after = base(server, characteristic);
        LOGGER.info("[test] {}: capital {}, base {} -> {}", characteristic.getName(), capital, before, after);
        if (after != before + 1) {
            failures.add("a click on the + of " + characteristic.getName() + " bought " + (after - before) + " points");
        }
    }

    /** The mouse on the middle of the button of the column of "+" this far below the top of the panel. */
    private static void moveTo(ClientGameTestContext context, int y) {
        moveTo(context, 47 + 3.5, y + 3.5);
    }

    /** The mouse there in the panel, from its top left corner. */
    private static void moveTo(ClientGameTestContext context, double x, double y) {
        double[] gui = context.computeOnClient(client -> {
            ContainerScreenAccessor screen = (ContainerScreenAccessor) client.gui.screen();
            int left = screen.dofuscraft$getLeftPos() - 4 - CharacteristicsPanel.WIDTH;
            return new double[]{left + x, screen.dofuscraft$getTopPos() + y};
        });
        int scale = context.computeOnClient(client -> client.getWindow().getGuiScale());
        context.getInput().setCursorPos(gui[0] * scale, gui[1] * scale);
        context.waitTick();
    }

    /** The mouse on the middle of a slot of the inventory. */
    private static void moveToSlot(ClientGameTestContext context, int index) {
        double[] gui = context.computeOnClient(client -> {
            ContainerScreenAccessor screen = (ContainerScreenAccessor) client.gui.screen();
            Slot slot = client.player.inventoryMenu.getSlot(index);
            return new double[]{screen.dofuscraft$getLeftPos() + slot.x + 8, screen.dofuscraft$getTopPos() + slot.y + 8};
        });
        int scale = context.computeOnClient(client -> client.getWindow().getGuiScale());
        context.getInput().setCursorPos(gui[0] * scale, gui[1] * scale);
        context.waitTick();
    }

    private static int base(TestServerContext server, Characteristic characteristic) {
        return server.computeOnServer(minecraft -> PlayerLevel.getBase(player(minecraft), characteristic));
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }
}
