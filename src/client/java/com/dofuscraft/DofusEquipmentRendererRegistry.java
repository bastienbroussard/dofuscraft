package com.dofuscraft;

import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.render.entity.DofusEquipmentRenderer;
import com.dofuscraft.render.entity.model.equipment.*;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;

import java.util.*;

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
