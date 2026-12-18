from fractions import Fraction

from modes.tarot_race.algorithms.four_gap import (
    explore_value,
    four_hidden,
    miss_value,
    new_first,
    no_pairs,
)
from modes.tarot_race.algorithms.three_gap import three_gap
from tests.tarot_race.test_four_gap import generate_boards
from tests.tarot_race.test_three_gap import check
from tools.tarot_race.solve_counts import action_values


#====================Four Gap 外侧比分====================
#领先一分与落后两分在完成配对后相互转移.
#只有领先一方在DD1耗尽后获得行动权时才存在胜负风险.


#计算没有已知配对且领先一分时的失败概率
def final_risk(unknown, own):
    return 1-no_pairs(
        unknown-8, own, own+1
    )


#计算首次耗尽配对时可能出现的最早偶数时刻
def first_even(pairs):
    return pairs+pairs%2


#计算首次耗尽配对时可能出现的最早奇数时刻
def first_odd(pairs):
    return pairs+1-pairs%2


#判断领先一分时连续配对是否保证获胜
def guaranteed_win(pairs, singles, hidden, own):
    unknown = singles+2*hidden
    limit = min(2*own-2, unknown-9)

    return first_even(pairs) > limit


#判断落后两分时连续配对是否必败
def guaranteed_loss(pairs, singles, hidden, opponent):
    unknown = singles+2*hidden
    limit = min(2*opponent-1, unknown-9)

    return first_odd(pairs) > limit


#====================首次到达风险分解====================
#领先一分时仅累加偶数时刻的风险.
#落后两分时仅累加奇数时刻的风险.


#计算领先一分时的连续配对失败概率
def ahead_risk(pairs, singles, hidden, own):
    unknown = singles+2*hidden
    limit = min(2*own-2, unknown-9)
    risk = Fraction(0)

    for turn in range(first_even(pairs), limit+1, 2):
        probability = four_hidden(unknown, hidden, turn)
        remaining = unknown-turn
        target = own-turn//2

        risk += probability*final_risk(
            remaining, target
        )

    return risk


#计算落后两分时的连续配对逆转概率
def behind_chance(pairs, singles, hidden, opponent):
    unknown = singles+2*hidden
    limit = min(2*opponent-1, unknown-9)
    chance = Fraction(0)

    for turn in range(first_odd(pairs), limit+1, 2):
        probability = four_hidden(unknown, hidden, turn)
        remaining = unknown-turn
        target = opponent-turn//2

        chance += probability*final_risk(
            remaining, target
        )

    return chance


#====================主动失配分解====================
#第一回合主动失配不会改变已有单牌结构.
#后续启示过程与连续完成配对时具有相同的首次到达分布.


#计算领先一分时主动失配的条件胜率
def pass_score(remaining, own, turn):
    if turn >= 2*own:
        return Fraction(1)

    target = own-turn//2

    if turn%2:
        return 1-three_gap(
            1, remaining-8, 4,
            target+1, target
        )

    return three_gap(
        1, remaining-8, 4,
        target+1, target+1
    )


#计算领先一分时立即配对的条件胜率
def match_score(remaining, own, turn):
    if turn >= 2*own-1:
        return Fraction(1)

    if turn%2:
        return Fraction(1)

    target = own-turn//2

    return 1-final_risk(
        remaining, target
    )


#====================直接探索风险比较====================
#只考察第一张命中全新牌的分支.
#分别检查主动失配和继续探索两个分支的失败风险.
#尝试建立由连续配对失败风险给出的统一下界.


#计算连续配对后使用探索动作产生的失败风险上界
def exploration_bound(pairs, singles, hidden, own):
    unknown = singles+2*hidden
    limit = min(2*own-2, unknown-9)
    result = Fraction(0)

    for turn in range(first_even(pairs), limit+1, 2):
        probability = four_hidden(unknown, hidden, turn)
        remaining = unknown-turn
        target = own-turn//2

        score = new_first(
            0, remaining-8, 4,
            target, target+1
        )

        result += probability*Fraction(
            8, remaining
        )*(1-score)

    return result


#====================领先一分验证====================

