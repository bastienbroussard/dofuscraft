package com.dofuscraft.render.item;

import com.dofuscraft.BowSpellItem;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.render.entity.RetreatArrowEntityRenderer;
import com.mojang.blaze3d.systems.RenderSystem;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.object.builder.v1.client.model.FabricModelPredicateProviderRegistry;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.Camera;
import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.model.json.ModelTransformationMode;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.LivingEntity;
import net.minecraft.item.BowItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.HashMap;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * The spells shot with a bow ({@link BowSpellItem}) look like a bow in the hand, drawn like the vanilla one with the
 * arrow of the spell nocked, and like the icon of the spell in the inventory, on the ground and in item frames (see
 * ItemRendererMixin): the same trick as the trident, which has a model for the hand and another for the rest.
 * <p>
 * The bow of a spell is {@code models/item/spell/<spell>_in_hand.json}, which picks its drawn models like the vanilla
 * bow (textures made by tools/textures/bow_spell_textures.py).
 * <p>
 * Its effects play on the head of the arrow, found where the bow is drawn, in first or third person: a glow drawn with
 * the bow once fully drawn, and the Snowstorm effects of the spell while drawing and when shooting.
 */
@Environment(EnvType.CLIENT)
public final class BowSpellItemRendering {
    /** A glowing spot drawn on the head of the arrow once the bow is fully drawn: an area of a texture. */
    public record Glow(Identifier texture, float u0, float v0, float u1, float v1) {
    }

    private record ArrowHead(Vec3d position, int age) {
    }

    private static final Identifier PULL = Identifier.of("pull");
    private static final Identifier PULLING = Identifier.of("pulling");
    // the pull at which the vanilla bow models change, models/item/spell/<spell>_in_hand.json
    private static final float PULL_STAGE_1 = 0.65f;
    private static final float PULL_STAGE_2 = 0.9f;
    // radius of the glow, in pixels of the bow texture
    private static final float GLOW_PIXELS = 1.8f;
    // first person: the hand has its own field of view, the effects play this far in the world where the head is seen
    private static final float FIRST_PERSON_DISTANCE = 1.5f;
    // a head found where the bow was drawn that long ago is still good, else it is guessed
    private static final int ARROW_HEAD_TICKS = 2;
    private static final int DRAWING_EFFECT_INTERVAL = 3;

    private static final Map<Item, Identifier> IN_HAND_MODELS = new HashMap<>();
    private static final Map<Item, Glow> GLOWS = new HashMap<>();
    private static final Map<LivingEntity, ArrowHead> ARROW_HEADS = new WeakHashMap<>();
    // scale of the projection of the world on the screen (its field of view), to compare with the one of the hand
    private static float worldProjectionX = 0;
    private static float worldProjectionY = 0;

    private BowSpellItemRendering() {
    }

    /** Called by the client initializer, after the items are registered. */
    public static void registerAll() {
        for (Item item : Registries.ITEM) {
            if (item instanceof BowSpellItem) {
                Identifier id = Registries.ITEM.getId(item);
                IN_HAND_MODELS.put(item, Identifier.of(id.getNamespace(), "item/spell/" + id.getPath() + "_in_hand"));
                // the predicates of the vanilla bow, which only exist for it
                FabricModelPredicateProviderRegistry.register(item, PULL, (stack, world, entity, seed) ->
                        entity != null && entity.getActiveItem() == stack ? pull(entity, stack) : 0);
                FabricModelPredicateProviderRegistry.register(item, PULLING, (stack, world, entity, seed) ->
                        entity != null && entity.isUsingItem() && entity.getActiveItem() == stack ? 1 : 0);
            }
        }
        // not the model of any item: loaded on their own, with the drawn models they point to
        ModelLoadingPlugin.register(context -> context.addModels(IN_HAND_MODELS.values()));

        // the glow of the head of its projectile
        GLOWS.put(DofusItemRegistry.SPELLITEM_RETREAT_ARROW, new Glow(RetreatArrowEntityRenderer.TEXTURE,
                RetreatArrowEntityRenderer.HEAD_U0, 0, RetreatArrowEntityRenderer.HEAD_U1, RetreatArrowEntityRenderer.HEAD_V));

        WorldRenderEvents.START.register(context -> {
            worldProjectionX = context.projectionMatrix().m00();
            worldProjectionY = context.projectionMatrix().m11();
        });
        ClientTickEvents.END_WORLD_TICK.register(BowSpellItemRendering::tick);
        BowSpellItem.clientShot = BowSpellItemRendering::playShot;
    }

    /** The model of the bow of a spell in the hand, or null if it isn't a spell shot with a bow. */
    @Nullable
    public static Identifier inHandModel(Item item) {
        return IN_HAND_MODELS.get(item);
    }

    /** How far the bow is drawn, as the vanilla "pull" predicate: seconds of drawing. */
    private static float pull(LivingEntity entity, ItemStack stack) {
        return (stack.getMaxUseTime(entity) - entity.getItemUseTimeLeft()) / 20f;
    }

