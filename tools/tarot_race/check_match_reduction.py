#====================永久疲倦直接配对归约====================
#将命中已有单牌后的第二张决策归约到未知位置更少的回合开始局面
from collections import Counter, defaultdict
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.solve_counts import action_values, known_first, settle, value


#====================启示价值====================
#保持行动方不变, 计算额外启示一次后的平均胜率
def reveal_value(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    if own <= 0:
        return Fraction(1)
    if opponent <= 0:
        return Fraction(0)

    if unknown <= 3:
        return Fraction(int(own <= opponent))

    result = Fraction(0)

    if singles:
        result += singles*value(
            pairs+1, singles-1, hidden, own, opponent
        )

    if hidden:
        result += 2*hidden*value(
            pairs, singles+1, hidden-1, own, opponent
        )

    return result/unknown


#计算启示一次对当前行动方造成的价值变化
def reveal_difference(pairs, singles, hidden, own, opponent):
    current = value(pairs, singles, hidden, own, opponent)
    following = reveal_value(pairs, singles, hidden, own, opponent)

    return following-current


#====================命中已有单牌====================
#分别计算直接配对、确定失配及继续探索的价值
def known_values(pairs, singles, hidden, own, opponent):
    remaining = singles+2*hidden-1

    match = settle(pairs, singles-1, hidden, own-1, opponent)

    passed = None
    if 2*pairs+singles > 1:
        passed = settle(pairs+1, singles-1, hidden, own, opponent)

    explore = 2*hidden*settle(
        pairs+1, singles, hidden-1, own, opponent
    )

    if singles > 1:
        explore += (singles-1)*settle(
            pairs+2, singles-2, hidden, own, opponent
        )

    return match, passed, explore/remaining


#====================辅助局面====================
#指定辅助局面中的一个现成配对, 探索后使用该配对中的牌确定失配
def fixed_failure(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden
    result = Fraction(0)

    if singles:
        result += singles*settle(
            pairs+1, singles-1, hidden, own, opponent
        )

    if hidden:
        result += 2*hidden*settle(
            pairs, singles+1, hidden-1, own, opponent
        )

    return result/unknown


#====================归约验证====================
#检查所有命中已有单牌的半回合及对应辅助局面
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    differences = defaultdict(Counter)
    widths = defaultdict(Counter)

    #记录候选性质的首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    for size in range(2, limit+1):
        counts = Counter()

        for pairs in range(size):
            for hidden in range(1, size-pairs+1):
                singles = size-pairs-hidden

                if not singles:
                    continue

                unknown = singles+2*hidden

                for own in range(1, size):
                    for opponent in range(1, size-own+1):
                        state = (pairs, singles, hidden, own, opponent)
                        reduced = (pairs+1, singles-1, hidden, own, opponent)

                        counts["states"] += 1

                        #====================半回合价值====================
                        match, passed, explore = known_values(*state)
                        optimal = known_first(*state)

                        check("known", match == optimal, state, match-optimal)
                        check("explore", match >= explore, state, match-explore)

                        if passed is not None:
                            counts["pass"] += 1
                            check("pass", match >= passed, state, match-passed)

                        #====================固定失配恒等式====================
                        fixed = fixed_failure(*reduced)

                        check("fixed_identity", fixed == explore, state, fixed-explore)

                        if unknown-1 <= 2:
                            counts["complete"] += 1

                            reduced_value = value(*reduced)

                            check(
                                "complete_match",
                                match == reduced_value,
                                state,
                                match-reduced_value
                            )

                            continue

                        #====================辅助局面动作====================
                        actions = action_values(*reduced)

                        reduced_match = actions["MATCH"]
                        reduced_unknown = actions["U"]

                        check(
                            "match_identity",
                            reduced_match == match,
                            state,
                            reduced_match-match
                        )

                        check(
                            "pass_legal",
                            ("PASS" in actions) == (passed is not None),
                            state,
                            passed
                        )

                        if passed is not None and "PASS" in actions:
                            check(
                                "pass_identity",
                                actions["PASS"] == passed,
                                state,
                                actions["PASS"]-passed
                            )

                        check(
                            "fixed_bound",
                            reduced_unknown >= fixed,
                            state,
                            reduced_unknown-fixed
                        )

                        check(
                            "reduced_match",
                            reduced_match == max(actions.values()),
                            state,
                            reduced_match-max(actions.values())
                        )

                        if boundary_value(*reduced) is None:
                            counts["uncertain"] += 1

                            check(
                                "strict_explore",
                                match > explore,
                                state,
                                match-explore
                            )

                            if passed is not None:
                                check(
                                    "strict_pass",
                                    match > passed,
                                    state,
                                    match-passed
                                )

                        #====================启示差分====================
                        if not pairs or own <= 1:
                            continue

                        if boundary_value(*state) is not None:
                            continue

                        counts["exchange"] += 1

                        following = (pairs, singles-1, hidden, opponent, own-1)

                        revealed = 1-value(*following)
                        difference = reveal_difference(*following)

                        check(
                            "reveal_identity",
                            revealed-match == difference,
                            state,
                            revealed-match-difference
                        )

                        distance = own-opponent
                        width = hidden-pairs-3*abs(distance)

                        difference_row = differences[distance]
                        width_row = widths[width]

                        for row in (difference_row, width_row):
                            row["states"] += 1

                            if difference > 0:
                                row["positive"] += 1
                            elif difference < 0:
                                row["negative"] += 1
                            else:
                                row["zero"] += 1

                        if difference < 0:
                            counts["negative"] += 1
                        elif difference > 0:
                            counts["positive"] += 1
                        else:
                            counts["zero"] += 1

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"complete={counts['complete']}",
            f"uncertain={counts['uncertain']}",
            f"exchange={counts['exchange']}",
            f"positive={counts['positive']}",
            f"negative={counts['negative']}",
            f"zero={counts['zero']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("difference states positive negative zero")

    for distance, row in sorted(differences.items()):
        print(
            distance,
            row["states"],
            row["positive"],
            row["negative"],
            row["zero"]
        )

    print()
    print("width states positive negative zero")

    for width, row in sorted(widths.items()):
        print(
            width,
            row["states"],
            row["positive"],
            row["negative"],
            row["zero"]
        )

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)