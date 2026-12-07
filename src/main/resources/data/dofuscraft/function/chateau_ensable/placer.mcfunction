# Every second after chateau_ensable: the castle is placed from each marker it left where the player stood.
execute as @e[type=minecraft:marker,tag=dofuscraft.chateau_ensable.sud] at @s run function dofuscraft:chateau_ensable/placer_sud
execute as @e[type=minecraft:marker,tag=dofuscraft.chateau_ensable.ouest] at @s run function dofuscraft:chateau_ensable/placer_ouest
execute as @e[type=minecraft:marker,tag=dofuscraft.chateau_ensable.nord] at @s run function dofuscraft:chateau_ensable/placer_nord
execute as @e[type=minecraft:marker,tag=dofuscraft.chateau_ensable.est] at @s run function dofuscraft:chateau_ensable/placer_est
