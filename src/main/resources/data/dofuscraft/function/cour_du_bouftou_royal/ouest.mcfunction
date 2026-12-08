# The Cour du Bouftou Royal, built toward the ouest (made by tools/structures/cour_du_bouftou_royal.py).
# place template only places a template if all its chunks are loaded (counted as if it were not turned),
# so they are loaded here, and the dungeon is placed from a marker where the player is, once they are.
data remove storage dofuscraft:cour_du_bouftou_royal placed
forceload add ~-113 ~-23 ~42 ~101
summon minecraft:marker ~ ~ ~ {Tags:["dofuscraft.cour_du_bouftou_royal","dofuscraft.cour_du_bouftou_royal.ouest"]}
tellraw @s {"text":"La Cour du Bouftou Royal se construit...","color":"gold"}
schedule function dofuscraft:cour_du_bouftou_royal/placer 20t append
