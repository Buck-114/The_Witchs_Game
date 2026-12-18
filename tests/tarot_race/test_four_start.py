from fractions import Fraction

from modes.tarot_race.algorithms.four_gap import (
    first_action,
    four_gap,
    four_hidden,
    known_first,
    no_pairs,
    pass_value,
    should_pass,
    unknown_value,
)
from tests.tarot_race.test_four_gap import generate_boards
from tests.tarot_race.test_three_gap import (
    check,
    generate_scores,
)
from tools.tarot_race.solve_counts import (
    action_values,
    known_first as exact_known,
    settle,
)


#====================首次到达时间验证====================

#验证首次只剩四种全新牌面的概率之和
def verify_probability(pairs, singles, hidden, errors):
    unknown = singles+2*hidden

    total = sum(
        four_hidden(unknown, hidden, turn)
        for turn in range(unknown-7)
    )

    check(
        errors, "probability_errors",
        (pairs, singles, hidden),
        total, Fraction(1)
    )


#====================动作差记录====================
#按照当前比分记录立即配对相对于其他动作的最小胜率优势.


#记录非平凡局面的最小动作价值差
def record_minimum(minimum, name, state, difference):
    if name not in minimum or difference < minimum[name][0]:
        minimum[name] = difference, state


#记录存在DD1时的动作比较
def record_actions(state, actions, minimum):
    pairs, singles, hidden, own, opponent = state
    match = actions["MATCH"]

    if match == 0 or match == 1:
        return

    difference = own-opponent

    record_minimum(
        minimum,
        (difference, "U"),
        state,
        match-actions["U"]
    )

    if "PASS" in actions:
        record_minimum(
            minimum,
            (difference, "PASS"),
            state,
            match-actions["PASS"]
        )


#====================回合开始价值验证====================
#同时验证无已知配对的最优价值和存在DD1时的候选连续配对价值.
#对于直接探索命中已有单牌的情况, 独立验证第二张立即配对.


#验证指定规模的全部Four Gap局面
def verify(size, errors, exceptions, minimum):
    boards = 0
    states = 0
    matched = 0
    passed = 0
    explored = 0
    known = 0
    equal = 0

    for pairs, singles, hidden in generate_boards(size):
        boards += 1

        verify_probability(
            pairs, singles, hidden, errors
        )

        for own, opponent in generate_scores(size):
            state = pairs, singles, hidden, own, opponent
            states += 1

            actions = action_values(*state)
            exact = max(actions.values())
            first = first_action(*state)

            check(
                errors, "value_errors", state,
                four_gap(*state), exact
            )
            check(
                errors, "action_errors", state,
                actions[first], exact
            )

            if singles:
                known += 1

                matched_value = settle(
                    pairs, singles-1, hidden,
                    own-1, opponent
                )

                check(
                    errors, "known_errors", state,
                    known_first(*state), exact_known(*state)
                )
                check(
                    errors, "known_match_errors", state,
                    matched_value, exact_known(*state)
                )

            if pairs:
                matched += 1

                check(
                    errors, "match_errors", state,
                    actions["MATCH"], exact
                )

                record_actions(
                    state, actions, minimum
                )

                continue

            check(
                errors, "no_pairs_errors", state,
                no_pairs(singles, own, opponent), exact
            )
            check(
                errors, "unknown_errors", state,
                unknown_value(singles, own, opponent),
                actions["U"]
            )

            if singles < 2:
                explored += 1
                continue

            check(
                errors, "pass_errors", state,
                pass_value(singles, own, opponent),
                actions["PASS"]
            )

            check(
                errors, "pass_rule_errors", state,
                should_pass(singles, own, opponent),
                actions["PASS"] > actions["U"]
            )

            if actions["PASS"] > actions["U"]:
                passed += 1

                exceptions.append(
                    (state, actions["PASS"], actions["U"])
                )

            else:
                explored += 1

                if actions["PASS"] == actions["U"]:
                    equal += 1

    print(
        f"n={size} boards={boards} states={states} "
        f"match={matched} pass={passed} "
        f"explore={explored} known={known} equal={equal}"
    )


#====================验证入口====================

#验证Four Gap回合开始价值和候选贪心
def main():
    errors = {
        "probability_errors": 0,
        "value_errors": 0,
        "action_errors": 0,
        "known_errors": 0,
        "known_match_errors": 0,
        "match_errors": 0,
        "no_pairs_errors": 0,
        "unknown_errors": 0,
        "pass_errors": 0,
        "pass_rule_errors": 0,
    }

    exceptions = []
    minimum = {}

    for size in range(4, 23):
        verify(size, errors, exceptions, minimum)

    print(errors)
    print("state PASS U")

    for state, passed, explored in exceptions:
        print(state, passed, explored)

    print("difference action minimum state")

    for name, result in sorted(minimum.items()):
        difference, action = name
        value, state = result

        print(difference, action, value, state)


if __name__ == "__main__":
    main()