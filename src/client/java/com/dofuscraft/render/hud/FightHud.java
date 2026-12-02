package com.dofuscraft.render.hud;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.resources.Identifier;

/**
 * The fight mode of the player (see Fights) on its HUD: the crossed swords of Dofus at the left of its health and
 * action points while in a fight, and the jingle of Dofus as it gets into one. Not the jingle again when it was in a
 * fight a moment ago, e.g. caught again by a mob it was running away from.
 */
public final class FightHud {
    private static final Identifier ELEMENT = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "fight");
    // crossedSwordsShadowOutline of Dofus 3, its icon for "in fight": white with a dark outline, seen on any background
    private static final Identifier ICON = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/gui/fight.png");
    private static final int TEXTURE = 64;
    // as high as the health bar and the bar of action points together, at their left
    private static final int SIZE = 15;
    private static final int BOTTOM = 24;
    private static final int GAP = 3;
    private static final int BARS_WIDTH = 182;

    // client ticks since the player was last in a fight, counted up to just over BLOW_TICKS: a first fight has its
    // jingle too
    private static int ticksOutOfFight = Fights.BLOW_TICKS + 1;

    private FightHud() {
    }

    public static void register() {
        HudElementRegistry.attachElementAfter(VanillaHudElements.INFO_BAR, ELEMENT, (graphics, deltaTracker) -> draw(graphics));
    }

    public static void tick(Minecraft client) {
        LocalPlayer player = client.player;
        if (player != null && Fights.isInFight(player)) {
            if (ticksOutOfFight > Fights.BLOW_TICKS) {
                client.getSoundManager().play(SimpleSoundInstance.forUI(DofusSoundEventRegistry.FIGHT_START, 1f, 1f));
            }
            ticksOutOfFight = 0;
        } else if (ticksOutOfFight <= Fights.BLOW_TICKS) {
            ticksOutOfFight++;
        }
    }

    private static void draw(GuiGraphicsExtractor graphics) {
        LocalPlayer player = Minecraft.getInstance().player;
        if (player == null || !Fights.isInFight(player)) {
            return;
        }
        int x = (graphics.guiWidth() - BARS_WIDTH) / 2 - GAP - SIZE;
        int y = graphics.guiHeight() - BOTTOM - SIZE;
        graphics.blit(RenderPipelines.GUI_TEXTURED, ICON, x, y, 0, 0, SIZE, SIZE, TEXTURE, TEXTURE, TEXTURE, TEXTURE);
    }
}
