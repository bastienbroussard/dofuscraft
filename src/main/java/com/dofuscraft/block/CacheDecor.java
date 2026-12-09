package com.dofuscraft.block;

import net.minecraft.world.level.block.SoundType;

/**
 * The small objects of the attic of Kerubim, in the Cache de Kankreblath: their names, their sounds, the light they
 * give, and their collision boxes in pixels as they face north (see CacheDecorBlock). Their models are drawn by
 * tools/models/cache_decor.py, which writes this file too: change them there and run it again.
 */
public enum CacheDecor {
    NAIL_HEAD("nail_head", SoundType.METAL, 0, true, new double[][]{{2.86, 0, 3.36, 8.14, 0.9, 8.64}}),
    BOTTLE_CAP("bottle_cap", SoundType.METAL, 0, true, new double[][]{{6.78, 0, 6.78, 12.22, 1.6, 12.22}}),
    BOTTLE_CAP_STANDING("bottle_cap_standing", SoundType.METAL, 0, true, new double[][]{{5, 0, 5.5, 11, 6.8, 10}}),
    MATCHBOX("matchbox", SoundType.WOOD, 0, true, new double[][]{{3, 0, 5, 10.5, 2.6, 10}, {10.5, 0.15, 5.3, 13.5, 2.35, 9.7}}),
    MATCHES("matches", SoundType.WOOD, 0, false, new double[][]{}),
    PENCIL_GREEN("pencil_green", SoundType.WOOD, 0, true, new double[][]{{2, 0, 7.5, 14, 1.6, 9.5}}),
    PENCIL_BLUE("pencil_blue", SoundType.WOOD, 0, true, new double[][]{{2, 0, 5, 14, 1.6, 7}}),
    PENCIL_YELLOW("pencil_yellow", SoundType.WOOD, 0, true, new double[][]{{3, 0, 9.5, 15, 1.6, 11.5}}),
    DIE("die", SoundType.BONE_BLOCK, 0, true, new double[][]{{4.5, 0, 4.9, 10.1, 4.6, 10.5}}),
    RED_DIE("red_die", SoundType.BONE_BLOCK, 0, true, new double[][]{{4.5, 0, 4.9, 10.1, 4.6, 10.5}}),
    LETTER_BLOCK_A("letter_block_a", SoundType.WOOD, 0, true, new double[][]{{3.5, 0, 3.5, 12.5, 8, 12.5}}),
    LETTER_BLOCK_B("letter_block_b", SoundType.WOOD, 0, true, new double[][]{{3.5, 0, 3.5, 12.5, 8, 12.5}}),
    LETTER_BLOCK_P("letter_block_p", SoundType.WOOD, 0, true, new double[][]{{3.5, 0, 3.5, 12.5, 8, 12.5}}),
    LETTER_BLOCK_K("letter_block_k", SoundType.WOOD, 0, true, new double[][]{{3.5, 0, 3.5, 12.5, 8, 12.5}}),
    SEWING_BUTTON("sewing_button", SoundType.WOOD, 0, true, new double[][]{{3.94, 0, 6.94, 9.06, 1, 12.06}}),
    KAMA("kama", SoundType.METAL, 0, true, new double[][]{{6.92, 0, 3.92, 11.08, 0.7, 8.08}}),
    KAMA_STACK("kama_stack", SoundType.METAL, 0, true, new double[][]{{4.4, 0, 5.4, 9.8, 4.5, 10.6}, {9.8, 0, 5.2, 11.6, 5.6, 10.8}}),
    STAMPS("stamps", SoundType.WOOL, 0, false, new double[][]{}),
    PLAYING_CARD("playing_card", SoundType.WOOL, 0, false, new double[][]{}),
    CARD_STANDING("card_standing", SoundType.WOOL, 0, true, new double[][]{{3.5, 0, 0, 12.5, 12.7, 2.6}}),
    CARD_TENT("card_tent", SoundType.WOOL, 0, true, new double[][]{{3, 0, 1.8, 13, 2, 3.3405}, {3, 0, 12.6595, 13, 2, 14.2}, {3, 2, 2.8405, 13, 4, 4.3811}, {3, 2, 11.6189, 13, 4, 13.1595}, {3, 4, 3.8811, 13, 6, 5.4216}, {3, 4, 10.5784, 13, 6, 12.1189}, {3, 6, 4.9216, 13, 8, 6.4621}, {3, 6, 9.5379, 13, 8, 11.0784}, {3, 8, 5.9621, 13, 10, 7.5027}, {3, 8, 8.4973, 13, 10, 10.0379}, {3, 10, 7.0027, 13, 11.6, 8}, {3, 10, 8, 13, 11.6, 8.9973}}),
    CARD_SHELTER("card_shelter", SoundType.WOOL, 0, true, new double[][]{{1.5, 0, 5.2, 5.9, 4.4, 9.6}, {9.7, 0, 5.8, 14.9, 4.4, 11}, {1.2, 4.4, 1.7, 14.8, 4.65, 14.3}}),
    RULER("ruler", SoundType.WOOD, 0, true, new double[][]{{1, 0, 5.4, 15, 0.8, 8.6}}),
    SPOOL("spool", SoundType.WOOL, 0, true, new double[][]{{3.36, 0, 4.36, 8.64, 0.8, 9.64}, {3, 0, 4, 9, 7, 10}}),
    MARBLES("marbles", SoundType.GLASS, 0, true, new double[][]{{3.8, 0, 8.8, 6.2, 3.2, 11.2}, {9.45, 0, 4.95, 11.55, 2.8, 7.05}, {10.6, 0, 10.1, 12.4, 2.4, 11.9}}),
    BALL("ball", SoundType.WOOL, 0, true, new double[][]{{4.625, 0, 4.625, 11.375, 9, 11.375}}),
    PUZZLE("puzzle", SoundType.WOOL, 0, false, new double[][]{}),
    PUZZLE_STANDING("puzzle_standing", SoundType.WOOL, 0, true, new double[][]{{3, 0, 0, 12, 10.5, 2.8}}),
    GEMS("gems", SoundType.AMETHYST_CLUSTER, 0, true, new double[][]{{3.9, 0, 4.9, 6.1, 2.42, 7.1}, {8.2, 0, 8.2, 10.8, 2.86, 10.8}, {10.1, 0, 3.6, 11.9, 1.98, 5.4}, {4.7, 0, 10.7, 6.3, 1.76, 12.3}}),
    GEAR("gear", SoundType.METAL, 0, true, new double[][]{{5.12, 0, 5.12, 10.88, 1.2, 10.88}, {3.6, 0, 3.6, 12.4, 1.2, 12.4}}),
    MAGNIFIER("magnifier", SoundType.GLASS, 0, true, new double[][]{{1.4, 0, 2.9, 11.6, 1.1, 13.1}, {11.1, 0, 7.3, 15.8, 1.2, 8.7}}),
    TOY_ROCKET("toy_rocket", SoundType.WOOD, 0, true, new double[][]{{2.2, 0, 6, 13.5, 3.8, 10}}),
    MELTED_CANDLE("melted_candle", SoundType.WOOL, 11, true, new double[][]{{6.62, 0, 6.62, 12.38, 0.5, 12.38}, {6.3, 0, 6.3, 12.7, 0.5, 12.7}, {7.5, 0.5, 7.5, 11.5, 3.4, 11.5}}),
    PENNANT("pennant", SoundType.WOOD, 0, true, new double[][]{{4.96, 0, 4.96, 7.04, 0.6, 7.04}, {5.4, 0, 5.4, 6.6, 12, 6.6}}),
    PENCIL_LADDER("pencil_ladder", SoundType.WOOD, 0, true, new double[][]{{3.2, 0, 0.5, 12.8, 15, 5.5}}),
    SPRIG("sprig", SoundType.GRASS, 0, false, new double[][]{}),
    CHESTNUT_BURR("chestnut_burr", SoundType.GRASS, 0, true, new double[][]{{7.2, 0, 5.2, 10.8, 4.8, 8.8}}),
    KERUBIM_BOOK("kerubim_book", SoundType.WOOL, 0, true, new double[][]{{2, 0, 0, 14, 15.4, 4.2}}),
    CORNER_COBWEB("corner_cobweb", SoundType.WOOL, 0, false, new double[][]{}),
    WANTED_POSTER("wanted_poster", SoundType.WOOL, 0, false, new double[][]{}),
    SUNBEAM("sunbeam", SoundType.WOOL, 7, false, new double[][]{}),
    MOUSE_HOLE("mouse_hole", SoundType.WOOD, 0, true, new double[][]{{0, 0, 0, 5, 16, 16}, {11, 0, 0, 16, 16, 16}, {5, 8, 0, 11, 16, 16}, {5, 6.4, 0, 6, 8, 16}, {10, 6.4, 0, 11, 8, 16}, {6, 7.4, 0, 7, 8, 16}, {9, 7.4, 0, 10, 8, 16}});

    /** Its id, in the namespace of the mod. */
    public final String id;
    public final SoundType sound;
    /** The light it gives, 0 for none. */
    public final int light;
    /** Whether it stops what moves (the tiny ones), else one goes through it. */
    public final boolean collides;
    /** Its collision boxes facing north: x, y, z from, x, y, z to, in pixels. */
    final double[][] boxes;

    CacheDecor(String id, SoundType sound, int light, boolean collides, double[][] boxes) {
        this.id = id;
        this.sound = sound;
        this.light = light;
        this.collides = collides;
        this.boxes = boxes;
    }
}
