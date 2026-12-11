# The Crypte de Kardorim, built toward the ouest (made by tools/structures/crypte_de_kardorim.py).
# place template only places a template if all its chunks are loaded (counted as if it were not turned),
# so they are loaded here, and the dungeon is placed from a marker where the player is, once they are.
data remove storage dofuscraft:crypte_de_kardorim placed
forceload add ~-138 ~-57 ~46 ~88
summon minecraft:marker ~ ~ ~ {Tags:["dofuscraft.crypte_de_kardorim","dofuscraft.crypte_de_kardorim.ouest"]}
tellraw @s {"text":"La Crypte de Kardorim se construit...","color":"gold"}
schedule function dofuscraft:crypte_de_kardorim/placer 20t append
