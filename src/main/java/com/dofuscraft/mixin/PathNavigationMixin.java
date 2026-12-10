package com.dofuscraft.mixin;

import com.dofuscraft.spell.RogueSpells;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/**
 * Near a wall of fire of a Rogue, the mobs look for longer paths than usual: theirs are at most as long as their follow
 * range, 16 blocks, so that the way round a wall halfway to a Rogue was too long for them, and they went through it.
 */
@Mixin(PathNavigation.class)
public abstract class PathNavigationMixin {
    // this much longer than usual, in blocks: more than the length of a wall
    private static final float WAY_ROUND = 16;
    // this many times more spots looked at
    private static final float MORE_NODES = 2;

    @Shadow
    @Final
    protected Mob mob;

    @ModifyVariable(method = "createPath(Ljava/util/Set;IZIF)Lnet/minecraft/world/level/pathfinder/Path;", at = @At("HEAD"), argsOnly = true)
    private float dofuscraft$wayRoundWalls(float maxPathLength) {
        return RogueSpells.isNearWalls(this.mob) ? maxPathLength + WAY_ROUND : maxPathLength;
    }

    @ModifyArg(method = "createPath(Ljava/util/Set;IZIF)Lnet/minecraft/world/level/pathfinder/Path;", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/pathfinder/PathFinder;findPath(Lnet/minecraft/world/level/PathNavigationRegion;Lnet/minecraft/world/entity/Mob;Ljava/util/Set;FIF)Lnet/minecraft/world/level/pathfinder/Path;"),
            index = 5)
    private float dofuscraft$moreNodesNearWalls(float maxVisitedNodesMultiplier) {
        return RogueSpells.isNearWalls(this.mob) ? maxVisitedNodesMultiplier * MORE_NODES : maxVisitedNodesMultiplier;
    }
}
