from fractions import Fraction

from modes.tarot_race.algorithms.three_gap import (
    first_action,
    known_first,
    no_pairs,
    pass_value,
    three_gap,
    three_hidden,
    unknown_value,
)
from tests.tarot_race.test_three_gap import (
    check,
    generate_boards,
    generate_scores,
)
from tools.tarot_race.solve_counts import (
    action_values,
    known_first as exact_known,
    settle,
)


#====================首次到达时间验证====================
#所有首次只剩三种全新牌面的概率之和必须为1.


#验证首次到达时间的概率分布
def verify_probability(pairs, singles, hidden, errors):
    unknown = singles+2*hidden

    total = sum(
        three_hidden(unknown, hidden, turn)
        for turn in range(unknown-5)
    )

    check(
        errors, "probability_errors",
        (pairs, singles, hidden), total, Fraction(1)
    )


#====================回合开始验证====================
#分别验证连续配对公式, 无已知配对公式和第一张动作.
#另外单独验证命中已知单牌后立即配对的最优性.


#验证指定规模的所有 Three Gap 局面
def verify(size, errors, exceptions):
    boards = 0
    states = 0
    match_count = 0
    known_count = 0
    pass_count = 0
    equal_count = 0

    for pairs, singles, hidden in generate_boards(size):
        boards += 1
        verify_probability(pairs, singles, hidden, errors)

        for own, opponent in generate_scores(size):
            state = pairs, singles, hidden, own, opponent
            states += 1

            actions = action_values(*state)
            exact = max(actions.values())
            action = first_action(*state)

            check(
                errors, "value_errors", state,
                three_gap(*state), exact
            )
            check(
                errors, "action_errors", state,
                actions[action], exact
            )

            if singles:
                known_count += 1
                known = exact_known(*state)
                match = settle(
                    pairs, singles-1, hidden, own-1, opponent
                )

                check(
                    errors, "known_errors", state,
                    known_first(*state), known
                )
                check(
                    errors, "known_match_errors", state,
                    match, known
                )

            if pairs:
                match_count += 1

                check(
                    errors, "match_errors", state,
                    actions["MATCH"], exact
                )

                continue

            check(
                errors, "no_pairs_errors", state,
                no_pairs(singles, own, opponent), exact
            )
            check(
                errors, "unknown_errors", state,
                unknown_value(singles, own, opponent), actions["U"]
            )

            if singles < 2:
                continue

            check(
                errors, "pass_errors", state,
                pass_value(singles, own, opponent), actions["PASS"]
            )

            if actions["PASS"] > actions["U"]:
                pass_count += 1
                exceptions.append(
                    (state, actions["PASS"], actions["U"])
                )
            elif actions["PASS"] == actions["U"]:
                equal_count += 1

    print(
        f"n={size} boards={boards} states={states} "
        f"match={match_count} known={known_count} "
        f"pass={pass_count} equal={equal_count}"
    )


#====================验证入口====================

#验证全部回合开始公式并记录主动失配严格占优的局面
def main():
    errors = {
        "probability_errors": 0,
        "value_errors": 0,
        "action_errors": 0,
        "match_errors": 0,
        "known_errors": 0,
        "known_match_errors": 0,
        "no_pairs_errors": 0,
        "unknown_errors": 0,
        "pass_errors": 0,
    }

    exceptions = []

    for size in range(3, 23):
        verify(size, errors, exceptions)

    print(errors)
    print("state PASS U")

    for state, passed, explore in exceptions:
        print(state, passed, explore)


if __name__ == "__main__":
    main()