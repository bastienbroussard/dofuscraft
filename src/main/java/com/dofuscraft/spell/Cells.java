package com.dofuscraft.spell;

import net.minecraft.world.entity.LivingEntity;

/**
 * The cells of Dofus in blocks, the same everywhere: one each for the pushes and the zones. The ranges are counted from
 * contact, as far here as a creature can stand from another without touching it: a range of 1 is 2 blocks, and each cell
 * more a block more. Only the rooms of the dungeons have a scale of their own. For a tiny caster, times his size (see
 * Miniature).
 */
public final class Cells {
    // what a range is longer than its cells
    private static final double CONTACT = 1;

    private Cells() {
    }

    /** A range of that many cells, from the middle of the caster; a zone around himself too, reaching as far. */
    public static double range(double cells) {
        return cells + CONTACT;
    }

    /** The radius of a zone of that many cells around the one in its middle, where a spell lands. */
    public static double zone(double cells) {
        return cells + 0.5;
    }

    /**
     * How far the look of a creature goes for a range along the ground from its feet: its eyes are above it. In blocks,
     * its size included.
     */
    public static double look(LivingEntity caster, double range) {
        return Math.hypot(range, caster.getEyeHeight());
    }
}
