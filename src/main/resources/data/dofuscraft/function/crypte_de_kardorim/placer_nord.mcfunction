# The Crypte de Kardorim, built toward the nord, placed from the marker of crypte_de_kardorim/nord:
# every second, the templates not placed yet (their chunks may still be generated), for up to 30 seconds.
# Which ones are placed is kept on the marker, and copied in the storage dofuscraft:crypte_de_kardorim.
data modify entity @s data.tries append value 1b
# nord_1: 44 x 28 x 48
execute unless data entity @s data.placed{nord_1:1b} store success entity @s data.placed.nord_1 byte 1 run place template dofuscraft:crypte_de_kardorim/nord_1 ~-39 ~-4 ~1 counterclockwise_90
# nord_2: 47 x 28 x 48
execute unless data entity @s data.placed{nord_2:1b} store success entity @s data.placed.nord_2 byte 1 run place template dofuscraft:crypte_de_kardorim/nord_2 ~-39 ~-4 ~-43 counterclockwise_90
# nord_3: 48 x 28 x 48
execute unless data entity @s data.placed{nord_3:1b} store success entity @s data.placed.nord_3 byte 1 run place template dofuscraft:crypte_de_kardorim/nord_3 ~-39 ~-4 ~-90 counterclockwise_90
# sud_1: 44 x 28 x 48
execute unless data entity @s data.placed{sud_1:1b} store success entity @s data.placed.sud_1 byte 1 run place template dofuscraft:crypte_de_kardorim/sud_1 ~9 ~-4 ~1 counterclockwise_90
# sud_2: 47 x 28 x 48
execute unless data entity @s data.placed{sud_2:1b} store success entity @s data.placed.sud_2 byte 1 run place template dofuscraft:crypte_de_kardorim/sud_2 ~9 ~-4 ~-43 counterclockwise_90
# sud_3: 48 x 28 x 48
execute unless data entity @s data.placed{sud_3:1b} store success entity @s data.placed.sud_3 byte 1 run place template dofuscraft:crypte_de_kardorim/sud_3 ~9 ~-4 ~-90 counterclockwise_90
data modify storage dofuscraft:crypte_de_kardorim placed set from entity @s data.placed
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run tellraw @a[distance=..150] {"text":"La Crypte de Kardorim est posée.","color":"gold"}
# its rooms and its doors work from then on (com.dofuscraft.dungeon, plan in data/dofuscraft/dungeon)
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run dofuscraft dungeon add crypte_de_kardorim ~ ~ ~ counterclockwise_90
execute unless data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} if data entity @s data.tries[29] run tellraw @a[distance=..150] {"text":"La Crypte de Kardorim n'a pas pu être posée en entier : des chunks ne se sont pas chargés en 30 secondes, ou elle dépasse du monde. Relance la fonction au même endroit, en regardant du même côté.","color":"red"}
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run data modify entity @s data.done set value 1b
execute if data entity @s data.tries[29] run data modify entity @s data.done set value 1b
execute unless data entity @s data.done run schedule function dofuscraft:crypte_de_kardorim/placer 20t append
# placed or given up: the chunks are let go (also those someone would have force loaded there)
execute if data entity @s data.done run forceload remove ~-40 ~-138 ~58 ~50
execute if data entity @s data.done run kill @s
