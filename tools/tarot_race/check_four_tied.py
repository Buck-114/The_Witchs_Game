from fractions import Fraction

from modes.tarot_race.algorithms.arrival import (
    added_weight,
    arrival_probability,
    fresh_weight,
    original_weight,
    success_weight,
)
from modes.tarot_race.algorithms.four_gap import (
    explore_value,
    miss_value,
    no_pairs,
)
from modes.tarot_race.algorithms.three_gap import three_gap
from tests.tarot_race.test_four_gap import generate_boards
from tests.tarot_race.test_three_gap import check
from tools.tarot_race.solve_counts import (
    action_values,
    known_first,
    settle,
)


#====================Four Gap 同分风险控制====================
#连续配对过程产生的新增单牌权重用于覆盖提前探索的额外风险.
#Two Gap的最大失配风险为3/5, 因此统一采用该常数.


RISK_LIMIT = Fraction(3, 5)


#====================首次到达条件价值====================
#偶数时刻当前玩家同分行动.
#奇数时刻对手落后一分行动.
#如果在此前已经达到目标, 则当前玩家获胜.


#计算连续完成已知配对后的条件胜率
def match_score(remaining, own, turn):
    if turn >= 2*own-1:
        return Fraction(1)

    target = own-turn//2

    if turn%2:
        return 1-no_pairs(
            remaining-8, target, target-1
        )

    return no_pairs(
        remaining-8, target, target
    )


#计算第一张探索命中原始单牌后的条件胜率
def known_score(remaining, own, turn):
    if turn >= 2*own-1:
        return Fraction(1)

    target = own-turn//2

    if turn%2:
        return 1-three_gap(
            1, remaining-9, 4,
            target, target-1
        )

    return three_gap(
        1, remaining-9, 4,
        target, target
    )


#计算首次到达时两个全新牌分支的价值上界
def fresh_limits(remaining, own, turn):
    if turn%2 or turn >= 2*own:
        return RISK_LIMIT, RISK_LIMIT

    target = own-turn//2
    state = 0, remaining-8, 4, target, target

    return miss_value(*state), explore_value(*state)


#====================直接探索精确贡献====================
#直接使用精确结算模型计算主动失配和继续探索的加权贡献.
#这里不使用待验证的首次到达概率分解.


#计算第一张命中全新牌后主动失配的精确贡献
def direct_miss(state):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden

    score = settle(
        pairs, singles+1, hidden-1,
        own, opponent
    )

    return Fraction(2*hidden, unknown)*score


#计算第一张命中全新牌后继续探索的精确贡献
def direct_explore(state):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden

    total = settle(
        pairs, singles, hidden-1,
        own-1, opponent
    )

    if singles:
        total += singles*settle(
            pairs+1, singles, hidden-1,
            own, opponent
        )

    total += 2*(hidden-1)*settle(
        pairs, singles+2, hidden-2,
        own, opponent
    )

    return Fraction(
        2*hidden, unknown*(unknown-1)
    )*total


#====================局部价值不等式====================
#偶数时刻使用实际的新牌半回合价值.
#奇数时刻用全新牌面的额外价值补偿已知单牌分支的不足.


#验证指定首次到达时刻的条件价值下界
def verify_term(state, turn, errors, statistics):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden
    remaining = unknown-turn

    key = state, turn
    arguments = unknown, hidden, 4, turn

    probability = arrival_probability(*arguments)
    known = original_weight(*arguments)
    fresh = fresh_weight(*arguments)
    added = added_weight(*arguments)
    success = success_weight(*arguments)

    matched = match_score(remaining, own, turn)
    original = known_score(remaining, own, turn)

    missed, explored = fresh_limits(
        remaining, own, turn
    )

    match_part = probability*matched
    known_part = known*original
    miss_part = fresh*missed
    explore_part = fresh*explored

    local_bound = (
        known_part
        +RISK_LIMIT*added
        +max(miss_part, explore_part)
    )

    check(
        errors, "local_errors", key,
        match_part >= local_bound, True
    )

    if turn%2 == 0:
        statistics["even"] += 1

        check(
            errors, "even_known_errors", key,
            original >= RISK_LIMIT, True
        )

    else:
        statistics["odd"] += 1

        minimum = (
            RISK_LIMIT
            if remaining >= 16
            else Fraction(3, 10)
        )

        check(
            errors, "odd_known_errors", key,
            original >= minimum, True
        )

        if remaining <= 15:
            check(
                errors, "small_odd_errors", key,
                match_part-local_bound
                >= probability/(10*remaining),
                True
            )

    return {
        "match": match_part,
        "known": known_part,
        "miss": miss_part,
        "explore": explore_part,
        "optimal": max(miss_part, explore_part),
        "added": added,
        "inserted": turn*success,
    }


