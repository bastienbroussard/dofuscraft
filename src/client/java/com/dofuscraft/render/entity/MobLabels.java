package com.dofuscraft.render.entity;

import com.dofuscraft.entity.BombEntity;
import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.render.hud.StatesHud;
import com.dofuscraft.render.hud.WorldProjection;
import com.dofuscraft.spell.CreatureStates;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.network.chat.Component;
import net.minecraft.util.ARGB;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityAttachment;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix3x2fStack;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * The name and health of the Dofus mobs above them (and of the bombs of the Rogue, with their Combo), on the HUD: a bar with the number of health points on it. Shown
 * for the mob looked at (like Cobblemon does for its Pokémon), for a moment after, and for the ones just hurt, to
 * follow a fight, and as long as a state of Dofus lasts on it: the icons of its states are in a row above its name (see
 * CreatureStates), in the order it got them, each in a small tile like the ones of the player, red for the ones which harm
 * it and green for the ones which help it, emptying with the time left (StatesHud). The bosses only have these icons:
 * their name and health are in a bar at the top of the screen, see DofusMobEntity#isBoss.
 */
public final class MobLabels {
    // looked at from this far, in blocks, through nothing solid
    private static final double LOOK_DISTANCE = 32;
    // hurt farther than this from the camera, or out of its sight: no label
    private static final double HURT_DISTANCE = 32;
    // still shown this long once not looked at anymore, and after being hurt, in ticks
    private static final int LINGER_TICKS = 30;
    private static final int HURT_TICKS = 60;
    // fades in and out over this many ticks
    private static final int FADE_TICKS = 4;
    // the part of the bar just lost stays a moment, then shrinks to the health left
    private static final int TRAIL_DELAY_TICKS = 10;
    private static final float TRAIL_SHRINK = 0.15f;

    // in pixels of the font, 9 high, each as big as 0.025 block like the name tags (bigger from afar, see SCALE_DISTANCE)
    private static final float PIXEL = 0.025f;
    // the label has that size at this distance in blocks, smaller closer and bigger farther, within these limits
    private static final float SCALE_DISTANCE = 10;
    private static final float MIN_SCALE = 0.8f;
    private static final float MAX_SCALE = 1.5f;
    private static final float BAR_HALF_WIDTH = 24;
    private static final int BAR_TOP = 0;
    private static final int BAR_BOTTOM = 10;
    private static final int NAME_Y = -11;
    // the tiles of the states, this big, in a row above the name
    private static final int STATE_SIZE = 16;
    private static final int STATE_GAP = 1;
    private static final int STATES_Y = NAME_Y - 2 - STATE_SIZE;
    // of a boss, without a name nor a bar under them
    private static final int BOSS_STATES_Y = BAR_BOTTOM - STATE_SIZE;

    private static final int TEXT = 0xFFFFFFFF;
    private static final int FRAME = 0x99000000;
    private static final int NAME_BACKGROUND = 0x66000000;
    private static final int EMPTY = 0xCC2A0E0E;
    private static final int TRAIL = 0xE6FFE7A6;
    private static final int FULL = 0xFF5CC23A;
    private static final int HALF = 0xFFE8C62A;
    private static final int LOW = 0xFFD63A2A;

    private static final Map<LivingEntity, State> STATES = new WeakHashMap<>();

    private MobLabels() {
    }

    public static void tick(Minecraft client) {
        if (client.level == null || client.getCameraEntity() == null) {
            STATES.clear();
            return;
        }
        if (client.isPaused()) {
            return;
        }
        Entity camera = client.getCameraEntity();
        LivingEntity lookedAt = findLookedAt(camera);
        for (Entity entity : client.level.entitiesForRendering()) {
            if (!(entity instanceof LivingEntity mob) || !isLabeled(mob) && !isBoss(mob)) {
                continue;
            }
            int show = mob == lookedAt || hasStatesInSight(mob, camera) ? LINGER_TICKS
                    : isHurtInSight(mob, camera) && isLabeled(mob) ? HURT_TICKS : 0;
            State state = STATES.get(mob);
            if (state == null) {
                if (show == 0) {
                    continue;
                }
                state = new State(mob.getHealth());
                STATES.put(mob, state);
            }
            state.tick(mob, show);
        }
        STATES.entrySet().removeIf(entry -> entry.getKey().isRemoved() || entry.getValue().isOver());
    }

    private static float world(LivingEntity mob) {
        return Math.max(mob.getScale(), 0.01f);
    }

