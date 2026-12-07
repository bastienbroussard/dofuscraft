# The Château Ensablé, built toward the nord, placed from the marker of chateau_ensable/nord: every second,
# the templates not placed yet (their chunks may still be generated), for up to 30 seconds. Which ones are
# placed is kept on the marker, and copied in the storage dofuscraft:chateau_ensable.
data modify entity @s data.tries append value 1b
# nord_est: 38 x 47 x 37
execute unless data entity @s data.placed{nord_est:1b} store success entity @s data.placed.nord_est byte 1 run place template dofuscraft:chateau_ensable/nord_est ~-33 ~-4 ~-49 counterclockwise_90
# nord_ouest: 47 x 47 x 37
execute unless data entity @s data.placed{nord_ouest:1b} store success entity @s data.placed.nord_ouest byte 1 run place template dofuscraft:chateau_ensable/nord_ouest ~-33 ~-4 ~-2 counterclockwise_90
# sud_est: 38 x 47 x 38
execute unless data entity @s data.placed{sud_est:1b} store success entity @s data.placed.sud_est byte 1 run place template dofuscraft:chateau_ensable/sud_est ~4 ~-4 ~-49 counterclockwise_90
# sud_ouest: 47 x 47 x 38
execute unless data entity @s data.placed{sud_ouest:1b} store success entity @s data.placed.sud_ouest byte 1 run place template dofuscraft:chateau_ensable/sud_ouest ~4 ~-4 ~-2 counterclockwise_90
data modify storage dofuscraft:chateau_ensable placed set from entity @s data.placed
execute if data entity @s data.placed{nord_est:1b,nord_ouest:1b,sud_est:1b,sud_ouest:1b} run tellraw @a[distance=..150] {"text":"Le Château Ensablé est posé.","color":"gold"}
# its rooms and its doors work from then on (com.dofuscraft.dungeon, plan in data/dofuscraft/dungeon)
execute if data entity @s data.placed{nord_est:1b,nord_ouest:1b,sud_est:1b,sud_ouest:1b} run dofuscraft dungeon add chateau_ensable ~ ~ ~ counterclockwise_90
execute unless data entity @s data.placed{nord_est:1b,nord_ouest:1b,sud_est:1b,sud_ouest:1b} if data entity @s data.tries[29] run tellraw @a[distance=..150] {"text":"Le Château Ensablé n'a pas pu être posé en entier : des chunks ne se sont pas chargés en 30 secondes, ou il dépasse du monde. Relance la fonction au même endroit, en regardant du même côté.","color":"red"}
execute if data entity @s data.placed{nord_est:1b,nord_ouest:1b,sud_est:1b,sud_ouest:1b} run data modify entity @s data.done set value 1b
execute if data entity @s data.tries[29] run data modify entity @s data.done set value 1b
execute unless data entity @s data.done run schedule function dofuscraft:chateau_ensable/placer 20t append
# placed or given up: the chunks are let go (also those someone would have force loaded there)
execute if data entity @s data.done run forceload remove ~-34 ~-87 ~52 ~37
execute if data entity @s data.done run kill @s