#验证领先一分时的价值公式, 胜负边界和动作比较
def verify_ahead(state, errors, statistics):
    pairs, singles, hidden, own, opponent = state
    unknown = singles+2*hidden

    actions = action_values(*state)
    exact = max(actions.values())
    match = actions["MATCH"]
    explore = actions["U"]

    risk = ahead_risk(
        pairs, singles, hidden, own
    )

    check(
        errors, "ahead_value_errors", state,
        1-risk, match
    )
    check(
        errors, "ahead_match_errors", state,
        match, exact
    )
    check(
        errors, "win_errors", state,
        guaranteed_win(pairs, singles, hidden, own),
        exact == 1
    )

    if risk:
        statistics["ahead_risk"] += 1

    bound = exploration_bound(
        pairs, singles, hidden, own
    )

    fresh = Fraction(2*hidden, unknown)

    miss_risk = fresh*(1-miss_value(*state))
    explore_risk = fresh*(1-explore_value(*state))

    check(
        errors, "risk_bound_errors", state,
        risk <= bound, True
    )
    check(
        errors, "miss_bound_errors", state,
        miss_risk >= bound, True
    )
    check(
        errors, "explore_bound_errors", state,
        explore_risk >= bound, True
    )
    check(
        errors, "explore_identity_errors", state,
        1-explore, min(miss_risk, explore_risk)
    )

    if "PASS" not in actions:
        return

    passed = Fraction(0)

    for turn in range(pairs, unknown-8):
        probability = four_hidden(
            unknown, hidden, turn
        )

        if not probability:
            continue

        remaining = unknown-turn

        current_match = match_score(
            remaining, own, turn
        )
        current_pass = pass_score(
            remaining, own, turn
        )

        key = state, turn

        check(
            errors, "pass_term_errors", key,
            current_match >= current_pass, True
        )

        passed += probability*current_pass
        statistics["pass_terms"] += 1

    check(
        errors, "pass_value_errors", state,
        passed, actions["PASS"]
    )


#====================落后两分验证====================

#验证落后两分时仅有立即配对可能具有正胜率
def verify_behind(state, errors, statistics):
    pairs, singles, hidden, own, opponent = state
    actions = action_values(*state)
    exact = max(actions.values())

    chance = behind_chance(
        pairs, singles, hidden, opponent
    )

    check(
        errors, "behind_value_errors", state,
        chance, actions["MATCH"]
    )
    check(
        errors, "behind_match_errors", state,
        actions["MATCH"], exact
    )
    check(
        errors, "loss_errors", state,
        guaranteed_loss(
            pairs, singles, hidden, opponent
        ),
        exact == 0
    )
    check(
        errors, "behind_explore_errors", state,
        actions["U"], Fraction(0)
    )

    if "PASS" in actions:
        check(
            errors, "behind_pass_errors", state,
            actions["PASS"], Fraction(0)
        )

    if chance:
        statistics["behind_positive"] += 1


#====================指定规模验证====================

#枚举存在DD1的全部外侧比分局面
def verify(size, errors):
    statistics = {
        "ahead": 0,
        "ahead_risk": 0,
        "behind": 0,
        "behind_positive": 0,
        "pass_terms": 0,
    }

    for pairs, singles, hidden in generate_boards(size):
        if pairs == 0:
            continue

        for own in range(1, (size-1)//2+1):
            state = pairs, singles, hidden, own, own+1

            statistics["ahead"] += 1

            verify_ahead(
                state, errors, statistics
            )

        for opponent in range(1, (size-2)//2+1):
            state = (
                pairs, singles, hidden,
                opponent+2, opponent
            )

            statistics["behind"] += 1

            verify_behind(
                state, errors, statistics
            )

    print(
        f"n={size} ahead={statistics['ahead']} "
        f"ahead_risk={statistics['ahead_risk']} "
        f"behind={statistics['behind']} "
        f"behind_positive={statistics['behind_positive']} "
        f"pass_terms={statistics['pass_terms']}"
    )


#====================验证入口====================

#检查Four Gap领先一分和落后两分的统一风险结构
def main():
    errors = {
        "ahead_value_errors": 0,
        "ahead_match_errors": 0,
        "win_errors": 0,
        "risk_bound_errors": 0,
        "miss_bound_errors": 0,
        "explore_bound_errors": 0,
        "explore_identity_errors": 0,
        "pass_term_errors": 0,
        "pass_value_errors": 0,
        "behind_value_errors": 0,
        "behind_match_errors": 0,
        "loss_errors": 0,
        "behind_explore_errors": 0,
        "behind_pass_errors": 0,
    }

    for size in range(6, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()