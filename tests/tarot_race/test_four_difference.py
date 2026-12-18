from fractions import Fraction

from modes.tarot_race.algorithms.four_gap import (
    ahead_difference,
    difference_denominator,
    direct_difference,
    direct_second,
    explore_value,
    final_difference,
    miss_value,
    should_miss,
    tied_difference,
)
from tests.tarot_race.test_four_gap import (
    exact_branches,
    exact_miss,
)
from tests.tarot_race.test_three_gap import check


#====================精确动作价值====================
#通过精确计数决策模型计算全新牌半回合的两个动作价值.
#独立验证新推导的六次整数多项式.


#计算继续探索的精确胜率
def exact_explore(singles, own, opponent):
    state = 0, singles, 4, own, opponent
    matched, known, fresh = exact_branches(*state)

    return (matched+singles*known+6*fresh)/(singles+7)


#====================小规模完整对拍====================
#枚举全部无DD1的Four Gap合法比分.
#分别检查同分公式, 领先一分公式和实际贪心动作.


#验证指定单牌数量的全部合法比分
def verify_exact(singles, errors):
    size = singles+4
    states = 0
    tied = 0
    ahead = 0
    missed = 0

    for own in range(1, size):
        for opponent in range(1, size-own+1):
            state = 0, singles, 4, own, opponent
            states += 1

            miss = exact_miss(*state)
            explore = exact_explore(singles, own, opponent)
            exact = max(miss, explore)

            action = direct_second(singles, own, opponent)
            selected = miss if action == "MISS" else explore

            check(
                errors, "action_errors", state,
                selected, exact
            )

            if action == "MISS":
                missed += 1

            if own == opponent:
                tied += 1

                predicted = direct_difference(
                    singles, own, opponent
                )

                check(
                    errors, "tied_formula_errors", state,
                    predicted, miss-explore
                )

                check(
                    errors, "tied_action_errors", state,
                    should_miss(singles, own, opponent),
                    miss > explore
                )

            elif own+1 == opponent:
                ahead += 1

                predicted = direct_difference(
                    singles, own, opponent
                )

                check(
                    errors, "ahead_formula_errors", state,
                    predicted, miss-explore
                )

                check(
                    errors, "ahead_negative_errors", state,
                    predicted < 0, True
                )

            else:
                check(
                    errors, "unequal_errors", state,
                    explore, exact
                )

    print(
        f"n={size} states={states} tied={tied} "
        f"ahead={ahead} miss={missed}"
    )


#====================最终一分恒等式====================
#检查六次多项式能否精确退化为此前独立推导的三次多项式.


#验证双方均差一分时的因式分解
def verify_final(errors):
    for singles in range(1, 1001):
        expected = (
            5*(singles+1)*(singles+2)
            *(singles+3)*final_difference(singles)
        )

        check(
            errors, "final_identity_errors", singles,
            tied_difference(singles, 1), expected
        )


#====================大规模解析分界====================
#使用整数判据定位每种目标分数的动作分界.
#仅在分界附近调用原始低层解析价值函数.
#避免构建大规模完整精确决策图.


#使用整数二分定位最后一个主动失配严格占优的单牌数量
def find_boundary(own):
    left = max(1, 2*own-4)
    right = max(left+1, 24*own)

    while tied_difference(right, own) > 0:
        right *= 2

    while left+1 < right:
        middle = (left+right)//2

        if tied_difference(middle, own) > 0:
            left = middle
        else:
            right = middle

    return left


#验证指定同分目标下的动作分界
def verify_boundary(own, errors):
    boundary = find_boundary(own)
    minimum = max(1, 2*own-4)

    for singles in range(max(minimum, boundary-2), boundary+4):
        state = 0, singles, 4, own, own

        miss = miss_value(*state)
        explore = explore_value(*state)

        predicted = direct_difference(
            singles, own, own
        )

        check(
            errors, "large_formula_errors", state,
            predicted, miss-explore
        )

        check(
            errors, "boundary_errors", state,
            singles <= boundary, miss > explore
        )

    print(
        f"own={own} boundary={boundary} "
        f"next={boundary+1} linear={20*own-6} "
        f"gap={20*own-6-boundary}"
    )


#====================整数判据性质====================
#仅进行整数运算, 检查固定目标分数时的单一分界性质.
#同时检查领先一分时的多项式是否始终严格为负.


#验证较大范围的整数判据
def verify_integer(errors):
    for own in range(1, 101):
        minimum = max(1, 2*own-4)
        boundary = find_boundary(own)

        for singles in range(minimum, 25*own+1):
            check(
                errors, "monotonic_errors", (singles, own),
                tied_difference(singles, own) > 0,
                singles <= boundary
            )

            if singles+4 >= 2*own+1:
                check(
                    errors, "integer_ahead_errors",
                    (singles, own),
                    ahead_difference(singles, own) < 0,
                    True
                )


#====================验证入口====================

#验证Four Gap无已知配对第二张整数公式
def main():
    errors = {
        "action_errors": 0,
        "tied_formula_errors": 0,
        "tied_action_errors": 0,
        "ahead_formula_errors": 0,
        "ahead_negative_errors": 0,
        "unequal_errors": 0,
        "final_identity_errors": 0,
        "large_formula_errors": 0,
        "boundary_errors": 0,
        "monotonic_errors": 0,
        "integer_ahead_errors": 0,
    }

    print("exact")

    for singles in range(1, 19):
        verify_exact(singles, errors)

    print("boundary")

    for own in range(1, 23):
        verify_boundary(own, errors)

    verify_final(errors)
    verify_integer(errors)

    print(errors)


if __name__ == "__main__":
    main()