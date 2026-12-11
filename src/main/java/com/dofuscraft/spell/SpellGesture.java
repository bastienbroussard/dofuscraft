package com.dofuscraft.spell;

/**
 * How a player moves as he casts a spell, played on the clients: by his own as he casts it, by those of the players
 * around as the server tells them (SpellGesturePayload). See IopSpells#gesturedByClient.
 */
public enum SpellGesture {
    /** Pression: the Iop takes his sword in both hands and plants it in the ground in front of him. */
    PLANT_SWORD,
    /** Concentration: the Iop points his sword forward, and raises it up and back as the fists close on his target. */
    RAISE_SWORD,
    /** Bond: the Iop leaps, his sword pointed forward, and raises it up and back as he lands. */
    LEAP,
    /**
     * A hammer (HammerItem): raised up and behind the head as long as the player holds the use key, slammed on the ground in front
     * of him as he lets it go. Told to the players around as he slams it: they see him raise it as he uses it.
     */
    RAISE_HAMMER,
    /** Explobombe: the Rogue raises the bomb in his hand over his shoulder and throws it, his hand empty a moment. */
    THROW_BOMB,
    /** Détonateur: the Rogue raises his detonator and pushes its handle down. */
    PRESS_DETONATOR,
    /**
     * Pulsar, Botte: the Rogue points his blunderbuss forward and fires, its kick throwing it up, then spins it around
     * his finger.
     */
    SHOOT,
    /**
     * Gelure, Ralentissement, Pétrification: the Xélor points the hand of his clock at his target, and strikes down with
     * it as the spell hits.
     */
    POINT_CLOCK_HAND,
    /** Téléportation: the Xélor raises the hand of his clock as he is taken away, and lowers it where he comes. */
    RAISE_CLOCK_HAND
}
