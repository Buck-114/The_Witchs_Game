from fractions import Fraction

from modes.tarot_race.algorithms.three_gap import (
    continuous_probability,
    final_behind,
    is_second_critical,
    second_behind_difference,
    second_behind_explore,
    second_critical_value,
    second_risk,
    single_reveal_probability,
    three_hidden,
)
from tests.tarot_race.test_three_gap import (
    check,
    generate_boards,
)
from tools.tarot_race.solve_counts import action_values


#====================第二层临界比分====================
#余量为2时, 双方剩余目标分数之和等于已有配对数量加3.
#奇数DD1对应双方持平, 偶数DD1对应当前玩家落后一分.


#根据已有配对数量生成临界比分
def critical_scores(pairs):
    own = (pairs+4)//2
    opponent = (pairs+3)//2

    return own, opponent


#====================首次到达概率验证====================
#分别使用首次只剩三种全新牌面的组合公式验证两个概率.


#验证没有额外单牌启示和一次单牌启示的概率
def verify_probability(pairs, singles, hidden, errors):
    state = pairs, singles, hidden
    unknown = singles+2*hidden

    continuous = continuous_probability(*state)
    single = single_reveal_probability(*state)

    check(
        errors, "continuous_errors", state,
        continuous, three_hidden(unknown, hidden, pairs)
    )
    check(
        errors, "single_errors", state,
        single, three_hidden(unknown, hidden, pairs+1)
    )
    check(
        errors, "probability_errors", state,
        continuous+single <= 1, True
    )


#====================第二层临界价值验证====================
#分别检查解析价值, 第一张动作和落后一分时的动作差.
#同分局面另外检查三个用于数学证明的风险上界.


#验证指定规模的全部第二层临界局面
def verify(size, errors):
    tied = 0
    behind = 0
    passed = 0

    for pairs, singles, hidden in generate_boards(size):
        own, opponent = critical_scores(pairs)
        state = pairs, singles, hidden, own, opponent
        remaining = singles+pairs+6

        verify_probability(pairs, singles, hidden, errors)

        actions = action_values(*state)
        exact = max(actions.values())
        predicted = second_critical_value(*state)

        check(
            errors, "condition_errors", state,
            is_second_critical(pairs, own, opponent), True
        )
        check(
            errors, "value_errors", state,
            predicted, exact
        )

        if pairs == 0:
            check(
                errors, "final_errors", state,
                final_behind(remaining), exact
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

        if own == opponent+1:
            behind += 1

            check(
                errors, "behind_explore_errors", state,
                second_behind_explore(pairs, singles, hidden),
                explore
            )
            check(
                errors, "difference_errors", state,
                second_behind_difference(pairs, singles, hidden),
                match-explore
            )

            continue

        tied += 1
        risk = second_risk(pairs, singles, hidden)
        unknown = singles+2*hidden

        check(
            errors, "risk_errors", state,
            risk, 1-match
        )
        check(
            errors, "explore_bound_errors", state,
            1-explore >= Fraction(4*hidden, 3*unknown), True
        )

        if remaining < 11:
            continue

        risk_bound = Fraction(
            6*(remaining-3),
            (remaining-1)*(remaining-2)
        )

        check(
            errors, "risk_bound_errors", state,
            risk <= risk_bound, True
        )

        if "PASS" in actions:
            check(
                errors, "pass_bound_errors", state,
                actions["PASS"] <= Fraction(4, remaining-2),
                True
            )

    print(
        f"n={size} tied={tied} behind={behind} "
        f"pass={passed}"
    )


#====================验证入口====================

#验证第二层临界解析公式和候选不等式
def main():
    errors = {
        "condition_errors": 0,
        "continuous_errors": 0,
        "single_errors": 0,
        "probability_errors": 0,
        "value_errors": 0,
        "final_errors": 0,
        "match_errors": 0,
        "strict_explore_errors": 0,
        "strict_pass_errors": 0,
        "behind_explore_errors": 0,
        "difference_errors": 0,
        "risk_errors": 0,
        "explore_bound_errors": 0,
        "risk_bound_errors": 0,
        "pass_bound_errors": 0,
    }

    for size in range(3, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()