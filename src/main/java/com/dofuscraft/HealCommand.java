package com.dofuscraft;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;

import java.util.Collection;
import java.util.List;

/**
 * /heal, the other way round of /damage, for the tests in game:
 * <ul>
 * <li>/heal: all its health back to the one who runs it;</li>
 * <li>/heal &lt;targets&gt;: all their health back to them (players or mobs);</li>
 * <li>/heal &lt;targets&gt; &lt;amount&gt;: that much health back, in the points of /damage.</li>
 * </ul>
 */
public final class HealCommand {
    // all its health back
    private static final float FULL = -1;

    private HealCommand() {
    }

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, context, selection) -> registerCommand(dispatcher));
    }

    private static void registerCommand(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(Commands.literal("heal")
                .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                .executes(context -> heal(context.getSource(), List.of(context.getSource().getEntityOrException()), FULL))
                .then(Commands.argument("targets", EntityArgument.entities())
                        .executes(context -> heal(context.getSource(), EntityArgument.getEntities(context, "targets"), FULL))
                        .then(Commands.argument("amount", FloatArgumentType.floatArg(0))
                                .executes(context -> heal(context.getSource(), EntityArgument.getEntities(context, "targets"),
                                        FloatArgumentType.getFloat(context, "amount"))))));
    }

    private static int heal(CommandSourceStack source, Collection<? extends Entity> targets, float amount)
            throws CommandSyntaxException {
        int healed = 0;
        float gained = 0;
        LivingEntity last = null;
        for (Entity target : targets) {
            if (!(target instanceof LivingEntity living) || !living.isAlive()) {
                continue;
            }
            float before = living.getHealth();
            if (amount == FULL) {
                living.setHealth(living.getMaxHealth());
            } else {
                living.heal(amount);
            }
            gained = living.getHealth() - before;
            last = living;
            healed++;
        }
        if (last == null) {
            source.sendFailure(Component.translatable("commands.dofuscraft.heal.failed"));
            return 0;
        }
        if (healed == 1) {
            Component name = last.getDisplayName();
            float points = Math.round(gained * 10) / 10.0F;
            source.sendSuccess(() -> Component.translatable("commands.dofuscraft.heal.single", name, points), true);
        } else {
            int count = healed;
            source.sendSuccess(() -> Component.translatable("commands.dofuscraft.heal.multiple", count), true);
        }
        return healed;
    }
}
