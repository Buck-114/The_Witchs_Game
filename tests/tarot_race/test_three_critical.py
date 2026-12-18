from fractions import Fraction

from modes.tarot_race.algorithms.three_gap import (
    critical_pass,
    critical_value,
    final_risk,
    is_critical,
)
from tests.tarot_race.test_three_gap import (
    check,
    generate_boards,
)
from tools.tarot_race.solve_counts import action_values


#====================Three Gap 临界配对验证====================
#根据已知配对数量直接生成两类临界比分.
#偶数对应双方持平, 奇数对应当前玩家落后一分.


#生成指定DD1数量对应的临界比分
def critical_scores(pairs):
    opponent = pairs//2+1
    own = opponent+pairs%2

    return own, opponent


#验证指定规模的临界配对局面
def verify(size, errors):
    tied = 0
    behind = 0
    passed = 0

    for pairs, singles, hidden in generate_boards(size):
        own, opponent = critical_scores(pairs)
        state = pairs, singles, hidden, own, opponent

        actions = action_values(*state)
        exact = max(actions.values())
        predicted = critical_value(*state)

        check(
            errors, "condition_errors", state,
            is_critical(pairs, own, opponent), True
        )
        check(
            errors, "value_errors", state,
            predicted, exact
        )

        if pairs == 0:
            check(
                errors, "final_errors", state,
                final_risk(singles+6), 1-exact
            )
            continue

        match = actions["MATCH"]
        explore = actions["U"]

        check(
            errors, "match_errors", state,
            match, exact
        )
        check(
            errors, "strict_explore_errors", state,
            match > explore, True
        )

        if "PASS" in actions:
            passed += 1

            check(
                errors, "strict_pass_errors", state,
                match > actions["PASS"], True
            )

        if own == opponent:
            tied += 1

            check(
                errors, "pass_formula_errors", state,
                critical_pass(pairs, singles, hidden),
                actions["PASS"]
            )
            check(
                errors, "match_bound_errors", state,
                match >= Fraction(3, 7), True
            )
            check(
                errors, "pass_bound_errors", state,
                actions["PASS"] <= Fraction(80, 189), True
            )
            check(
                errors, "difference_errors", state,
                match-actions["PASS"] >= Fraction(1, 189), True
            )

        else:
            behind += 1

            check(
                errors, "behind_explore_errors", state,
                explore, Fraction(0)
            )
            check(
                errors, "positive_errors", state,
                match > 0, True
            )

    print(
        f"n={size} tied={tied} behind={behind} "
        f"pass={passed}"
    )


#====================验证入口====================

#验证临界价值公式及证明过程中使用的不等式
def main():
    errors = {
        "condition_errors": 0,
        "value_errors": 0,
        "final_errors": 0,
        "match_errors": 0,
        "strict_explore_errors": 0,
        "strict_pass_errors": 0,
        "pass_formula_errors": 0,
        "match_bound_errors": 0,
        "pass_bound_errors": 0,
        "difference_errors": 0,
        "behind_explore_errors": 0,
        "positive_errors": 0,
    }

    for size in range(3, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()