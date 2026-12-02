package com.dofuscraft;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;

import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The level of a player, like in Dofus: from 1 to 200, reached with the experience of the table of Dofus 3 and won only
 * in fights against the Dofus mobs (see DofusMobEntity and Fights). The experience of Minecraft is gone (no more orbs,
 * see VanillaExperience): what still gives it, the /xp command, gives this one, and the level of Minecraft is this one,
 * for /xp query and the selectors (@p[level=10..]).
 * <p>
 * Each level gives 5 health points (see EquipmentCharacteristics) and 5 points of capital, spent on the six main
 * characteristics for points of base, for more capital as they grow, and all given back by a reset; the level 100
 * gives an action point. Kept with the player, also after its death, and sent to its client.
 */
public final class PlayerLevel {
    public static final int MAX_LEVEL = 200;
    private static final int CAPITAL_PER_LEVEL = 5;
    // the level from which a player has one more action point
    public static final int EXTRA_ACTION_POINT_LEVEL = 100;
    // the most a monster gives at once in Dofus 3
    private static final long MAX_FIGHT_EXPERIENCE = 2_000_000_000L;
    // the experience of a group times this, by number of players: 1 alone, 1.1 for 2, 1.5 for 3... 6.2 from 12 on
    private static final double[] GROUP_BONUS = {1, 1.1, 1.5, 2.3, 3.1, 3.6, 4.2, 4.7, 5.15, 5.55, 5.9, 6.2};

    /** The experience to reach each level, from the level 1: the table of Dofus 3 (characterxpmappings). */
    private static final long[] EXPERIENCE = {
            0, 110, 650, 1500, 2800, 4800, 7300, 10500, 14500, 19200, 25200, 32600, 41000, 50500, 61000, 75000,
            91000, 115000, 142000, 171000, 202000, 235000, 270000, 310000, 353000, 398500, 448000, 503000,
            561000, 621600, 687000, 755000, 829000, 910000, 1000000, 1100000, 1240000, 1400000, 1580000,
            1780000, 2000000, 2250000, 2530000, 2850000, 3200000, 3570000, 3960000, 4400000, 4860000, 5350000,
            5860000, 6390000, 6950000, 7530000, 8130000, 8765100, 9420000, 10150000, 10894000, 11655000,
            12450000, 13278000, 14138000, 15171000, 16251000, 17377000, 18553000, 19778000, 21055000, 22385000,
            23769000, 25209000, 26707000, 28264000, 29882000, 31563000, 33307000, 35118000, 36997000, 38945000,
            40965000, 43059000, 45229000, 47476000, 49803000, 52211000, 54704000, 57284000, 59952000, 62712000,
            65565000, 68514000, 71561000, 74710000, 77963000, 81323000, 84792000, 88374000, 92071000, 95886000,
            99823000, 103885000, 108075000, 112396000, 116853000, 121447000, 126184000, 131066000, 136098000,
            141283000, 146626000, 152130000, 157800000, 163640000, 169655000, 175848000, 182225000, 188791000,
            195550000, 202507000, 209667000, 217037000, 224620000, 232424000, 240452000, 248712000, 257209000,
            265949000, 274939000, 284186000, 293694000, 303473000, 313527000, 323866000, 334495000, 345423000,
            356657000, 368206000, 380076000, 392278000, 404818000, 417706000, 430952000, 444564000, 458551000,
            472924000, 487693000, 502867000, 518458000, 534476000, 550933000, 567839000, 585206000, 603047000,
            621374000, 640199000, 659536000, 679398000, 699798000, 720751000, 742272000, 764374000, 787074000,
            810387000, 834329000, 858917000, 884167000, 910098000, 936727000, 964073000, 992154000, 1020991000,
            1050603000, 1081010000, 1112235000, 1144298000, 1177222000, 1211030000, 1245745000, 1281393000,
            1317997000, 1355584000, 1404179000, 1463811000, 1534506000, 1616294000, 1709205000, 1813267000,
            1928513000, 2054975000, 2192686000L, 2341679000L, 2501990000L, 2673655000L, 2856710000L,
            3051194000L, 3257146000L, 3474606000L, 3703616000L, 5555424000L
    };