#====================完整动作贡献比较====================
#检查局部贡献之和是否覆盖立即探索的两个分支.
#分别记录主动失配和继续探索所实际需要的新增权重补偿比例.


#记录当前最大的补偿比例及对应状态
def record_maximum(maximum, name, state, ratio):
    if name not in maximum or ratio > maximum[name][0]:
        maximum[name] = ratio, state


#验证指定同分局面的完整分解
def verify_state(state, errors, statistics, maximum):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden

    total = {
        "match": Fraction(0),
        "known": Fraction(0),
        "miss": Fraction(0),
        "explore": Fraction(0),
        "optimal": Fraction(0),
        "added": Fraction(0),
        "inserted": Fraction(0),
    }

    for turn in range(pairs, unknown-8):
        parts = verify_term(
            state, turn, errors, statistics
        )

        statistics["terms"] += 1

        for name, part in parts.items():
            total[name] += part

    actions = action_values(*state)
    missed = direct_miss(state)
    explored = direct_explore(state)

    known = Fraction(0)

    if singles:
        known = Fraction(
            singles, unknown
        )*known_first(*state)

    check(
        errors, "weight_errors", state,
        total["added"], total["inserted"]
    )

    check(
        errors, "match_errors", state,
        total["match"], actions["MATCH"]
    )

    check(
        errors, "known_errors", state,
        total["known"], known
    )

    check(
        errors, "explore_identity_errors", state,
        known+max(missed, explored), actions["U"]
    )

    compensation = RISK_LIMIT*total["added"]

    miss_bound = total["miss"]+compensation
    explore_bound = total["explore"]+compensation

    combined_bound = (
        total["known"]
        +total["optimal"]
        +compensation
    )

    check(
        errors, "miss_bound_errors", state,
        missed <= miss_bound, True
    )

    check(
        errors, "explore_bound_errors", state,
        explored <= explore_bound, True
    )

    check(
        errors, "combined_errors", state,
        actions["U"] <= combined_bound, True
    )

    check(
        errors, "match_bound_errors", state,
        combined_bound <= actions["MATCH"], True
    )

    check(
        errors, "strict_errors", state,
        actions["MATCH"] > actions["U"], True
    )

    if not total["added"]:
        return

    miss_ratio = (
        missed-total["miss"]
    )/total["added"]

    explore_ratio = (
        explored-total["explore"]
    )/total["added"]

    record_maximum(
        maximum, "miss", state, miss_ratio
    )

    record_maximum(
        maximum, "explore", state, explore_ratio
    )

    if miss_ratio > 0:
        statistics["miss_positive"] += 1

    if explore_ratio > 0:
        statistics["explore_positive"] += 1


#====================指定规模验证====================

#枚举存在DD1的全部同分Four Gap局面
def verify(size, errors, maximum):
    statistics = {
        "states": 0,
        "terms": 0,
        "even": 0,
        "odd": 0,
        "miss_positive": 0,
        "explore_positive": 0,
    }

    for pairs, singles, hidden in generate_boards(size):
        if pairs == 0:
            continue

        for own in range(1, size//2+1):
            state = pairs, singles, hidden, own, own
            statistics["states"] += 1

            verify_state(
                state, errors, statistics, maximum
            )

    print(
        f"n={size} states={statistics['states']} "
        f"terms={statistics['terms']} "
        f"even={statistics['even']} "
        f"odd={statistics['odd']} "
        f"miss_positive={statistics['miss_positive']} "
        f"explore_positive={statistics['explore_positive']}"
    )


#====================验证入口====================

#验证Four Gap同分时立即配对相对于直接探索的统一优势
def main():
    errors = {
        "local_errors": 0,
        "even_known_errors": 0,
        "odd_known_errors": 0,
        "small_odd_errors": 0,
        "weight_errors": 0,
        "match_errors": 0,
        "known_errors": 0,
        "explore_identity_errors": 0,
        "miss_bound_errors": 0,
        "explore_bound_errors": 0,
        "combined_errors": 0,
        "match_bound_errors": 0,
        "strict_errors": 0,
    }

    maximum = {}

    for size in range(6, 23):
        verify(size, errors, maximum)

    print(errors)
    print("branch maximum state")

    for name, result in maximum.items():
        ratio, state = result
        print(name, ratio, state)


if __name__ == "__main__":
    main()