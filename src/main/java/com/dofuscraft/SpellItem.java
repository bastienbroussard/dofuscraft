package com.dofuscraft;

import com.dofuscraft.entity.spell.HandEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;

public class SpellItem extends Item {
    public SpellItem(Item.Properties settings) {
        super(settings.stacksTo(1));
    }

    @Override
    public InteractionResult use(Level world, Player user, InteractionHand hand) {
        if (hand == InteractionHand.MAIN_HAND) {
            var hit = user.pick(1000, 0, false);
            switch (hit.getType()) {
                case HitResult.Type.BLOCK:
                    var handEntity = new HandEntity(DofusEntityRegistry.HAND, world);
                    handEntity.setPos(hit.getLocation().x, hit.getLocation().y, hit.getLocation().z);
                    world.addFreshEntity(handEntity);

                    world.playSound(null, ((BlockHitResult)hit).getBlockPos(), DofusSoundEventRegistry.HAND, SoundSource.PLAYERS);
                    break;
            }
        }

        return super.use(world, user, hand);
    }
}
