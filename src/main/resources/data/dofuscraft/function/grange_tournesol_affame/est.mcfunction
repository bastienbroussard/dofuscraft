# The Grange du Tournesol Affamé, built toward the est (made by tools/structures/grange_tournesol_affame.py).
# place template only places a template if all its chunks are loaded (counted as if it were not turned),
# so they are loaded here, and the farm is placed from a marker where the player is, once they are.
data remove storage dofuscraft:grange_tournesol_affame placed
forceload add ~-4 ~-54 ~108 ~23
summon minecraft:marker ~ ~ ~ {Tags:["dofuscraft.grange_tournesol_affame","dofuscraft.grange_tournesol_affame.est"]}
tellraw @s {"text":"La Grange du Tournesol Affamé se construit...","color":"gold"}
schedule function dofuscraft:grange_tournesol_affame/placer 20t append
