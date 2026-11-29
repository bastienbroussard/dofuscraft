package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.PiwiEntity;
import com.dofuscraft.entity.RoyalGobballEntity;
import com.dofuscraft.entity.TelegraphEntity;
import com.dofuscraft.entity.spell.HandEntity;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricEntityTypeBuilder;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityDimensions;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.util.Identifier;

public class DofusEntityRegistry {
    // misc
    public static final EntityType<TelegraphEntity> TELEGRAPH = register("telegraph", 1, 1, TelegraphEntity::new, SpawnGroup.MISC);

    // mobs
    public static final EntityType<PiwiEntity> PIWI = register("piwi", 0.75f, 0.75f, PiwiEntity::new, SpawnGroup.CREATURE);
    // its animations scale the model by 1.5: about 2.1 blocks wide and 2.5 tall in game
    public static final EntityType<RoyalGobballEntity> ROYAL_GOBBALL = register("royal_gobball", 2f, 2.4f, RoyalGobballEntity::new, SpawnGroup.MONSTER);

    // spells
    public static final EntityType<HandEntity> HAND = register("hand", 1f, 1f, HandEntity::new, SpawnGroup.MISC);

    /**
     * Called by the common initializer: attributes must also exist on a dedicated server.
     */
    public static void registerAttributes() {
        FabricDefaultAttributeRegistry.register(PIWI, PiwiEntity.createMobAttributes());
        FabricDefaultAttributeRegistry.register(ROYAL_GOBBALL, RoyalGobballEntity.createRoyalGobballAttributes());
    }

    private static <E extends Entity> EntityType<E> register(
            String name, float width, float height, EntityType.EntityFactory<E> entityType, SpawnGroup spawnGroup) {
        return Registry.register(Registries.ENTITY_TYPE,
                new Identifier(DofusCraft.MOD_ID, name),
                FabricEntityTypeBuilder
                        .create(spawnGroup, entityType)
                        .dimensions(EntityDimensions.fixed(width, height))
                        .build());
    }
}
