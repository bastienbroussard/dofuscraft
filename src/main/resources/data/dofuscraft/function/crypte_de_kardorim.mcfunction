# Places the Crypte de Kardorim (dungeon of Kardorim) made by tools/structures/crypte_de_kardorim.py.
# Stand where the path to its chapel should start and look where it should go: it is built in front of you,
# 137 blocks ahead, 39 on your left, 56 on your right. Its templates are placed by the function
# of that side.
execute if entity @s[y_rotation=-45..45] run function dofuscraft:crypte_de_kardorim/sud
execute if entity @s[y_rotation=45.01..135] run function dofuscraft:crypte_de_kardorim/ouest
execute if entity @s[y_rotation=135.01..180] run function dofuscraft:crypte_de_kardorim/nord
execute if entity @s[y_rotation=-180..-135.01] run function dofuscraft:crypte_de_kardorim/nord
execute if entity @s[y_rotation=-135..-45.01] run function dofuscraft:crypte_de_kardorim/est
