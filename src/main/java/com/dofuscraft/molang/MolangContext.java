package com.dofuscraft.molang;

import it.unimi.dsi.fastutil.objects.Object2DoubleOpenHashMap;
import org.jetbrains.annotations.Nullable;

/**
 * Variables visible to Molang expressions. Names are always the long form ({@code variable.x}, {@code temp.x},
 * {@code query.x}). A context can read the variables of its parent, e.g. a particle reads the variables of its emitter,
 * but always writes to itself.
 */
public class MolangContext {
    @Nullable
    private final MolangContext parent;
    private final Object2DoubleOpenHashMap<String> variables = new Object2DoubleOpenHashMap<>();

    public MolangContext() {
        this(null);
    }

    public MolangContext(@Nullable MolangContext parent) {
        this.parent = parent;
    }

    public double get(String name) {
        for (MolangContext context = this; context != null; context = context.parent) {
            if (context.variables.containsKey(name)) {
                return context.variables.getDouble(name);
            }
        }
        return 0.0;
    }

    public boolean has(String name) {
        for (MolangContext context = this; context != null; context = context.parent) {
            if (context.variables.containsKey(name)) {
                return true;
            }
        }
        return false;
    }

    public void set(String name, double value) {
        this.variables.put(name, value);
    }
}
