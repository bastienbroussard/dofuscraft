# The house of Kerubim, built toward the ouest, placed from the marker of cache_de_kankreblath/ouest:
# every second, the templates not placed yet, for up to 30 seconds.
data modify entity @s data.tries append value 1b
# maison_de_kerubim: 40 x 21 x 21
execute unless data entity @s data.placed{maison_de_kerubim:1b} store success entity @s data.placed.maison_de_kerubim byte 1 run place template dofuscraft:cache_de_kankreblath/maison_de_kerubim ~3 ~-3 ~10 180
data modify storage dofuscraft:cache_de_kankreblath placed set from entity @s data.placed
execute if data entity @s data.placed{maison_de_kerubim:1b} run tellraw @a[distance=..150] {"text":"La maison de Kerubim est posée.","color":"gold"}
# the Cache in its attic works from then on (com.dofuscraft.dungeon, plan in data/dofuscraft/dungeon)
execute if data entity @s data.placed{maison_de_kerubim:1b} run dofuscraft dungeon add cache_de_kankreblath ~ ~ ~ 180
execute unless data entity @s data.placed{maison_de_kerubim:1b} if data entity @s data.tries[29] run tellraw @a[distance=..150] {"text":"La maison de Kerubim n'a pas pu être posée en entier : des chunks ne se sont pas chargés en 30 secondes, ou elle dépasse du monde. Relance la fonction au même endroit, en regardant du même côté.","color":"red"}
execute if data entity @s data.placed{maison_de_kerubim:1b} run data modify entity @s data.done set value 1b
execute if data entity @s data.tries[29] run data modify entity @s data.done set value 1b
execute unless data entity @s data.done run schedule function dofuscraft:cache_de_kankreblath/placer 20t append
execute if data entity @s data.done run forceload remove ~-37 ~-11 ~44 ~32
execute if data entity @s data.done run kill @s
