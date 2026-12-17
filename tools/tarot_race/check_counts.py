#====================纯U局面解析规则检查====================
#验证未见牌面胜负边界, 分别统计两类半回合的最优动作。
from collections import Counter
from fractions import Fraction

from tools.tarot_race.solve_counts import (
    settle, value, action_values,
    known_first, new_first
)


#====================数量状态枚举====================
#排除已经全部确定的局面
def generate_counts(size):
    for pairs in range(size+1):
        for singles in range(size-pairs+1):
            hidden = size-pairs-singles

            if hidden == 0:
                continue

            if singles+2*hidden < 3:
                continue

            yield pairs, singles, hidden


#枚举双方距离目标的分数
def generate_scores(size):
    for own in range(1, size):
        for opponent in range(1, size-own+1):
            yield own, opponent


#====================解析边界====================
#根据未见牌面数量判断回合开始胜负
def start_boundary(hidden, own, opponent):
    if own+hidden <= opponent:
        return Fraction(1)

    if opponent+hidden < own:
        return Fraction(0)

    return None


#根据未见牌面数量判断翻出新牌后的半回合价值
def new_boundary(singles, hidden, own, opponent):
    if own+hidden <= opponent:
        return Fraction(1)

    if opponent+hidden <= own:
        return Fraction(0)

    if hidden == 1:
        return Fraction(1, singles+1)

    return None


#====================第二张动作价值====================
#第一张命中已有单牌时, 直接完成配对
def match_value(pairs, singles, hidden, own, opponent):
    return settle(
        pairs, singles-1, hidden,
        own-1, opponent
    )


#第一张翻出全新牌面时, 选择确定位置主动失配
def miss_value(pairs, singles, hidden, own, opponent):
    return settle(
        pairs, singles+1, hidden-1,
        own, opponent
    )


#第一张翻出全新牌面时, 第二张继续探索
def explore_value(pairs, singles, hidden, own, opponent):
    remaining = singles+2*hidden-1

    result = settle(
        pairs, singles, hidden-1,
        own-1, opponent
    )

    if singles:
        result += singles*settle(
            pairs+1, singles, hidden-1,
            own, opponent
        )

    if hidden > 1:
        result += 2*(hidden-1)*settle(
            pairs, singles+2, hidden-2,
            own, opponent
        )

    return result/remaining


#====================错误记录====================
#每类错误仅输出当前规模下的首个反例
def record(counts, name, state, actual, expected):
    if counts[name] == 0:
        print(
            name, state, actual, expected,
            flush = True
        )

    counts[name] += 1


#====================回合开始检查====================
#独立验证最大失配次数推导出的胜负边界
def check_start(state, counts):
    pairs, singles, hidden, own, opponent = state

    expected = start_boundary(hidden, own, opponent)

    if expected is None:
        return

    counts["start_boundary"] += 1

    actual = value(*state)

    if actual != expected:
        record(
            counts, "start_errors",
            state, actual, expected
        )

    #验证直接探索策略是否能够达到胜负边界
    explore = action_values(*state)["U"]

    if explore != expected:
        record(
            counts, "start_explore_errors",
            state, explore, expected
        )


#====================命中已有单牌检查====================
#比较直接配对与完整半回合价值
def check_known(state, counts):
    pairs, singles, hidden, own, opponent = state

    if singles == 0:
        return

    counts["known"] += 1

    best = known_first(*state)
    direct = match_value(*state)

    if direct != best:
        record(
            counts, "known_errors",
            state, direct, best
        )


#====================翻出新牌检查====================
#验证解析边界, 统计探索与主动失配的分布
def check_new(state, counts, statistics):
    pairs, singles, hidden, own, opponent = state

    best = new_first(*state)
    expected = new_boundary(
        singles, hidden, own, opponent
    )

    counts["new"] += 1

    if expected is not None:
        counts["new_boundary"] += 1

        if best != expected:
            record(
                counts, "new_errors",
                state, best, expected
            )

    if pairs+singles == 0:
        return

    explore = explore_value(*state)
    miss = miss_value(*state)

    assert best == max(explore, miss)

    if hidden == 1:
        counts["last_hidden"] += 1

        if explore < miss:
            record(
                counts, "last_hidden_errors",
                state, explore, miss
            )

    if explore > miss:
        preferred = "explore"
    elif explore < miss:
        preferred = "miss"
    else:
        preferred = "equal"

    counts[preferred] += 1

    difference = opponent-own

    statistics[(hidden, difference, preferred)] += 1

    if preferred == "miss":
        if pairs:
            counts["miss_with_pairs"] += 1

        if own < opponent:
            counts["miss_ahead"] += 1
        elif own == opponent:
            counts["miss_equal"] += 1
        else:
            counts["miss_behind"] += 1


#====================直接取分检查====================
#检查纯U局面存在DD1时直接取分是否始终最优
def check_match(state, counts):
    pairs, singles, hidden, own, opponent = state

    if pairs == 0:
        return

    counts["match"] += 1

    actions = action_values(*state)

    direct = actions["MATCH"]
    best = max(actions.values())

    if direct != best:
        record(
            counts, "match_errors",
            state, direct, best
        )


#====================指定规模检查====================
#数量状态直接递推, 无需再次展开分量图
def verify(size, statistics):
    counts = Counter()

    for pairs, singles, hidden in generate_counts(size):
        counts["boards"] += 1

        for own, opponent in generate_scores(size):
            state = (
                pairs, singles, hidden,
                own, opponent
            )

            counts["states"] += 1

            check_start(state, counts)
            check_known(state, counts)
            check_new(state, counts, statistics)
            check_match(state, counts)

    print(
        f"n={size} "
        f"boards={counts['boards']} "
        f"states={counts['states']} "
        f"start_boundary={counts['start_boundary']} "
        f"new_boundary={counts['new_boundary']} "
        f"known={counts['known']} "
        f"match={counts['match']}",
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "start_errors",
                "start_explore_errors",
                "new_errors",
                "last_hidden_errors",
                "known_errors",
                "match_errors"
            )
        },
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "explore",
                "miss",
                "equal",
                "miss_with_pairs",
                "miss_ahead",
                "miss_equal",
                "miss_behind"
            )
        },
        flush = True
    )


#====================半回合动作统计====================
#只输出至少存在一个主动失配严格最优的分类
def print_statistics(statistics):
    groups = sorted({
        (hidden, difference)
        for hidden, difference, preferred in statistics
    })

    print()
    print("hidden difference explore miss equal")

    for hidden, difference in groups:
        explore = statistics[(hidden, difference, "explore")]
        miss = statistics[(hidden, difference, "miss")]
        equal = statistics[(hidden, difference, "equal")]

        if miss:
            print(
                hidden, difference,
                explore, miss, equal
            )


#====================运行入口====================
if __name__ == "__main__":
    statistics = Counter()

    for size in range(2, 23):
        verify(size, statistics)

    print_statistics(statistics)
    print(value.cache_info())
    print(settle.cache_info())