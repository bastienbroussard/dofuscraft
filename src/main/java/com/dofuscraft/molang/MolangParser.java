package com.dofuscraft.molang;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ThreadLocalRandom;
import java.util.function.DoubleBinaryOperator;
import java.util.function.DoubleUnaryOperator;

/**
 * Parser for the subset of Molang used by Snowstorm particles: numbers, variables ({@code variable.x} / {@code v.x},
 * {@code temp.x} / {@code t.x}, {@code query.x} / {@code q.x}), {@code math.*} functions, arithmetic, comparisons,
 * logical operators, ternaries, {@code ??}, assignments and {@code return}. Loops and blocks are not supported.
 * <p>
 * Like in Bedrock, a single expression returns its value, and a script made of several {@code ;} statements returns
 * 0 unless it reaches a {@code return}. Molang is case-insensitive and {@code math.sin} / {@code math.cos} take degrees.
 */
public final class MolangParser {
    private static final String[] SYMBOLS = {
            "&&", "||", "==", "!=", "<=", ">=", "??", "->",
            "<", ">", "+", "-", "*", "/", "!", "?", ":", "(", ")", ",", ";", "=", "{", "}", "[", "]"
    };

    private enum Kind { NUMBER, IDENTIFIER, STRING, SYMBOL, END }

    private record Token(Kind kind, String text, double number) {
    }

    private record VariableRead(String name) implements MolangExpression {
        @Override
        public double evaluate(MolangContext context) {
            return context.get(this.name);
        }
    }

    private record Return(MolangExpression value) implements MolangExpression {
        @Override
        public double evaluate(MolangContext context) {
            return this.value.evaluate(context);
        }
    }

    @FunctionalInterface
    private interface DoubleTernaryOperator {
        double apply(double a, double b, double c);
    }

    private final List<Token> tokens;
    private int index = 0;

    private MolangParser(List<Token> tokens) {
        this.tokens = tokens;
    }

    public static MolangExpression parse(String source) throws MolangException {
        return new MolangParser(tokenize(source)).parseScript();
    }

    // --- tokens ---

    private static List<Token> tokenize(String source) throws MolangException {
        List<Token> tokens = new ArrayList<>();
        int i = 0;
        while (i < source.length()) {
            char c = source.charAt(i);
            if (Character.isWhitespace(c)) {
                i++;
            } else if (Character.isDigit(c) || (c == '.' && i + 1 < source.length() && Character.isDigit(source.charAt(i + 1)))) {
                int start = i;
                while (i < source.length() && (Character.isDigit(source.charAt(i)) || source.charAt(i) == '.')) {
                    i++;
                }
                String text = source.substring(start, i);
                double value;
                try {
                    value = Double.parseDouble(text);
                } catch (NumberFormatException e) {
                    throw new MolangException("Invalid number '" + text + "'");
                }
                // C-like float suffix, accepted by Bedrock
                if (i < source.length() && (source.charAt(i) == 'f' || source.charAt(i) == 'F')) {
                    i++;
                }
                tokens.add(new Token(Kind.NUMBER, text, value));
            } else if (Character.isLetter(c) || c == '_') {
                int start = i;
                while (i < source.length() && (Character.isLetterOrDigit(source.charAt(i)) || source.charAt(i) == '_' || source.charAt(i) == '.')) {
                    i++;
                }
                tokens.add(new Token(Kind.IDENTIFIER, source.substring(start, i).toLowerCase(Locale.ROOT), 0));
            } else if (c == '\'') {
                int end = source.indexOf('\'', i + 1);
                if (end < 0) {
                    throw new MolangException("Unterminated string");
                }
                tokens.add(new Token(Kind.STRING, source.substring(i + 1, end), 0));
                i = end + 1;
            } else {
                String symbol = null;
                for (String candidate : SYMBOLS) {
                    if (source.startsWith(candidate, i)) {
                        symbol = candidate;
                        break;
                    }
                }
                if (symbol == null) {
                    throw new MolangException("Unexpected character '" + c + "'");
                }
                tokens.add(new Token(Kind.SYMBOL, symbol, 0));
                i += symbol.length();
            }
        }
        tokens.add(new Token(Kind.END, "", 0));
        return tokens;
    }

    private Token peek() {
        return this.tokens.get(this.index);
    }

    private Token peek(int offset) {
        return this.tokens.get(Math.min(this.index + offset, this.tokens.size() - 1));
    }

    private Token next() {
        Token token = this.peek();
        if (token.kind != Kind.END) {
            this.index++;
        }
        return token;
    }

    private boolean acceptSymbol(String symbol) {
        Token token = this.peek();
        if (token.kind == Kind.SYMBOL && token.text.equals(symbol)) {
            this.index++;
            return true;
        }
        return false;
    }

