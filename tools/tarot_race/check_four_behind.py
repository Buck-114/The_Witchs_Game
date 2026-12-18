from fractions import Fraction

from modes.tarot_race.algorithms.four_gap import (
    explore_value,
    four_hidden,
    new_first,
    no_pairs,
)
from modes.tarot_race.algorithms.three_gap import (
    three_gap,
    three_hidden,
)
from tests.tarot_race.test_four_gap import generate_boards
from tests.tarot_race.test_three_gap import check
from tools.tarot_race.solve_counts import action_values


#====================Four Gap 落后一分概率分解====================
#按照首次耗尽DD1的启示次数划分概率.
#连续配对和探索命中已知单牌使用相同的首次到达层.
#探索成功配对后使用首次只剩三种全新牌面的概率.


#计算指定启示时刻的概率权重
def probabilities(singles, hidden, turn):
    unknown = singles+2*hidden
    remaining = unknown-turn

    match = four_hidden(
        unknown, hidden, turn
    )

    known = Fraction(0)

    if singles:
        known = Fraction(singles, unknown)*four_hidden(
            unknown-1, hidden, turn
        )

    fresh = match*Fraction(8, remaining)

    success = Fraction(
        2*hidden, unknown*(unknown-1)
    )*three_hidden(
        unknown-2, hidden-1, turn
    )

    added = match-known-fresh

    return match, known, fresh, success, added


#====================首次到达条件价值====================
#偶数时刻仍由当前玩家行动且落后一分.
#奇数时刻由对手行动且双方持平.
#分别计算连续配对和探索命中已知单牌的条件胜率.


#计算连续配对后的条件胜率
def match_score(remaining, opponent, turn):
    if turn >= 2*opponent:
        return Fraction(0)

    target = opponent-turn//2

    if turn%2:
        return 1-no_pairs(
            remaining-8, target, target
        )

    return no_pairs(
        remaining-8, target+1, target
    )


#计算第一张命中已知单牌后的条件胜率
def known_score(remaining, opponent, turn):
    if turn >= 2*opponent:
        return Fraction(0)

    target = opponent-turn//2

    if turn%2:
        return 1-three_gap(
            1, remaining-9, 4,
            target, target
        )

    return three_gap(
        1, remaining-9, 4,
        target+1, target
    )


#====================第二张成功配对分支====================
#当前玩家落后一分时, 第一张命中新牌后必须成功配对.
#成功配对后进入Two Gap, 双方重新持平.
#利用首次只剩三种全新牌面的概率继续分解.


#计算成功配对分支在指定时刻的条件胜率
def success_score(remaining, opponent, turn):
    if turn >= 2*opponent:
        return Fraction(0)

    target = opponent-turn//2

    from modes.tarot_race.algorithms.two_gap import two_gap

    if turn%2:
        return 1-two_gap(
            1, remaining-8, 3,
            target, target
        )

    return two_gap(
        1, remaining-8, 3,
        target+1, target
    )


#====================逐项比较====================

#验证指定局面和首次到达时刻的动作贡献
def contributions(state, turn, errors, statistics):
    pairs, singles, hidden, own, opponent = state
    remaining = singles+2*hidden-turn
    key = state, turn

    match, known, fresh, success, added = probabilities(
        singles, hidden, turn
    )

    check(
        errors, "success_probability_errors", key,
        success, fresh/(remaining-1)
    )

    check(
        errors, "added_errors", key,
        added >= match/remaining, True
    )

    current_match = match_score(
        remaining, opponent, turn
    )

    current_known = known_score(
        remaining, opponent, turn
    )

    current_success = success_score(
        remaining, opponent, turn
    )

    matched = match*current_match
    explored = (
        known*current_known
        +success*current_success
    )

    difference = matched-explored

    if difference < 0:
        statistics["negative"] += 1

        check(
            errors, "negative_errors", key,
            difference >= 0, True
        )

    elif difference > 0:
        statistics["positive"] += 1

    else:
        statistics["equal"] += 1

    if turn%2 == 0:
        statistics["even"] += 1

        check(
            errors, "even_identity_errors", key,
            difference, added*current_known
        )

    else:
        statistics["odd"] += 1

        check(
            errors, "odd_bound_errors", key,
            difference >= added*current_known, True
        )

    return matched, explored


#====================完整动作价值对拍====================

#验证全部首次到达贡献之和与精确动作价值的一致性
def verify_state(state, errors, statistics):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden

    actions = action_values(*state)

    matched = Fraction(0)
    explored = Fraction(0)

    limit = min(2*opponent-1, unknown-9)

    for turn in range(pairs, limit+1):
        first, second = contributions(
            state, turn, errors, statistics
        )

        matched += first
        explored += second
        statistics["terms"] += 1

    check(
        errors, "match_errors", state,
        matched, actions["MATCH"]
    )

    check(
        errors, "explore_errors", state,
        explored, actions["U"]
    )

    check(
        errors, "difference_errors", state,
        matched-explored,
        actions["MATCH"]-actions["U"]
    )

    check(
        errors, "match_optimal_errors", state,
        matched, max(actions.values())
    )

    if "PASS" in actions:
        check(
            errors, "pass_errors", state,
            actions["PASS"], Fraction(0)
        )

    if matched > 0:
        statistics["nonzero"] += 1

        check(
            errors, "strict_errors", state,
            matched > explored, True
        )


#====================指定规模验证====================

#枚举存在DD1且当前玩家落后一分的局面
def verify(size, errors):
    statistics = {
        "states": 0,
        "terms": 0,
        "nonzero": 0,
        "even": 0,
        "odd": 0,
        "positive": 0,
        "equal": 0,
        "negative": 0,
    }

    for pairs, singles, hidden in generate_boards(size):
        if pairs == 0:
            continue

        for opponent in range(1, (size-1)//2+1):
            state = (
                pairs, singles, hidden,
                opponent+1, opponent
            )

            statistics["states"] += 1

            verify_state(
                state, errors, statistics
            )

    print(
        f"n={size} states={statistics['states']} "
        f"terms={statistics['terms']} "
        f"nonzero={statistics['nonzero']} "
        f"even={statistics['even']} "
        f"odd={statistics['odd']} "
        f"positive={statistics['positive']} "
        f"equal={statistics['equal']} "
        f"negative={statistics['negative']}"
    )


#====================验证入口====================

#检查Four Gap落后一分时的逐项非负分解
def main():
    errors = {
        "success_probability_errors": 0,
        "added_errors": 0,
        "negative_errors": 0,
        "even_identity_errors": 0,
        "odd_bound_errors": 0,
        "match_errors": 0,
        "explore_errors": 0,
        "difference_errors": 0,
        "match_optimal_errors": 0,
        "pass_errors": 0,
        "strict_errors": 0,
    }

    for size in range(6, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()