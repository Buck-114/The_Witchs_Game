#====================确定配对支配关系研究====================
#比较直接配对, 主动失配和探索动作。
#按照首次公开的位置类型拆分直接配对与探索的价值差。
from collections import Counter, defaultdict
from fractions import Fraction

from tools.tarot_race.solve_counts import (
    value, action_values,
    known_first, new_first
)

from tools.tarot_race.check_counts import (
    generate_counts, generate_scores
)


#====================启示价值====================
#保持行动方和目标距离不变, 计算额外公开一次信息后的期望
def reveal_value(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    if unknown <= 2:
        return value(
            pairs, singles, hidden,
            own, opponent
        )

    result = Fraction(0)

    if singles:
        result += singles*value(
            pairs+1, singles-1, hidden,
            own, opponent
        )

    if hidden:
        result += 2*hidden*value(
            pairs, singles+1, hidden-1,
            own, opponent
        )

    return result/unknown


#====================反例记录====================
#每种异常只输出前五个反例
def record(counts, name, state, *details):
    if counts[name] < 5:
        print(
            name,
            state,
            *details,
            flush = True
        )

    counts[name] += 1


#====================增加确定牌对====================
#牌桌增加一个DD1, 同时对手距离目标增加一分
def check_extra_pair(state, counts, statistics):
    pairs, singles, hidden, own, opponent = state

    original = value(*state)

    extended = value(
        pairs+1, singles, hidden,
        own, opponent+1
    )

    deficit = hidden-pairs

    counts["extra_pair"] += 1

    if extended < original:
        record(
            counts, "extra_pair_errors",
            state, original, extended
        )

        statistics[deficit]["extra_pair_errors"] += 1

    elif extended > original:
        counts["extra_pair_better"] += 1


#====================额外启示检查====================
#统计相同行动权下启示的正负价值
def check_revelation(state, counts, statistics):
    pairs, singles, hidden, own, opponent = state

    original = value(*state)
    revealed = reveal_value(*state)

    deficit = hidden-pairs

    if revealed > original:
        counts["reveal_positive"] += 1
        statistics[deficit]["positive"] += 1

    elif revealed < original:
        counts["reveal_negative"] += 1
        statistics[deficit]["negative"] += 1

        if pairs:
            counts["negative_with_pairs"] += 1

        if own < opponent:
            counts["negative_ahead"] += 1
        elif own == opponent:
            counts["negative_equal"] += 1
        else:
            counts["negative_behind"] += 1

        if counts["reveal_negative"] <= 5:
            print(
                "reveal_negative",
                state, original, revealed,
                flush = True
            )

    else:
        counts["reveal_equal"] += 1


#====================配对与主动失配====================
#直接比较同一局面的MATCH和PASS
def check_pass(state, counts):
    pairs, singles, hidden, own, opponent = state

    if pairs == 0 or pairs+singles < 2:
        return

    actions = action_values(*state)

    match = actions["MATCH"]
    skip = actions["PASS"]

    counts["pass"] += 1

    if skip > match:
        record(
            counts, "pass_errors",
            state, skip, match
        )


#====================配对与探索分支====================
#比较MATCH后的第一次启示与U动作第一次探索的对应分支
def check_branches(state, counts, statistics):
    pairs, singles, hidden, own, opponent = state

    if not pairs:
        return

    deficit = hidden-pairs
    unknown = singles+2*hidden
    actions = action_values(*state)

    counts["match"] += 1

    if actions["MATCH"] < actions["U"]:
        record(
            counts, "match_errors",
            state, actions
        )

    #直接配对即可获胜时无需继续研究分支
    if own == 1:
        return

    known_difference = Fraction(0)

    #直接配对后启示已有单牌
    if singles:
        match_known = 1-value(
            pairs, singles-1, hidden,
            opponent, own-1
        )

        explore_known = known_first(*state)

        known_difference = match_known-explore_known

        counts["known_branches"] += 1

        if known_difference < 0:
            record(
                counts, "known_negative",
                state, match_known, explore_known
            )

            statistics[deficit]["known_negative"] += 1

    #直接配对后启示全新牌面
    match_new = 1-value(
        pairs-1, singles+1, hidden-1,
        opponent, own-1
    )

    explore_new = new_first(*state)
    new_difference = match_new-explore_new

    counts["new_branches"] += 1

    if new_difference < 0:
        record(
            counts, "new_negative",
            state, match_new, explore_new
        )

        statistics[deficit]["new_negative"] += 1

    #验证两个分支的加权差与完整动作差完全一致
    difference = (
        singles*known_difference
        +2*hidden*new_difference
    )/unknown

    actual = actions["MATCH"]-actions["U"]

    assert difference == actual, (
        state, difference, actual
    )

    if known_difference < 0 and new_difference > 0:
        counts["new_compensates"] += 1

    if known_difference > 0 and new_difference < 0:
        counts["known_compensates"] += 1

    if known_difference < 0 and new_difference < 0:
        record(
            counts, "both_negative",
            state, known_difference, new_difference
        )


#====================指定规模验证====================
#增加确定牌对检查最多产生size+1的局面
def verify(size, total, statistics):
    counts = Counter()

    for pairs, singles, hidden in generate_counts(size):
        for own, opponent in generate_scores(size):
            state = (
                pairs, singles, hidden,
                own, opponent
            )

            counts["states"] += 1

            check_extra_pair(state, counts, statistics)
            check_revelation(state, counts, statistics)
            check_pass(state, counts)
            check_branches(state, counts, statistics)

    total.update(counts)

    print(
        f"n={size} "
        f"states={counts['states']} "
        f"extra_pair_errors={counts['extra_pair_errors']} "
        f"reveal_negative={counts['reveal_negative']} "
        f"known_negative={counts['known_negative']} "
        f"new_negative={counts['new_negative']} "
        f"pass_errors={counts['pass_errors']} "
        f"match_errors={counts['match_errors']}",
        flush = True
    )


#====================分层统计====================
#按照r统计每种候选不等式的反例数量
def print_statistics(statistics):
    print()
    print(
        "r positive negative extra_pair_errors "
        "known_negative new_negative"
    )

    for deficit in sorted(statistics):
        counts = statistics[deficit]

        print(
            deficit,
            counts["positive"],
            counts["negative"],
            counts["extra_pair_errors"],
            counts["known_negative"],
            counts["new_negative"]
        )


#====================运行入口====================
if __name__ == "__main__":
    total = Counter()
    statistics = defaultdict(Counter)

    for size in range(2, 23):
        verify(size, total, statistics)

    print()
    print(
        {
            name: total[name]
            for name in (
                "states",
                "extra_pair",
                "extra_pair_better",
                "extra_pair_errors",
                "pass",
                "pass_errors",
                "match",
                "match_errors"
            )
        }
    )

    print(
        {
            name: total[name]
            for name in (
                "reveal_positive",
                "reveal_negative",
                "reveal_equal",
                "negative_with_pairs",
                "negative_ahead",
                "negative_equal",
                "negative_behind"
            )
        }
    )

    print(
        {
            name: total[name]
            for name in (
                "known_branches",
                "new_branches",
                "known_negative",
                "new_negative",
                "new_compensates",
                "known_compensates",
                "both_negative"
            )
        }
    )

    print_statistics(statistics)