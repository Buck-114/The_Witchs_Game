#====================永久疲倦 r = 2解析对拍====================
#检查无确定牌对解析价值, 连续取分策略和第二张贪心。
from collections import Counter
from fractions import Fraction

from modes.tarot_race.algorithms.two_gap import (
    known_value, no_pairs,
    two_hidden, two_gap
)

from tools.tarot_race.solve_counts import (
    value, action_values,
    known_first, new_first
)

from tools.tarot_race.check_counts import (
    generate_scores,
    match_value, explore_value
)


#====================异常记录====================
#每类错误输出前五个反例
def record(counts, name, state, actual, expected):
    if counts[name] < 5:
        print(
            name,
            state,
            actual,
            expected,
            flush = True
        )

    counts[name] += 1


#====================概率分布检查====================
#所有可能的确定牌对耗尽时刻概率之和必须为1
def check_distribution(singles, hidden):
    unknown = singles+2*hidden

    total = sum(
        two_hidden(unknown, hidden, turn)
        for turn in range(unknown-3)
    )

    assert total == Fraction(1), (
        singles, hidden, total
    )


#====================回合开始检查====================
#比较组合数公式与原始精确数量递推
def check_start(state, counts):
    pairs, singles, hidden, own, opponent = state

    actual = value(*state)
    expected = two_gap(*state)
    actions = action_values(*state)

    counts["states"] += 1

    if actual != expected:
        record(
            counts, "value_errors",
            state, actual, expected
        )

    if pairs:
        counts["match"] += 1
        selected = actions["MATCH"]

        if selected != actual:
            record(
                counts, "match_errors",
                state, selected, actual
            )

    else:
        counts["no_pairs"] += 1

        predicted = no_pairs(
            singles, own, opponent
        )

        if predicted != actual:
            record(
                counts, "no_pairs_errors",
                state, predicted, actual
            )

        selected = actions["U"]

        if selected != actual:
            record(
                counts, "explore_errors",
                state, selected, actual
            )


#====================第一张命中已有单牌====================
#检查第二张直接配对及无DD1局面的解析公式
def check_known(state, counts):
    pairs, singles, hidden, own, opponent = state

    if not singles:
        return

    counts["known"] += 1

    actual = known_first(*state)
    direct = match_value(*state)

    if direct != actual:
        record(
            counts, "known_errors",
            state, direct, actual
        )

    if not pairs:
        expected = known_value(
            singles, own, opponent
        )

        if expected != actual:
            record(
                counts, "known_formula_errors",
                state, expected, actual
            )


#====================第一张翻出全新牌面====================
#检查继续探索及其半回合解析价值
def check_new(state, counts):
    pairs, singles, hidden, own, opponent = state

    counts["new"] += 1

    actual = new_first(*state)
    explore = explore_value(*state)

    if own < opponent:
        expected = Fraction(1)
    elif own > opponent:
        expected = Fraction(0)
    else:
        expected = Fraction(
            1, singles+2*hidden-1
        )

    if actual != expected:
        record(
            counts, "new_errors",
            state, actual, expected
        )

    if explore != actual:
        record(
            counts, "second_errors",
            state, explore, actual
        )


#====================指定规模验证====================
#由hidden = pairs+2枚举全部对应数量状态
def verify(size, total):
    counts = Counter()

    for pairs in range((size-2)//2+1):
        hidden = pairs+2
        singles = size-pairs-hidden

        check_distribution(singles, hidden)

        counts["boards"] += 1

        for own, opponent in generate_scores(size):
            state = (
                pairs, singles, hidden,
                own, opponent
            )

            check_start(state, counts)
            check_known(state, counts)
            check_new(state, counts)

    total.update(counts)

    print(
        f"n={size} "
        f"boards={counts['boards']} "
        f"states={counts['states']} "
        f"match={counts['match']} "
        f"no_pairs={counts['no_pairs']} "
        f"known={counts['known']} "
        f"new={counts['new']}",
        flush = True
    )


#====================运行入口====================
if __name__ == "__main__":
    total = Counter()

    for size in range(2, 23):
        verify(size, total)

    print(
        {
            name: total[name]
            for name in (
                "boards",
                "states",
                "match",
                "no_pairs",
                "known",
                "new"
            )
        }
    )

    print(
        {
            name: total[name]
            for name in (
                "value_errors",
                "match_errors",
                "no_pairs_errors",
                "explore_errors",
                "known_errors",
                "known_formula_errors",
                "new_errors",
                "second_errors"
            )
        }
    )