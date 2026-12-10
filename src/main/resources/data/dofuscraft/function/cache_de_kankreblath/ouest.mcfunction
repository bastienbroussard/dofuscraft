# The house of Kerubim, built toward the ouest (made by tools/structures/cache_de_kankreblath.py).
# place template only places a template if all its chunks are loaded: they are loaded here, and the
# house is placed from a marker where the player is, once they are.
data remove storage dofuscraft:cache_de_kankreblath placed
forceload add ~-39 ~-12 ~46 ~33
summon minecraft:marker ~ ~ ~ {Tags:["dofuscraft.cache_de_kankreblath","dofuscraft.cache_de_kankreblath.ouest"]}
tellraw @s {"text":"La maison de Kerubim se construit...","color":"gold"}
schedule function dofuscraft:cache_de_kankreblath/placer 20t append