    private void expectSymbol(String symbol) throws MolangException {
        if (!this.acceptSymbol(symbol)) {
            throw this.error("Expected '" + symbol + "'");
        }
    }

    private MolangException error(String message) {
        Token token = this.peek();
        return new MolangException(message + (token.kind == Kind.END ? " at the end" : " near '" + token.text + "'"));
    }

    // --- statements ---

    private MolangExpression parseScript() throws MolangException {
        List<MolangExpression> statements = new ArrayList<>();
        boolean complex = false;
        while (true) {
            while (this.acceptSymbol(";")) {
                complex = true;
            }
            if (this.peek().kind == Kind.END) {
                break;
            }
            statements.add(this.parseStatement());
            if (this.acceptSymbol(";")) {
                complex = true;
            } else if (this.peek().kind != Kind.END) {
                throw this.error("Expected ';'");
            }
        }

        if (statements.isEmpty()) {
            return MolangExpression.ZERO;
        }
        if (!complex && statements.size() == 1) {
            return statements.get(0);
        }

        MolangExpression[] body = statements.toArray(new MolangExpression[0]);
        return context -> {
            for (MolangExpression statement : body) {
                double value = statement.evaluate(context);
                if (statement instanceof Return) {
                    return value;
                }
            }
            return 0.0;
        };
    }

    private MolangExpression parseStatement() throws MolangException {
        Token token = this.peek();
        if (token.kind == Kind.IDENTIFIER && token.text.equals("return")) {
            this.next();
            return new Return(this.parseExpression());
        }

        Token following = this.peek(1);
        if (token.kind == Kind.IDENTIFIER && following.kind == Kind.SYMBOL && following.text.equals("=")) {
            String name = normalize(token.text);
            if (!name.startsWith("variable.") && !name.startsWith("temp.")) {
                throw this.error("Only variable.* and temp.* can be assigned");
            }
            this.next();
            this.next();
            MolangExpression value = this.parseExpression();
            return context -> {
                double result = value.evaluate(context);
                context.set(name, result);
                return result;
            };
        }

        return this.parseExpression();
    }

    // --- expressions, from the lowest to the highest precedence ---

    private MolangExpression parseExpression() throws MolangException {
        MolangExpression left = this.parseTernary();
        while (this.acceptSymbol("??")) {
            MolangExpression fallback = this.parseTernary();
            // only variables can be undefined, other values always win
            if (left instanceof VariableRead read) {
                String name = read.name();
                left = context -> context.has(name) ? context.get(name) : fallback.evaluate(context);
            }
        }
        return left;
    }

    private MolangExpression parseTernary() throws MolangException {
        MolangExpression condition = this.parseOr();
        if (this.acceptSymbol("?")) {
            MolangExpression whenTrue = this.parseTernary();
            MolangExpression whenFalse = this.acceptSymbol(":") ? this.parseTernary() : MolangExpression.ZERO;
            return context -> condition.test(context) ? whenTrue.evaluate(context) : whenFalse.evaluate(context);
        }
        return condition;
    }

    private MolangExpression parseOr() throws MolangException {
        MolangExpression left = this.parseAnd();
        while (this.acceptSymbol("||")) {
            MolangExpression a = left;
            MolangExpression b = this.parseAnd();
            left = context -> a.test(context) || b.test(context) ? 1.0 : 0.0;
        }
        return left;
    }

    private MolangExpression parseAnd() throws MolangException {
        MolangExpression left = this.parseEquality();
        while (this.acceptSymbol("&&")) {
            MolangExpression a = left;
            MolangExpression b = this.parseEquality();
            left = context -> a.test(context) && b.test(context) ? 1.0 : 0.0;
        }
        return left;
    }

    private MolangExpression parseEquality() throws MolangException {
        MolangExpression left = this.parseComparison();
        while (true) {
            MolangExpression a = left;
            if (this.acceptSymbol("==")) {
                MolangExpression b = this.parseComparison();
                left = context -> a.evaluate(context) == b.evaluate(context) ? 1.0 : 0.0;
            } else if (this.acceptSymbol("!=")) {
                MolangExpression b = this.parseComparison();
                left = context -> a.evaluate(context) != b.evaluate(context) ? 1.0 : 0.0;
            } else {
                return left;
            }
        }
    }

    private MolangExpression parseComparison() throws MolangException {
        MolangExpression left = this.parseAdditive();
        while (true) {
            MolangExpression a = left;
            if (this.acceptSymbol("<")) {
                MolangExpression b = this.parseAdditive();
                left = context -> a.evaluate(context) < b.evaluate(context) ? 1.0 : 0.0;
            } else if (this.acceptSymbol("<=")) {
                MolangExpression b = this.parseAdditive();
                left = context -> a.evaluate(context) <= b.evaluate(context) ? 1.0 : 0.0;
            } else if (this.acceptSymbol(">")) {
                MolangExpression b = this.parseAdditive();
                left = context -> a.evaluate(context) > b.evaluate(context) ? 1.0 : 0.0;
            } else if (this.acceptSymbol(">=")) {
                MolangExpression b = this.parseAdditive();
                left = context -> a.evaluate(context) >= b.evaluate(context) ? 1.0 : 0.0;
            } else {
                return left;
            }
        }
    }

