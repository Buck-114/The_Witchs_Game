from fractions import Fraction

from modes.tarot_race.algorithms.one_gap import upset
from modes.tarot_race.algorithms.two_gap import two_gap
from modes.tarot_race.algorithms.three_gap import (
    no_pairs,
    three_hidden,
)
from tools.tarot_race.solve_counts import (
    action_values,
    known_first,
    settle,
)


#====================Three Gap 同分概率分解====================
#按照首次只剩三种全新牌面的时刻分解动作价值.
#分别记录原始单牌, 剩余全新牌和新增单牌的概率权重.


#记录错误并输出每种错误的首个反例
def check(errors, name, state, predicted, exact):
    if predicted == exact:
        return

    if errors[name] == 0:
        print(name, state, predicted, exact)

    errors[name] += 1


#计算指定启示次数对应的全部概率权重
def probabilities(singles, hidden, turn):
    unknown = singles+2*hidden
    remaining = unknown-turn

    match = three_hidden(unknown, hidden, turn)
    known = Fraction(0)

    if singles:
        known = Fraction(singles, unknown)*three_hidden(
            unknown-1, hidden, turn
        )

    fresh = match*Fraction(6, remaining)
    success = fresh/(remaining-1)
    added = match-fresh-known

    return match, known, fresh, success, added


#====================第二张动作分解====================
#主动失配后新增的单牌可能在首次到达前被启示.
#将这一事件独立取出, 使用插入位置数量计算额外贡献.


#计算主动失配在指定时刻的两个贡献
def miss_contributions(remaining, own, turn, fresh, success):
    normal = fresh*upset(
        remaining-1, 2,
        (1-turn)%2, 2*own-1-turn
    )

    inserted = turn*success*upset(
        remaining-2, 2,
        turn%2, 2*own-2-turn
    )

    return normal, inserted


#计算继续探索成功配对的价值贡献
def success_contribution(remaining, own, turn, success):
    risk = upset(
        remaining-2, 2,
        turn%2, 2*own-2-turn
    )

    return success*(1-risk)


#====================回合开始条件价值====================
#偶数时刻仍由当前玩家行动.
#奇数时刻由对手行动, 需要转换为当前玩家的胜率.


#计算连续完成已知配对后的条件胜率
def match_score(remaining, own, turn):
    if turn >= 2*own-1:
        return Fraction(1)

    first = own-(turn+1)//2
    second = own-turn//2

    if turn%2:
        return 1-no_pairs(remaining-6, second, first)

    return no_pairs(remaining-6, first, second)


#计算探索命中已知单牌后的条件胜率
def known_score(remaining, own, turn):
    if turn >= 2*own-1:
        return Fraction(1)

    first = own-(turn+1)//2
    second = own-turn//2

    if turn%2:
        return 1-two_gap(
            1, remaining-7, 3, second, first
        )

    return two_gap(
        1, remaining-7, 3, first, second
    )


#计算回合开始主动失配后的条件胜率
def pass_score(remaining, own, turn):
    if turn >= 2*own:
        return Fraction(0)

    target = own-turn//2

    if turn%2:
        return 1-two_gap(
            1, remaining-6, 3, target, target
        )

    return two_gap(
        1, remaining-6, 3, target+1, target
    )


#====================精确半回合价值====================
#直接通过精确结算函数计算两个第二张动作的贡献.
#独立验证主动失配的插入分解和探索成功的概率分解.


#计算主动失配的精确加权贡献
def exact_miss(pairs, singles, hidden, own):
    unknown = singles+2*hidden

    return Fraction(2*hidden, unknown)*settle(
        pairs, singles+1, hidden-1, own, own
    )


#计算继续探索的精确加权贡献
def exact_success(pairs, singles, hidden, own):
    unknown = singles+2*hidden

    return Fraction(
        2*hidden, unknown*(unknown-1)
    )*settle(
        pairs, singles, hidden-1, own-1, own
    )


#====================同分动作价值验证====================

