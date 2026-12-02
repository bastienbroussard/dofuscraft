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
    RALLYING
}
