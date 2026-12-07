package com.dofuscraft.registry;

import com.dofuscraft.wood.DofusWood;
import net.fabricmc.fabric.api.registry.FlammableBlockRegistry;
import net.minecraft.util.random.Weighted;
import net.minecraft.world.level.block.entity.BlockEntityTypes;
import net.minecraft.world.level.material.MapColor;

import java.util.List;

/**
 * The woods of Dofus, in place of those of Minecraft (VanillaWood): the ash (Frêne, the common wood of Dofus, like the
 * oak of Minecraft) and the chestnut (Châtaignier, warm brown wood, dark bark). The ash grows straight, sometimes branching (fancy_ash); the
 * chestnut is shorter and broader. No tree grows from 4 saplings: the elm (Orme), the biggest tree of Dofus, will.
 */
public class DofusWoodRegistry {
    public static final DofusWood ASH = new DofusWood("ash", MapColor.WOOD, MapColor.PODZOL,
            List.of(new Weighted<>("ash", 9), new Weighted<>("fancy_ash", 1)), null);
    public static final DofusWood CHESTNUT = new DofusWood("chestnut", MapColor.COLOR_BROWN, MapColor.TERRACOTTA_BROWN,
            List.of(new Weighted<>("chestnut", 1)), null);
    public static final List<DofusWood> WOODS = List.of(ASH, CHESTNUT);

    public static void registerAll() {
        // the woods are registered when this class loads; their blocks burn like the oak's (FireBlock.bootStrap)
        FlammableBlockRegistry flammable = FlammableBlockRegistry.getDefaultInstance();
        for (DofusWood wood : WOODS) {
            for (var block : List.of(wood.planks, wood.slab, wood.fenceGate, wood.fence, wood.stairs)) {
                flammable.add(block, 5, 20);
            }
            for (var block : List.of(wood.log, wood.strippedLog, wood.strippedWood, wood.wood)) {
                flammable.add(block, 5, 5);
            }
            flammable.add(wood.leaves, 30, 60);
            flammable.add(wood.shelf, 30, 20);

            // the block entities of the signs and shelves accept them
            BlockEntityTypes.SIGN.addValidBlock(wood.sign);
            BlockEntityTypes.SIGN.addValidBlock(wood.wallSign);
            BlockEntityTypes.HANGING_SIGN.addValidBlock(wood.hangingSign);
            BlockEntityTypes.HANGING_SIGN.addValidBlock(wood.wallHangingSign);
            BlockEntityTypes.SHELF.addValidBlock(wood.shelf);
        }
        // in the creative inventory, they take the place of the oak and the spruce (VanillaWood)
    }
}
