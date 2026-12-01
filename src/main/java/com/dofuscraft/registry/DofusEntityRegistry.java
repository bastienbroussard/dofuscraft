package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.GobballEntity;
import com.dofuscraft.entity.GroundShockwaveEntity;
import com.dofuscraft.entity.PiwiEntity;
import com.dofuscraft.entity.RoyalGobballEntity;
import com.dofuscraft.entity.RoyalGobballRockEntity;
import com.dofuscraft.entity.TelegraphEntity;
import com.dofuscraft.entity.spell.HandEntity;
import com.dofuscraft.entity.spell.RetreatArrowEntity;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;

import java.util.LinkedHashMap;
import java.util.Map;

public class DofusEntityRegistry {
    // misc
    public static final EntityType<TelegraphEntity> TELEGRAPH = register("telegraph", 1, 1, TelegraphEntity::new, MobCategory.MISC);

    // mobs
    // a piwi per color, like in Dofus: dofuscraft:red_piwi...
    public static final Map<String, EntityType<PiwiEntity>> PIWIS = new LinkedHashMap<>();

    static {
        for (String color : DofusItemRegistry.PIWI_COLORS) {
            PIWIS.put(color, register(color + "_piwi", 0.75f, 0.75f, (type, world) -> new PiwiEntity(type, world, color), MobCategory.CREATURE));
        }
    }

    public static final EntityType<GobballEntity> GOBBALL = register("gobball", 0.9f, 1f, GobballEntity::new, MobCategory.MONSTER);
    // its model is drawn 1.25 times bigger: about 2 blocks wide and 2.4 tall without the horns and the crown
    public static final EntityType<RoyalGobballEntity> ROYAL_GOBBALL = register("royal_gobball", 2f, 2.4f, RoyalGobballEntity::new, MobCategory.MONSTER);
    // the clod of earth it throws, tracked like the vanilla thrown items
    public static final EntityType<RoyalGobballRockEntity> ROYAL_GOBBALL_ROCK = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "royal_gobball_rock"),
            EntityType.Builder.<RoyalGobballRockEntity>of(RoyalGobballRockEntity::new, MobCategory.MISC)
                    .sized(0.9f, 0.9f)
                    .clientTrackingRange(4)
                    .updateInterval(10)
                    .noSave()
                    .build(key("royal_gobball_rock")));
    // the shockwave its stomp sends along the ground: lives a few seconds, never saved
    public static final EntityType<GroundShockwaveEntity> GROUND_SHOCKWAVE = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "ground_shockwave"),
            EntityType.Builder.<GroundShockwaveEntity>of(GroundShockwaveEntity::new, MobCategory.MISC)
                    .sized(1f, 0.5f)
                    .clientTrackingRange(8)
                    .noSave()
                    .fireImmune()
                    .build(key("ground_shockwave")));

    // spells
    public static final EntityType<HandEntity> HAND = register("hand", 1f, 1f, HandEntity::new, MobCategory.MISC);
    // the arrow of the Flèche de Recul, tracked like the vanilla arrows: the client moves it between updates
    public static final EntityType<RetreatArrowEntity> RETREAT_ARROW = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "retreat_arrow"),
            EntityType.Builder.<RetreatArrowEntity>of(RetreatArrowEntity::new, MobCategory.MISC)
                    .sized(0.5f, 0.5f)
                    .clientTrackingRange(4)
                    .updateInterval(20)
                    .noSave()
                    .build(key("retreat_arrow")));

    /**
     * Called by the common initializer: attributes must also exist on a dedicated server.
     */
    public static void registerAttributes() {
        PIWIS.values().forEach(piwi -> FabricDefaultAttributeRegistry.register(piwi, PiwiEntity.createPiwiAttributes()));
        FabricDefaultAttributeRegistry.register(ROYAL_GOBBALL, RoyalGobballEntity.createRoyalGobballAttributes());
        FabricDefaultAttributeRegistry.register(GOBBALL, GobballEntity.createGobballAttributes());
    }

    private static <E extends Entity> EntityType<E> register(
            String name, float width, float height, EntityType.EntityFactory<E> entityType, MobCategory spawnGroup) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name),
                EntityType.Builder.of(entityType, spawnGroup)
                        .sized(width, height)
                        .build(key(name)));
    }

    private static ResourceKey<EntityType<?>> key(String name) {
        return ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name));
    }
}
