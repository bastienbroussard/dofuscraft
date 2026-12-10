# The house of Kerubim, built toward the nord (made by tools/structures/cache_de_kankreblath.py).
# place template only places a template if all its chunks are loaded: they are loaded here, and the
# house is placed from a marker where the player is, once they are.
data remove storage dofuscraft:cache_de_kankreblath placed
forceload add ~-11 ~-39 ~33 ~26
summon minecraft:marker ~ ~ ~ {Tags:["dofuscraft.cache_de_kankreblath","dofuscraft.cache_de_kankreblath.nord"]}
tellraw @s {"text":"La maison de Kerubim se construit...","color":"gold"}
schedule function dofuscraft:cache_de_kankreblath/placer 20t append
