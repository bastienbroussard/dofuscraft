package com.dofuscraft.particle.snowstorm;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.molang.MolangException;
import com.dofuscraft.molang.MolangExpression;
import com.dofuscraft.molang.MolangParser;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.resources.Identifier;
import net.minecraft.util.GsonHelper;
import net.minecraft.util.Mth;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

/**
 * A particle effect exported by Snowstorm (Blockbench's particle editor, Bedrock format). Each component of the file
 * becomes the fields below, read by {@link SnowstormEmitter} and {@link SnowstormParticle}.
 * Units are the Bedrock ones: blocks, seconds and degrees.
 */
@Environment(EnvType.CLIENT)
public final class SnowstormEffect {
    enum Material { ALPHA_TEST, BLEND, ADDITIVE }

    enum RateType { INSTANT, STEADY, MANUAL }

    enum LifetimeType { ONCE, LOOPING, EXPRESSION }

    enum ShapeType { POINT, SPHERE, BOX, DISC, CUSTOM, ENTITY_AABB }

    enum DirectionType { OUTWARDS, INWARDS, CUSTOM }

    enum FacingMode {
        ROTATE_XYZ, ROTATE_Y, LOOKAT_XYZ, LOOKAT_Y, LOOKAT_DIRECTION, DIRECTION_X, DIRECTION_Y, DIRECTION_Z,
        EMITTER_TRANSFORM_XY, EMITTER_TRANSFORM_XZ, EMITTER_TRANSFORM_YZ;

        /** The other modes can be seen from behind, so they are drawn on both sides. */
        boolean facesCamera() {
            return this == ROTATE_XYZ || this == ROTATE_Y || this == LOOKAT_XYZ || this == LOOKAT_Y;
        }
    }

    record Flipbook(MolangExpression[] baseUv, MolangExpression[] sizeUv, MolangExpression[] stepUv,
                    MolangExpression framesPerSecond, MolangExpression maxFrame, boolean stretchToLifetime, boolean loop) {
    }

    record Gradient(MolangExpression interpolant, float[] keys, float[][] colors) {
        void sample(double t, float[] out) {
            int last = this.keys.length - 1;
            if (t <= this.keys[0]) {
                System.arraycopy(this.colors[0], 0, out, 0, 4);
                return;
            }
            if (t >= this.keys[last]) {
                System.arraycopy(this.colors[last], 0, out, 0, 4);
                return;
            }
            int i = 0;
            while (i < last - 1 && t > this.keys[i + 1]) {
                i++;
            }
            float delta = (float) ((t - this.keys[i]) / (this.keys[i + 1] - this.keys[i]));
            for (int c = 0; c < 4; c++) {
                out[c] = Mth.lerp(delta, this.colors[i][c], this.colors[i + 1][c]);
            }
        }
    }

    final Identifier id;
    Material material = Material.ALPHA_TEST;
    SnowstormTexture texture;
    final List<SnowstormCurve> curves = new ArrayList<>();

    // emitter
    MolangExpression emitterCreation = MolangExpression.ZERO;
    MolangExpression emitterUpdate = MolangExpression.ZERO;
    RateType rateType = RateType.MANUAL;
    MolangExpression rateAmount = MolangExpression.ONE;
    MolangExpression maxParticles = MolangExpression.constant(50);
    LifetimeType lifetimeType = LifetimeType.ONCE;
    MolangExpression activeTime = MolangExpression.constant(10);
    MolangExpression sleepTime = MolangExpression.ZERO;
    MolangExpression activation = MolangExpression.ONE;
    MolangExpression expiration = MolangExpression.ZERO;
    ShapeType shapeType = ShapeType.POINT;
    MolangExpression[] shapeOffset = constants(3, 0);
    MolangExpression shapeRadius = MolangExpression.ONE;
    MolangExpression[] halfDimensions = constants(3, 0);
    MolangExpression[] planeNormal = {MolangExpression.ZERO, MolangExpression.ONE, MolangExpression.ZERO};
    boolean surfaceOnly = false;
    DirectionType directionType = DirectionType.OUTWARDS;
    MolangExpression[] customDirection = constants(3, 0);

