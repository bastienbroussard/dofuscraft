package com.dofuscraft.render.entity.model.mob;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.DofusMobEntity;
import com.geckolib.animatable.GeoAnimatable;
import com.geckolib.animation.AnimationController;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.fabricmc.fabric.api.client.command.v2.ClientCommands;
import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Entity;
import org.jetbrains.annotations.Nullable;

import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.WeakHashMap;

/**
 * The mobs modelled twice, with the same animations: a detailed model, and a simple one closer to Minecraft, named
 * &lt;mob&gt;_simple (tools/models/&lt;mob&gt;_simple.py). Until one of the two is chosen for each, a client command picks the
 * ones shown, on the spot: /mobmodels simple|detailed|both [mob], "both" making every second mob simple, to see them
 * side by side.
 */
public final class MobModels {
    private static final String SIMPLE_SUFFIX = "_simple";

    private enum Shown {
        SIMPLE, DETAILED, BOTH
    }

    private static final Map<String, Shown> SHOWN = new TreeMap<>();
    // with both shown, the version each mob was given as it was first seen, the other one than the mob before
    private static final Map<Entity, Boolean> GIVEN = new WeakHashMap<>();
    private static boolean nextSimple = true;

    private MobModels() {
    }

    /** The model of this mob, in two versions: the simple one shown first, or the detailed one. */
    public static <T extends GeoAnimatable> DofusMobModel<T> inTwoVersions(String mob, boolean simple) {
        SHOWN.put(mob, simple ? Shown.SIMPLE : Shown.DETAILED);
        return new DofusMobModel<>(mob, mob + SIMPLE_SUFFIX);
    }

    static boolean isSimple(String mob, Object animatable) {
        return switch (SHOWN.getOrDefault(mob, Shown.DETAILED)) {
            case SIMPLE -> true;
            case DETAILED -> false;
            case BOTH -> animatable instanceof Entity entity && GIVEN.computeIfAbsent(entity, seen -> {
                nextSimple = !nextSimple;
                return !nextSimple;
            });
        };
    }

    public static void registerCommand() {
        ClientCommandRegistrationCallback.EVENT.register((dispatcher, access) -> {
            LiteralArgumentBuilder<FabricClientCommandSource> command = ClientCommands.literal("mobmodels");
            for (Shown shown : Shown.values()) {
                command.then(ClientCommands.literal(shown.name().toLowerCase(Locale.ROOT))
                        .executes(context -> show(context.getSource(), shown, null))
                        .then(ClientCommands.argument("mob", StringArgumentType.word())
                                .suggests((context, builder) -> SharedSuggestionProvider.suggest(SHOWN.keySet(), builder))
                                .executes(context -> show(context.getSource(), shown, StringArgumentType.getString(context, "mob")))));
            }
            dispatcher.register(command);
        });
    }

    private static int show(FabricClientCommandSource source, Shown shown, @Nullable String mob) {
        if (mob != null && !SHOWN.containsKey(mob)) {
            source.sendError(Component.translatable("commands.dofuscraft.mobmodels.unknown", mob));
            return 0;
        }
        if (mob != null) {
            SHOWN.put(mob, shown);
        } else {
            SHOWN.replaceAll((name, before) -> shown);
        }
        GIVEN.clear();
        nextSimple = true;
        restartAnimations(source.getLevel());
        Component name = mob != null ? Component.translatable("entity." + DofusCraft.MOD_ID + "." + mob)
                : Component.translatable("commands.dofuscraft.mobmodels.all", SHOWN.size());
        source.sendFeedback(Component.translatable("commands.dofuscraft.mobmodels." + shown.name().toLowerCase(Locale.ROOT), name));
        return mob != null ? 1 : SHOWN.size();
    }

    // the animation being played is the one of the other model, for its bones
    private static void restartAnimations(ClientLevel level) {
        for (Entity entity : level.entitiesForRendering()) {
            if (entity instanceof DofusMobEntity mob && mob instanceof GeoAnimatable animatable) {
                animatable.getAnimatableInstanceCache().getManagerForId(entity.getId()).getAnimationControllers().values()
                        .forEach(AnimationController::reset);
            }
        }
    }
}
