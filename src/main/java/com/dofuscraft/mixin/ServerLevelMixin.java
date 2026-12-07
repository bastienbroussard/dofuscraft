package com.dofuscraft.mixin;

import com.dofuscraft.VanillaMobs;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ExperienceOrb;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.stream.Stream;

/**
 * Entities kept out of the world:
 * <ul>
 * <li>experience orbs: those made by hand (breeding, trading, fishing...) never get into it, see VanillaExperience;</li>
 * <li>the mobs of Minecraft, see VanillaMobs: neither those spawned (spawn eggs, spawners, commands...) nor those of
 * the structures generated with a chunk (villages...).</li>
 * </ul>
 */
@Mixin(ServerLevel.class)
public abstract class ServerLevelMixin {
    @Inject(method = "addFreshEntity", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$keepOut(Entity entity, CallbackInfoReturnable<Boolean> callback) {
        if (entity instanceof ExperienceOrb || VanillaMobs.isKeptOut(entity)) {
            callback.setReturnValue(false);
        }
    }

    @ModifyVariable(method = {"addWorldGenChunkEntities", "addLegacyChunkEntities"}, at = @At("HEAD"), argsOnly = true)
    private Stream<Entity> dofuscraft$noGeneratedVanillaMobs(Stream<Entity> entities) {
        return entities.filter(entity -> !VanillaMobs.isKeptOut(entity));
    }
}