    // particle
    MolangExpression particleUpdate = MolangExpression.ZERO;
    MolangExpression particleRender = MolangExpression.ZERO;
    MolangExpression maxLifetime = MolangExpression.ONE;
    @Nullable
    MolangExpression particleExpiration;
    MolangExpression[] initialSpeed = {MolangExpression.ZERO};
    MolangExpression initialRotation = MolangExpression.ZERO;
    MolangExpression initialRotationRate = MolangExpression.ZERO;
    MolangExpression[] linearAcceleration = constants(3, 0);
    MolangExpression linearDrag = MolangExpression.ZERO;
    MolangExpression rotationAcceleration = MolangExpression.ZERO;
    MolangExpression rotationDrag = MolangExpression.ZERO;
    @Nullable
    MolangExpression[] parametricPosition;
    @Nullable
    MolangExpression[] parametricDirection;
    @Nullable
    MolangExpression parametricRotation;
    boolean collision = false;
    MolangExpression collisionEnabled = MolangExpression.ONE;
    double collisionDrag = 0;
    double restitution = 0;
    double collisionRadius = 0.1;
    boolean expireOnContact = false;
    @Nullable
    double[] killPlane;
    Set<String> expireInBlocks = Set.of();
    Set<String> expireNotInBlocks = Set.of();

    // appearance
    MolangExpression[] size = constants(2, 0.1);
    FacingMode facing = FacingMode.ROTATE_XYZ;
    @Nullable
    MolangExpression[] facingDirection;
    double minSpeedThreshold = 0.01;
    float textureWidth = 1;
    float textureHeight = 1;
    MolangExpression[] uv = constants(2, 0);
    MolangExpression[] uvSize = constants(2, 1);
    @Nullable
    Flipbook flipbook;
    @Nullable
    MolangExpression[] color;
    @Nullable
    Gradient gradient;
    boolean lighting = false;

    private SnowstormEffect(Identifier id) {
        this.id = id;
    }

    public Identifier id() {
        return this.id;
    }

    /**
     * @param file the resource the effect comes from, its name is used when the effect has no identifier
     */
    static SnowstormEffect parse(Identifier file, JsonObject root) {
        JsonObject effectJson = GsonHelper.getAsJsonObject(root, "particle_effect");
        JsonObject description = GsonHelper.getAsJsonObject(effectJson, "description", new JsonObject());

        Identifier id = Identifier.tryParse(GsonHelper.getAsString(description, "identifier", ""));
        if (id == null || id.getPath().isEmpty()) {
            String path = file.getPath();
            id = Identifier.fromNamespaceAndPath(file.getNamespace(), path.substring(path.lastIndexOf('/') + 1, path.length() - ".json".length()));
        }

        SnowstormEffect effect = new SnowstormEffect(id);
        new Reader(effect).read(effectJson, description);
        return effect;
    }

    private static MolangExpression[] constants(int count, double value) {
        MolangExpression[] expressions = new MolangExpression[count];
        Arrays.fill(expressions, MolangExpression.constant(value));
        return expressions;
    }

    /** Reads the JSON into an effect, logging what it can't read instead of failing. */
    private record Reader(SnowstormEffect effect) {
        void read(JsonObject effectJson, JsonObject description) {
            JsonObject render = GsonHelper.getAsJsonObject(description, "basic_render_parameters", new JsonObject());
            this.effect.material = switch (GsonHelper.getAsString(render, "material", "particles_alpha")) {
                case "particles_blend" -> Material.BLEND;
                case "particles_add" -> Material.ADDITIVE;
                default -> Material.ALPHA_TEST;
            };
            this.effect.texture = SnowstormTexture.of(this.effect.id, GsonHelper.getAsString(render, "texture", BedrockParticleAtlas.TEXTURE));

            for (Map.Entry<String, JsonElement> curve : GsonHelper.getAsJsonObject(effectJson, "curves", new JsonObject()).entrySet()) {
                if (curve.getValue().isJsonObject()) {
                    this.readCurve(curve.getKey(), curve.getValue().getAsJsonObject());
                }
            }

            Set<String> unsupported = new HashSet<>();
            for (Map.Entry<String, JsonElement> component : GsonHelper.getAsJsonObject(effectJson, "components", new JsonObject()).entrySet()) {
                String name = component.getKey().startsWith("minecraft:") ? component.getKey().substring("minecraft:".length()) : component.getKey();
                if (!this.readComponent(name, component.getValue())) {
                    unsupported.add(component.getKey());
                }
            }
            if (effectJson.has("events")) {
                unsupported.add("events");
            }
            if (!unsupported.isEmpty()) {
                DofusCraft.LOGGER.warn("Snowstorm effect {}: not supported yet, ignored: {}", this.effect.id, unsupported);
            }
        }

