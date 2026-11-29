package com.dofuscraft.molang;

/**
 * A parsed Molang expression or script, see {@link MolangParser}.
 */
@FunctionalInterface
public interface MolangExpression {
    MolangExpression ZERO = context -> 0.0;
    MolangExpression ONE = context -> 1.0;

    double evaluate(MolangContext context);

    default boolean test(MolangContext context) {
        return this.evaluate(context) != 0.0;
    }

    static MolangExpression constant(double value) {
        return context -> value;
    }
}
