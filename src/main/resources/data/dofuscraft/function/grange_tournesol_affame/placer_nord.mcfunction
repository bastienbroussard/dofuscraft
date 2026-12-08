# The Grange du Tournesol Affamé, built toward the nord, placed from the marker of grange_tournesol_affame/nord:
# every second, the templates not placed yet (their chunks may still be generated), for up to 30 seconds.
# Which ones are placed is kept on the marker, and copied in the storage dofuscraft:grange_tournesol_affame.
data modify entity @s data.tries append value 1b
# nord_1: 37 x 22 x 37
execute unless data entity @s data.placed{nord_1:1b} store success entity @s data.placed.nord_1 byte 1 run place template dofuscraft:grange_tournesol_affame/nord_1 ~-53 ~-4 ~3 counterclockwise_90
# nord_2: 37 x 22 x 37
execute unless data entity @s data.placed{nord_2:1b} store success entity @s data.placed.nord_2 byte 1 run place template dofuscraft:grange_tournesol_affame/nord_2 ~-53 ~-4 ~-34 counterclockwise_90
# nord_3: 36 x 22 x 37
execute unless data entity @s data.placed{nord_3:1b} store success entity @s data.placed.nord_3 byte 1 run place template dofuscraft:grange_tournesol_affame/nord_3 ~-53 ~-4 ~-71 counterclockwise_90
# sud_1: 37 x 22 x 38
execute unless data entity @s data.placed{sud_1:1b} store success entity @s data.placed.sud_1 byte 1 run place template dofuscraft:grange_tournesol_affame/sud_1 ~-16 ~-4 ~3 counterclockwise_90
# sud_2: 37 x 22 x 38
execute unless data entity @s data.placed{sud_2:1b} store success entity @s data.placed.sud_2 byte 1 run place template dofuscraft:grange_tournesol_affame/sud_2 ~-16 ~-4 ~-34 counterclockwise_90
# sud_3: 36 x 22 x 38
execute unless data entity @s data.placed{sud_3:1b} store success entity @s data.placed.sud_3 byte 1 run place template dofuscraft:grange_tournesol_affame/sud_3 ~-16 ~-4 ~-71 counterclockwise_90
data modify storage dofuscraft:grange_tournesol_affame placed set from entity @s data.placed
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run tellraw @a[distance=..150] {"text":"La Grange du Tournesol Affamé est posée.","color":"gold"}
# its rooms and its doors work from then on (com.dofuscraft.dungeon, plan in data/dofuscraft/dungeon)
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run dofuscraft dungeon add grange_tournesol_affame ~ ~ ~ counterclockwise_90
execute unless data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} if data entity @s data.tries[29] run tellraw @a[distance=..150] {"text":"La Grange du Tournesol Affamé n'a pas pu être posée en entier : des chunks ne se sont pas chargés en 30 secondes, ou elle dépasse du monde. Relance la fonction au même endroit, en regardant du même côté.","color":"red"}
execute if data entity @s data.placed{nord_1:1b,nord_2:1b,nord_3:1b,sud_1:1b,sud_2:1b,sud_3:1b} run data modify entity @s data.done set value 1b
execute if data entity @s data.tries[29] run data modify entity @s data.done set value 1b
execute unless data entity @s data.done run schedule function dofuscraft:grange_tournesol_affame/placer 20t append
# placed or given up: the chunks are let go (also those someone would have force loaded there)
execute if data entity @s data.done run forceload remove ~-54 ~-107 ~22 ~42
execute if data entity @s data.done run kill @s
