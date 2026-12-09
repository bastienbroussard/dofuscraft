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
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix3x2fStack;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * What a mob or another player loses, popping out of it and rising while it fades, like in Dofus: its health, "-12" in
 * red, bigger the more of its health it was, and its action and movement points taken off by a spell, "-2 PA" in blue
 * and "-2 PM" in green. A critical hit is bigger still and shakes, with the exclamation mark and the sound of the
 * critical hits of Dofus. The numbers of an entity pop out one after the other, not to hide each other: the damage of
 * the Flèche Cinglante, then the movement points it took off. Never above the player itself. Drawn on the HUD over the
 * world, like the damage of Dofus.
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

    // the next number of an entity pops out this many ticks after the last one
    private static final int STAGGER = 8;
    // the points lost, all as big
    private static final float POINTS_SIZE = 1.1f;

    private static final int COLOR = 0xFFFF5A3C;
    private static final int OUTLINE = 0xFF3A0A04;
    // the colors of the points in the HUD, see PointsHud
    private static final int ACTION_POINTS_COLOR = 0xFF4FB0FF;
    private static final int ACTION_POINTS_OUTLINE = 0xFF0A2440;
    private static final int MOVEMENT_POINTS_COLOR = 0xFF6ED048;
    private static final int MOVEMENT_POINTS_OUTLINE = 0xFF10330A;
    // a critical hit: the exclamation mark of Dofus next to the number (made by tools/textures/critical_hit.py), this
    // many pixels of the font high, and its size in the texture
    private static final Identifier CRITICAL_MARK = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/gui/critical_hit.png");
    private static final int MARK_WIDTH = 12;
    private static final int MARK_HEIGHT = 24;
    private static final float MARK_SIZE = 14;

    private static final List<DamageNumber> NUMBERS = new ArrayList<>();
    // the tick from which the next number of an entity can pop out, by its id
    private static final Map<Integer, Integer> NEXT_START = new HashMap<>();
    private static final RandomSource RANDOM = RandomSource.create();
    private static int ticks;

    private static final class DamageNumber {
        private final int entityId;
        private Vec3 position;
        private final String text;
        private final float size;
        private final boolean critical;
        private final int color;
        private final int outline;
        private final int lifetime;
        // the scale of its entity: a tiny one (see Miniature) has its numbers as small, rising as little
        private final float world;
        // negative while it waits for the one before it
        private int age;

        private DamageNumber(int entityId, float world, Vec3 position, String text, float size, boolean critical, int color, int outline,
                             int age) {
            this.entityId = entityId;
            this.world = world;
            this.position = position;
            this.text = text;
            this.size = size;
            this.critical = critical;
            this.color = color;
            this.outline = outline;
            this.lifetime = critical ? CRITICAL_LIFETIME : LIFETIME;
            this.age = age;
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
        if (mob == null || mob == client.player) {
            return;
        }
        String text;
        float size;
        int color;
        int outline;
        switch (payload.kind()) {
            case ACTION_POINTS -> {
                text = Component.translatable("dofuscraft.points_lost.action_points", payload.points()).getString();
                size = POINTS_SIZE;
                color = ACTION_POINTS_COLOR;
                outline = ACTION_POINTS_OUTLINE;
            }
            case MOVEMENT_POINTS -> {
                text = Component.translatable("dofuscraft.points_lost.movement_points", payload.points()).getString();
                size = POINTS_SIZE;
                color = MOVEMENT_POINTS_COLOR;
                outline = MOVEMENT_POINTS_OUTLINE;
            }
            default -> {
                text = "-" + payload.points();
                size = Mth.lerp(Mth.sqrt(Mth.clamp(payload.ratio() / BIG_HIT, 0, 1)), MIN_SIZE, MAX_SIZE);
                color = COLOR;
                outline = OUTLINE;
            }
        }
        if (payload.critical()) {
            size *= CRITICAL_SIZE;
            // the effect 1062 of Dofus 3, played as the hit lands
            client.level.playLocalSound(mob.getX(), mob.getY(0.5), mob.getZ(), DofusSoundEventRegistry.CRITICAL_HIT,
                    SoundSource.PLAYERS, 1f, 1f, false);
        }
        // after the last number of the entity
        int start = Math.max(ticks, NEXT_START.getOrDefault(mob.getId(), ticks));
        NEXT_START.put(mob.getId(), start + STAGGER);
        NUMBERS.add(new DamageNumber(mob.getId(), scaleOf(mob), position(client, mob), text, size, payload.critical(), color, outline,
                ticks - start));
    }

    /** Where a number of the entity pops out: a little above its middle, to the side as seen from the camera. */
    private static Vec3 position(Minecraft client, Entity mob) {
        Vec3 right = Vec3.directionFromRotation(0, client.gameRenderer.mainCamera().yRot() + 90);
        return mob.position()
                .add(right.scale((RANDOM.nextFloat() * 2 - 1) * SPREAD * scaleOf(mob)))
                .add(0, mob.getBbHeight() * START_HEIGHT, 0);
    }

    private static float scaleOf(Entity mob) {
        return mob instanceof LivingEntity living ? Math.max(living.getScale(), 0.01f) : 1;
    }

    public static void tick() {
        ticks++;
        Minecraft client = Minecraft.getInstance();
        NUMBERS.removeIf(number -> {
            if (++number.age == 0 && client.level != null) {
                // its turn: where the entity is now if it is still there, as high as it was hit (not where the hit
                // knocked it up)
                Entity mob = client.level.getEntity(number.entityId);
                if (mob != null) {
                    Vec3 now = position(client, mob);
                    number.position = new Vec3(now.x, number.position.y, now.z);
                }
            }
            return number.age >= number.lifetime;
        });
        NEXT_START.values().removeIf(start -> start <= ticks);
    }

    public static void clear() {
        NUMBERS.clear();
        NEXT_START.clear();
    }

    /** The texts of the numbers shown now, the first ones first: for the tests. */
    public static List<String> shown() {
        return NUMBERS.stream().filter(number -> number.age >= 0).map(number -> number.text).toList();
    }

    /** Draws the numbers on the HUD, the last ones over the others. */
    public static void draw(GuiGraphicsExtractor graphics) {
        float partialTick = WorldProjection.partialTick();
        for (DamageNumber number : NUMBERS) {
            if (number.age >= 0) {
                draw(graphics, number, number.age + partialTick);
            }
        }
    }

    private static void draw(GuiGraphicsExtractor graphics, DamageNumber number, float age) {
        float progress = Math.min(age / number.lifetime, 1);
        float alpha = Mth.clamp((number.lifetime - age) / FADE_TICKS, 0, 1);
        if (alpha <= 0.02f) {
            return;
        }
        // rises fast then slows down
        float rise = RISE * number.world * (1 - (1 - progress) * (1 - progress));
        WorldProjection.Projected at = WorldProjection.project(number.position.add(0, rise, 0), graphics.guiWidth(), graphics.guiHeight());
        if (at == null) {
            return;
        }
        float pop = Mth.lerp(Mth.clamp(age / POP_TICKS, 0, 1), number.critical ? CRITICAL_POP_SCALE : POP_SCALE, 1);
        float scale = PIXEL * number.world * number.size * pop * Mth.clamp(at.distance() / number.world / SCALE_DISTANCE, 0.8f, 1.5f)
                * at.pixelsPerBlock();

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
        int outline = ARGB.multiplyAlpha(number.outline, alpha);
        for (int[] offset : OUTLINE_OFFSETS) {
            graphics.text(font, number.text, offset[0], offset[1], outline, false);
        }
        graphics.text(font, number.text, 0, 0, ARGB.multiplyAlpha(number.color, alpha), false);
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