        /** @return false if the component is not supported */
        private boolean readComponent(String name, JsonElement value) {
            JsonObject json = value.isJsonObject() ? value.getAsJsonObject() : new JsonObject();
            SnowstormEffect e = this.effect;
            switch (name) {
                case "emitter_initialization" -> {
                    e.emitterCreation = this.expression(json.get("creation_expression"), 0, name);
                    e.emitterUpdate = this.expression(json.get("per_update_expression"), 0, name);
                }
                case "emitter_rate_instant" -> {
                    e.rateType = RateType.INSTANT;
                    e.rateAmount = this.expression(json.get("num_particles"), 10, name);
                }
                case "emitter_rate_steady" -> {
                    e.rateType = RateType.STEADY;
                    e.rateAmount = this.expression(json.get("spawn_rate"), 1, name);
                    e.maxParticles = this.expression(json.get("max_particles"), 50, name);
                }
                case "emitter_rate_manual" -> {
                    e.rateType = RateType.MANUAL;
                    e.maxParticles = this.expression(json.get("max_particles"), 50, name);
                }
                case "emitter_lifetime_once" -> {
                    e.lifetimeType = LifetimeType.ONCE;
                    e.activeTime = this.expression(json.get("active_time"), 10, name);
                }
                case "emitter_lifetime_looping" -> {
                    e.lifetimeType = LifetimeType.LOOPING;
                    e.activeTime = this.expression(json.get("active_time"), 10, name);
                    e.sleepTime = this.expression(json.get("sleep_time"), 0, name);
                }
                case "emitter_lifetime_expression" -> {
                    e.lifetimeType = LifetimeType.EXPRESSION;
                    e.activation = this.expression(json.get("activation_expression"), 1, name);
                    e.expiration = this.expression(json.get("expiration_expression"), 0, name);
                }
                case "emitter_shape_point" -> this.readShape(ShapeType.POINT, json, name);
                case "emitter_shape_sphere" -> this.readShape(ShapeType.SPHERE, json, name);
                case "emitter_shape_box" -> this.readShape(ShapeType.BOX, json, name);
                case "emitter_shape_disc" -> this.readShape(ShapeType.DISC, json, name);
                case "emitter_shape_custom" -> this.readShape(ShapeType.CUSTOM, json, name);
                case "emitter_shape_entity_aabb" -> this.readShape(ShapeType.ENTITY_AABB, json, name);
                case "particle_initialization" -> {
                    e.particleUpdate = this.expression(json.get("per_update_expression"), 0, name);
                    e.particleRender = this.expression(json.get("per_render_expression"), 0, name);
                }
                case "particle_lifetime_expression" -> {
                    e.maxLifetime = this.expression(json.get("max_lifetime"), 1, name);
                    if (json.has("expiration_expression")) {
                        e.particleExpiration = this.expression(json.get("expiration_expression"), 0, name);
                    }
                }
                case "particle_initial_speed" -> e.initialSpeed = value.isJsonArray()
                        ? this.vector(value, 3, 0, name)
                        : new MolangExpression[]{this.expression(value, 0, name)};
                case "particle_initial_spin" -> {
                    e.initialRotation = this.expression(json.get("rotation"), 0, name);
                    e.initialRotationRate = this.expression(json.get("rotation_rate"), 0, name);
                }
                case "particle_motion_dynamic" -> {
                    e.linearAcceleration = this.vector(json.get("linear_acceleration"), 3, 0, name);
                    e.linearDrag = this.expression(json.get("linear_drag_coefficient"), 0, name);
                    e.rotationAcceleration = this.expression(json.get("rotation_acceleration"), 0, name);
                    e.rotationDrag = this.expression(json.get("rotation_drag_coefficient"), 0, name);
                }
                case "particle_motion_parametric" -> {
                    if (json.has("relative_position")) {
                        e.parametricPosition = this.vector(json.get("relative_position"), 3, 0, name);
                    }
                    if (json.has("direction")) {
                        e.parametricDirection = this.vector(json.get("direction"), 3, 0, name);
                    }
                    if (json.has("rotation")) {
                        e.parametricRotation = this.expression(json.get("rotation"), 0, name);
                    }
                }
                case "particle_motion_collision" -> {
                    e.collision = true;
                    e.collisionEnabled = this.expression(json.get("enabled"), 1, name);
                    e.collisionDrag = GsonHelper.getAsDouble(json, "collision_drag", 0);
                    e.restitution = GsonHelper.getAsDouble(json, "coefficient_of_restitution", 0);
                    e.collisionRadius = GsonHelper.getAsDouble(json, "collision_radius", 0.1);
                    e.expireOnContact = GsonHelper.getAsBoolean(json, "expire_on_contact", false);
                }
                case "particle_kill_plane" -> {
                    if (value.isJsonArray() && value.getAsJsonArray().size() == 4) {
                        JsonArray plane = value.getAsJsonArray();
                        e.killPlane = new double[]{plane.get(0).getAsDouble(), plane.get(1).getAsDouble(), plane.get(2).getAsDouble(), plane.get(3).getAsDouble()};
                    }
                }
                case "particle_expire_if_in_blocks" -> e.expireInBlocks = this.blocks(value);
                case "particle_expire_if_not_in_blocks" -> e.expireNotInBlocks = this.blocks(value);
                case "particle_appearance_billboard" -> this.readBillboard(json, name);
                case "particle_appearance_tinting" -> this.readTinting(json.get("color"), name);
                case "particle_appearance_lighting" -> e.lighting = true;
                default -> {
                    return false;
                }
            }
            return true;
        }

