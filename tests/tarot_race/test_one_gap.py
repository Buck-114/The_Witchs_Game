#====================永久疲倦 r = 1解析对拍====================
#分别检查启示次数概率分布, 解析价值和纯贪心动作。
from collections import Counter
from fractions import Fraction

from modes.tarot_race.algorithms.one_gap import (
    first_action,
    last_hidden,
    one_gap
)

from tools.tarot_race.solve_counts import (
    value,
    action_values,
    known_first,
    new_first
)

from tools.tarot_race.check_counts import (
    generate_scores,
    match_value,
    explore_value
)


#====================概率分布检查====================
#全部可能的确定牌对耗尽时刻概率之和必须为1
def check_distribution(pairs, singles, hidden):
    unknown = singles+2*hidden

    total = sum(
        last_hidden(unknown, hidden, turn)
        for turn in range(unknown-2)
    )

    assert total == Fraction(1), (
        pairs, singles, hidden, total
    )


#====================解析价值检查====================
#比较组合数解析公式与原始数量递推
def check_value(state, counts):
    actual = value(*state)
    expected = one_gap(*state)

    counts["states"] += 1

    if actual != expected:
        if counts["value_errors"] < 5:
            print(
                "value_errors",
                state, actual, expected
            )

        counts["value_errors"] += 1


#====================第一张贪心检查====================
#检查直接取DD1或探索U是否达到最优价值
def check_first(state, counts):
    pairs, singles, hidden, own, opponent = state

    actions = action_values(*state)
    selected = first_action(pairs)

    actual = actions[selected]
    best = max(actions.values())

    counts["first"] += 1

    if actual != best:
        if counts["first_errors"] < 5:
            print(
                "first_errors",
                state, selected, actions
            )

        counts["first_errors"] += 1


#====================第二张贪心检查====================
#检查命中已有单牌直接配对及翻出新牌继续探索
def check_second(state, counts):
    pairs, singles, hidden, own, opponent = state

    if singles:
        actual = match_value(*state)
        best = known_first(*state)

        counts["known"] += 1

        if actual != best:
            if counts["known_errors"] < 5:
                print(
                    "known_errors",
                    state, actual, best
                )

            counts["known_errors"] += 1

    actual = explore_value(*state)
    best = new_first(*state)

    counts["new"] += 1

    if actual != best:
        if counts["new_errors"] < 5:
            print(
                "new_errors",
                state, actual, best
            )

        counts["new_errors"] += 1


#====================指定规模验证====================
#由hidden = pairs+1直接确定全部合法数量组合
def verify(size, total):
    counts = Counter()

    for pairs in range((size-1)//2+1):
        hidden = pairs+1
        singles = size-pairs-hidden

        check_distribution(
            pairs, singles, hidden
        )

        counts["boards"] += 1

        for own, opponent in generate_scores(size):
            state = (
                pairs, singles, hidden,
                own, opponent
            )

            check_value(state, counts)
            check_first(state, counts)
            check_second(state, counts)

    total.update(counts)

    print(
        f"n={size} "
        f"boards={counts['boards']} "
        f"states={counts['states']} "
        f"first={counts['first']} "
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
                "first",
                "known",
                "new",
                "value_errors",
                "first_errors",
                "known_errors",
                "new_errors"
            )
        }
    )