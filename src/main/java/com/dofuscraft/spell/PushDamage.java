package com.dofuscraft.spell;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.particle.ParticleScale;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * The push damage of Dofus (Dommages de poussée): a creature pushed back by a spell and stopped before the end of its
 * push, by a wall or by another creature, is hurt for each cell it had left to go. The creature it is thrown against
 * takes half of what its own resistance leaves. The formula of Dofus, with no element and no resistance in percent:
 * <p>
 * (level of the caster / 2 + 32 + its push damage - the push resistance of the target) x cells left / 4
 * <p>
 * The creatures pushed by a speed are followed here until they stop ({@link #thrown}); the spells sliding what they push
 * themselves tell when it bumps into something ({@link #collide}). A pull does no push damage.
 */
public final class PushDamage {
    public static final ResourceKey<DamageType> DAMAGE =
            ResourceKey.create(Registries.DAMAGE_TYPE, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "push"));
    private static final int BASE = 32;
    // the cells for the whole of its push damage, a quarter each
    private static final int CELLS = 4;
    // stopped with less than this left to go, in cells: at the end of its push, not hurt
    private static final double MIN_CELLS_LEFT = 0.25;
    // how long a creature thrown is followed at most; it isn't anymore once it came to rest, for this many ticks (a
    // player takes a while to move: his client is the one to)
    private static final int MAX_TICKS = 30;
    private static final int REST_TICKS = 3;
    private static final int START_TICKS = 12;
    private static final double REST_SPEED = 0.02;

    // the upward speed of a push or a pull at the size of a player, and how far it carries for a horizontal speed of 1
    // (airborne then sliding: the same for a tiny player, his gravity shrunk as much)
    private static final double KNOCK_LIFT = 0.3;
    private static final double KNOCK_CARRY = 4.8;

    private static final Map<LivingEntity, Thrown> THROWN = new WeakHashMap<>();

    private PushDamage() {
    }

    // thrown that way by this caster, how far in blocks, for how many cells of Dofus
    private static final class Thrown {
        @Nullable
        private final LivingEntity caster;
        private final ServerLevel level;
        private final Vec3 start;
        private final Vec3 direction;
        private final double blocks;
        private final double cells;
        private Vec3 last;
        private int ticks;
        private int rest;

        private Thrown(@Nullable LivingEntity caster, ServerLevel level, Vec3 start, Vec3 direction, double blocks, double cells) {
            this.caster = caster;
            this.level = level;
            this.start = start;
            this.direction = direction;
            this.blocks = blocks;
            this.cells = cells;
            this.last = start;
        }
    }

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (!THROWN.isEmpty()) {
                new ArrayList<>(THROWN.entrySet()).forEach(entry -> follow(entry.getKey(), entry.getValue()));
            }
        });
    }

    /**
     * Pushes (or pulls) a creature this many blocks along a horizontal direction: thrown up a little, at its size, then
     * sliding. It does no damage by itself, see {@link #push} and {@link #thrown}.
     */
    public static void knock(LivingEntity creature, Vec3 direction, double blocks) {
        Vec3 flat = new Vec3(direction.x, 0, direction.z);
        if (flat.lengthSqr() < 1.0E-8 || blocks <= 0) {
            return;
        }
        Vec3 speed = flat.normalize().scale(blocks / KNOCK_CARRY);
        creature.setDeltaMovement(speed.x, KNOCK_LIFT * creature.getScale(), speed.z);
        creature.needsSync = true;
        // a player sent it at once on his own client, which moves him: a tick later, the server would have slowed him
        // down by half
        if (creature instanceof ServerPlayer player) {
            player.connection.send(new ClientboundSetEntityMotionPacket(player));
            player.syncVelocity = false;
        }
    }

    /**
     * Pushes a creature back that many cells, a block each, that way, as far as it doesn't resist it: hurt by what it
     * bumps into before the end.
     */
    public static void push(LivingEntity creature, @Nullable LivingEntity caster, Vec3 direction, double cells) {
        double pushed = cells * (1 - Mth.clamp(creature.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1));
        if (pushed > 0) {
            knock(creature, direction, pushed);
            thrown(creature, caster, pushed);
        }
    }

    /**
     * The creature was just given its speed by a push of that many cells: hurt if something stops it before where this
     * speed carries it.
     */
    public static void thrown(LivingEntity creature, @Nullable LivingEntity caster, double cells) {
        Vec3 speed = creature.getDeltaMovement();
        Vec3 flat = new Vec3(speed.x, 0, speed.z);
        if (cells > 0 && flat.lengthSqr() > 1e-4 && creature.level() instanceof ServerLevel level) {
            THROWN.put(creature, new Thrown(caster, level, creature.position(), flat.normalize(), carried(creature, speed), cells));
        }
    }

    /** How far this speed carries the creature on a flat ground: thrown up, then sliding. */
    private static double carried(LivingEntity creature, Vec3 speed) {
        double along = speed.horizontalDistance();
        double up = speed.y;
        double height = 0;
        double distance = 0;
        boolean ground = creature.onGround();
        while (along > 0.01) {
            distance += along;
            height += up;
            along *= ground ? 0.546 : 0.91;
            ground = height <= 0;
            if (ground) {
                height = 0;
                up = 0;
            }
            up = (up - creature.getGravity()) * 0.98;
        }
        return distance;
    }

    private static void follow(LivingEntity creature, Thrown thrown) {
        if (!creature.isAlive() || creature.isRemoved() || creature.level() != thrown.level) {
            THROWN.remove(creature, thrown);
            return;
        }
        double gone = creature.position().subtract(thrown.start).dot(thrown.direction);
        double left = thrown.cells * (1 - Math.max(gone, 0) / thrown.blocks);
        Vec3 moved = creature.position().subtract(thrown.last);
        thrown.last = creature.position();
        thrown.ticks++;
        if (left >= MIN_CELLS_LEFT) {
            LivingEntity obstacle = creatureAhead(creature, thrown.caster, thrown.direction, moved);
            if (obstacle != null) {
                stop(creature);
            }
            if (obstacle != null || isBlocked(creature, thrown.direction)) {
                THROWN.remove(creature, thrown);
                collide(creature, obstacle, thrown.caster, thrown.direction, left);
                return;
            }
        }
        thrown.rest = moved.dot(thrown.direction) < REST_SPEED * creature.getScale() ? thrown.rest + 1 : 0;
        boolean started = gone > 0.1 * creature.getScale() || thrown.ticks > START_TICKS;
        if (left < MIN_CELLS_LEFT || thrown.ticks > MAX_TICKS || started && thrown.rest >= REST_TICKS) {
            THROWN.remove(creature, thrown);
        }
    }

    // against the other creature: it goes no further
    private static void stop(LivingEntity creature) {
        creature.setDeltaMovement(0, Math.min(creature.getDeltaMovement().y, 0), 0);
        creature.needsSync = true;
        if (creature instanceof ServerPlayer player) {
            player.connection.send(new ClientboundSetEntityMotionPacket(player));
            player.syncVelocity = false;
        }
    }

    /** Whether a block is in the way of the creature that way, higher than what it walks up: not one it slides along. */
    public static boolean isBlocked(LivingEntity creature, Vec3 direction) {
        AABB box = creature.getBoundingBox();
        double margin = Math.min(0.05, box.getXsize() * 0.08);
        double step = Math.min(creature.maxUpStep(), box.getYsize() * 0.6);
        AABB body = new AABB(box.minX + margin, box.minY + step, box.minZ + margin, box.maxX - margin, box.maxY - margin / 2, box.maxZ - margin);
        return creature.level().noCollision(creature, body) && !creature.level().noCollision(creature, body.move(direction.scale(2 * margin)));
    }

    /** The closest creature in the way of one pushed that way, that just moved by this: null if none. */
    @Nullable
    public static LivingEntity creatureAhead(LivingEntity pushed, @Nullable LivingEntity caster, Vec3 direction, Vec3 moved) {
        double reach = 0.15 * pushed.getScale();
        AABB way = pushed.getBoundingBox().expandTowards(moved.scale(-1)).expandTowards(direction.scale(reach));
        Vec3 from = pushed.position().subtract(moved);
        LivingEntity closest = null;
        double closestAlong = Double.MAX_VALUE;
        for (LivingEntity other : pushed.level().getEntitiesOfClass(LivingEntity.class, way, entity -> entity != pushed && entity != caster
                && entity.isAlive() && EntitySelector.NO_SPECTATORS.test(entity))) {
            Vec3 toward = other.position().subtract(from).multiply(1, 0, 1);
            double along = toward.dot(direction);
            // in front of it, not beside it
            if (along < 0.7 * toward.horizontalDistance() || toward.lengthSqr() < 1e-4 || along >= closestAlong || isPushedAlong(other, direction)) {
                continue;
            }
            closest = other;
            closestAlong = along;
        }
        return closest;
    }

    // on its way that way too
    private static boolean isPushedAlong(LivingEntity creature, Vec3 direction) {
        Thrown thrown = THROWN.get(creature);
        return thrown != null && thrown.direction.dot(direction) > 0.5 || RogueSpells.isPushedAlong(creature, direction);
    }

    /**
     * A creature pushed that way bumped into something with that many cells left to go: it takes the push damage of its
     * caster, and the creature it bumped into, if it is one, half of its own.
     */
    public static void collide(LivingEntity pushed, @Nullable LivingEntity obstacle, @Nullable LivingEntity caster, Vec3 direction,
                               double cellsLeft) {
        if (!(pushed.level() instanceof ServerLevel level) || cellsLeft < MIN_CELLS_LEFT) {
            return;
        }
        float scale = pushed.getScale();
        Vec3 at = pushed.position().add(direction.scale(pushed.getBbWidth() / 2)).add(0, pushed.getBbHeight() * 0.5, 0);
        BlockState block = level.getBlockState(BlockPos.containing(at.add(direction.scale(0.2 * scale))));
        if (block.getRenderShape() != RenderShape.INVISIBLE) {
            ParticleScale.send(level, scale, new BlockParticleOption(ParticleTypes.BLOCK, block), at.x, at.y, at.z, 14, 0.2 * scale, 0.4 * scale,
                    0.2 * scale, 0.1);
        }
        ParticleScale.send(level, scale, ParticleTypes.CRIT, at.x, at.y, at.z, 8, 0.2 * scale, 0.3 * scale, 0.2 * scale, 0.25);
        level.playSound(null, at.x, at.y, at.z, SoundEvents.GOAT_RAM_IMPACT, SoundSource.PLAYERS, 0.8f, 0.9f + 0.2f * level.getRandom().nextFloat());
        hurt(level, pushed, caster, value(caster, pushed, cellsLeft));
        if (obstacle != null) {
            hurt(level, obstacle, caster, value(caster, obstacle, cellsLeft) / 2);
        }
    }

    // a player hurts his enemies only, like with his spells
    private static void hurt(ServerLevel level, LivingEntity victim, @Nullable LivingEntity caster, double damage) {
        if (damage < 1 || !victim.isAlive() || caster instanceof Player player && !IopSpells.isEnemy(player, victim)) {
            return;
        }
        // on top of the damage of the spell that pushed it
        victim.setInvulnerableTime(0);
        victim.hurtServer(level, level.damageSources().source(DAMAGE, caster), Mth.floor(damage));
    }

    /** What a creature takes from the push of a caster stopped that many cells early. */
    public static double value(@Nullable LivingEntity caster, LivingEntity target, double cellsLeft) {
        double push = caster != null ? levelOf(caster) / 2.0 + Characteristic.PUSH_DAMAGE.getValue(caster) : 0;
        return Math.max(0, BASE + push - Characteristic.PUSH_RESISTANCE.getValue(target)) * cellsLeft / CELLS;
    }

    private static int levelOf(LivingEntity caster) {
        if (caster instanceof Player player) {
            return PlayerLevel.getLevel(player);
        }
        return caster instanceof DofusMobEntity mob ? mob.getDofusLevel() : 0;
    }

    /** The line of the tooltip of a spell pushing that many cells: what it does at most, against an obstacle. */
    public static Component detail(int cells) {
        Player caster = SpellTooltip.viewer.get();
        double push = BASE;
        if (caster != null) {
            push += levelOf(caster) / 2.0 + Characteristic.PUSH_DAMAGE.getValue(caster);
        }
        return Component.translatable("dofuscraft.spell.push_damage", Mth.floor(Math.max(0, push) * cells / CELLS)).withStyle(ChatFormatting.GRAY);
    }
}