        private void readShape(ShapeType type, JsonObject json, String component) {
            SnowstormEffect e = this.effect;
            e.shapeType = type;
            e.shapeOffset = this.vector(json.get("offset"), 3, 0, component);
            e.shapeRadius = this.expression(json.get("radius"), 1, component);
            e.halfDimensions = this.vector(json.get("half_dimensions"), 3, 0, component);
            e.surfaceOnly = GsonHelper.getAsBoolean(json, "surface_only", false);

            JsonElement normal = json.get("plane_normal");
            if (normal != null && normal.isJsonPrimitive() && normal.getAsJsonPrimitive().isString()) {
                String axis = normal.getAsString().toLowerCase(Locale.ROOT);
                e.planeNormal = new MolangExpression[]{
                        axis.equals("x") ? MolangExpression.ONE : MolangExpression.ZERO,
                        axis.equals("y") ? MolangExpression.ONE : MolangExpression.ZERO,
                        axis.equals("z") ? MolangExpression.ONE : MolangExpression.ZERO
                };
            } else if (normal != null) {
                e.planeNormal = this.vector(normal, 3, 0, component);
            }

            JsonElement direction = json.get("direction");
            if (direction != null && direction.isJsonArray()) {
                e.directionType = DirectionType.CUSTOM;
                e.customDirection = this.vector(direction, 3, 0, component);
            } else {
                String mode = direction != null ? direction.getAsString() : "outwards";
                e.directionType = mode.equals("inwards") ? DirectionType.INWARDS : DirectionType.OUTWARDS;
            }
        }

        private void readBillboard(JsonObject json, String component) {
            SnowstormEffect e = this.effect;
            e.size = this.vector(json.get("size"), 2, 0.1, component);

            String mode = GsonHelper.getAsString(json, "facing_camera_mode", "rotate_xyz");
            try {
                e.facing = FacingMode.valueOf(mode.toUpperCase(Locale.ROOT));
            } catch (IllegalArgumentException exception) {
                DofusCraft.LOGGER.warn("Snowstorm effect {}: unknown facing_camera_mode '{}'", e.id, mode);
            }

            JsonObject direction = GsonHelper.getAsJsonObject(json, "direction", null);
            if (direction != null) {
                if (GsonHelper.getAsString(direction, "mode", "derive_from_velocity").equals("custom")) {
                    e.facingDirection = this.vector(direction.get("custom_direction"), 3, 0, component);
                }
                e.minSpeedThreshold = GsonHelper.getAsDouble(direction, "min_speed_threshold", 0.01);
            }

            JsonObject uv = GsonHelper.getAsJsonObject(json, "uv", null);
            if (uv == null) {
                return;
            }
            e.textureWidth = GsonHelper.getAsFloat(uv, "texture_width", 1);
            e.textureHeight = GsonHelper.getAsFloat(uv, "texture_height", 1);
            JsonObject flipbook = GsonHelper.getAsJsonObject(uv, "flipbook", null);
            if (flipbook != null) {
                e.flipbook = new Flipbook(
                        this.vector(flipbook.get("base_UV"), 2, 0, component),
                        this.vector(flipbook.get("size_UV"), 2, 1, component),
                        this.vector(flipbook.get("step_UV"), 2, 0, component),
                        this.expression(flipbook.get("frames_per_second"), 8, component),
                        this.expression(flipbook.get("max_frame"), 1, component),
                        GsonHelper.getAsBoolean(flipbook, "stretch_to_lifetime", false),
                        GsonHelper.getAsBoolean(flipbook, "loop", false));
            } else {
                e.uv = this.vector(uv.get("uv"), 2, 0, component);
                MolangExpression[] size = this.vector(uv.get("uv_size"), 2, 0, component);
                // no uv_size: the whole texture
                if (!uv.has("uv_size")) {
                    size = new MolangExpression[]{MolangExpression.constant(e.textureWidth), MolangExpression.constant(e.textureHeight)};
                }
                e.uvSize = size;
            }
        }

