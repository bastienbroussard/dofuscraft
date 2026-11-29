package com.dofuscraft.particle.snowstorm;

import com.dofuscraft.DofusCraft;
import it.unimi.dsi.fastutil.ints.IntOpenHashSet;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.texture.MissingSprite;
import net.minecraft.client.texture.Sprite;
import net.minecraft.client.texture.SpriteAtlasTexture;
import net.minecraft.util.Identifier;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;

/**
 * The texture of a Snowstorm effect, drawn from the particle atlas. Java stitches every
 * {@code assets/<namespace>/textures/particle/*.png} in that atlas, so custom textures must be there.
 */
@Environment(EnvType.CLIENT)
final class SnowstormTexture {
    private static final String PARTICLE_FOLDER = "textures/particle/";

    @Nullable
    private static SpriteAtlasTexture atlas;

    private final Identifier effectId;
    private final String texture;
    private final boolean bedrockAtlas;
    private final List<Identifier> candidates;
    @Nullable
    private Identifier resolved;
    private boolean warnedMissing;
    private final IntOpenHashSet warnedCells = new IntOpenHashSet();

    private SnowstormTexture(Identifier effectId, String texture, boolean bedrockAtlas, List<Identifier> candidates) {
        this.effectId = effectId;
        this.texture = texture;
        this.bedrockAtlas = bedrockAtlas;
        this.candidates = candidates;
    }

    static SnowstormTexture of(Identifier effectId, String texture) {
        String namespace = null;
        String path = texture;
        int colon = texture.indexOf(':');
        if (colon >= 0) {
            namespace = texture.substring(0, colon);
            path = texture.substring(colon + 1);
        }
        if (path.endsWith(".png")) {
            path = path.substring(0, path.length() - ".png".length());
        }

        if (path.equals(BedrockParticleAtlas.TEXTURE)) {
            return new SnowstormTexture(effectId, texture, true, List.of());
        }

        List<Identifier> candidates = new ArrayList<>();
        if (path.startsWith(PARTICLE_FOLDER)) {
            String name = path.substring(PARTICLE_FOLDER.length());
            // without a namespace: the effect's own textures first, then the vanilla ones
            for (String candidate : namespace != null ? List.of(namespace) : List.of(effectId.getNamespace(), "minecraft")) {
                Identifier id = Identifier.of(candidate, name);
                if (id != null) {
                    candidates.add(id);
                }
            }
        } else {
            DofusCraft.LOGGER.warn("Snowstorm effect {}: texture '{}' must be in {} to be used in Java", effectId, texture, PARTICLE_FOLDER);
        }
        return new SnowstormTexture(effectId, texture, false, candidates);
    }

    /**
     * Finds the sprite for an area of the texture given in 0..1 coordinates, and writes its atlas coordinates
     * to {@code out} as (minU, minV, maxU, maxV).
     */
    Sprite resolve(float u0, float v0, float u1, float v1, float[] out) {
        SpriteAtlasTexture atlas = getAtlas();
        Sprite sprite;
        if (this.bedrockAtlas) {
            // the cell holding the center of the area
            int column = (int) Math.floor((u0 + u1) * 0.5f * BedrockParticleAtlas.GRID);
            int row = (int) Math.floor((v0 + v1) * 0.5f * BedrockParticleAtlas.GRID);
            Identifier id = BedrockParticleAtlas.sprite(column, row);
            if (id == null) {
                if (this.warnedCells.add(row * BedrockParticleAtlas.GRID + column)) {
                    DofusCraft.LOGGER.warn("Snowstorm effect {}: no Java sprite for cell ({}, {}) of {}, use your own texture in {}",
                            this.effectId, column, row, BedrockParticleAtlas.TEXTURE, PARTICLE_FOLDER);
                }
                id = MissingSprite.getMissingSpriteId();
            }
            sprite = atlas.getSprite(id);
            u0 = u0 * BedrockParticleAtlas.GRID - column;
            u1 = u1 * BedrockParticleAtlas.GRID - column;
            v0 = v0 * BedrockParticleAtlas.GRID - row;
            v1 = v1 * BedrockParticleAtlas.GRID - row;
        } else {
            sprite = atlas.getSprite(this.resolveCustom(atlas));
        }

        out[0] = sprite.getFrameU(u0);
        out[1] = sprite.getFrameV(v0);
        out[2] = sprite.getFrameU(u1);
        out[3] = sprite.getFrameV(v1);
        return sprite;
    }

    private Identifier resolveCustom(SpriteAtlasTexture atlas) {
        if (this.resolved != null) {
            return this.resolved;
        }
        for (Identifier candidate : this.candidates) {
            if (!isMissing(atlas.getSprite(candidate))) {
                this.resolved = candidate;
                return candidate;
            }
        }
        if (!this.warnedMissing) {
            this.warnedMissing = true;
            DofusCraft.LOGGER.warn("Snowstorm effect {}: texture '{}' not found in the particle atlas (tried {})",
                    this.effectId, this.texture, this.candidates);
        }
        return MissingSprite.getMissingSpriteId();
    }

    private static boolean isMissing(Sprite sprite) {
        return sprite.getContents().getId().equals(MissingSprite.getMissingSpriteId());
    }

    private static SpriteAtlasTexture getAtlas() {
        if (atlas == null) {
            // created once by the particle manager and refilled on each resource reload
            atlas = (SpriteAtlasTexture) MinecraftClient.getInstance().getTextureManager().getTexture(SpriteAtlasTexture.PARTICLE_ATLAS_TEXTURE);
        }
        return atlas;
    }
}
