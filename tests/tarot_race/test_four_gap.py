from fractions import Fraction

from modes.tarot_race.algorithms.four_gap import (
    explore_value,
    final_difference,
    final_explore,
    final_miss,
    final_should_miss,
    fresh_value,
    known_value,
    match_value,
    miss_value,
    new_first,
    second_action,
)
from tests.tarot_race.test_three_gap import (
    check,
    generate_scores,
)
from tools.tarot_race.solve_counts import (
    new_first as exact_new,
    settle,
)


#====================Four Gap 局面生成====================
#固定剩余牌对数量后, 枚举满足hidden-pairs等于4的全部局面.


#生成指定规模的Four Gap局面
def generate_boards(size):
    for pairs in range((size-4)//2+1):
        hidden = pairs+4
        singles = size-pairs-hidden

        yield pairs, singles, hidden


#====================精确动作价值====================
#直接使用精确计数模型的回合结算函数.
#分别计算三个探索分支和主动失配分支.


#计算主动失配的精确胜率
def exact_miss(pairs, singles, hidden, own, opponent):
    return settle(
        pairs, singles+1, hidden-1, own, opponent
    )


#计算继续探索的精确条件胜率
def exact_branches(pairs, singles, hidden, own, opponent):
    matched = settle(
        pairs, singles, hidden-1, own-1, opponent
    )

    known = Fraction(0)

    if singles:
        known = settle(
            pairs+1, singles, hidden-1, own, opponent
        )

    fresh = settle(
        pairs, singles+2, hidden-2, own, opponent
    )

    return matched, known, fresh


#====================最终一分公式验证====================

#验证双方均差一分时的解析公式和整数判据
def verify_final(state, miss, explore, errors):
    pairs, singles, hidden, own, opponent = state

    check(
        errors, "final_miss_errors", state,
        final_miss(singles), miss
    )
    check(
        errors, "final_explore_errors", state,
        final_explore(singles), explore
    )

    denominator = (
        (singles+7)*(singles+6)
        *(singles+5)*(singles+4)
    )

    predicted = Fraction(
        final_difference(singles), denominator
    )

    check(
        errors, "final_difference_errors", state,
        predicted, miss-explore
    )
    check(
        errors, "final_action_errors", state,
        final_should_miss(singles), miss > explore
    )


#====================同分动作分布====================
#分别记录无已知配对时每种剩余目标分数对应的动作分布.
#用于寻找主动失配和继续探索之间的分界.


#记录指定同分局面的动作比较结果
def record_distribution(distribution, singles, own, miss, explore):
    if own not in distribution:
        distribution[own] = {
            "miss": [],
            "explore": [],
            "equal": [],
        }

    if miss > explore:
        name = "miss"
    elif miss < explore:
        name = "explore"
    else:
        name = "equal"

    distribution[own][name].append(singles)


#====================Four Gap 半回合验证====================

#验证指定规模的全部Four Gap局面
def verify(size, errors, distribution):
    boards = 0
    states = 0
    missed = 0
    explored = 0
    equal = 0
    ahead_miss = 0
    tied_miss = 0
    behind_miss = 0

    for pairs, singles, hidden in generate_boards(size):
        boards += 1

        for own, opponent in generate_scores(size):
            state = pairs, singles, hidden, own, opponent
            unknown = singles+2*hidden
            states += 1

            exact = exact_new(*state)
            matched, known, fresh = exact_branches(*state)

            explore = (
                matched+singles*known+2*(hidden-1)*fresh
            )/(unknown-1)

            check(
                errors, "value_errors", state,
                new_first(*state), exact
            )
            check(
                errors, "match_errors", state,
                match_value(*state), matched
            )
            check(
                errors, "fresh_errors", state,
                fresh_value(*state), fresh
            )
            check(
                errors, "explore_errors", state,
                explore_value(*state), explore
            )

            if singles:
                check(
                    errors, "known_errors", state,
                    known_value(*state), known
                )

            action = second_action(*state)

            if pairs+singles == 0:
                explored += 1

                check(
                    errors, "action_errors", state,
                    action, "EXPLORE"
                )

                continue

            miss = exact_miss(*state)

            check(
                errors, "miss_errors", state,
                miss_value(*state), miss
            )

            selected = miss if action == "MISS" else explore

            check(
                errors, "action_errors", state,
                selected, exact
            )

            if miss > explore:
                missed += 1

                if own < opponent:
                    ahead_miss += 1
                elif own == opponent:
                    tied_miss += 1
                else:
                    behind_miss += 1

            elif miss < explore:
                explored += 1
            else:
                equal += 1

            if own != opponent:
                check(
                    errors, "unequal_errors", state,
                    explore, exact
                )

            if pairs == 0 and own == opponent:
                record_distribution(
                    distribution, singles, own, miss, explore
                )

                if own == 1:
                    verify_final(state, miss, explore, errors)

    print(
        f"n={size} boards={boards} states={states} "
        f"miss={missed} explore={explored} equal={equal} "
        f"ahead_miss={ahead_miss} tied_miss={tied_miss} "
        f"behind_miss={behind_miss}"
    )


#====================验证入口====================

#验证Four Gap解析公式并输出同分动作分布
def main():
    errors = {
        "value_errors": 0,
        "match_errors": 0,
        "known_errors": 0,
        "fresh_errors": 0,
        "miss_errors": 0,
        "explore_errors": 0,
        "action_errors": 0,
        "unequal_errors": 0,
        "final_miss_errors": 0,
        "final_explore_errors": 0,
        "final_difference_errors": 0,
        "final_action_errors": 0,
    }

    distribution = {}

    for size in range(4, 23):
        verify(size, errors, distribution)

    print(errors)
    print("own miss explore equal")

    for own, actions in sorted(distribution.items()):
        print(
            own,
            actions["miss"],
            actions["explore"],
            actions["equal"]
        )


if __name__ == "__main__":
    main()