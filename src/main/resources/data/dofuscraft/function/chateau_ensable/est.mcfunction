# The Château Ensablé, built toward the est (made by tools/structures/sandy_castle.py).
# place template only places a template if all its chunks are loaded (counted as if it were not turned),
# so they are loaded here, and the castle is placed from a marker where the player is, once they are.
data remove storage dofuscraft:chateau_ensable placed
forceload add ~1 ~-34 ~88 ~43
summon minecraft:marker ~ ~ ~ {Tags:["dofuscraft.chateau_ensable","dofuscraft.chateau_ensable.est"]}
tellraw @s {"text":"Le Château Ensablé se construit...","color":"gold"}
schedule function dofuscraft:chateau_ensable/placer 20t append
