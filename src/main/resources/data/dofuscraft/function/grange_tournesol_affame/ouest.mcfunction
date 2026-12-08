# The Grange du Tournesol Affamé, built toward the ouest (made by tools/structures/grange_tournesol_affame.py).
# place template only places a template if all its chunks are loaded (counted as if it were not turned),
# so they are loaded here, and the farm is placed from a marker where the player is, once they are.
data remove storage dofuscraft:grange_tournesol_affame placed
forceload add ~-107 ~-22 ~41 ~91
summon minecraft:marker ~ ~ ~ {Tags:["dofuscraft.grange_tournesol_affame","dofuscraft.grange_tournesol_affame.ouest"]}
tellraw @s {"text":"La Grange du Tournesol Affamé se construit...","color":"gold"}
schedule function dofuscraft:grange_tournesol_affame/placer 20t append
