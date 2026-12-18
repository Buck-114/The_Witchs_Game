#====================永久疲倦启示算子====================
#将单DD已有单牌分支归约到更小局面的启示收益与虚拟失配收益
from collections import Counter, defaultdict
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.solve_counts import settle, value


#====================启示算子====================
#保持行动方与目标距离不变, 枚举一次启示后的数量状态
def reveal_branches(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    if singles:
        probability = Fraction(singles, unknown)
        state = (pairs+1, singles-1, hidden, own, opponent)
        yield probability, state

    if hidden:
        probability = Fraction(2*hidden, unknown)
        state = (pairs, singles+1, hidden-1, own, opponent)
        yield probability, state


#对指定价值函数执行一次启示平均
def reveal(function, pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    if unknown <= 2:
        return function(pairs, singles, hidden, own, opponent)

    result = Fraction(0)

    for probability, state in reveal_branches(
        pairs, singles, hidden, own, opponent
    ):
        result += probability*function(*state)

    return result


#计算保持行动方不变时一次启示后的价值
def revealed_value(pairs, singles, hidden, own, opponent):
    return reveal(value, pairs, singles, hidden, own, opponent)


#计算额外一次启示产生的价值变化
def information_gain(pairs, singles, hidden, own, opponent):
    current = value(pairs, singles, hidden, own, opponent)
    following = revealed_value(pairs, singles, hidden, own, opponent)

    return following-current


#计算允许直接跳过当前回合所产生的额外收益
def virtual_gain(pairs, singles, hidden, own, opponent):
    passed = settle(pairs, singles, hidden, own, opponent)
    current = value(pairs, singles, hidden, own, opponent)

    return passed-current


#====================已有单牌分支归约====================
#分别计算直接配对、确定失配与探索命中单牌的条件价值
def known_values(singles, hidden, own, opponent):
    matched = 1-value(
        1, singles-1, hidden, opponent, own-1
    )

    passed = 1-value(
        2, singles-1, hidden, opponent, own
    )

    known = settle(
        1, singles-1, hidden, own-1, opponent
    )

    return matched, passed, known


#====================启示算子验证====================
#检查辅助局面的三种价值恒等式及PASS额外收益的必要条件
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    single_rows = defaultdict(Counter)
    hidden_rows = defaultdict(Counter)
    difference_rows = defaultdict(Counter)

    maximum = {}

    #记录候选性质的首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    #记录指定差分的最大值
    def record(name, state, number):
        if name not in maximum or number > maximum[name][0]:
            maximum[name] = (number, state)

    for size in range(4, limit+1):
        counts = Counter()

        for hidden in range(1, size-1):
            singles = size-hidden-1
            unknown = singles+2*hidden

            if unknown <= 3:
                continue

            for own in range(2, size):
                for opponent in range(2, size-own+1):
                    state = (1, singles, hidden, own, opponent)
                    reduced = (0, singles-1, hidden, own-1, opponent-1)

                    counts["states"] += 1

                    matched, passed, known = known_values(
                        singles, hidden, own, opponent
                    )

                    #====================三个算子恒等式====================
                    first = reveal(value, *reduced)
                    second = reveal(revealed_value, *reduced)
                    delayed = reveal(settle, *reduced)

                    check(
                        "match_identity",
                        matched == first,
                        state,
                        matched-first
                    )

                    check(
                        "known_identity",
                        known == second,
                        state,
                        known-second
                    )

                    check(
                        "pass_identity",
                        passed == delayed,
                        state,
                        passed-delayed
                    )

                    #====================两个差分恒等式====================
                    information = reveal(information_gain, *reduced)
                    virtual = reveal(virtual_gain, *reduced)

                    known_difference = known-matched
                    pass_difference = passed-matched

                    check(
                        "information_identity",
                        information == known_difference,
                        state,
                        information-known_difference
                    )

                    check(
                        "virtual_identity",
                        virtual == pass_difference,
                        state,
                        virtual-pass_difference
                    )

                    #====================辅助局面合法性====================
                    for probability, following in reveal_branches(*reduced):
                        pairs, current_singles, current_hidden, target, other = following

                        gain = virtual_gain(*following)

                        if pairs+current_singles >= 2:
                            counts["legal"] += 1

                            check(
                                "legal_pass",
                                gain <= 0,
                                following,
                                gain
                            )

                        elif pairs:
                            counts["virtual_dd"] += 1

                            check(
                                "virtual_dd",
                                gain <= 0,
                                following,
                                gain
                            )

                        else:
                            counts["virtual_single"] += 1

                            check(
                                "virtual_single_type",
                                current_singles == 1,
                                following,
                                current_singles
                            )

                    #====================PASS额外收益边界====================
                    if singles >= 3:
                        check(
                            "multiple_pass",
                            pass_difference <= 0,
                            state,
                            pass_difference
                        )

                    if singles == 2:
                        check(
                            "double_pass",
                            pass_difference <= 0,
                            state,
                            pass_difference
                        )

                    if singles == 1:
                        expected = virtual_gain(
                            0, 1, hidden-1, own-1, opponent-1
                        )

                        check(
                            "single_identity",
                            expected == pass_difference,
                            state,
                            expected-pass_difference
                        )

                    if pass_difference > 0:
                        counts["pass_positive"] += 1

                        check(
                            "pass_condition",
                            singles == 1,
                            state,
                            pass_difference
                        )

                        record("pass_positive", state, pass_difference)

                    #====================非确定胜负区域====================
                    if boundary_value(*state) is not None:
                        continue

                    counts["uncertain"] += 1

                    if known_difference > 0:
                        counts["known_positive"] += 1

                    if pass_difference > 0:
                        counts["uncertain_pass"] += 1

                    if passed > max(matched, known):
                        counts["pass_best"] += 1

                    if known_difference > 0 and pass_difference > 0:
                        counts["both"] += 1

                    record("known_positive", state, known_difference)
                    record("pass_over_known", state, passed-known)

                    #====================分组统计====================
                    rows = (
                        single_rows[singles],
                        hidden_rows[hidden],
                        difference_rows[own-opponent]
                    )

                    for row in rows:
                        row["states"] += 1
                        row["known"] += known_difference > 0
                        row["pass"] += pass_difference > 0
                        row["both"] += known_difference > 0 and pass_difference > 0
                        row["pass_best"] += passed > max(matched, known)

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"uncertain={counts['uncertain']}",
            f"known={counts['known_positive']}",
            f"pass={counts['uncertain_pass']}",
            f"both={counts['both']}",
            f"pass_best={counts['pass_best']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("singles states known pass both pass_best")

    for singles, row in sorted(single_rows.items()):
        print(
            singles,
            row["states"],
            row["known"],
            row["pass"],
            row["both"],
            row["pass_best"]
        )

    print()
    print("hidden states known pass both pass_best")

    for hidden, row in sorted(hidden_rows.items()):
        print(
            hidden,
            row["states"],
            row["known"],
            row["pass"],
            row["both"],
            row["pass_best"]
        )

    print()
    print("difference states known pass both pass_best")

    for distance, row in sorted(difference_rows.items()):
        print(
            distance,
            row["states"],
            row["known"],
            row["pass"],
            row["both"],
            row["pass_best"]
        )

    print()
    print("comparison maximum state")

    for name, (number, state) in maximum.items():
        print(name, number, state)

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)