    private MolangExpression parseAdditive() throws MolangException {
        MolangExpression left = this.parseMultiplicative();
        while (true) {
            MolangExpression a = left;
            if (this.acceptSymbol("+")) {
                MolangExpression b = this.parseMultiplicative();
                left = context -> a.evaluate(context) + b.evaluate(context);
            } else if (this.acceptSymbol("-")) {
                MolangExpression b = this.parseMultiplicative();
                left = context -> a.evaluate(context) - b.evaluate(context);
            } else {
                return left;
            }
        }
    }

    private MolangExpression parseMultiplicative() throws MolangException {
        MolangExpression left = this.parseUnary();
        while (true) {
            MolangExpression a = left;
            if (this.acceptSymbol("*")) {
                MolangExpression b = this.parseUnary();
                left = context -> a.evaluate(context) * b.evaluate(context);
            } else if (this.acceptSymbol("/")) {
                MolangExpression b = this.parseUnary();
                left = context -> a.evaluate(context) / b.evaluate(context);
            } else {
                return left;
            }
        }
    }

    private MolangExpression parseUnary() throws MolangException {
        if (this.acceptSymbol("-")) {
            MolangExpression value = this.parseUnary();
            return context -> -value.evaluate(context);
        }
        if (this.acceptSymbol("!")) {
            MolangExpression value = this.parseUnary();
            return context -> value.test(context) ? 0.0 : 1.0;
        }
        if (this.acceptSymbol("+")) {
            return this.parseUnary();
        }
        return this.parsePrimary();
    }

    private MolangExpression parsePrimary() throws MolangException {
        Token token = this.peek();
        switch (token.kind) {
            case NUMBER -> {
                this.next();
                return MolangExpression.constant(token.number);
            }
            case STRING -> {
                // strings have no numeric value in particles
                this.next();
                return MolangExpression.ZERO;
            }
            case IDENTIFIER -> {
                this.next();
                return this.parseIdentifier(normalize(token.text));
            }
            case SYMBOL -> {
                if (this.acceptSymbol("(")) {
                    MolangExpression value = this.parseExpression();
                    this.expectSymbol(")");
                    return value;
                }
                if (token.text.equals("{")) {
                    throw this.error("Blocks and loops are not supported");
                }
            }
            default -> {
            }
        }
        throw this.error("Unexpected token");
    }

    private MolangExpression parseIdentifier(String name) throws MolangException {
        switch (name) {
            case "true":
                return MolangExpression.ONE;
            case "false":
                return MolangExpression.ZERO;
            case "math.pi":
                this.skipEmptyArguments();
                return MolangExpression.constant(Math.PI);
            default:
                break;
        }

        if (name.startsWith("math.")) {
            return this.parseFunction(name.substring("math.".length()));
        }
        if (name.startsWith("variable.") || name.startsWith("temp.") || name.startsWith("query.") || name.startsWith("context.")) {
            // queries are read like variables, the host sets the ones it supports. Their arguments are ignored.
            if (name.startsWith("query.")) {
                this.parseArguments();
            }
            return new VariableRead(name);
        }
        throw this.error("Unknown identifier '" + name + "'");
    }

    private void skipEmptyArguments() throws MolangException {
        if (this.acceptSymbol("(")) {
            this.expectSymbol(")");
        }
    }

    private MolangExpression[] parseArguments() throws MolangException {
        List<MolangExpression> arguments = new ArrayList<>();
        if (this.acceptSymbol("(") && !this.acceptSymbol(")")) {
            do {
                arguments.add(this.parseExpression());
            } while (this.acceptSymbol(","));
            this.expectSymbol(")");
        }
        return arguments.toArray(new MolangExpression[0]);
    }

