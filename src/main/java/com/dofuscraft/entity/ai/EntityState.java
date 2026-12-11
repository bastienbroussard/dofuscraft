package com.dofuscraft.entity.ai;

public enum EntityState {
    IDLING,
    WAITING,
    APPROACHING,
    ATTACKING,
    FLEEING,
    ROARING,
    // lowering the head before a charge
    PREPARING_CHARGE,
    CHARGING,
    // dazed after hitting a wall or an obstacle
    STUNNED,
    // walking sideways relative to the target
    STRAFING,
    // digging the ground to throw what comes out
    THROWING_ROCK,
    // rearing up to slam the ground
    STOMPING,
    // spitting at the target
    SPITTING,
    // calling its allies to the attack
    RALLYING,
    // casting a spell around it, on the players and its allies nearby
    CASTING,
    // gone under the ground, swimming in it
    BURROWING,
    // healing itself and its allies nearby
    HEALING,
    // soaking up water, swelling, before wringing itself out all around it
    SOAKING,
    // wrung out, dry and shrunk: it stands there, weaker, for a while
    DRIED,
    // its entrance as it appears (a boss), see DofusMobEntity#spawnState
    ENTERING,
    // spinning on itself, hitting all around it
    SPINNING,
    // calling another mob at its side
    SUMMONING,
    // the head of Kardorim lost (see KardorimEntity): falling to pieces, a heap of bones, then back on his feet
    COLLAPSING,
    SCATTERED,
    RISING
}