    /** The Dofus mob under the crosshair, the way Minecraft picks the entity looked at, but from farther. */
    private static @Nullable LivingEntity findLookedAt(Entity camera) {
        Vec3 from = camera.getEyePosition();
        Vec3 look = camera.getViewVector(1);
        double distance = LOOK_DISTANCE;
        HitResult block = camera.pick(distance, 1, false);
        if (block.getType() != HitResult.Type.MISS) {
            distance = block.getLocation().distanceTo(from);
        }
        Vec3 to = from.add(look.scale(distance));
        AABB area = camera.getBoundingBox().expandTowards(look.scale(distance)).inflate(1);
        EntityHitResult hit = ProjectileUtil.getEntityHitResult(camera, from, to, area,
                entity -> entity instanceof LivingEntity mob && isLabeled(mob) && !entity.isInvisible(), distance * distance);
        return hit != null ? (LivingEntity) hit.getEntity() : null;
    }

    // the Dofus mobs but the bosses (their bar at the top of the screen instead), the bombs of the Rogue
    private static boolean isLabeled(LivingEntity entity) {
        return entity instanceof DofusMobEntity mob && !mob.isBoss() || entity instanceof BombEntity;
    }

    private static boolean isBoss(LivingEntity entity) {
        return entity instanceof DofusMobEntity mob && mob.isBoss();
    }

    // a mob with its level, like in Dofus; a bomb with its Combo
    private static Component labelOf(LivingEntity entity) {
        if (entity instanceof DofusMobEntity mob && mob.getDofusLevel() > 0) {
            return Component.translatable("dofuscraft.mob.name_level", mob.getName(), mob.getDofusLevel());
        }
        if (entity instanceof BombEntity bomb) {
            return Component.translatable("dofuscraft.bomb.name_combo", bomb.getName(), roman(bomb.getCombo()));
        }
        return entity.getName();
    }

    private static String roman(int number) {
        String[] numerals = {"X", "IX", "V", "IV", "I"};
        int[] values = {10, 9, 5, 4, 1};
        StringBuilder text = new StringBuilder();
        for (int i = 0; i < values.length; i++) {
            while (number >= values[i]) {
                text.append(numerals[i]);
                number -= values[i];
            }
        }
        return text.toString();
    }

    private static boolean hasStatesInSight(LivingEntity mob, Entity camera) {
        return !CreatureStates.of(mob).isEmpty() && isInSight(mob, camera);
    }

    private static boolean isHurtInSight(LivingEntity mob, Entity camera) {
        return mob.hurtTime > 0 && isInSight(mob, camera);
    }

    private static boolean isInSight(LivingEntity mob, Entity camera) {
        return mob.distanceToSqr(camera) < HURT_DISTANCE * HURT_DISTANCE
                && (!(camera instanceof LivingEntity viewer) || viewer.hasLineOfSight(mob));
    }

    /** Draws the labels on the HUD, the closest ones over the others. */
    public static void draw(GuiGraphicsExtractor graphics) {
        if (STATES.isEmpty()) {
            return;
        }
        float partialTick = WorldProjection.partialTick();
        record Label(LivingEntity mob, State state, float alpha, WorldProjection.Projected at) {
        }
        List<Label> labels = new ArrayList<>();
        STATES.forEach((mob, state) -> {
            float alpha = Mth.lerp(partialTick, state.previousFade, state.fade);
            if (alpha <= 0.02f || mob.isInvisible()) {
                return;
            }
            Vec3 attachment = mob.getAttachments().getNullable(EntityAttachment.NAME_TAG, 0, mob.getYRot(partialTick));
            Vec3 anchor = mob.getPosition(partialTick).add(attachment != null ? attachment : new Vec3(0, mob.getBbHeight(), 0))
                    .add(0, 0.5 * world(mob), 0);
            WorldProjection.Projected at = WorldProjection.project(anchor, graphics.guiWidth(), graphics.guiHeight());
            if (at != null) {
                labels.add(new Label(mob, state, alpha, at));
            }
        });
        labels.sort(Comparator.comparingDouble(label -> -label.at().distance()));
        for (Label label : labels) {
            draw(graphics, label.mob(), label.state(), label.alpha(), label.at(), partialTick);
            // the next one over this one, its text too
            graphics.nextStratum();
        }
    }

