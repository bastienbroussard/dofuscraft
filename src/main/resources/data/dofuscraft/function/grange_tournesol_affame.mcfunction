# Places the Grange du Tournesol Affamé (dungeon of the Tournesol Affamé) made by
# tools/structures/grange_tournesol_affame.py. Stand where its gate should be and look where it should go: it
# is built in front of you, 98 blocks ahead, 47 on your left, 15 on your right. Its templates are placed by
# the function of that side.
execute if entity @s[y_rotation=-45..45] run function dofuscraft:grange_tournesol_affame/sud
execute if entity @s[y_rotation=45.01..135] run function dofuscraft:grange_tournesol_affame/ouest
execute if entity @s[y_rotation=135.01..180] run function dofuscraft:grange_tournesol_affame/nord
execute if entity @s[y_rotation=-180..-135.01] run function dofuscraft:grange_tournesol_affame/nord
execute if entity @s[y_rotation=-135..-45.01] run function dofuscraft:grange_tournesol_affame/est
