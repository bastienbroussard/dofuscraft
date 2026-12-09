# Places the house of Kerubim and the Cache de Kankreblath in its attic, made by tools/structures/cache_de_kankreblath.py.
# Stand where its porch should be and look where it should go: it is built in front of you,
# 36 blocks ahead, 10 on your left, 10 on your right.
execute if entity @s[y_rotation=-45..45] run function dofuscraft:cache_de_kankreblath/sud
execute if entity @s[y_rotation=45.01..135] run function dofuscraft:cache_de_kankreblath/ouest
execute if entity @s[y_rotation=135.01..180] run function dofuscraft:cache_de_kankreblath/nord
execute if entity @s[y_rotation=-180..-135.01] run function dofuscraft:cache_de_kankreblath/nord
execute if entity @s[y_rotation=-135..-45.01] run function dofuscraft:cache_de_kankreblath/est
