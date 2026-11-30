package com.dofuscraft.particle.snowstorm;

import it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.resources.Identifier;
import org.jetbrains.annotations.Nullable;

/**
 * Bedrock packs all vanilla particles in one {@code textures/particle/particles.png} (a 16x16 grid of 8x8 pixel cells),
 * while Java has one sprite per frame. This maps the known cells of that grid to the Java sprites.
 */
@Environment(EnvType.CLIENT)
final class BedrockParticleAtlas {
    static final String TEXTURE = "textures/particle/particles";
    static final int GRID = 16;

    private static final Int2ObjectOpenHashMap<Identifier> CELLS = new Int2ObjectOpenHashMap<>();

    static {
        sequence(0, 0, "generic_", 8);
        sequence(3, 1, "splash_", 4);
        cell(0, 2, "bubble");
        cell(0, 3, "flame");
        cell(1, 3, "lava");
        cell(0, 4, "note");
        cell(1, 4, "critical_hit");
        cell(0, 5, "heart");
        cell(1, 5, "angry");
        cell(2, 5, "glint");
        sequence(0, 8, "effect_", 8);
        sequence(0, 9, "spell_", 8);
        sequence(0, 10, "spark_", 8);
        sequence(0, 11, "glitter_", 8);
        // enchanting table glyphs, sga_a to sga_z
        for (int i = 0; i < 26; i++) {
            int index = 14 * GRID + 1 + i;
            cell(index % GRID, index / GRID, "sga_" + (char) ('a' + i));
        }
    }

    private BedrockParticleAtlas() {
    }

    @Nullable
    static Identifier sprite(int column, int row) {
        if (column < 0 || column >= GRID || row < 0 || row >= GRID) {
            return null;
        }
        return CELLS.get(row * GRID + column);
    }

    private static void cell(int column, int row, String sprite) {
        CELLS.put(row * GRID + column, Identifier.fromNamespaceAndPath("minecraft", sprite));
    }

    private static void sequence(int column, int row, String prefix, int count) {
        for (int i = 0; i < count; i++) {
            cell(column + i, row, prefix + i);
        }
    }
}
