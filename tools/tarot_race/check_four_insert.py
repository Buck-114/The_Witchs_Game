from fractions import Fraction

from modes.tarot_race.algorithms.arrival import (
    added_weight,
    arrival_probability,
    fresh_weight,
    original_weight,
    success_weight,
)
from modes.tarot_race.algorithms.one_gap import one_gap
from modes.tarot_race.algorithms.two_gap import two_gap
from tests.tarot_race.test_four_gap import generate_boards
from tests.tarot_race.test_three_gap import check
from tools.tarot_race.check_four_tied import (
    direct_explore,
    direct_miss,
    fresh_limits,
    known_score,
    match_score,
)
from tools.tarot_race.solve_counts import action_values


#====================首次到达条件价值====================
#第一回合是否得分决定后续比分变化.
#启示次数的奇偶性决定当前行动方.
#达到终局时直接返回原行动方的胜率.


#计算第一回合探索后指定启示时刻的条件胜率
def conditional_value(deficit, pairs, unknown, turn, own, matched):
    if matched and turn >= 2*own-1:
        return Fraction(1)

    if not matched and turn >= 2*own:
        return Fraction(0)

    if deficit == 1:
        value = one_gap
    elif deficit == 2:
        value = two_gap
    else:
        raise ValueError("仅支持 One Gap 和 Two Gap")

    hidden = pairs+deficit
    singles = unknown-2*hidden
    target = own-turn//2

    if singles < 0:
        raise ValueError("剩余单牌数量不能为负数")

    if turn%2:
        return 1-value(
            pairs, singles, hidden,
            target, target-int(matched)
        )

    return value(
        pairs, singles, hidden,
        target+1-int(matched), target
    )


#====================主动失配条件贡献====================
#新增单牌未被启示时使用原首次到达时间.
#新增单牌已经被启示时, 额外消耗一次启示和一个未知位置.


#计算主动失配的普通条件胜率
def normal_miss(remaining, turn, own):
    return conditional_value(
        2, 1, remaining-1, turn, own, False
    )


#计算主动失配的插入条件胜率
def inserted_miss(remaining, turn, own):
    return conditional_value(
        2, 1, remaining-2, turn+1, own, False
    )


#====================继续探索条件贡献====================
#探索失败后进入One Gap.
#命中单牌时存在两个DD1, 命中新牌时存在一个DD1.
#两个分支分别按照剩余未知位置数量加权.


#计算探索失败的两个分支之和
def failed_total(remaining, unknown, turn, own):
    known = conditional_value(
        1, 2, unknown, turn, own, False
    )

    fresh = conditional_value(
        1, 1, unknown, turn, own, False
    )

    return (remaining-8)*known+6*fresh


#计算第二张成功配对的条件胜率
def matched_score(remaining, turn, own):
    return conditional_value(
        2, 1, remaining-2, turn, own, True
    )


#计算继续探索的普通条件胜率
def normal_explore(remaining, turn, own):
    matched = matched_score(remaining, turn, own)

    failed = failed_total(
        remaining, remaining-2, turn, own
    )

    return (matched+failed)/(remaining-1)


#计算继续探索的插入条件胜率
def inserted_explore(remaining, turn, own):
    failed = failed_total(
        remaining, remaining-3, turn+1, own
    )

    return failed/(remaining-2)


#====================插入风险极值====================

#记录指定类别的最大条件风险
def record_maximum(maximum, name, state, value):
    if name not in maximum or value > maximum[name][0]:
        maximum[name] = value, state


#====================首次到达逐项验证====================
#验证普通贡献和插入贡献的条件上界.
#同时检查连续配对策略给出的局部价值下界.


#计算一个首次到达时刻的全部价值贡献
def verify_term(state, turn, errors, maximum):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden
    remaining = unknown-turn

    arguments = unknown, hidden, 4, turn
    key = state, turn

    probability = arrival_probability(*arguments)
    original = original_weight(*arguments)
    fresh = fresh_weight(*arguments)
    added = added_weight(*arguments)
    success = success_weight(*arguments)

    missed = normal_miss(
        remaining, turn, own
    )

    explored = normal_explore(
        remaining, turn, own
    )

    extra_miss = inserted_miss(
        remaining, turn, own
    )

    extra_explore = inserted_explore(
        remaining, turn, own
    )

    miss_limit, explore_limit = fresh_limits(
        remaining, own, turn
    )

    check(
        errors, "normal_miss_errors", key,
        missed <= miss_limit, True
    )

    check(
        errors, "normal_explore_errors", key,
        explored <= explore_limit, True
    )

    check(
        errors, "inserted_miss_bound_errors", key,
        extra_miss <= Fraction(3, 5), True
    )

    check(
        errors, "inserted_explore_bound_errors", key,
        extra_explore <= Fraction(1, 3), True
    )

    matched = probability*match_score(
        remaining, own, turn
    )

    known = original*known_score(
        remaining, own, turn
    )

    local_bound = (
        known+Fraction(3, 5)*added
        +fresh*max(missed, explored)
    )

    check(
        errors, "local_errors", key,
        matched >= local_bound, True
    )

    if turn*success:
        record_maximum(
            maximum, "inserted_miss",
            key, extra_miss
        )

        record_maximum(
            maximum, "inserted_explore",
            key, extra_explore
        )

    return {
        "match": matched,
        "known": known,
        "normal_miss": fresh*missed,
        "normal_explore": fresh*explored,
        "inserted_miss": turn*success*extra_miss,
        "inserted_explore": turn*success*extra_explore,
        "added": added,
        "inserted": turn*success,
        "bound": local_bound,
    }


