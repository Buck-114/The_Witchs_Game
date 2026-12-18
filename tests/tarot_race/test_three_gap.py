from fractions import Fraction

from modes.tarot_race.algorithms.three_gap import (
    difference,
    direct_explore,
    direct_miss,
    explore_value,
    miss_value,
    new_first,
    second_action,
)
from tools.tarot_race.solve_counts import (
    new_first as exact_new,
    settle,
)


#====================精确动作价值====================
#直接利用计数求解器的回合结算函数计算动作价值.
#不使用 Three Gap 的任何解析公式.


#计算主动失配的精确胜率
def exact_miss(pairs, singles, hidden, own, opponent):
    return settle(pairs, singles+1, hidden-1, own, opponent)


#计算继续探索的精确胜率
def exact_explore(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    total = settle(pairs, singles, hidden-1, own-1, opponent)

    if singles:
        total += singles*settle(
            pairs+1, singles, hidden-1, own, opponent
        )

    total += 2*(hidden-1)*settle(
        pairs, singles+2, hidden-2, own, opponent
    )

    return total/(unknown-1)


#====================局面生成====================
#Three Gap 满足 hidden = pairs+3.
#固定剩余对数后, 枚举所有合法牌面数量和比分.


#生成指定规模的 Three Gap 局面
def generate_boards(size):
    for pairs in range((size-3)//2+1):
        hidden = pairs+3
        singles = size-pairs-hidden

        yield pairs, singles, hidden


#生成所有合法比分
def generate_scores(size):
    for own in range(1, size):
        for opponent in range(1, size-own+1):
            yield own, opponent


#====================错误记录====================

#记录错误并输出每种错误的首个反例
def check(errors, name, state, predicted, exact):
    if predicted == exact:
        return

    if errors[name] == 0:
        print(name, state, predicted, exact)

    errors[name] += 1


#====================Three Gap 对拍====================
#分别验证动作价值, 最优半回合价值, 整数公式和贪心动作.
#对于价值相等的动作允许任选其一.


#验证指定规模的所有 Three Gap 局面
def verify(size, errors):
    boards = 0
    states = 0
    miss_count = 0
    explore_count = 0
    equal_count = 0
    direct_count = 0

    for pairs, singles, hidden in generate_boards(size):
        boards += 1

        for own, opponent in generate_scores(size):
            state = pairs, singles, hidden, own, opponent
            states += 1

            exact = exact_new(*state)
            explore = exact_explore(*state)

            check(
                errors, "value_errors", state,
                new_first(*state), exact
            )
            check(
                errors, "explore_errors", state,
                explore_value(*state), explore
            )

            action = second_action(*state)

            if pairs+singles == 0:
                check(
                    errors, "action_errors", state,
                    action, "EXPLORE"
                )
                explore_count += 1
                continue

            miss = exact_miss(*state)

            check(
                errors, "miss_errors", state,
                miss_value(*state), miss
            )

            if miss > explore:
                miss_count += 1
            elif miss < explore:
                explore_count += 1
            else:
                equal_count += 1

            selected = miss if action == "MISS" else explore

            check(
                errors, "action_errors", state,
                selected, exact
            )

            if own != opponent:
                check(
                    errors, "score_errors", state,
                    explore, exact
                )

            if pairs != 0 or own != opponent:
                continue

            direct_count += 1

            check(
                errors, "direct_miss_errors", state,
                direct_miss(size, own), miss
            )
            check(
                errors, "direct_explore_errors", state,
                direct_explore(size, own), explore
            )

            denominator = 3*(size+2)*(size+1)*size*(size-2)
            gap = Fraction(difference(size, own), denominator)

            check(
                errors, "difference_errors", state,
                gap, miss-explore
            )

    print(
        f"n={size} boards={boards} states={states} "
        f"miss={miss_count} explore={explore_count} "
        f"equal={equal_count} direct={direct_count}"
    )


#====================验证入口====================

#验证全部 Three Gap 局面
def main():
    errors = {
        "value_errors": 0,
        "miss_errors": 0,
        "explore_errors": 0,
        "action_errors": 0,
        "score_errors": 0,
        "direct_miss_errors": 0,
        "direct_explore_errors": 0,
        "difference_errors": 0,
    }

    for size in range(3, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()