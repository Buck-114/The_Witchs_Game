#====================新牌半回合贪心分界====================
#研究主动失配与继续探索之间的整数分界。
from collections import Counter, defaultdict
from fractions import Fraction

from tools.tarot_race.check_counts import (
    generate_counts, generate_scores,
    miss_value, explore_value
)


#====================解析公式====================
#双方均只差一分, 第一张翻出新牌且原有三种未见牌面
def three_hidden_values(pairs, singles):
    explore = Fraction(1, singles+5)

    if pairs:
        return explore, Fraction(0)

    miss = Fraction(
        8*(singles+2),
        (singles+3)*(singles+4)*(singles+5)
    )

    return explore, miss


#====================异常记录====================
#每种错误只输出前五个反例
def record(counts, name, *details):
    if counts[name] < 5:
        print(name, *details, flush = True)

    counts[name] += 1


#====================动作分类====================
#严格探索记为1, 等价记为0, 严格失配记为-1
def preference(explore, miss):
    if explore > miss:
        return 1

    if explore < miss:
        return -1

    return 0


#====================分界检查====================
#忽略等价动作, 判断严格失配区域是否被严格探索分割
def check_interval(groups, counts, prefix):
    for key, choices in groups.items():
        misses = [
            number
            for number, choice in choices.items()
            if choice == -1
        ]

        if not misses:
            continue

        counts[prefix+"_groups"] += 1

        left = min(misses)
        right = max(misses)

        for number, choice in choices.items():
            if choice != 1:
                continue

            if left < number < right:
                record(
                    counts,
                    prefix+"_interval_errors",
                    key,
                    sorted(choices.items())
                )
                break

        #检查是否存在较小参数严格探索, 较大参数严格失配
        if any(
            number < left and choice == 1
            for number, choice in choices.items()
        ):
            record(
                counts,
                prefix+"_prefix_errors",
                key,
                sorted(choices.items())
            )


#====================指定规模检查====================
#收集固定其他参数时的动作偏好
def verify(size, counts, single_groups, pair_groups):
    current = Counter()

    for pairs, singles, hidden in generate_counts(size):
        if pairs+singles == 0:
            continue

        for own, opponent in generate_scores(size):
            state = (
                pairs, singles, hidden,
                own, opponent
            )

            explore = explore_value(*state)
            miss = miss_value(*state)

            choice = preference(explore, miss)
            difference = abs(own-opponent)

            counts["states"] += 1
            current["states"] += 1

            single_groups[
                (pairs, hidden, own, opponent)
            ][singles] = choice

            pair_groups[
                (singles, hidden, own, opponent)
            ][pairs] = choice

            #验证三倍分差猜想
            if hidden < 3*(difference+1):
                counts["threshold"] += 1
                current["threshold"] += 1

                if choice == -1:
                    record(
                        counts,
                        "threshold_errors",
                        state,
                        explore,
                        miss
                    )

            #验证三种未见牌面的解析公式
            if hidden == 3 and own == opponent == 1:
                counts["formula"] += 1

                expected = three_hidden_values(
                    pairs, singles
                )

                if (explore, miss) != expected:
                    record(
                        counts,
                        "formula_errors",
                        state,
                        (explore, miss),
                        expected
                    )

            if choice == -1:
                current["miss"] += 1

    print(
        f"n={size} "
        f"states={current['states']} "
        f"threshold={current['threshold']} "
        f"miss={current['miss']}",
        flush = True
    )


#====================同分局面分界====================
#输出没有DD1且双方同分时的严格失配区间
def print_equal_groups(groups):
    print()
    print("hidden own min_miss max_miss first_explore")

    for key in sorted(groups):
        pairs, hidden, own, opponent = key

        if pairs or own != opponent:
            continue

        choices = groups[key]

        misses = [
            number
            for number, choice in choices.items()
            if choice == -1
        ]

        explores = [
            number
            for number, choice in choices.items()
            if choice == 1
        ]

        if not misses:
            continue

        print(
            hidden,
            own,
            min(misses),
            max(misses),
            min(explores, default = None)
        )


#====================运行入口====================
if __name__ == "__main__":
    counts = Counter()
    single_groups = defaultdict(dict)
    pair_groups = defaultdict(dict)

    for size in range(2, 23):
        verify(
            size,
            counts,
            single_groups,
            pair_groups
        )

    check_interval(
        single_groups,
        counts,
        "singles"
    )

    check_interval(
        pair_groups,
        counts,
        "pairs"
    )

    print()
    print(
        {
            name: counts[name]
            for name in (
                "states",
                "threshold",
                "formula",
                "threshold_errors",
                "formula_errors",
                "singles_groups",
                "singles_interval_errors",
                "singles_prefix_errors",
                "pairs_groups",
                "pairs_interval_errors",
                "pairs_prefix_errors"
            )
        }
    )

    print_equal_groups(single_groups)