    private MolangExpression parseFunction(String function) throws MolangException {
        MolangExpression[] args = this.parseArguments();
        return switch (function) {
            case "abs" -> this.unary(function, args, Math::abs);
            case "sin" -> this.unary(function, args, x -> Math.sin(Math.toRadians(x)));
            case "cos" -> this.unary(function, args, x -> Math.cos(Math.toRadians(x)));
            case "asin" -> this.unary(function, args, x -> Math.toDegrees(Math.asin(x)));
            case "acos" -> this.unary(function, args, x -> Math.toDegrees(Math.acos(x)));
            case "atan" -> this.unary(function, args, x -> Math.toDegrees(Math.atan(x)));
            case "atan2" -> this.binary(function, args, (y, x) -> Math.toDegrees(Math.atan2(y, x)));
            case "ceil" -> this.unary(function, args, Math::ceil);
            case "floor" -> this.unary(function, args, Math::floor);
            case "round" -> this.unary(function, args, x -> (double) Math.round(x));
            case "trunc" -> this.unary(function, args, x -> x < 0 ? Math.ceil(x) : Math.floor(x));
            case "sqrt" -> this.unary(function, args, Math::sqrt);
            case "exp" -> this.unary(function, args, Math::exp);
            case "ln" -> this.unary(function, args, Math::log);
            case "sign" -> this.unary(function, args, x -> x < 0 ? -1.0 : 1.0);
            case "pow" -> this.binary(function, args, Math::pow);
            case "mod" -> this.binary(function, args, (a, b) -> a % b);
            case "min" -> this.binary(function, args, Math::min);
            case "max" -> this.binary(function, args, Math::max);
            case "copy_sign" -> this.binary(function, args, Math::copySign);
            case "clamp" -> this.ternary(function, args, (x, min, max) -> Math.max(min, Math.min(max, x)));
            case "lerp" -> this.ternary(function, args, (start, end, t) -> start + (end - start) * t);
            case "inverse_lerp" -> this.ternary(function, args, (start, end, x) -> (x - start) / (end - start));
            case "lerprotate" -> this.ternary(function, args, (start, end, t) -> start + wrapDegrees(end - start) * t);
            case "min_angle" -> this.unary(function, args, MolangParser::wrapDegrees);
            case "hermite_blend" -> this.unary(function, args, t -> 3 * t * t - 2 * t * t * t);
            case "random" -> this.binary(function, args, MolangParser::random);
            case "random_integer" -> this.binary(function, args, MolangParser::randomInteger);
            case "die_roll" -> this.ternary(function, args, (count, min, max) -> {
                double sum = 0;
                for (int i = 0; i < (int) count; i++) {
                    sum += random(min, max);
                }
                return sum;
            });
            case "die_roll_integer" -> this.ternary(function, args, (count, min, max) -> {
                double sum = 0;
                for (int i = 0; i < (int) count; i++) {
                    sum += randomInteger(min, max);
                }
                return sum;
            });
            default -> throw new MolangException("Unknown function 'math." + function + "'");
        };
    }

    private MolangExpression unary(String function, MolangExpression[] args, DoubleUnaryOperator operator) throws MolangException {
        checkArgumentCount(function, args, 1);
        MolangExpression a = args[0];
        return context -> operator.applyAsDouble(a.evaluate(context));
    }

    private MolangExpression binary(String function, MolangExpression[] args, DoubleBinaryOperator operator) throws MolangException {
        checkArgumentCount(function, args, 2);
        MolangExpression a = args[0];
        MolangExpression b = args[1];
        return context -> operator.applyAsDouble(a.evaluate(context), b.evaluate(context));
    }

    private MolangExpression ternary(String function, MolangExpression[] args, DoubleTernaryOperator operator) throws MolangException {
        checkArgumentCount(function, args, 3);
        MolangExpression a = args[0];
        MolangExpression b = args[1];
        MolangExpression c = args[2];
        return context -> operator.apply(a.evaluate(context), b.evaluate(context), c.evaluate(context));
    }

    private static void checkArgumentCount(String function, MolangExpression[] args, int count) throws MolangException {
        if (args.length != count) {
            throw new MolangException("math." + function + " takes " + count + " argument(s), got " + args.length);
        }
    }

    // --- helpers ---

    /** Expands the short aliases: {@code v.} {@code t.} {@code q.} {@code c.} */
    private static String normalize(String name) {
        int dot = name.indexOf('.');
        if (dot < 0) {
            return name;
        }
        String rest = name.substring(dot);
        return switch (name.substring(0, dot)) {
            case "v" -> "variable" + rest;
            case "t" -> "temp" + rest;
            case "q" -> "query" + rest;
            case "c" -> "context" + rest;
            default -> name;
        };
    }

    private static double wrapDegrees(double degrees) {
        double wrapped = degrees % 360.0;
        if (wrapped >= 180.0) {
            wrapped -= 360.0;
        } else if (wrapped < -180.0) {
            wrapped += 360.0;
        }
        return wrapped;
    }

    private static double random(double min, double max) {
        return min + ThreadLocalRandom.current().nextDouble() * (max - min);
    }

    private static double randomInteger(double min, double max) {
        long low = Math.round(Math.min(min, max));
        long high = Math.round(Math.max(min, max));
        return ThreadLocalRandom.current().nextLong(low, high + 1);
    }
}