    private static void draw(GuiGraphicsExtractor graphics, LivingEntity mob, State state, float alpha, WorldProjection.Projected at,
                             float partialTick) {
        Font font = Minecraft.getInstance().font;
        // at the size of its mob: the label of a tiny one (see Miniature) as small, seen by a player as tiny like a normal one
        float world = world(mob);
        float scale = PIXEL * world * Mth.clamp(at.distance() / world / SCALE_DISTANCE, MIN_SCALE, MAX_SCALE) * at.pixelsPerBlock();
        Matrix3x2fStack pose = graphics.pose();
        pose.pushMatrix();
        pose.translate(at.x(), at.y());
        pose.scale(scale, scale);
        if (isBoss(mob)) {
            states(graphics, mob, BOSS_STATES_Y, alpha, partialTick);
            pose.popMatrix();
            return;
        }
        states(graphics, mob, STATES_Y, alpha, partialTick);

        Component label = labelOf(mob);
        FormattedCharSequence name = label.getVisualOrderText();
        int nameWidth = font.width(name);
        pose.pushMatrix();
        pose.translate(-nameWidth / 2f, NAME_Y);
        graphics.fill(-1, -1, nameWidth + 1, 9, fade(NAME_BACKGROUND, alpha));
        graphics.text(font, name, 0, 0, fade(TEXT, alpha), false);
        pose.popMatrix();

        float max = Math.max(mob.getMaxHealth(), 1);
        float health = mob.getHealth();
        float ratio = Mth.clamp(health / max, 0, 1);
        float trailRatio = Mth.clamp(Mth.lerp(partialTick, state.previousTrail, state.trail) / max, ratio, 1);
        float left = -BAR_HALF_WIDTH;
        float width = 2 * BAR_HALF_WIDTH;
        graphics.fill((int) left - 1, BAR_TOP, (int) (left + width) + 1, BAR_BOTTOM, fade(FRAME, alpha));
        fill(graphics, left, width, fade(EMPTY, alpha));
        if (trailRatio > ratio) {
            fill(graphics, left + width * ratio, width * (trailRatio - ratio), fade(TRAIL, alpha));
        }
        if (ratio > 0) {
            fill(graphics, left, width * ratio, fade(barColor(ratio), alpha));
        }
        // the health points on the bar, rounded up: a mob with 0.5 left isn't dead
        String points = Mth.ceil(health) + " / " + Mth.ceil(max);
        pose.pushMatrix();
        pose.translate(-font.width(points) / 2f, BAR_TOP + 1.5f);
        graphics.text(font, points, 0, 0, fade(TEXT, alpha), true);
        pose.popMatrix();
        pose.popMatrix();
    }

    /** The tiles of the states of the mob, in a row centered above it. */
    private static void states(GuiGraphicsExtractor graphics, LivingEntity mob, int y, float alpha, float partialTick) {
        List<CreatureStates.State> states = CreatureStates.of(mob);
        float x = -(states.size() * (STATE_SIZE + STATE_GAP) - STATE_GAP) / 2f;
        float scale = (float) STATE_SIZE / StatesHud.FRAME;
        Matrix3x2fStack pose = graphics.pose();
        for (CreatureStates.State state : states) {
            pose.pushMatrix();
            pose.translate(x, y);
            pose.scale(scale, scale);
            StatesHud.icon(graphics, state.effect(), 0, 0, state.left(mob.level().getGameTime(), partialTick), alpha);
            pose.popMatrix();
            x += STATE_SIZE + STATE_GAP;
        }
    }

    /** A part of the inside of the bar, from x and this wide, in pixels of the font that needn't be whole. */
    private static void fill(GuiGraphicsExtractor graphics, float x, float width, int color) {
        Matrix3x2fStack pose = graphics.pose();
        pose.pushMatrix();
        pose.translate(x, BAR_TOP + 1);
        pose.scale(width, BAR_BOTTOM - BAR_TOP - 2);
        graphics.fill(0, 0, 1, 1, color);
        pose.popMatrix();
    }

    /** Green when in good health, yellow at half, red when about to die. */
    private static int barColor(float ratio) {
        return ratio > 0.5f ? ARGB.srgbLerp((ratio - 0.5f) * 2, HALF, FULL) : ARGB.srgbLerp(ratio * 2, LOW, HALF);
    }

    private static int fade(int color, float alpha) {
        return ARGB.multiplyAlpha(color, alpha);
    }

    private static final class State {
        private int visibleTicks;
        private float fade;
        private float previousFade;
        private float trail;
        private float previousTrail;
        private int trailDelay;
        private float lastHealth;

        private State(float health) {
            this.trail = this.previousTrail = this.lastHealth = health;
        }

        private void tick(LivingEntity mob, int show) {
            this.visibleTicks = Math.max(this.visibleTicks - 1, show);
            this.previousFade = this.fade;
            this.fade = Mth.approach(this.fade, this.visibleTicks > 0 ? 1 : 0, 1f / FADE_TICKS);

            float health = mob.getHealth();
            if (health < this.lastHealth) {
                this.trailDelay = TRAIL_DELAY_TICKS;
            }
            this.lastHealth = health;
            this.previousTrail = this.trail;
            if (health >= this.trail) {
                this.trail = this.previousTrail = health;
            } else if (this.trailDelay > 0) {
                this.trailDelay--;
            } else {
                this.trail = Math.max(health, this.trail - Math.max((this.trail - health) * TRAIL_SHRINK, 0.05f));
            }
        }

        private boolean isOver() {
            return this.visibleTicks == 0 && this.fade == 0 && this.trail <= this.lastHealth;
        }
    }
}