#====================完整动作价值对拍====================
#将两个动作分别分解为普通贡献和插入贡献.
#直接与精确决策模型的有理数结果进行比较.


#验证指定同分状态的完整动作分解
def verify_state(state, errors, maximum, statistics):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden

    total = {
        "match": Fraction(0),
        "known": Fraction(0),
        "normal_miss": Fraction(0),
        "normal_explore": Fraction(0),
        "inserted_miss": Fraction(0),
        "inserted_explore": Fraction(0),
        "added": Fraction(0),
        "inserted": Fraction(0),
        "bound": Fraction(0),
    }

    for turn in range(pairs, unknown-8):
        parts = verify_term(
            state, turn, errors, maximum
        )

        statistics["terms"] += 1

        for name, value in parts.items():
            total[name] += value

    actions = action_values(*state)

    missed = (
        total["normal_miss"]
        +total["inserted_miss"]
    )

    explored = (
        total["normal_explore"]
        +total["inserted_explore"]
    )

    selected = total["known"]+max(missed, explored)

    check(
        errors, "weight_errors", state,
        total["added"], total["inserted"]
    )

    check(
        errors, "miss_identity_errors", state,
        missed, direct_miss(state)
    )

    check(
        errors, "explore_identity_errors", state,
        explored, direct_explore(state)
    )

    check(
        errors, "action_identity_errors", state,
        selected, actions["U"]
    )

    check(
        errors, "match_errors", state,
        total["match"], actions["MATCH"]
    )

    check(
        errors, "lower_bound_errors", state,
        total["bound"] <= total["match"], True
    )

    check(
        errors, "upper_bound_errors", state,
        selected <= total["bound"], True
    )

    check(
        errors, "strict_errors", state,
        total["match"] > selected, True
    )

    if total["inserted_miss"]:
        statistics["miss_positive"] += 1

    if total["inserted_explore"]:
        statistics["explore_positive"] += 1

    if total["added"]:
        record_maximum(
            maximum, "miss_ratio", state,
            total["inserted_miss"]/total["added"]
        )

        record_maximum(
            maximum, "explore_ratio", state,
            total["inserted_explore"]/total["added"]
        )


#====================指定规模验证====================

#验证存在DD1的全部Four Gap同分局面
def verify(size, errors, maximum):
    statistics = {
        "states": 0,
        "terms": 0,
        "miss_positive": 0,
        "explore_positive": 0,
    }

    for pairs, singles, hidden in generate_boards(size):
        if pairs == 0:
            continue

        for own in range(1, size//2+1):
            state = pairs, singles, hidden, own, own
            statistics["states"] += 1

            verify_state(
                state, errors, maximum, statistics
            )

    print(
        f"n={size} states={statistics['states']} "
        f"terms={statistics['terms']} "
        f"miss_positive={statistics['miss_positive']} "
        f"explore_positive={statistics['explore_positive']}"
    )


#====================验证入口====================

#验证Four Gap同分时两个探索动作的精确插入分解
def main():
    errors = {
        "normal_miss_errors": 0,
        "normal_explore_errors": 0,
        "inserted_miss_bound_errors": 0,
        "inserted_explore_bound_errors": 0,
        "local_errors": 0,
        "weight_errors": 0,
        "miss_identity_errors": 0,
        "explore_identity_errors": 0,
        "action_identity_errors": 0,
        "match_errors": 0,
        "lower_bound_errors": 0,
        "upper_bound_errors": 0,
        "strict_errors": 0,
    }

    maximum = {}

    for size in range(6, 23):
        verify(size, errors, maximum)

    print(errors)
    print("branch maximum state")

    for name, result in maximum.items():
        value, state = result
        print(name, value, state)


if __name__ == "__main__":
    main()