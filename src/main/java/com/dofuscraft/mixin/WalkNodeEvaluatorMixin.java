package com.dofuscraft.mixin;

import com.dofuscraft.spell.RogueSpells;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.pathfinder.PathType;
import net.minecraft.world.level.pathfinder.PathfindingContext;
import net.minecraft.world.level.pathfinder.WalkNodeEvaluator;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * The mobs go round the walls of fire of the Rogues and their bombs (RogueSpells#isBarred) like round the fires of
 * vanilla: their cells cost as much to walk in, a bit less next to them. They still go through one when there is no
 * other way, or only one much longer. How far they look for it: see PathNavigationMixin. The tiny mobs: see
 * FinePathNavigation.
 */
@Mixin(WalkNodeEvaluator.class)
public abstract class WalkNodeEvaluatorMixin {
    @Inject(method = "getPathTypeOfMob", at = @At("RETURN"), cancellable = true)
    private void dofuscraft$wallOfFire(PathfindingContext context, int x, int y, int z, Mob mob, CallbackInfoReturnable<PathType> callback) {
        PathType type = callback.getReturnValue();
        // in the air or not to be walked in: the same
        if (type == PathType.OPEN || mob.getPathfindingMalus(type) < 0) {
            return;
        }
        // where it stands on this node: in the middle of the blocks it takes up, see Path#getEntityPosAtNode
        double middle = Mth.floor(mob.getBbWidth() + 1) / 2.0;
        AABB box = AABB.ofSize(mob.position(), mob.getBbWidth(), 1, mob.getBbWidth())
                .move(x + middle - mob.getX(), y + 0.5 - mob.getY(), z + middle - mob.getZ());
        PathType fire = RogueSpells.isBarred(mob, box) ? PathType.FIRE
                : RogueSpells.burns(mob, box.inflate(0.5, 0, 0.5)) ? PathType.FIRE_IN_NEIGHBOR : null;
        if (fire != null && mob.getPathfindingMalus(fire) > mob.getPathfindingMalus(type)) {
            callback.setReturnValue(fire);
        }
    }
}
