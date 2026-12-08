package com.dofuscraft.render.entity.model.equipment;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.model.geom.PartNames;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;

/**
 * The worn models of the Gobball set, for HumanoidModel: only the parts of a piece have cubes, so only they are
 * drawn, posed like the parts of the same names of the player or the armor stand (DofusEquipmentRenderer).
 * <p>
 * Generated, with their textures, by tools/models/gobball_set.py: change them there.
 */
@Environment(EnvType.CLIENT)
public final class GobballSetModels {
    private GobballSetModels() {
    }

    /** The hat: a hood of wool with the eyes of a gobball, between two curled horns. */
    public static LayerDefinition hat() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.HEAD, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-4.5F, -9F, -4.5F, 9F, 5F, 9F) // hood
                        .texOffs(30, 14).addBox(-3.5F, -10F, -3.5F, 7F, 1F, 7F) // hood_top
                        .texOffs(0, 14).addBox(-4.5F, -4F, -1.5F, 9F, 3F, 6F) // hood_back
                        .texOffs(16, 23).addBox(4.5F, -8F, 0F, 2F, 2F, 3F) // horn_left_top
                        .texOffs(0, 23).addBox(4.5F, -8F, 3F, 2F, 6F, 2F) // horn_left_back
                        .texOffs(26, 23).addBox(4.5F, -4F, 0F, 2F, 2F, 3F) // horn_left_bottom
                        .texOffs(56, 23).addBox(5F, -5F, -1F, 1F, 2F, 1F) // horn_left_tip
                        .texOffs(36, 23).addBox(-6.5F, -8F, 0F, 2F, 2F, 3F) // horn_right_top
                        .texOffs(8, 23).addBox(-6.5F, -8F, 3F, 2F, 6F, 2F) // horn_right_back
                        .texOffs(46, 23).addBox(-6.5F, -4F, 0F, 2F, 2F, 3F) // horn_right_bottom
                        .texOffs(60, 23).addBox(-6F, -5F, -1F, 1F, 2F, 1F), // horn_right_tip
                PartPose.ZERO)
                .addOrReplaceChild(PartNames.HAT, CubeListBuilder.create(), PartPose.ZERO);
        return LayerDefinition.create(mesh, 64, 32);
    }

    /** The cape: a fleece hanging from a roll of wool on the shoulders, held by two horns. */
    public static LayerDefinition cape() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.BODY, CubeListBuilder.create()
                        .texOffs(22, 0).addBox(-6F, -1F, -1.5F, 12F, 3F, 3F) // collar
                        .texOffs(0, 0).addBox(-5F, 0F, -0.5F, 10F, 13F, 1F) // fleece
                        .texOffs(0, 14).addBox(-5F, 13F, 0F, 10F, 4F, 0F) // locks
                        .texOffs(20, 14).addBox(6F, -1F, -1F, 1F, 2F, 2F) // clasp_left
                        .texOffs(26, 14).addBox(-7F, -1F, -1F, 1F, 2F, 2F), // clasp_right
                PartPose.ZERO);
        return LayerDefinition.create(mesh, 64, 32);
    }

    /** The amulet: a cord around the neck and a hooked horn hanging from a gold ring. */
    public static LayerDefinition amulet() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.BODY, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-7F, -1F, -6F, 13F, 13F, 8F) // cord
                        .texOffs(4, 21).addBox(-1F, 5F, 2F, 1F, 1F, 1F) // ring
                        .texOffs(42, 0).addBox(-2F, 6F, 2F, 2F, 3F, 2F) // horn
                        .texOffs(50, 0).addBox(-2F, 9F, 2F, 4F, 1F, 2F) // horn_bend
                        .texOffs(0, 21).addBox(1F, 7F, 2.5F, 1F, 2F, 1F), // horn_tip
                PartPose.ZERO);
        return LayerDefinition.create(mesh, 64, 32);
    }

    /** The ring: a steel band and the head of a gobball between two horns. */
    public static LayerDefinition ring() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.LEFT_ARM, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-2F, 5.5F, -2F, 4F, 1F, 4F) // band_left
                        .texOffs(0, 5).addBox(-1F, 4.5F, -3F, 2F, 2F, 1F) // head_left
                        .texOffs(12, 5).addBox(-2F, 4F, -3F, 1F, 2F, 1F) // horn_left_1
                        .texOffs(16, 5).addBox(1F, 4F, -3F, 1F, 2F, 1F), // horn_left_2
                PartPose.offset(5F, 2F, 0F));
        root.addOrReplaceChild(PartNames.RIGHT_ARM, CubeListBuilder.create()
                        .texOffs(16, 0).addBox(-2F, 5.5F, -2F, 4F, 1F, 4F) // band_right
                        .texOffs(6, 5).addBox(-1F, 4.5F, -3F, 2F, 2F, 1F) // head_right
                        .texOffs(20, 5).addBox(-2F, 4F, -3F, 1F, 2F, 1F) // horn_right_1
                        .texOffs(24, 5).addBox(1F, 4F, -3F, 1F, 2F, 1F), // horn_right_2
                PartPose.offset(-5F, 2F, 0F));
        return LayerDefinition.create(mesh, 32, 16);
    }

    /** The ring slim: a steel band and the head of a gobball between two horns, for slim arms. */
    public static LayerDefinition ringSlim() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.LEFT_ARM, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-2F, 5.5F, -2F, 3F, 1F, 4F) // band_left
                        .texOffs(0, 5).addBox(-1.5F, 4.5F, -3F, 2F, 2F, 1F) // head_left
                        .texOffs(12, 5).addBox(-2.5F, 4F, -3F, 1F, 2F, 1F) // horn_left_1
                        .texOffs(16, 5).addBox(0.5F, 4F, -3F, 1F, 2F, 1F), // horn_left_2
                PartPose.offset(5F, 2F, 0F));
        root.addOrReplaceChild(PartNames.RIGHT_ARM, CubeListBuilder.create()
                        .texOffs(14, 0).addBox(-1F, 5.5F, -2F, 3F, 1F, 4F) // band_right
                        .texOffs(6, 5).addBox(-0.5F, 4.5F, -3F, 2F, 2F, 1F) // head_right
                        .texOffs(20, 5).addBox(-1.5F, 4F, -3F, 1F, 2F, 1F) // horn_right_1
                        .texOffs(24, 5).addBox(1.5F, 4F, -3F, 1F, 2F, 1F), // horn_right_2
                PartPose.offset(-5F, 2F, 0F));
        return LayerDefinition.create(mesh, 32, 16);
    }

    /** The belt: a roll of wool on a leather strap, closed by a gold buckle between two horns. */
    public static LayerDefinition belt() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.BODY, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-4F, 8F, -2F, 8F, 2F, 4F) // strap
                        .texOffs(24, 0).addBox(-1.5F, 7.5F, -3F, 3F, 3F, 1F) // buckle
                        .texOffs(0, 6).addBox(-2.5F, 7F, -3F, 1F, 2F, 1F) // horn_1
                        .texOffs(4, 6).addBox(1.5F, 7F, -3F, 1F, 2F, 1F), // horn_2
                PartPose.ZERO);
        return LayerDefinition.create(mesh, 32, 16);
    }

    /** The boots: steel-blue leather boots strapped in front, a cuff of wool on top. */
    public static LayerDefinition boots() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.RIGHT_LEG, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-2.5F, 5F, -2.5F, 5F, 7F, 5F) // boot_right
                        .texOffs(24, 12).addBox(-2.5F, 10F, -3.5F, 5F, 2F, 1F) // toe_right
                        .texOffs(40, 0).addBox(-3F, 4F, -3F, 6F, 2F, 6F), // cuff_right
                PartPose.offset(-1.9F, 12F, 0F));
        root.addOrReplaceChild(PartNames.LEFT_LEG, CubeListBuilder.create()
                        .texOffs(20, 0).addBox(-2.5F, 5F, -2.5F, 5F, 7F, 5F) // boot_left
                        .texOffs(36, 12).addBox(-2.5F, 10F, -3.5F, 5F, 2F, 1F) // toe_left
                        .texOffs(0, 12).addBox(-3F, 4F, -3F, 6F, 2F, 6F), // cuff_left
                PartPose.offset(1.9F, 12F, 0F));
        return LayerDefinition.create(mesh, 64, 32);
    }

    /** The shield: a round cushion of wool on the forearm, two horns curling out of its top. */
    public static LayerDefinition shield() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.LEFT_ARM, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(3F, 1F, -3.5F, 2F, 8F, 7F) // wool
                        .texOffs(6, 15).addBox(3F, 0F, -2.5F, 2F, 1F, 5F) // wool_top
                        .texOffs(0, 22).addBox(3F, 9F, -2.5F, 2F, 1F, 5F) // wool_bottom
                        .texOffs(26, 0).addBox(3F, 2F, -4.5F, 2F, 6F, 1F) // wool_front
                        .texOffs(0, 15).addBox(3F, 2F, 3.5F, 2F, 6F, 1F) // wool_back
                        .texOffs(18, 0).addBox(5F, 3F, -1.5F, 1F, 4F, 3F) // bump
                        .texOffs(14, 22).addBox(3.5F, -1F, -4.5F, 1F, 2F, 1F) // horn_front
                        .texOffs(22, 22).addBox(3.5F, -2F, -5.5F, 1F, 1F, 1F) // horn_front_tip
                        .texOffs(18, 22).addBox(3.5F, -1F, 3.5F, 1F, 2F, 1F) // horn_back
                        .texOffs(26, 22).addBox(3.5F, -2F, 4.5F, 1F, 1F, 1F), // horn_back_tip
                PartPose.offset(5F, 2F, 0F));
        return LayerDefinition.create(mesh, 32, 32);
    }

    /** The shield slim: a round cushion of wool on the forearm, two horns curling out of its top, for slim arms. */
    public static LayerDefinition shieldSlim() {
        MeshDefinition mesh = emptyMesh();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.LEFT_ARM, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(2F, 1F, -3.5F, 2F, 8F, 7F) // wool
                        .texOffs(6, 15).addBox(2F, 0F, -2.5F, 2F, 1F, 5F) // wool_top
                        .texOffs(0, 22).addBox(2F, 9F, -2.5F, 2F, 1F, 5F) // wool_bottom
                        .texOffs(26, 0).addBox(2F, 2F, -4.5F, 2F, 6F, 1F) // wool_front
                        .texOffs(0, 15).addBox(2F, 2F, 3.5F, 2F, 6F, 1F) // wool_back
                        .texOffs(18, 0).addBox(4F, 3F, -1.5F, 1F, 4F, 3F) // bump
                        .texOffs(14, 22).addBox(2.5F, -1F, -4.5F, 1F, 2F, 1F) // horn_front
                        .texOffs(22, 22).addBox(2.5F, -2F, -5.5F, 1F, 1F, 1F) // horn_front_tip
                        .texOffs(18, 22).addBox(2.5F, -1F, 3.5F, 1F, 2F, 1F) // horn_back
                        .texOffs(26, 22).addBox(2.5F, -2F, 4.5F, 1F, 1F, 1F), // horn_back_tip
                PartPose.offset(5F, 2F, 0F));
        return LayerDefinition.create(mesh, 32, 32);
    }

    /** The parts of the humanoid model, all empty. */
    private static MeshDefinition emptyMesh() {
        MeshDefinition mesh = new MeshDefinition();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.HEAD, CubeListBuilder.create(), PartPose.ZERO)
                .addOrReplaceChild(PartNames.HAT, CubeListBuilder.create(), PartPose.ZERO);
        root.addOrReplaceChild(PartNames.BODY, CubeListBuilder.create(), PartPose.ZERO);
        root.addOrReplaceChild(PartNames.RIGHT_ARM, CubeListBuilder.create(), PartPose.offset(-5F, 2F, 0F));
        root.addOrReplaceChild(PartNames.LEFT_ARM, CubeListBuilder.create(), PartPose.offset(5F, 2F, 0F));
        root.addOrReplaceChild(PartNames.RIGHT_LEG, CubeListBuilder.create(), PartPose.offset(-1.9F, 12F, 0F));
        root.addOrReplaceChild(PartNames.LEFT_LEG, CubeListBuilder.create(), PartPose.offset(1.9F, 12F, 0F));
        return mesh;
    }
}
