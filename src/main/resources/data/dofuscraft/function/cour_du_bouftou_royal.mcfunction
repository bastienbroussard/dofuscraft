# Places the Cour du Bouftou Royal (dungeon of the Bouftou Royal) made by tools/structures/cour_du_bouftou_royal.py.
# Stand where its gate should be and look where it should go: it is built in front of you,
# 112 blocks ahead, 57 on your left, 22 on your right. Its templates are placed by the function of that side.
execute if entity @s[y_rotation=-45..45] run function dofuscraft:cour_du_bouftou_royal/sud
execute if entity @s[y_rotation=45.01..135] run function dofuscraft:cour_du_bouftou_royal/ouest
execute if entity @s[y_rotation=135.01..180] run function dofuscraft:cour_du_bouftou_royal/nord
execute if entity @s[y_rotation=-180..-135.01] run function dofuscraft:cour_du_bouftou_royal/nord
execute if entity @s[y_rotation=-135..-45.01] run function dofuscraft:cour_du_bouftou_royal/est
