from fractions import Fraction

from modes.tarot_race.algorithms.arrival import (
    added_weight,
    arrival_probability,
    fresh_weight,
    original_weight,
    success_weight,
)
from modes.tarot_race.algorithms.one_gap import last_hidden
from modes.tarot_race.algorithms.two_gap import two_hidden
from modes.tarot_race.algorithms.three_gap import (
    three_gap,
    three_hidden,
)
from modes.tarot_race.algorithms.four_gap import (
    four_hidden,
    no_pairs,
)
from tests.tarot_race.test_four_gap import generate_boards
from tests.tarot_race.test_three_gap import check
from tools.tarot_race.solve_counts import action_values


#====================通用首次到达公式====================
#分别与此前独立实现的四个首次到达函数进行比较.
#同时检查概率之和, 单牌权重和末尾两个时刻的概率比.


#验证指定未知牌数量和目标全新牌面数量
def verify_arrival(unknown, hidden, target, errors):
    functions = (
        last_hidden,
        two_hidden,
        three_hidden,
        four_hidden,
    )

    total = Fraction(0)
    added_total = Fraction(0)
    inserted_total = Fraction(0)

    limit = unknown-2*target-1

    for turn in range(max(0, limit)+1):
        state = unknown, hidden, target, turn

        probability = arrival_probability(*state)
        total += probability

        if target <= 4:
            expected = functions[target-1](
                unknown, hidden, turn
            )

            check(
                errors, "arrival_errors", state,
                probability, expected
            )

        if not probability:
            continue

        fresh = fresh_weight(*state)
        original = original_weight(*state)
        added = added_weight(*state)
        success = success_weight(*state)

        check(
            errors, "weight_errors", state,
            fresh+original+added, probability
        )

        if hidden > target:
            check(
                errors, "added_bound_errors", state,
                added >= probability/(unknown-turn), True
            )

        added_total += added
        inserted_total += turn*success

    state = unknown, hidden, target

    check(
        errors, "total_errors", state,
        total, Fraction(1)
    )

    check(
        errors, "inserted_errors", state,
        added_total, inserted_total
    )

    if hidden-target < 1 or limit <= hidden-target:
        return

    last = arrival_probability(
        unknown, hidden, target, limit
    )

    previous = arrival_probability(
        unknown, hidden, target, limit-1
    )

    check(
        errors, "last_ratio_errors", state,
        previous, (2*target+2)*last
    )


#验证任意deficit下的首次到达组合公式
def verify_general(errors):
    count = 0

    for unknown in range(2, 45):
        for hidden in range(1, unknown//2+1):
            for target in range(1, hidden+1):
                verify_arrival(
                    unknown, hidden, target, errors
                )

                count += 1

    print(f"arrival={count}")


#====================同分时的条件价值====================
#双方持续配对时, 偶数次启示后由当前玩家同分行动.
#奇数次启示后由对手落后一分行动.


#计算连续配对策略的条件胜率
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


#计算回合开始主动失配后的条件胜率
def pass_score(remaining, own, turn):
    if turn >= 2*own:
        return Fraction(0)

    target = own-turn//2

    if turn%2:
        return 1-three_gap(
            1, remaining-8, 4,
            target, target
        )

    return three_gap(
        1, remaining-8, 4,
        target+1, target
    )


#====================同分动作分解====================
#分别检查奇数时刻与偶数时刻的价值差.
#最后一个可能为负的贡献与前一个时刻合并.


#验证指定同分局面的动作价值
def verify_state(state, errors, statistics):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden

    actions = action_values(*state)

    match_total = Fraction(0)
    pass_total = Fraction(0)

    previous_probability = Fraction(0)
    previous_difference = Fraction(0)

    for turn in range(pairs, unknown-8):
        probability = arrival_probability(
            unknown, hidden, 4, turn
        )

        if not probability:
            continue

        remaining = unknown-turn
        key = state, turn

        matched = match_score(
            remaining, own, turn
        )
        passed = pass_score(
            remaining, own, turn
        )

        difference = probability*(matched-passed)

        match_total += probability*matched
        pass_total += probability*passed

        statistics["terms"] += 1

        if turn%2:
            statistics["odd"] += 1

            check(
                errors, "odd_errors", key,
                difference > 0, True
            )

        elif remaining >= 10:
            statistics["even"] += 1

            check(
                errors, "even_errors", key,
                difference >= 0, True
            )

        else:
            statistics["last"] += 1

            check(
                errors, "last_errors", key,
                previous_probability, 10*probability
            )

            check(
                errors, "combined_errors", key,
                previous_difference+difference > 0,
                True
            )

            if difference < 0:
                statistics["negative"] += 1

        previous_probability = probability
        previous_difference = difference

    check(
        errors, "match_errors", state,
        match_total, actions["MATCH"]
    )

    check(
        errors, "pass_errors", state,
        pass_total, actions["PASS"]
    )

    check(
        errors, "strict_errors", state,
        match_total > pass_total, True
    )


#====================指定规模验证====================

#枚举存在DD1且允许主动失配的同分Four Gap局面
def verify(size, errors):
    statistics = {
        "states": 0,
        "terms": 0,
        "odd": 0,
        "even": 0,
        "last": 0,
        "negative": 0,
    }

    for pairs, singles, hidden in generate_boards(size):
        if pairs == 0 or pairs+singles < 2:
            continue

        for own in range(1, size//2+1):
            state = pairs, singles, hidden, own, own
            statistics["states"] += 1

            verify_state(
                state, errors, statistics
            )

    print(
        f"n={size} states={statistics['states']} "
        f"terms={statistics['terms']} "
        f"odd={statistics['odd']} "
        f"even={statistics['even']} "
        f"last={statistics['last']} "
        f"negative={statistics['negative']}"
    )


#====================验证入口====================

#验证通用首次到达公式和Four Gap同分主动失配分解
def main():
    errors = {
        "arrival_errors": 0,
        "total_errors": 0,
        "weight_errors": 0,
        "added_bound_errors": 0,
        "inserted_errors": 0,
        "last_ratio_errors": 0,
        "odd_errors": 0,
        "even_errors": 0,
        "last_errors": 0,
        "combined_errors": 0,
        "match_errors": 0,
        "pass_errors": 0,
        "strict_errors": 0,
    }

    verify_general(errors)

    for size in range(7, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()