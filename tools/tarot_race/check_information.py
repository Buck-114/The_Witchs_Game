#====================永久疲倦临界启示收益====================
#研究临界落后时启示非增、临界领先时启示非减及行动顺序优势
from collections import Counter, defaultdict
from fractions import Fraction

from tools.tarot_race.solve_counts import action_values, settle, value


#====================启示算子====================
#枚举一次启示产生的所有后继局面
def reveal_branches(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    if singles:
        probability = Fraction(singles, unknown)
        yield probability, (pairs+1, singles-1, hidden, own, opponent)

    if hidden:
        probability = Fraction(2*hidden, unknown)
        yield probability, (pairs, singles+1, hidden-1, own, opponent)


#计算保持行动方不变时的启示平均价值
def revealed_value(pairs, singles, hidden, own, opponent):
    if own <= 0:
        return Fraction(1)

    if opponent <= 0:
        return Fraction(0)

    if singles+2*hidden <= 2:
        return value(pairs, singles, hidden, own, opponent)

    result = Fraction(0)

    for probability, state in reveal_branches(
        pairs, singles, hidden, own, opponent
    ):
        result += probability*value(*state)

    return result


#计算额外启示一次产生的价值差
def information_gain(pairs, singles, hidden, own, opponent):
    if own <= 0 or opponent <= 0:
        return Fraction(0)

    current = value(pairs, singles, hidden, own, opponent)
    following = revealed_value(pairs, singles, hidden, own, opponent)

    return following-current


#计算双方交换行动顺序后的先行动优势
def initiative(pairs, singles, hidden, own, opponent):
    first = value(pairs, singles, hidden, own, opponent)
    second = value(pairs, singles, hidden, opponent, own)

    return first+second-1


#====================临界宽度====================
#分别使用领先必胜边界与落后必败边界
def critical_width(pairs, hidden, own, opponent):
    deficit = hidden-pairs

    if own <= opponent:
        return deficit-3*(opponent-own)

    return deficit-3*(own-opponent-1)


#====================配对交换====================
#消耗一个现成配对后, 计算下一行动方的平均启示收益
def exchanged_information(pairs, singles, hidden, own, opponent):
    if own == 1:
        return Fraction(0)

    result = Fraction(0)

    for probability, state in reveal_branches(
        pairs-1, singles, hidden, opponent, own-1
    ):
        result += probability*information_gain(*state)

    return result


#====================性质验证====================
#检查临界宽度、探索支配关系及先行动优势
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    widths = defaultdict(Counter)
    initiatives = defaultdict(Counter)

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
                unknown = singles+2*hidden

                if unknown <= 2:
                    continue

                for own in range(1, size):
                    for opponent in range(1, size-own+1):
                        state = (pairs, singles, hidden, own, opponent)

                        width = critical_width(
                            pairs, hidden, own, opponent
                        )

                        actions = action_values(*state)
                        current = max(actions.values())
                        revealed = revealed_value(*state)
                        difference = revealed-current

                        counts["states"] += 1

                        #====================启示支配探索====================
                        explore_difference = revealed-actions["U"]

                        check(
                            "explore",
                            explore_difference >= 0,
                            state,
                            explore_difference
                        )

                        if difference < 0 and not pairs:
                            counts["empty_negative"] += 1

                            check(
                                "negative_pass",
                                "PASS" in actions and actions["PASS"] > actions["U"],
                                state,
                                difference
                            )

                        #====================先行动优势====================
                        if own <= opponent:
                            advantage = initiative(*state)

                            row = initiatives[width]
                            row["states"] += 1
                            row["positive"] += advantage > 0
                            row["negative"] += advantage < 0
                            row["zero"] += advantage == 0

                            if width == 1:
                                check(
                                    "initiative_one",
                                    advantage >= 0,
                                    state,
                                    advantage
                                )

                            if width == 2:
                                check(
                                    "initiative_two",
                                    advantage >= 0,
                                    state,
                                    advantage
                                )

                        #====================临界区域统计====================
                        if width < 0 or width > 6:
                            continue

                        direction = "ahead" if own <= opponent else "behind"
                        row = widths[direction, width]

                        row["states"] += 1
                        row["positive"] += difference > 0
                        row["negative"] += difference < 0
                        row["zero"] += difference == 0

                        if width <= 1:
                            expected = Fraction(int(own <= opponent))

                            check(
                                "basic_reveal",
                                revealed == expected,
                                state,
                                revealed-expected
                            )

                        if width == 3:
                            if own <= opponent:
                                check(
                                    "ahead_three",
                                    difference >= 0,
                                    state,
                                    difference
                                )
                            else:
                                check(
                                    "behind_three",
                                    difference <= 0,
                                    state,
                                    difference
                                )

                        if width != 2:
                            continue

                        #====================临界落后====================
                        if own > opponent:
                            counts["behind"] += 1

                            check(
                                "behind",
                                difference <= 0,
                                state,
                                difference
                            )

                            if not pairs:
                                counts["behind_empty"] += 1

                                check(
                                    "behind_equal",
                                    difference == 0,
                                    state,
                                    difference
                                )

                                known = Fraction(0)

                                if singles:
                                    known = singles*settle(
                                        0, singles-1, hidden,
                                        own-1, opponent
                                    )/unknown

                                check(
                                    "behind_formula",
                                    current == known,
                                    state,
                                    current-known
                                )

                        #====================临界领先====================
                        else:
                            counts["ahead"] += 1

                            check(
                                "ahead",
                                difference >= 0,
                                state,
                                difference
                            )

                            if not pairs:
                                counts["ahead_empty"] += 1

                                if "PASS" in actions:
                                    counts["pass"] += 1

                                    passed = actions["PASS"]
                                    expected = Fraction(0)

                                    for probability, following in reveal_branches(*state):
                                        counts["branches"] += 1

                                        advantage = initiative(*following)
                                        expected += probability*advantage

                                        check(
                                            "initiative_branch",
                                            advantage >= 0,
                                            following,
                                            advantage
                                        )

                                    check(
                                        "pass_identity",
                                        revealed-passed == expected,
                                        state,
                                        revealed-passed-expected
                                    )

                                    check(
                                        "pass_bound",
                                        revealed >= passed,
                                        state,
                                        revealed-passed
                                    )

                        #====================现成配对交换====================
                        if pairs:
                            counts["exchange"] += 1

                            match = actions["MATCH"]
                            exchanged = exchanged_information(*state)

                            check(
                                "exchange_identity",
                                revealed-match == -exchanged,
                                state,
                                revealed-match+exchanged
                            )

                            check(
                                "match_optimal",
                                current == match,
                                state,
                                current-match
                            )

                            check(
                                "exchange_final",
                                difference == -exchanged,
                                state,
                                difference+exchanged
                            )

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"ahead={counts['ahead']}",
            f"behind={counts['behind']}",
            f"ahead_empty={counts['ahead_empty']}",
            f"behind_empty={counts['behind_empty']}",
            f"exchange={counts['exchange']}",
            f"negative={counts['empty_negative']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("direction width states positive negative zero")

    for key, row in sorted(widths.items()):
        direction, width = key

        print(
            direction,
            width,
            row["states"],
            row["positive"],
            row["negative"],
            row["zero"]
        )

    print()
    print("initiative_width states positive negative zero")

    for width, row in sorted(initiatives.items()):
        if -2 <= width <= 10:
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