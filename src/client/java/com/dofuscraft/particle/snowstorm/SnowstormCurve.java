package com.dofuscraft.particle.snowstorm;

import com.dofuscraft.molang.MolangContext;
import com.dofuscraft.molang.MolangExpression;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.util.math.MathHelper;

/**
 * A Snowstorm curve ({@code "curves"} in the effect file). Its value is written to its variable before the scripts run.
 *
 * @param nodes for {@code bezier_chain}: groups of {@link #CHAIN_STRIDE} values (time, left value, right value,
 *              left slope, right slope) sorted by time, otherwise the node values
 */
@Environment(EnvType.CLIENT)
record SnowstormCurve(String variable, Type type, MolangExpression input, MolangExpression range, double[] nodes) {
    static final int CHAIN_STRIDE = 5;

    enum Type { LINEAR, CATMULL_ROM, BEZIER, BEZIER_CHAIN }

    void apply(MolangContext context) {
        context.set(this.variable, this.evaluate(context));
    }

    double evaluate(MolangContext context) {
        double range = this.range.evaluate(context);
        double input = this.input.evaluate(context);
        double t = range == 0.0 ? input : input / range;
        return switch (this.type) {
            case LINEAR -> this.linear(t);
            case CATMULL_ROM -> this.catmullRom(t);
            case BEZIER -> this.bezier(t);
            case BEZIER_CHAIN -> this.bezierChain(t);
        };
    }

    private double linear(double t) {
        if (this.nodes.length == 0) {
            return 0.0;
        }
        if (this.nodes.length == 1) {
            return this.nodes[0];
        }
        double position = MathHelper.clamp(t, 0.0, 1.0) * (this.nodes.length - 1);
        int i = Math.min((int) position, this.nodes.length - 2);
        return MathHelper.lerp(position - i, this.nodes[i], this.nodes[i + 1]);
    }

    /** The first and last nodes only shape the curve, it goes through the others. */
    private double catmullRom(double t) {
        if (this.nodes.length < 4) {
            return this.linear(t);
        }
        int segments = this.nodes.length - 3;
        double position = MathHelper.clamp(t, 0.0, 1.0) * segments;
        int i = Math.min((int) position, segments - 1);
        double u = position - i;
        double p0 = this.nodes[i], p1 = this.nodes[i + 1], p2 = this.nodes[i + 2], p3 = this.nodes[i + 3];
        return 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u * u * u);
    }

    private double bezier(double t) {
        if (this.nodes.length < 4) {
            return this.linear(t);
        }
        double u = MathHelper.clamp(t, 0.0, 1.0);
        double v = 1 - u;
        return v * v * v * this.nodes[0] + 3 * v * v * u * this.nodes[1] + 3 * v * u * u * this.nodes[2] + u * u * u * this.nodes[3];
    }

    /** Cubic hermite between keys. */
    private double bezierChain(double t) {
        int keys = this.nodes.length / CHAIN_STRIDE;
        if (keys == 0) {
            return 0.0;
        }
        if (t <= this.nodes[0]) {
            return this.nodes[1];
        }
        for (int k = 0; k < keys - 1; k++) {
            int start = k * CHAIN_STRIDE;
            int end = start + CHAIN_STRIDE;
            double t0 = this.nodes[start], v0 = this.nodes[start + 2], s0 = this.nodes[start + 4];
            double t1 = this.nodes[end], v1 = this.nodes[end + 1], s1 = this.nodes[end + 3];
            if (t <= t1) {
                double h = t1 - t0;
                if (h <= 0.0) {
                    return v1;
                }
                double u = (t - t0) / h;
                double u2 = u * u, u3 = u2 * u;
                return (2 * u3 - 3 * u2 + 1) * v0 + (u3 - 2 * u2 + u) * h * s0 + (-2 * u3 + 3 * u2) * v1 + (u3 - u2) * h * s1;
            }
        }
        return this.nodes[(keys - 1) * CHAIN_STRIDE + 2];
    }
}