        private void readTinting(@Nullable JsonElement color, String component) {
            if (color == null) {
                return;
            }
            if (color.isJsonPrimitive() && color.getAsJsonPrimitive().isString()) {
                float[] rgba = this.color(color);
                this.effect.color = new MolangExpression[]{
                        MolangExpression.constant(rgba[0]), MolangExpression.constant(rgba[1]),
                        MolangExpression.constant(rgba[2]), MolangExpression.constant(rgba[3])
                };
            } else if (color.isJsonArray()) {
                this.effect.color = this.vector(color, 4, 1, component);
            } else if (color.isJsonObject()) {
                JsonObject json = color.getAsJsonObject();
                MolangExpression interpolant = this.expression(json.get("interpolant"), 0, component);
                TreeMap<Float, float[]> stops = new TreeMap<>();
                JsonElement gradient = json.get("gradient");
                if (gradient != null && gradient.isJsonObject()) {
                    for (Map.Entry<String, JsonElement> stop : gradient.getAsJsonObject().entrySet()) {
                        try {
                            stops.put(Float.parseFloat(stop.getKey()), this.color(stop.getValue()));
                        } catch (NumberFormatException exception) {
                            DofusCraft.LOGGER.warn("Snowstorm effect {}: invalid gradient key '{}'", this.effect.id, stop.getKey());
                        }
                    }
                } else if (gradient != null && gradient.isJsonArray()) {
                    JsonArray array = gradient.getAsJsonArray();
                    for (int i = 0; i < array.size(); i++) {
                        stops.put(array.size() == 1 ? 0f : (float) i / (array.size() - 1), this.color(array.get(i)));
                    }
                }
                if (stops.isEmpty()) {
                    return;
                }
                float[] keys = new float[stops.size()];
                float[][] colors = new float[stops.size()][];
                int i = 0;
                for (Map.Entry<Float, float[]> stop : stops.entrySet()) {
                    keys[i] = stop.getKey();
                    colors[i] = stop.getValue();
                    i++;
                }
                this.effect.gradient = new Gradient(interpolant, keys, colors);
            }
        }

        private void readCurve(String name, JsonObject json) {
            String variable = name.toLowerCase(Locale.ROOT);
            if (variable.startsWith("v.")) {
                variable = "variable." + variable.substring(2);
            }

            SnowstormCurve.Type type = switch (GsonHelper.getAsString(json, "type", "linear")) {
                case "catmull_rom" -> SnowstormCurve.Type.CATMULL_ROM;
                case "bezier" -> SnowstormCurve.Type.BEZIER;
                case "bezier_chain" -> SnowstormCurve.Type.BEZIER_CHAIN;
                default -> SnowstormCurve.Type.LINEAR;
            };

            double[] nodes;
            JsonElement nodesJson = json.get("nodes");
            if (type == SnowstormCurve.Type.BEZIER_CHAIN && nodesJson != null && nodesJson.isJsonObject()) {
                TreeMap<Double, double[]> keys = new TreeMap<>();
                for (Map.Entry<String, JsonElement> key : nodesJson.getAsJsonObject().entrySet()) {
                    JsonObject node = key.getValue().getAsJsonObject();
                    double value = GsonHelper.getAsDouble(node, "value", 0);
                    double slope = GsonHelper.getAsDouble(node, "slope", 0);
                    keys.put(Double.parseDouble(key.getKey()), new double[]{
                            GsonHelper.getAsDouble(node, "left_value", value), GsonHelper.getAsDouble(node, "right_value", value),
                            GsonHelper.getAsDouble(node, "left_slope", slope), GsonHelper.getAsDouble(node, "right_slope", slope)
                    });
                }
                nodes = new double[keys.size() * SnowstormCurve.CHAIN_STRIDE];
                int i = 0;
                for (Map.Entry<Double, double[]> key : keys.entrySet()) {
                    nodes[i] = key.getKey();
                    System.arraycopy(key.getValue(), 0, nodes, i + 1, 4);
                    i += SnowstormCurve.CHAIN_STRIDE;
                }
            } else if (nodesJson != null && nodesJson.isJsonArray()) {
                JsonArray array = nodesJson.getAsJsonArray();
                nodes = new double[array.size()];
                for (int i = 0; i < array.size(); i++) {
                    nodes[i] = array.get(i).getAsDouble();
                }
            } else {
                nodes = new double[0];
            }

            this.effect.curves.add(new SnowstormCurve(variable, type,
                    this.expression(json.get("input"), 0, "curve " + name),
                    this.expression(json.get("horizontal_range"), 1, "curve " + name),
                    nodes));
        }

