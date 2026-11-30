package com.dofuscraft.particle.snowstorm;

import com.dofuscraft.DofusCraft;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.resource.SimpleSynchronousResourceReloadListener;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.util.GsonHelper;
import org.jetbrains.annotations.Nullable;

import java.io.Reader;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/**
 * Loads every Snowstorm effect in {@code assets/<namespace>/snowstorm/} (sub-folders included), on startup and on each
 * resource reload (F3+T). Effects are found by the identifier written in the file, e.g. {@code dofuscraft:hand}.
 */
@Environment(EnvType.CLIENT)
public final class SnowstormEffects implements SimpleSynchronousResourceReloadListener {
    public static final SnowstormEffects INSTANCE = new SnowstormEffects();
    private static final String DIRECTORY = "snowstorm";

    private Map<Identifier, SnowstormEffect> effects = Map.of();
    private final Set<Identifier> warnedMissing = new HashSet<>();

    private SnowstormEffects() {
    }

    @Override
    public Identifier getFabricId() {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "snowstorm_effects");
    }

    @Override
    public void onResourceManagerReload(ResourceManager manager) {
        Map<Identifier, SnowstormEffect> loaded = new HashMap<>();
        for (Map.Entry<Identifier, Resource> entry : manager.listResources(DIRECTORY, id -> id.getPath().endsWith(".json")).entrySet()) {
            Identifier file = entry.getKey();
            try (Reader reader = entry.getValue().openAsReader()) {
                SnowstormEffect effect = SnowstormEffect.parse(file, GsonHelper.parse(reader));
                if (loaded.put(effect.id(), effect) != null) {
                    DofusCraft.LOGGER.warn("Snowstorm effect {} is defined twice, using {}", effect.id(), file);
                }
            } catch (Exception exception) {
                DofusCraft.LOGGER.error("Could not load the Snowstorm effect {}", file, exception);
            }
        }

        this.effects = loaded;
        this.warnedMissing.clear();
        DofusCraft.LOGGER.info("Loaded {} Snowstorm particle effect(s): {}", loaded.size(), loaded.keySet());
    }

    @Nullable
    public SnowstormEffect get(Identifier id) {
        SnowstormEffect effect = this.effects.get(id);
        if (effect == null && this.warnedMissing.add(id)) {
            DofusCraft.LOGGER.warn("Unknown Snowstorm effect {}, known effects: {}", id, this.effects.keySet());
        }
        return effect;
    }
}
