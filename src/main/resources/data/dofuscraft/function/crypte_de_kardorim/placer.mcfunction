# Every second after crypte_de_kardorim: the dungeon is placed from each marker it left where the player stood.
execute as @e[type=minecraft:marker,tag=dofuscraft.crypte_de_kardorim.sud] at @s run function dofuscraft:crypte_de_kardorim/placer_sud
execute as @e[type=minecraft:marker,tag=dofuscraft.crypte_de_kardorim.ouest] at @s run function dofuscraft:crypte_de_kardorim/placer_ouest
execute as @e[type=minecraft:marker,tag=dofuscraft.crypte_de_kardorim.nord] at @s run function dofuscraft:crypte_de_kardorim/placer_nord
execute as @e[type=minecraft:marker,tag=dofuscraft.crypte_de_kardorim.est] at @s run function dofuscraft:crypte_de_kardorim/placer_est
