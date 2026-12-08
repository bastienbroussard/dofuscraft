# The Cour du Bouftou Royal, built toward the nord, placed from the marker of cour_du_bouftou_royal/nord:
# every second, the templates not placed yet (their chunks may still be generated), for up to 30 seconds.
# Which ones are placed is kept on the marker, and copied in the storage dofuscraft:cour_du_bouftou_royal.
data modify entity @s data.tries append value 1b
# nord_1: 38 x 28 x 43
execute unless data entity @s data.placed{nord_1:1b} store success entity @s data.placed.nord_1 byte 1 run place template dofuscraft:cour_du_bouftou_royal/nord_1 ~-57 ~-4 ~3 counterclockwise_90
# nord_2: 38 x 28 x 43
execute unless data entity @s data.placed{nord_2:1b} store success entity @s data.placed.nord_2 byte 1 run place template dofuscraft:cour_du_bouftou_royal/nord_2 ~-57 ~-4 ~-35 counterclockwise_90
# nord_3: 40 x 28 x 43
execute unless data entity @s data.placed{nord_3:1b} store success entity @s data.placed.nord_3 byte 1 run place template dofuscraft:cour_du_bouftou_royal/nord_3 ~-57 ~-4 ~-73 counterclockwise_90
# sud_1: 38 x 28 x 37
execute unless data entity @s data.placed{sud_1:1b} store success entity @s data.placed.sud_1 byte 1 run place template dofuscraft:cour_du_bouftou_royal/sud_1 ~-14 ~-4 ~3 counterclockwise_90
# sud_2: 38 x 28 x 37
execute unless data entity @s data.placed{sud_2:1b} store success entity @s data.placed.sud_2 byte 1 run place template dofuscraft:cour_du_bouftou_royal/sud_2 ~-14 ~-4 ~-35 counterclockwise_90
# sud_3: 40 x 28 x 37
execute unless data entity @s data.placed{sud_3:1b} store success entity @s data.placed.sud_3 byte 1 run place template dofuscraft:cour_du_bouftou_royal/sud_3 ~-14 ~-4 ~-73 counterclockwise_90
data modify storage dofuscraft:cour_du_bouftou_royal placed set from entity @s data.placed
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run tellraw @a[distance=..150] {"text":"La Cour du Bouftou Royal est posée.","color":"gold"}
# its rooms and its doors work from then on (com.dofuscraft.dungeon, plan in data/dofuscraft/dungeon)
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run dofuscraft dungeon add cour_du_bouftou_royal ~ ~ ~ counterclockwise_90
execute unless data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} if data entity @s data.tries[29] run tellraw @a[distance=..150] {"text":"La Cour du Bouftou Royal n'a pas pu être posée en entier : des chunks ne se sont pas chargés en 30 secondes, ou elle dépasse du monde. Relance la fonction au même endroit, en regardant du même côté.","color":"red"}
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run data modify entity @s data.done set value 1b
execute if data entity @s data.tries[29] run data modify entity @s data.done set value 1b
execute unless data entity @s data.done run schedule function dofuscraft:cour_du_bouftou_royal/placer 20t append
# placed or given up: the chunks are let go (also those someone would have force loaded there)
execute if data entity @s data.done run forceload remove ~-58 ~-113 ~27 ~47
execute if data entity @s data.done run kill @s
