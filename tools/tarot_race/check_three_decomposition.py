from fractions import Fraction

from modes.tarot_race.algorithms.one_gap import upset
from modes.tarot_race.algorithms.two_gap import (
    two_gap,
    two_hidden,
)
from modes.tarot_race.algorithms.three_gap import (
    no_pairs,
    three_hidden,
)
from tools.tarot_race.solve_counts import action_values


#====================Three Gap 首次到达概率====================
#将连续配对, 探索命中已知单牌和探索成功配对三个分支
#统一按照首次只剩三种全新牌面的时刻进行比较.


#计算连续完成已知配对时的首次到达概率
def match_probability(singles, hidden, turn):
    unknown = singles+2*hidden

    return three_hidden(unknown, hidden, turn)


#计算第一张命中已知单牌后的对应概率权重
def known_probability(singles, hidden, turn):
    if singles == 0:
        return Fraction(0)

    unknown = singles+2*hidden
    probability = three_hidden(unknown-1, hidden, turn)

    return Fraction(singles, unknown)*probability


#计算第一张命中全新牌且第二张成功配对后的对应概率权重
def fresh_probability(singles, hidden, turn):
    unknown = singles+2*hidden
    probability = two_hidden(unknown-2, hidden-1, turn)

    return Fraction(2*hidden, unknown*(unknown-1))*probability


#====================概率恒等式验证====================
#成功配对分支与连续配对分支具有相同的容斥计数项.
#已知单牌分支则受到剩余原始单牌数量的限制.


#记录每种错误并输出首个反例
def check(errors, name, state, predicted, exact):
    if predicted == exact:
        return

    if errors[name] == 0:
        print(name, state, predicted, exact)

    errors[name] += 1


#验证指定局面和启示次数的两个概率关系
def verify_probability(state, turn, errors):
    pairs, singles, hidden, own, opponent = state
    remaining = singles+2*hidden-turn
    key = state, turn

    match = match_probability(singles, hidden, turn)
    known = known_probability(singles, hidden, turn)
    fresh = fresh_probability(singles, hidden, turn)

    check(
        errors, "fresh_probability_errors", key,
        fresh, match*Fraction(6, remaining*(remaining-1))
    )
    check(
        errors, "known_probability_errors", key,
        known <= match*Fraction(remaining-7, remaining), True
    )

    return match, known, fresh


#====================落后一分的逐项分解====================
#偶数次启示后仍由当前玩家行动且落后一分.
#奇数次启示后由对手行动且双方持平.
#分别计算连续配对与直接探索在该时刻的胜率贡献.


#计算已知单牌分支在首次到达时的条件胜率
def known_score(remaining, first, second, turn):
    score = two_gap(1, remaining-7, 3, first, second)

    if turn%2:
        return 1-score

    return score


#计算全新牌成功配对分支在首次到达时的条件胜率
def fresh_score(remaining, opponent, turn):
    limit = 2*opponent-1-turn
    parity = (1-turn)%2

    return upset(remaining-2, 2, parity, limit)


#计算指定时刻的两个动作价值贡献
def contributions(state, turn, errors):
    pairs, singles, hidden, own, opponent = state
    remaining = singles+2*hidden-turn

    match, known, fresh = verify_probability(
        state, turn, errors
    )

    if not match:
        return Fraction(0), Fraction(0)

    first = own-(turn+1)//2
    second = opponent-turn//2

    if turn%2:
        first, second = second, first

    score = no_pairs(remaining-6, first, second)

    if turn%2:
        score = 1-score

    match_value = match*score

    known_value = known_score(
        remaining, first, second, turn
    )
    fresh_value = fresh_score(
        remaining, opponent, turn
    )

    explore_value = known*known_value+fresh*fresh_value
    difference = match_value-explore_value

    key = state, turn

    check(
        errors, "negative_errors", key,
        difference >= 0, True
    )

    if turn%2 == 0:
        predicted = (
            match*Fraction(remaining-6, remaining)-known
        )*known_value

        check(
            errors, "even_identity_errors", key,
            difference, predicted
        )
        check(
            errors, "even_bound_errors", key,
            difference >= match*known_value/remaining, True
        )

    else:
        special = (
            first == second
            and first == remaining-6
            and 2 <= first <= 3
        )

        if special:
            check(
                errors, "special_errors", key,
                difference > 0, True
            )
        else:
            check(
                errors, "odd_bound_errors", key,
                difference >= 3*match/remaining, True
            )

    return match_value, explore_value


#====================完整动作价值对拍====================
#累加各个首次到达时刻的胜率贡献.
#直接与精确计数决策模型中的动作价值比较.


#验证指定规模的全部落后一分局面
def verify(size, errors):
    states = 0
    terms = 0
    even = 0
    odd = 0
    positive = 0

    for pairs in range(1, (size-3)//2+1):
        hidden = pairs+3
        singles = size-pairs-hidden
        unknown = singles+2*hidden

        for opponent in range(1, (size-1)//2+1):
            own = opponent+1
            state = pairs, singles, hidden, own, opponent
            states += 1

            actions = action_values(*state)

            match = Fraction(0)
            explore = Fraction(0)

            limit = min(2*opponent-1, unknown-7)

            for turn in range(pairs, limit+1):
                first, second = contributions(
                    state, turn, errors
                )

                match += first
                explore += second
                terms += 1

                if turn%2:
                    odd += 1
                else:
                    even += 1

                if first > second:
                    positive += 1

            check(
                errors, "match_errors", state,
                match, actions["MATCH"]
            )
            check(
                errors, "explore_errors", state,
                explore, actions["U"]
            )
            check(
                errors, "difference_errors", state,
                match-explore,
                actions["MATCH"]-actions["U"]
            )

            if pairs < 2*opponent:
                check(
                    errors, "strict_errors", state,
                    match > explore, True
                )

    print(
        f"n={size} states={states} terms={terms} "
        f"even={even} odd={odd} positive={positive}"
    )


#====================验证入口====================

#验证任意余量下落后一分的逐项非负分解
def main():
    errors = {
        "fresh_probability_errors": 0,
        "known_probability_errors": 0,
        "negative_errors": 0,
        "even_identity_errors": 0,
        "even_bound_errors": 0,
        "odd_bound_errors": 0,
        "special_errors": 0,
        "match_errors": 0,
        "explore_errors": 0,
        "difference_errors": 0,
        "strict_errors": 0,
    }

    for size in range(5, 23):
        verify(size, errors)

    print(errors)


if __name__ == "__main__":
    main()