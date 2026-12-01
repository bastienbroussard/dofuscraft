package com.dofuscraft.test;

import com.dofuscraft.Characteristic;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.mixin.client.ContainerScreenAccessor;
import com.dofuscraft.render.screen.CharacteristicsPanel;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.client.gui.screens.DeathScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;

/**
 * A click on a "+" of the characteristics panel buys a point of its characteristic with the capital: with the left
 * button of SDL (1, where GLFW had 0), after opening the inventory with its key, and again after a death.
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
            // the level 6: 25 points of capital
            server.runCommand("xp add @a 7500");
            context.waitTicks(10);

            openInventory(context);
            context.takeScreenshot("characteristics_panel");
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
        double[] gui = context.computeOnClient(client -> {
            ContainerScreenAccessor screen = (ContainerScreenAccessor) client.gui.screen();
            int left = screen.dofuscraft$getLeftPos() - 4 - CharacteristicsPanel.WIDTH;
            return new double[]{left + 47 + 3.5, screen.dofuscraft$getTopPos() + 21 + row * 11 + 1 + 1 + 3.5};
        });
        int scale = context.computeOnClient(client -> client.getWindow().getGuiScale());
        context.getInput().setCursorPos(gui[0] * scale, gui[1] * scale);
        context.waitTick();
        context.getInput().pressMouse(InputConstants.MOUSE_BUTTON_LEFT);
        context.waitTicks(10);
        int after = base(server, characteristic);
        LOGGER.info("[test] {}: capital {}, + at {} {} (scale {}), base {} -> {}", characteristic.getName(), capital, gui[0], gui[1],
                scale, before, after);
        if (after != before + 1) {
            failures.add("a click on the + of " + characteristic.getName() + " bought " + (after - before) + " points");
        }
    }

    private static int base(TestServerContext server, Characteristic characteristic) {
        return server.computeOnServer(minecraft -> PlayerLevel.getBase(minecraft.getPlayerList().getPlayers().getFirst(), characteristic));
    }
}
