from fractions import Fraction

from modes.tarot_race.algorithms.four_gap import (
    explore_value,
    four_hidden,
    fresh_value,
    known_value,
    miss_value,
    new_first,
    no_pairs,
)
from tests.tarot_race.test_four_gap import generate_boards
from tests.tarot_race.test_three_gap import check
from tools.tarot_race.solve_counts import action_values


#====================Four Gap 探索顺序交换====================
#仅研究存在DD1且当前玩家领先一分的局面.
#将首次耗尽DD1后的探索位置提前到原始局面.
#分别比较主动失配和继续探索的失败风险.


#计算第一张命中全新牌后主动失配的加权风险
def miss_risk(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    score = miss_value(
        pairs, singles, hidden, own, opponent
    )

    return Fraction(2*hidden, unknown)*(1-score)


#计算第二张命中已有单牌的加权风险
def known_risk(pairs, singles, hidden, own, opponent):
    if singles == 0:
        return Fraction(0)

    unknown = singles+2*hidden

    score = known_value(
        pairs, singles, hidden, own, opponent
    )

    probability = Fraction(
        2*hidden*singles,
        unknown*(unknown-1)
    )

    return probability*(1-score)


#计算第二张命中其他全新牌面的加权风险
def fresh_risk(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    score = fresh_value(
        pairs, singles, hidden, own, opponent
    )

    probability = Fraction(
        4*hidden*(hidden-1),
        unknown*(unknown-1)
    )

    return probability*(1-score)


#计算第一张命中全新牌后继续探索的加权风险
def explore_risk(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    score = explore_value(
        pairs, singles, hidden, own, opponent
    )

    return Fraction(2*hidden, unknown)*(1-score)


#====================原始单牌与新增单牌====================
#首次耗尽DD1后剩余的单牌由两部分构成.
#一部分来自初始UD1, 另一部分来自启示曾经命中的UU1.
#利用移除一个指定原始单牌后的首次到达概率区分两者.


#计算首次到达时原始单牌对应的概率权重
def original_weight(singles, hidden, turn):
    if singles == 0:
        return Fraction(0)

    unknown = singles+2*hidden

    return Fraction(singles, unknown)*four_hidden(
        unknown-1, hidden, turn
    )


#计算首次到达时新增单牌对应的概率权重
def added_weight(singles, hidden, turn):
    unknown = singles+2*hidden
    remaining = unknown-turn

    probability = four_hidden(
        unknown, hidden, turn
    )

    total = probability*Fraction(
        remaining-8, remaining
    )

    return total-original_weight(
        singles, hidden, turn
    )


#====================首次到达贡献====================
#连续完成配对后仅有偶数时刻可能承担探索失败风险.
#分别累加局部最优动作, 主动失配和继续探索的条件风险.


#计算连续配对后各个动作对应的加权风险
def delayed_risks(state, errors, statistics):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden
    limit = min(2*own-2, unknown-9)

    result = {
        "match": Fraction(0),
        "optimal": Fraction(0),
        "miss": Fraction(0),
        "explore": Fraction(0),
        "known": Fraction(0),
        "fresh": Fraction(0),
        "original": Fraction(0),
        "added": Fraction(0),
    }

    for turn in range(pairs+pairs%2, limit+1, 2):
        probability = four_hidden(
            unknown, hidden, turn
        )

        if not probability:
            continue

        statistics["terms"] += 1

        remaining = unknown-turn
        target = own-turn//2
        current = 0, remaining-8, 4, target, target+1

        weight = probability*Fraction(8, remaining)

        score = no_pairs(
            remaining-8, target, target+1
        )

        optimal = new_first(*current)
        missed = miss_value(*current)
        explored = explore_value(*current)

        result["match"] += probability*(1-score)
        result["optimal"] += weight*(1-optimal)
        result["miss"] += weight*(1-missed)
        result["explore"] += weight*(1-explored)

        result["known"] += probability*known_risk(*current)
        result["fresh"] += probability*fresh_risk(*current)

        original = original_weight(
            singles, hidden, turn
        )
        added = added_weight(
            singles, hidden, turn
        )

        check(
            errors, "added_weight_errors",
            (state, turn),
            added >= probability/remaining, True
        )

        known_score = known_value(*current)
        factor = Fraction(8, remaining-1)

        result["original"] += (
            original*factor*(1-known_score)
        )

        result["added"] += (
            added*factor*(1-known_score)
        )

    return result


#====================动作风险对拍====================
#比较直接探索的失败风险和延迟探索的失败风险.
#第二张命中新增单牌时, 将其计入原始局面的全新牌面分支.


#验证一个领先一分的Four Gap局面
def verify_state(state, errors, statistics):
    pairs, singles, hidden, own, opponent = state

    actions = action_values(*state)
    delayed = delayed_risks(
        state, errors, statistics
    )

    missed = miss_risk(*state)
    explored = explore_risk(*state)
    known = known_risk(*state)
    fresh = fresh_risk(*state)

    check(
        errors, "match_errors", state,
        delayed["match"], 1-actions["MATCH"]
    )

    check(
        errors, "optimal_errors", state,
        delayed["optimal"], delayed["match"]
    )

    check(
        errors, "direct_identity_errors", state,
        known+fresh, explored
    )

    check(
        errors, "delayed_identity_errors", state,
        delayed["known"]+delayed["fresh"],
        delayed["explore"]
    )

    check(
        errors, "known_split_errors", state,
        delayed["original"]+delayed["added"],
        delayed["known"]
    )

    check(
        errors, "miss_exchange_errors", state,
        missed >= delayed["miss"], True
    )

    check(
        errors, "explore_exchange_errors", state,
        explored >= delayed["explore"], True
    )

    check(
        errors, "known_exchange_errors", state,
        known >= delayed["original"], True
    )

    check(
        errors, "fresh_exchange_errors", state,
        fresh >= delayed["fresh"]+delayed["added"],
        True
    )

    check(
        errors, "explore_optimal_errors", state,
        min(missed, explored), 1-actions["U"]
    )

    if missed > delayed["miss"]:
        statistics["miss_strict"] += 1

    if explored > delayed["explore"]:
        statistics["explore_strict"] += 1

    if known > delayed["original"]:
        statistics["known_strict"] += 1

    if fresh > delayed["fresh"]+delayed["added"]:
        statistics["fresh_strict"] += 1

    if delayed["match"] > 0:
        statistics["positive"] += 1


#====================指定规模验证====================

#验证指定规模的全部领先一分局面
def verify(size, errors):
    statistics = {
        "states": 0,
        "terms": 0,
        "positive": 0,
        "miss_strict": 0,
        "explore_strict": 0,
        "known_strict": 0,
        "fresh_strict": 0,
    }

    for pairs, singles, hidden in generate_boards(size):
        if pairs == 0:
            continue

        for own in range(1, (size-1)//2+1):
            state = pairs, singles, hidden, own, own+1
            statistics["states"] += 1

            verify_state(
                state, errors, statistics
            )

    print(
        f"n={size} states={statistics['states']} "
        f"terms={statistics['terms']} "
        f"positive={statistics['positive']} "
        f"miss={statistics['miss_strict']} "
        f"explore={statistics['explore_strict']} "
        f"known={statistics['known_strict']} "
        f"fresh={statistics['fresh_strict']}"
    )


#====================验证入口====================

#检查主动探索与延迟探索之间的概率贡献关系
def main():
    errors = {
        "added_weight_errors": 0,
        "match_errors": 0,
        "optimal_errors": 0,
        "direct_identity_errors": 0,
        "delayed_identity_errors": 0,
        "known_split_errors": 0,
        "miss_exchange_errors": 0,
        "explore_exchange_errors": 0,
        "known_exchange_errors": 0,
        "fresh_exchange_errors": 0,
        "explore_optimal_errors": 0,
    }

    for size in range(6, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()