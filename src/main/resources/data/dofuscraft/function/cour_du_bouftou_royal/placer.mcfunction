# Every second after cour_du_bouftou_royal: the dungeon is placed from each marker it left where the player stood.
execute as @e[type=minecraft:marker,tag=dofuscraft.cour_du_bouftou_royal.sud] at @s run function dofuscraft:cour_du_bouftou_royal/placer_sud
execute as @e[type=minecraft:marker,tag=dofuscraft.cour_du_bouftou_royal.ouest] at @s run function dofuscraft:cour_du_bouftou_royal/placer_ouest
execute as @e[type=minecraft:marker,tag=dofuscraft.cour_du_bouftou_royal.nord] at @s run function dofuscraft:cour_du_bouftou_royal/placer_nord
execute as @e[type=minecraft:marker,tag=dofuscraft.cour_du_bouftou_royal.est] at @s run function dofuscraft:cour_du_bouftou_royal/placer_est
