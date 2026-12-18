from fractions import Fraction
from math import comb

from modes.tarot_race.algorithms.three_gap import no_pairs
from tools.tarot_race.solve_counts import action_values


#====================Three Gap 胜负边界====================
#仅研究存在DD1的Three Gap局面.
#分别检查必胜边界, 必败边界及临界配对公式.


#判断当前局面是否必胜
def guaranteed_win(pairs, own, opponent):
    return own < opponent or (
        own == opponent and pairs >= 2*own-1
    )


#判断当前局面是否必败
def guaranteed_loss(pairs, own, opponent):
    return own > opponent+1 or (
        own == opponent+1 and pairs >= 2*opponent
    )


#计算落后一分且DD1恰好不足一个时的连续配对价值
def critical_value(pairs, singles, hidden):
    unknown = singles+2*hidden

    probability = Fraction(
        2**pairs*comb(hidden, 3),
        comb(unknown, pairs)
    )

    remaining = singles+pairs
    loss = no_pairs(remaining, 1, 1)

    return probability*(1-loss)


#====================动作比较====================
#将无法直接由胜负边界解决的局面按比分分类.
#分别记录MATCH相对U和PASS的价值差.


#记录每种错误的首个反例
def check(errors, name, state, predicted, exact):
    if predicted == exact:
        return

    if errors[name] == 0:
        print(name, state, predicted, exact)

    errors[name] += 1


#记录指定分类中的最小动作价值差
def record_minimum(minimum, name, state, difference):
    if name not in minimum or difference < minimum[name][0]:
        minimum[name] = difference, state


#====================指定规模验证====================

#枚举存在DD1的全部Three Gap局面
def verify(size, errors, minimum):
    states = 0
    wins = 0
    losses = 0
    critical = 0
    tied = 0
    behind = 0
    equal = 0

    for pairs in range(1, (size-3)//2+1):
        hidden = pairs+3
        singles = size-pairs-hidden

        for own in range(1, size):
            for opponent in range(1, size-own+1):
                state = pairs, singles, hidden, own, opponent
                states += 1

                actions = action_values(*state)
                exact = max(actions.values())
                match = actions["MATCH"]
                explore = actions["U"]

                win = guaranteed_win(pairs, own, opponent)
                loss = guaranteed_loss(pairs, own, opponent)

                check(
                    errors, "win_errors", state,
                    win, exact == 1
                )
                check(
                    errors, "loss_errors", state,
                    loss, exact == 0
                )
                check(
                    errors, "match_errors", state,
                    match, exact
                )

                if win:
                    wins += 1
                    continue

                if loss:
                    losses += 1
                    continue

                if own == opponent+1:
                    check(
                        errors, "explore_positive_errors", state,
                        explore > 0, pairs <= 2*opponent-2
                    )

                    if "PASS" in actions:
                        check(
                            errors, "behind_pass_errors", state,
                            actions["PASS"], Fraction(0)
                        )

                    if pairs == 2*opponent-1:
                        critical += 1

                        predicted = critical_value(
                            pairs, singles, hidden
                        )

                        check(
                            errors, "critical_errors", state,
                            predicted, exact
                        )
                        check(
                            errors, "critical_positive_errors", state,
                            match > 0, True
                        )

                        continue

                    behind += 1

                    record_minimum(
                        minimum, "behind_explore",
                        state, match-explore
                    )

                elif own == opponent:
                    tied += 1

                    record_minimum(
                        minimum, "tied_explore",
                        state, match-explore
                    )

                    if "PASS" in actions:
                        record_minimum(
                            minimum, "tied_pass",
                            state, match-actions["PASS"]
                        )

                if match == explore:
                    equal += 1

    print(
        f"n={size} states={states} win={wins} loss={losses} "
        f"critical={critical} tied={tied} "
        f"behind={behind} equal={equal}"
    )


#====================验证入口====================

#验证Three Gap的DD1配对性质
def main():
    errors = {
        "win_errors": 0,
        "loss_errors": 0,
        "match_errors": 0,
        "explore_positive_errors": 0,
        "behind_pass_errors": 0,
        "critical_errors": 0,
        "critical_positive_errors": 0,
    }

    minimum = {}

    for size in range(5, 23):
        verify(size, errors, minimum)

    print(errors)
    print("comparison difference state")

    for name, (difference, state) in minimum.items():
        print(name, difference, state)


if __name__ == "__main__":
    main()