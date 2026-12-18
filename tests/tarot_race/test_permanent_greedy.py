from fractions import Fraction

from modes.tarot_race.algorithms.permanent_greedy import (
    first_action,
    second_action,
)
from tools.tarot_race.solve_counts import (
    action_values,
    known_first,
    new_first,
    settle,
    value,
)


#====================局面生成====================
#枚举全部已经完成解析研究的非平凡纯U局面.
#稳定区域中没有未知选择的局面无需比较探索动作.


#生成指定规模且deficit不超过3的局面
def generate_boards(size):
    for pairs in range(size+1):
        for hidden in range(size-pairs+1):
            singles = size-pairs-hidden

            if hidden-pairs > 3:
                continue

            if hidden == 0 or singles+2*hidden < 3:
                continue

            yield pairs, singles, hidden


#生成合法比分
def generate_scores(size):
    for own in range(1, size):
        for opponent in range(1, size-own+1):
            yield own, opponent


#====================精确半回合动作价值====================

#计算第一张命中已知单牌后立即配对的胜率
def known_match(pairs, singles, hidden, own, opponent):
    return settle(
        pairs, singles-1, hidden, own-1, opponent
    )


#计算第一张命中全新牌后主动失配的胜率
def fresh_miss(pairs, singles, hidden, own, opponent):
    return settle(
        pairs, singles+1, hidden-1, own, opponent
    )


#计算第一张命中全新牌后继续探索的胜率
def fresh_explore(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    total = settle(
        pairs, singles, hidden-1, own-1, opponent
    )

    if singles:
        total += singles*settle(
            pairs+1, singles, hidden-1, own, opponent
        )

    if hidden > 1:
        total += 2*(hidden-1)*settle(
            pairs, singles+2, hidden-2, own, opponent
        )

    return total/(unknown-1)


#====================错误记录====================

#记录每种错误并输出首个反例
def check(errors, name, state, predicted, exact):
    if predicted == exact:
        return

    if errors[name] == 0:
        print(name, state, predicted, exact)

    errors[name] += 1


#====================实际贪心验证====================
#第一张直接比较所选动作与精确最优胜率.
#第一张选择探索时继续检查两种可能的第二张决策.


#验证指定规模的全部已解决局面
def verify(size, errors):
    boards = 0
    states = 0
    matched = 0
    passed = 0
    explored = 0
    known = 0
    fresh = 0
    missed = 0

    for pairs, singles, hidden in generate_boards(size):
        boards += 1

        for own, opponent in generate_scores(size):
            state = pairs, singles, hidden, own, opponent
            states += 1

            actions = action_values(*state)
            exact = value(*state)
            first = first_action(*state)

            check(
                errors, "first_errors", state,
                actions.get(first), exact
            )

            if first == "MATCH":
                matched += 1
                continue

            if first == "PASS":
                passed += 1
                continue

            explored += 1

            if singles:
                known += 1
                second = second_action(*state, True)

                check(
                    errors, "known_action_errors", state,
                    second, "MATCH"
                )
                check(
                    errors, "known_value_errors", state,
                    known_match(*state), known_first(*state)
                )

            if hidden:
                fresh += 1
                second = second_action(*state, False)

                if second == "MISS":
                    missed += 1

                    check(
                        errors, "miss_legal_errors", state,
                        pairs+singles > 0, True
                    )

                    predicted = fresh_miss(*state)

                elif second == "EXPLORE":
                    predicted = fresh_explore(*state)

                else:
                    errors["fresh_action_errors"] += 1
                    continue

                check(
                    errors, "fresh_value_errors", state,
                    predicted, new_first(*state)
                )

    print(
        f"n={size} boards={boards} states={states} "
        f"match={matched} pass={passed} explore={explored} "
        f"known={known} fresh={fresh} miss={missed}"
    )


#====================验证入口====================

#验证永久疲倦纯U局面的统一贪心
def main():
    errors = {
        "first_errors": 0,
        "known_action_errors": 0,
        "known_value_errors": 0,
        "fresh_action_errors": 0,
        "fresh_value_errors": 0,
        "miss_legal_errors": 0,
    }

    for size in range(2, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()