#验证指定同分局面的全部概率和动作价值
def verify_state(state, errors, statistics):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden
    actions = action_values(*state)

    match_total = Fraction(0)
    known_total = Fraction(0)
    miss_total = Fraction(0)
    success_total = Fraction(0)
    pass_total = Fraction(0)

    added_total = Fraction(0)
    inserted_total = Fraction(0)
    previous_difference = Fraction(0)
    previous_probability = Fraction(0)

    for turn in range(pairs, unknown-6):
        remaining = unknown-turn
        key = state, turn

        match, known, fresh, success, added = probabilities(
            singles, hidden, turn
        )

        if not match:
            continue

        statistics["terms"] += 1

        check(
            errors, "added_errors", key,
            added >= match/remaining, True
        )

        added_total += added
        inserted_total += turn*success

        normal, inserted = miss_contributions(
            remaining, own, turn, fresh, success
        )

        explored = success_contribution(
            remaining, own, turn, success
        )

        current_match = match_score(remaining, own, turn)
        current_known = known_score(remaining, own, turn)

        check(
            errors, "known_bound_errors", key,
            current_known >= Fraction(2, 5), True
        )

        check(
            errors, "inserted_bound_errors", key,
            inserted <= turn*success/3, True
        )

        local_bound = (
            known*current_known
            +Fraction(2, 5)*added
            +max(normal, explored)
        )

        check(
            errors, "local_bound_errors", key,
            match*current_match >= local_bound, True
        )

        match_total += match*current_match
        known_total += known*current_known
        miss_total += normal+inserted
        success_total += explored

        if "PASS" not in actions:
            continue

        current_pass = pass_score(remaining, own, turn)
        pass_total += match*current_pass

        difference = match*(current_match-current_pass)

        if turn%2:
            statistics["odd"] += 1

            check(
                errors, "odd_pass_errors", key,
                difference > 0, True
            )

        elif remaining >= 8:
            statistics["even"] += 1

            check(
                errors, "even_pass_errors", key,
                difference >= 0, True
            )

        else:
            statistics["last"] += 1

            check(
                errors, "last_probability_errors", key,
                previous_probability, 8*match
            )
            check(
                errors, "combined_errors", key,
                previous_difference+difference > 0, True
            )

            if difference < 0:
                statistics["negative"] += 1

        previous_difference = difference
        previous_probability = match

    explore_total = known_total+max(miss_total, success_total)

    check(
        errors, "weight_errors", state,
        added_total, inserted_total
    )

    check(
        errors, "match_errors", state,
        match_total, actions["MATCH"]
    )

    check(
        errors, "explore_errors", state,
        explore_total, actions["U"]
    )

    check(
        errors, "miss_errors", state,
        miss_total, exact_miss(pairs, singles, hidden, own)
    )

    check(
        errors, "success_errors", state,
        success_total, exact_success(pairs, singles, hidden, own)
    )

    if singles:
        exact_known = Fraction(singles, unknown)*known_first(*state)

        check(
            errors, "known_errors", state,
            known_total, exact_known
        )

    if "PASS" in actions:
        check(
            errors, "pass_errors", state,
            pass_total, actions["PASS"]
        )
        check(
            errors, "strict_pass_errors", state,
            match_total > pass_total, True
        )

    check(
        errors, "difference_errors", state,
        match_total-explore_total >= added_total/15, True
    )

    check(
        errors, "strict_explore_errors", state,
        match_total > explore_total, True
    )


#====================指定规模验证====================

#枚举指定规模下所有存在DD1的同分Three Gap局面
def verify(size, errors):
    statistics = {
        "states": 0,
        "terms": 0,
        "even": 0,
        "odd": 0,
        "last": 0,
        "negative": 0,
    }

    for pairs in range(1, (size-3)//2+1):
        hidden = pairs+3
        singles = size-pairs-hidden

        for own in range(1, size//2+1):
            state = pairs, singles, hidden, own, own
            statistics["states"] += 1

            verify_state(state, errors, statistics)

    print(
        f"n={size} states={statistics['states']} "
        f"terms={statistics['terms']} "
        f"even={statistics['even']} "
        f"odd={statistics['odd']} "
        f"last={statistics['last']} "
        f"negative={statistics['negative']}"
    )


#====================验证入口====================

#验证任意余量下同分局面的概率分解和动作比较
def main():
    errors = {
        "added_errors": 0,
        "weight_errors": 0,
        "known_bound_errors": 0,
        "inserted_bound_errors": 0,
        "local_bound_errors": 0,
        "odd_pass_errors": 0,
        "even_pass_errors": 0,
        "last_probability_errors": 0,
        "combined_errors": 0,
        "match_errors": 0,
        "known_errors": 0,
        "miss_errors": 0,
        "success_errors": 0,
        "explore_errors": 0,
        "pass_errors": 0,
        "difference_errors": 0,
        "strict_pass_errors": 0,
        "strict_explore_errors": 0,
    }

    for size in range(5, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()