    /** Its experience, and the points of base it bought with its capital, by name of characteristic. */
    public record State(long experience, Map<String, Integer> base) {
        private static final State START = new State(0, Map.of());
        private static final Codec<State> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.LONG.fieldOf("experience").forGetter(State::experience),
                Codec.unboundedMap(Codec.STRING, Codec.INT).optionalFieldOf("base", Map.of()).forGetter(State::base)
        ).apply(instance, State::new));
        private static final StreamCodec<RegistryFriendlyByteBuf, State> STREAM_CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_LONG, State::experience,
                ByteBufCodecs.map(HashMap::new, ByteBufCodecs.STRING_UTF8, ByteBufCodecs.VAR_INT), State::base,
                State::new);

        public State {
            base = Map.copyOf(base);
        }
    }

    private static final AttachmentType<State> STATE = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "level"),
            builder -> builder.initializer(() -> State.START)
                    .persistent(State.CODEC)
                    .syncWith(State.STREAM_CODEC, AttachmentSyncPredicate.targetOnly())
                    .copyOnDeath());

    private PlayerLevel() {
    }

    public static void register() {
        // the level of Minecraft follows, also on a new player after its death
        ServerPlayerEvents.JOIN.register(PlayerLevel::mirror);
        ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer, alive) -> mirror(newPlayer));
    }

    private static State state(Player player) {
        return player.getAttachedOrElse(STATE, State.START);
    }

    public static long getExperience(Player player) {
        return state(player).experience();
    }

    public static int getLevel(Player player) {
        return levelOf(getExperience(player));
    }

    public static int levelOf(long experience) {
        int level = 1;
        while (level < MAX_LEVEL && EXPERIENCE[level] <= experience) {
            level++;
        }
        return level;
    }

    /** The experience to reach a level. */
    public static long experienceFor(int level) {
        return EXPERIENCE[Mth.clamp(level, 1, MAX_LEVEL) - 1];
    }

    /** How far it is from its level to the next, from 0 to 1: 0 at the last level. */
    public static float progress(Player player) {
        int level = getLevel(player);
        if (level >= MAX_LEVEL) {
            return 0;
        }
        long from = experienceFor(level);
        return (float) (getExperience(player) - from) / (experienceFor(level + 1) - from);
    }

    /** The experience between its level and the next: 0 at the last level. */
    public static long neededForNextLevel(Player player) {
        int level = getLevel(player);
        return level >= MAX_LEVEL ? 0 : experienceFor(level + 1) - experienceFor(level);
    }

    /** The points of base it bought in a characteristic with its capital. */
    public static int getBase(Player player, Characteristic characteristic) {
        return state(player).base().getOrDefault(characteristic.getName(), 0);
    }

    /** Whether capital can be spent on it: the six main characteristics. */
    public static boolean isBuyable(Characteristic characteristic) {
        return switch (characteristic) {
            case VITALITY, WISDOM, STRENGTH, INTELLIGENCE, CHANCE, AGILITY -> true;
            default -> false;
        };
    }

    /**
     * The capital a point of base costs when it already has this many, the same for every class in Dofus 3 (breeds):
     * 1 for a point of vitality, 3 for a point of wisdom, and for the four elements 1 up to 100, 2 up to 200, 3 up to
     * 300, 4 beyond.
     */
    public static int cost(Characteristic characteristic, int base) {
        return switch (characteristic) {
            case VITALITY -> 1;
            case WISDOM -> 3;
            default -> base < 100 ? 1 : base < 200 ? 2 : base < 300 ? 3 : 4;
        };
    }

    /** The capital it has left: 5 per level from the second, less what its points of base cost. */
    public static int capital(Player player) {
        return CAPITAL_PER_LEVEL * (getLevel(player) - 1) - spent(state(player));
    }

    /** The capital its points of base cost: what a reset gives back. */
    public static int spentCapital(Player player) {
        return spent(state(player));
    }

    private static int spent(State state) {
        int spent = 0;
        for (Characteristic characteristic : Characteristic.values()) {
            int base = state.base().getOrDefault(characteristic.getName(), 0);
            for (int point = 0; point < base; point++) {
                spent += cost(characteristic, point);
            }
        }
        return spent;
    }

    /**
     * The experience a group of players of these levels wins together for a monster of this level and experience: the
     * formula of Dofus 3 for a fight (luaformulas 24), the monster alone. Fewer when the levels are far apart: times the
     * monster's level over the sum of the players' when that sum is more than 5 above it, times that sum plus 10 over
     * the monster's level when the monster is more than 10 above it. Then more for a group (GROUP_BONUS), counting only
     * the players above a third of the highest level.
     */
    public static long groupExperience(int[] levels, int monsterLevel, long monsterExperience) {
        int total = 0;
        int max = 0;
        for (int level : levels) {
            total += level;
            max = Math.max(max, level);
        }
        double coefficient = 1;
        if (total - 5 > monsterLevel) {
            coefficient = (double) monsterLevel / total;
        } else if (monsterLevel > total + 10) {
            coefficient = (total + 10.0) / monsterLevel;
        }
        int players = 0;
        for (int level : levels) {
            if (level > max / 3.0) {
                players++;
            }
        }
        double bonus = players > 0 ? GROUP_BONUS[Math.min(players, GROUP_BONUS.length) - 1] : 1;
        return (long) Math.floor(monsterExperience * coefficient * bonus);
    }

    /**
     * The share of a player of this level and wisdom in the experience its group won for a monster of this level (see
     * {@link #groupExperience}), the highest level of the group being {@code maxLevel}: the formula of Dofus 3
     * (luaformulas 25). All of it for the highest level, the lower ones times their level over the highest; fewer for
     * a player more than 2.5 times the level of the monster. Then more with wisdom, 1 % per point (none taken off when
     * negative). At least 1. Alone, a player of level 30 wins all the 3952 of a gobball of level 26; two of them win
     * 1883 each, the group 1.1 times more but the monster's level over the sum of theirs.
     */
    public static long fightExperience(long groupExperience, int playerLevel, int maxLevel, int wisdom, int monsterLevel) {
        double experience = groupExperience * Math.min(playerLevel, monsterLevel * 2.5) / maxLevel;
        if (wisdom > 0) {
            experience *= (100 + wisdom) / 100.0;
        }
        return Math.min((long) Math.floor(Math.max(1, experience)), MAX_FIGHT_EXPERIENCE);
    }

    /** Players won a fight against a monster: each wins its share of the experience of the group, and sees how much. */
    public static void winFight(List<ServerPlayer> players, int monsterLevel, long monsterExperience) {
        int[] levels = new int[players.size()];
        int maxLevel = 1;
        for (int i = 0; i < levels.length; i++) {
            levels[i] = getLevel(players.get(i));
            maxLevel = Math.max(maxLevel, levels[i]);
        }
        long group = groupExperience(levels, monsterLevel, monsterExperience);
        for (int i = 0; i < levels.length; i++) {
            ServerPlayer player = players.get(i);
            long experience = fightExperience(group, levels[i], maxLevel, Characteristic.WISDOM.getValue(player), monsterLevel);
            addExperience(player, experience);
            player.sendOverlayMessage(Component.translatable("dofuscraft.level.experience_gained", format(experience))
                    .withStyle(ChatFormatting.YELLOW));
        }
    }

    public static void addExperience(ServerPlayer player, long experience) {
        setExperience(player, getExperience(player) + experience);
    }

    /** Some levels more, or less: at the start of the level reached. */
    public static void addLevels(ServerPlayer player, int levels) {
        setLevel(player, getLevel(player) + levels);
    }

    public static void setLevel(ServerPlayer player, int level) {
        setExperience(player, experienceFor(level));
    }

    /** The experience it has beyond its level, below what the next one needs. */
    public static void setExperienceInLevel(ServerPlayer player, int experience) {
        long from = experienceFor(getLevel(player));
        setExperience(player, from + Mth.clamp(experience, 0, Math.max(0, neededForNextLevel(player) - 1)));
    }

    /**
     * Sets its experience, up to the last level. A level reached is announced; its characteristics follow (health,
     * action points). If it goes down below what its points of base cost, they are taken back and its capital given
     * back.
     */
    public static void setExperience(ServerPlayer player, long experience) {
        experience = Mth.clamp(experience, 0, experienceFor(MAX_LEVEL));
        State before = state(player);
        int levelBefore = levelOf(before.experience());
        State after = new State(experience, before.base());
        int level = levelOf(experience);
        if (spent(after) > CAPITAL_PER_LEVEL * (level - 1)) {
            after = new State(experience, Map.of());
            player.sendSystemMessage(Component.translatable("dofuscraft.level.capital_refunded").withStyle(ChatFormatting.GRAY));
        }
        player.setAttached(STATE, after);
        if (level != levelBefore || !after.base().equals(before.base())) {
            EquipmentCharacteristics.update(player);
        }
        if (level > levelBefore) {
            player.sendSystemMessage(Component.translatable("dofuscraft.level.up", level).withStyle(ChatFormatting.GOLD));
            player.level().playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.PLAYER_LEVELUP,
                    player.getSoundSource(), 0.75f, 1);
        }
        mirror(player);
    }

    /**
     * Spends capital on a characteristic, a point of base at a time, up to this many while it can pay: its
     * characteristics follow.
     */
    public static void buy(ServerPlayer player, Characteristic characteristic, int points) {
        if (!isBuyable(characteristic)) {
            return;
        }
        int capital = capital(player);
        int base = getBase(player, characteristic);
        int bought = 0;
        while (bought < points && capital >= cost(characteristic, base + bought)) {
            capital -= cost(characteristic, base + bought);
            bought++;
        }
        if (bought == 0) {
            return;
        }
        State state = state(player);
        Map<String, Integer> bases = new HashMap<>(state.base());
        bases.put(characteristic.getName(), base + bought);
        player.setAttached(STATE, new State(state.experience(), bases));
        EquipmentCharacteristics.update(player);
    }

    /** Takes back all the points of base it bought, for all the capital they cost: its characteristics follow. */
    public static void reset(ServerPlayer player) {
        State state = state(player);
        if (state.base().isEmpty()) {
            return;
        }
        player.setAttached(STATE, new State(state.experience(), Map.of()));
        EquipmentCharacteristics.update(player);
    }

    /** The level of Minecraft is this one: for the commands, the selectors, and the vanilla parts still reading it. */
    public static void mirror(Player player) {
        long experience = getExperience(player);
        player.experienceLevel = levelOf(experience);
        player.experienceProgress = progress(player);
        player.totalExperience = (int) Math.min(experience, Integer.MAX_VALUE);
    }

    /** "1 234 567". */
    public static String format(long value) {
        return String.format(Locale.ROOT, "%,d", value).replace(',', ' ');
    }
}
