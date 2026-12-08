package com.dofuscraft;

import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.render.entity.DofusEquipmentRenderer;
import com.dofuscraft.render.entity.model.equipment.*;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;

import java.util.*;
import java.util.function.Supplier;

@Environment(EnvType.CLIENT)
public class DofusEquipmentRendererRegistry {
    private static final Map<Item, List<DofusEquipmentRenderer>> RENDERERS = new HashMap<>();

    public static void registerAll() {
        // the piwi sets, a model per piece drawn with the texture of its color (and the rings a second one, for slim arms)
        DofusItemRegistry.PIWI_EQUIPMENT.forEach((color, items) -> items.forEach((type, item) -> {
            String name = BuiltInRegistries.ITEM.getKey(item).getPath();
            switch (type) {
                case HAT -> register(item, new DofusEquipmentRenderer(name, () -> new PiwiHatModel(PiwiHatModel.getTexturedModelData().bakeRoot())));
                case CLOAK -> register(item, new DofusEquipmentRenderer(name, () -> new PiwiCapeModel(PiwiCapeModel.getTexturedModelData().bakeRoot())));
                case AMULET -> register(item, new DofusEquipmentRenderer(name, () -> new PiwiAmuletModel(PiwiAmuletModel.getTexturedModelData().bakeRoot())));
                case RING -> {
                    register(item, new DofusEquipmentRenderer(name, () -> new PiwiRingModel(PiwiRingModel.getTexturedModelData().bakeRoot())));
                    register(item, new DofusEquipmentRenderer(name + "_slim", () -> new PiwiRingModel(PiwiRingModel.getSlimTexturedModelData().bakeRoot())));
                }
                case BELT -> register(item, new DofusEquipmentRenderer(name, () -> new PiwiBeltModel(PiwiBeltModel.getTexturedModelData().bakeRoot())));
                case BOOTS -> register(item, new DofusEquipmentRenderer(name, () -> new PiwiSandalsModel(PiwiSandalsModel.getTexturedModelData().bakeRoot())));
            }
        }));

        // the gobball set, its models made by tools/models/gobball_set.py (and the ring and the shield a second one, for
        // slim arms); its hammer is drawn in the hand only, as it is held (see WeaponHolding)
        register(DofusItemRegistry.GOBBALL_HAT, generated("gobball_hat", GobballSetModels::hat));
        register(DofusItemRegistry.GOBBALL_CAPE, generated("gobball_cape", GobballSetModels::cape));
        register(DofusItemRegistry.GOBBALL_AMULET, generated("gobball_amulet", GobballSetModels::amulet));
        register(DofusItemRegistry.GOBBALL_RING, generated("gobball_ring", GobballSetModels::ring));
        register(DofusItemRegistry.GOBBALL_RING, generated("gobball_ring_slim", GobballSetModels::ringSlim));
        register(DofusItemRegistry.GOBBALL_BELT, generated("gobball_belt", GobballSetModels::belt));
        register(DofusItemRegistry.GOBBALL_BOOTS, generated("gobball_boots", GobballSetModels::boots));
        register(DofusItemRegistry.GOBBALL_SHIELD, generated("gobball_shield", GobballSetModels::shield));
        register(DofusItemRegistry.GOBBALL_SHIELD, generated("gobball_shield_slim", GobballSetModels::shieldSlim));
    }

    // a piece whose layer has cubes only in its own parts, so that a plain humanoid model draws nothing else
    private static DofusEquipmentRenderer generated(String texture, Supplier<LayerDefinition> layer) {
        return new DofusEquipmentRenderer(texture, () -> new HumanoidModel<>(layer.get().bakeRoot()));
    }

    private static void register(Item item, DofusEquipmentRenderer renderer) {
        if (RENDERERS.containsKey(item)) {
            var renderers = RENDERERS.get(item);
            renderers.add(renderer);
        }
        else {
            var renderers = new ArrayList<DofusEquipmentRenderer>();
            renderers.add(renderer);
            RENDERERS.put(item, renderers);
        }
    }

    public static DofusEquipmentRenderer getRenderer(Item item, boolean isSlim) {
        if (RENDERERS.containsKey(item)) {
            var renderers = RENDERERS.get(item);
            if (isSlim && renderers.size() == 2) {
                return renderers.get(1);
            }
            else {
                return renderers.get(0);
            }
        }
        else {
            return null;
        }
    }
}
