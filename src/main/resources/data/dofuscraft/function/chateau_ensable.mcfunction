# Places the Château Ensablé (dungeon of Mob l'Éponge) made by tools/structures/sandy_castle.py.
# Stand where its entrance should be and look where it should go: it is built in front of you, its
# gatehouse just ahead, its sea wall on your right. Its templates are placed by the function of that side.
execute if entity @s[y_rotation=-45..45] run function dofuscraft:chateau_ensable/sud
execute if entity @s[y_rotation=45.01..135] run function dofuscraft:chateau_ensable/ouest
execute if entity @s[y_rotation=135.01..180] run function dofuscraft:chateau_ensable/nord
execute if entity @s[y_rotation=-180..-135.01] run function dofuscraft:chateau_ensable/nord
execute if entity @s[y_rotation=-135..-45.01] run function dofuscraft:chateau_ensable/est