    /**
     * Called by ItemRendererMixin when an item held by an entity is drawn, with the matrices of its model (from its
     * 0..1 box to the world around the camera, the rotation of the view being applied apart by the model-view matrix):
     * finds the head of the arrow of a drawn bow spell, and makes it glow once fully drawn.
     */
    public static void onHeldItemRendered(@Nullable LivingEntity entity, ItemStack stack, ModelTransformationMode mode,
                                          MatrixStack matrices, VertexConsumerProvider vertexConsumers) {
        if (entity == null || !(stack.getItem() instanceof BowSpellItem) || !entity.isUsingItem() || entity.getActiveItem() != stack
                || !(mode.isFirstPerson() || mode == ModelTransformationMode.THIRD_PERSON_LEFT_HAND
                || mode == ModelTransformationMode.THIRD_PERSON_RIGHT_HAND)) {
            return;
        }
        // the head of the arrow is its top left pixel in the drawn bow textures, one more down and right per stage: its
        // point is the top left corner of that pixel
        float pull = pull(entity, stack);
        int stage = pull >= PULL_STAGE_2 ? 2 : pull >= PULL_STAGE_1 ? 1 : 0;
        Matrix4f model = matrices.peek().getPositionMatrix();
        Vector3f head = model.transformPosition(new Vector3f((1f + stage) / 16, 1 - (float) stage / 16, 0.5f));
        ARROW_HEADS.put(entity, new ArrowHead(toWorld(head, mode.isFirstPerson()), entity.age));

        Glow glow = GLOWS.get(stack.getItem());
        int useTicks = stack.getMaxUseTime(entity) - entity.getItemUseTimeLeft();
        if (glow != null && BowItem.getPullProgress(useTicks) >= 1) {
            float time = entity.age + MinecraftClient.getInstance().getRenderTickCounter().getTickDelta(true);
            float radius = GLOW_PIXELS / 16 * model.getScale(new Vector3f()).x * (1 + 0.12f * MathHelper.sin(time * 1.7f));
            drawGlow(vertexConsumers.getBuffer(RenderLayer.getEntityTranslucentEmissive(glow.texture())), head, radius, glow);
        }
    }

    // a square facing the camera, a little in front of the head: made in the view (looking along -z), turned to the world
    private static void drawGlow(VertexConsumer buffer, Vector3f head, float radius, Glow glow) {
        Quaternionf view = MinecraftClient.getInstance().gameRenderer.getCamera().getRotation();
        Vector3f normal = RetreatArrowEntityRenderer.litNormal();
        float z = radius * 0.5f;
        glowVertex(buffer, view, head, -radius, -radius, z, glow.u0(), glow.v1(), normal);
        glowVertex(buffer, view, head, radius, -radius, z, glow.u1(), glow.v1(), normal);
        glowVertex(buffer, view, head, radius, radius, z, glow.u1(), glow.v0(), normal);
        glowVertex(buffer, view, head, -radius, radius, z, glow.u0(), glow.v0(), normal);
    }

    private static void glowVertex(VertexConsumer buffer, Quaternionf view, Vector3f head, float x, float y, float z,
                                   float u, float v, Vector3f normal) {
        Vector3f at = view.transform(new Vector3f(x, y, z)).add(head);
        buffer.vertex(at.x, at.y, at.z).color(255, 255, 255, 255).texture(u, v).overlay(OverlayTexture.DEFAULT_UV)
                .light(LightmapTextureManager.MAX_LIGHT_COORDINATE).normal(normal.x, normal.y, normal.z);
    }

    /** From the world around the camera (where the items are drawn) to the world. */
    private static Vec3d toWorld(Vector3f relative, boolean firstPerson) {
        Camera camera = MinecraftClient.getInstance().gameRenderer.getCamera();
        Vector3f point = new Vector3f(relative);
        if (firstPerson && worldProjectionX != 0 && worldProjectionY != 0) {
            // the hand is drawn with a field of view of its own: the point of the world seen at the same place on the
            // screen, a little farther, worked out in the view (looking along -z)
            Quaternionf view = camera.getRotation();
            view.transformInverse(point);
            if (point.z < 0) {
                Matrix4f hand = RenderSystem.getProjectionMatrix();
                point.set(point.x / -point.z * hand.m00() / worldProjectionX, point.y / -point.z * hand.m11() / worldProjectionY, -1)
                        .normalize(FIRST_PERSON_DISTANCE);
            }
            view.transform(point);
        }
        return camera.getPos().add(point.x, point.y, point.z);
    }

    /** Where the head of the arrow of an entity drawing a bow spell is: where it was last drawn, or else guessed. */
    private static Vec3d arrowHead(LivingEntity entity) {
        ArrowHead head = ARROW_HEADS.get(entity);
        return head != null && entity.age - head.age() <= ARROW_HEAD_TICKS ? head.position() : BowSpellItem.arrowHead(entity);
    }

    // while drawing: the effect of the spell every few ticks, for everyone seen drawing
    private static void tick(ClientWorld world) {
        for (AbstractClientPlayerEntity player : world.getPlayers()) {
            ItemStack stack = player.getActiveItem();
            if (player.isUsingItem() && stack.getItem() instanceof BowSpellItem item && item.getEffects().drawing() != null
                    && (stack.getMaxUseTime(player) - player.getItemUseTimeLeft()) % DRAWING_EFFECT_INTERVAL == 0) {
                SnowstormParticleEffect.spawnAt(world, item.getEffects().drawing(), arrowHead(player));
            }
        }
    }

    // shot by the player of this client: from the head of the arrow it sees
    private static void playShot(LivingEntity user, BowSpellItem.Effects effects) {
        Vec3d at = arrowHead(user);
        Vec3d direction = user.getRotationVec(1);
        for (String effect : effects.shot()) {
            SnowstormParticleEffect.spawnAt(user.getWorld(), effect, at, direction);
        }
    }
}
