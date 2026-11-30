package com.dofuscraft.render.effect;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.render.hud.WorldProjection;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix3x2fStack;

import java.util.ArrayList;
import java.util.List;

/**
 * The health a mob loses, popping out of it and rising while it fades: "-12", bigger the more of its health it was.
 * A critical hit is bigger still and shakes, with the exclamation mark and the sound of the critical hits of Dofus.
 * Drawn on the HUD over the world, like the damage of Dofus.
 */
public final class DamageNumbers {
    private static final int LIFETIME = 22;
    private static final int CRITICAL_LIFETIME = 32;
    private static final int FADE_TICKS = 8;
    // pops out bigger, back to its size over these ticks
    private static final float POP_TICKS = 4;
    private static final float POP_SCALE = 1.8f;
    private static final float CRITICAL_POP_SCALE = 2.6f;
    // starts at this height of the mob (0 at its feet, 1 at the top of its hitbox), up to this many blocks higher
    private static final float START_HEIGHT = 0.6f;
    private static final float RISE = 0.8f;
    // a little to the side, at random, so that hits in a row don't hide each other
    private static final float SPREAD = 0.35f;
    // in blocks per pixel of the font, at 10 blocks from the camera (smaller closer, bigger farther, like MobLabels)
    private static final float PIXEL = 0.03f;
    private static final float SCALE_DISTANCE = 10;
    // size for the share of its maximum health lost: from a scratch to half of it or more
    private static final float MIN_SIZE = 0.8f;
    private static final float MAX_SIZE = 1.8f;
    private static final float BIG_HIT = 0.5f;
    private static final float CRITICAL_SIZE = 1.3f;

    private static final int COLOR = 0xFFFF5A3C;
    private static final int OUTLINE = 0xFF3A0A04;
    // a critical hit: the exclamation mark of Dofus next to the number (made by tools/textures/critical_hit.py), this
    // many pixels of the font high, and its size in the texture
    private static final Identifier CRITICAL_MARK = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/gui/critical_hit.png");
    private static final int MARK_WIDTH = 12;
    private static final int MARK_HEIGHT = 24;
    private static final float MARK_SIZE = 14;

    private static final List<DamageNumber> NUMBERS = new ArrayList<>();
    private static final RandomSource RANDOM = RandomSource.create();

    private static final class DamageNumber {
        private final Vec3 position;
        private final String text;
        private final float size;
        private final boolean critical;
        private final int lifetime;
        private int age;

        private DamageNumber(Vec3 position, String text, float size, boolean critical) {
            this.position = position;
            this.text = text;
            this.size = size;
            this.critical = critical;
            this.lifetime = critical ? CRITICAL_LIFETIME : LIFETIME;
        }
    }

    private DamageNumbers() {
    }

    public static void register() {
        ClientPlayNetworking.registerGlobalReceiver(DamageNumberPayload.TYPE, (payload, context) -> add(payload));
    }

    private static void add(DamageNumberPayload payload) {
        Minecraft client = Minecraft.getInstance();
        Entity mob = client.level != null ? client.level.getEntity(payload.entityId()) : null;
        if (mob == null) {
            return;
        }
        // to the side as seen from the camera
        Vec3 right = Vec3.directionFromRotation(0, client.gameRenderer.mainCamera().yRot() + 90);
        Vec3 position = mob.position()
                .add(right.scale((RANDOM.nextFloat() * 2 - 1) * SPREAD))
                .add(0, mob.getBbHeight() * START_HEIGHT, 0);
        float size = Mth.lerp(Mth.sqrt(Mth.clamp(payload.ratio() / BIG_HIT, 0, 1)), MIN_SIZE, MAX_SIZE);
        if (payload.critical()) {
            size *= CRITICAL_SIZE;
            // the effect 1062 of Dofus 3, played as the hit lands
            client.level.playLocalSound(mob.getX(), mob.getY(0.5), mob.getZ(), DofusSoundEventRegistry.CRITICAL_HIT,
                    SoundSource.PLAYERS, 1f, 1f, false);
        }
        NUMBERS.add(new DamageNumber(position, "-" + payload.points(), size, payload.critical()));
    }

    public static void tick() {
        NUMBERS.removeIf(number -> ++number.age >= number.lifetime);
    }

    public static void clear() {
        NUMBERS.clear();
    }

    /** Draws the numbers on the HUD, the last ones over the others. */
    public static void draw(GuiGraphicsExtractor graphics) {
        float partialTick = WorldProjection.partialTick();
        for (DamageNumber number : NUMBERS) {
            draw(graphics, number, number.age + partialTick);
        }
    }

    private static void draw(GuiGraphicsExtractor graphics, DamageNumber number, float age) {
        float progress = Math.min(age / number.lifetime, 1);
        float alpha = Mth.clamp((number.lifetime - age) / FADE_TICKS, 0, 1);
        if (alpha <= 0.02f) {
            return;
        }
        // rises fast then slows down
        float rise = RISE * (1 - (1 - progress) * (1 - progress));
        WorldProjection.Projected at = WorldProjection.project(number.position.add(0, rise, 0), graphics.guiWidth(), graphics.guiHeight());
        if (at == null) {
            return;
        }
        float pop = Mth.lerp(Mth.clamp(age / POP_TICKS, 0, 1), number.critical ? CRITICAL_POP_SCALE : POP_SCALE, 1);
        float scale = PIXEL * number.size * pop * Mth.clamp(at.distance() / SCALE_DISTANCE, 0.8f, 1.5f) * at.pixelsPerBlock();

        Matrix3x2fStack pose = graphics.pose();
        pose.pushMatrix();
        pose.translate(at.x(), at.y());
        pose.scale(scale, scale);
        if (number.critical && age < 10) {
            // shakes a little as it pops out
            pose.translate(Mth.sin(age * 2.7f) * 0.8f, Mth.cos(age * 3.1f) * 0.5f);
        }
        Font font = Minecraft.getInstance().font;
        int textWidth = font.width(number.text);
        float markScale = MARK_SIZE / MARK_HEIGHT;
        // the number and its exclamation mark centered together
        float width = number.critical ? textWidth + 1 + MARK_WIDTH * markScale : textWidth;
        pose.translate(-width / 2f, -4);
        int outline = ARGB.multiplyAlpha(OUTLINE, alpha);
        for (int[] offset : OUTLINE_OFFSETS) {
            graphics.text(font, number.text, offset[0], offset[1], outline, false);
        }
        graphics.text(font, number.text, 0, 0, ARGB.multiplyAlpha(COLOR, alpha), false);
        if (number.critical) {
            // as high as the number twice, centered on it
            pose.translate(textWidth + 1, 3.5f - MARK_SIZE / 2);
            pose.scale(markScale, markScale);
            graphics.blit(RenderPipelines.GUI_TEXTURED, CRITICAL_MARK, 0, 0, 0, 0, MARK_WIDTH, MARK_HEIGHT, MARK_WIDTH, MARK_HEIGHT,
                    ARGB.white(alpha));
        }
        pose.popMatrix();
    }

    // the outline: the text drawn around it, under it
    private static final int[][] OUTLINE_OFFSETS = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {-1, 1}, {1, -1}, {-1, -1}};
}