        private Set<String> blocks(JsonElement value) {
            Set<String> blocks = new HashSet<>();
            if (value.isJsonArray()) {
                for (JsonElement block : value.getAsJsonArray()) {
                    String id = block.getAsString();
                    blocks.add(id.contains(":") ? id : "minecraft:" + id);
                }
            }
            return blocks;
        }

        private MolangExpression expression(@Nullable JsonElement json, double fallback, String component) {
            if (json == null || json.isJsonNull()) {
                return MolangExpression.constant(fallback);
            }
            if (json.isJsonPrimitive()) {
                JsonPrimitive primitive = json.getAsJsonPrimitive();
                if (primitive.isNumber()) {
                    return MolangExpression.constant(primitive.getAsDouble());
                }
                if (primitive.isBoolean()) {
                    return primitive.getAsBoolean() ? MolangExpression.ONE : MolangExpression.ZERO;
                }
                String source = primitive.getAsString();
                if (source.isBlank()) {
                    return MolangExpression.constant(fallback);
                }
                try {
                    return MolangParser.parse(source);
                } catch (MolangException exception) {
                    DofusCraft.LOGGER.warn("Snowstorm effect {}: invalid Molang in {}: '{}' ({})", this.effect.id, component, source, exception.getMessage());
                    return MolangExpression.constant(fallback);
                }
            }
            DofusCraft.LOGGER.warn("Snowstorm effect {}: expected a number or an expression in {}, got {}", this.effect.id, component, json);
            return MolangExpression.constant(fallback);
        }

        private MolangExpression[] vector(@Nullable JsonElement json, int count, double fallback, String component) {
            MolangExpression[] vector = constants(count, fallback);
            if (json != null && json.isJsonArray()) {
                JsonArray array = json.getAsJsonArray();
                for (int i = 0; i < Math.min(count, array.size()); i++) {
                    vector[i] = this.expression(array.get(i), fallback, component);
                }
            } else if (json != null) {
                Arrays.fill(vector, this.expression(json, fallback, component));
            }
            return vector;
        }

        /** A "#RRGGBB" / "#AARRGGBB" string or a [r, g, b, a] array of 0..1 values, as (r, g, b, a). */
        private float[] color(JsonElement json) {
            float[] rgba = {1, 1, 1, 1};
            if (json.isJsonArray()) {
                JsonArray array = json.getAsJsonArray();
                for (int i = 0; i < Math.min(4, array.size()); i++) {
                    rgba[i] = array.get(i).getAsFloat();
                }
                return rgba;
            }
            String hex = json.getAsString().startsWith("#") ? json.getAsString().substring(1) : json.getAsString();
            try {
                long value = Long.parseLong(hex, 16);
                if (hex.length() == 8) {
                    rgba[3] = ((value >> 24) & 0xFF) / 255f;
                }
                rgba[0] = ((value >> 16) & 0xFF) / 255f;
                rgba[1] = ((value >> 8) & 0xFF) / 255f;
                rgba[2] = (value & 0xFF) / 255f;
            } catch (NumberFormatException exception) {
                DofusCraft.LOGGER.warn("Snowstorm effect {}: invalid color '{}'", this.effect.id, json);
            }
            return rgba;
        }
    }
}
