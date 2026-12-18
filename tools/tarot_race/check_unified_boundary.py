#====================永久疲倦统一胜负边界====================
#验证领先必胜、落后必败及直接得分收益的零值边界
from collections import Counter, defaultdict
from fractions import Fraction

from tools.tarot_race.solve_counts import action_values, settle, value


#====================保证得分策略====================
#有现成配对时直接配对, 否则第一张探索
#命中已有单牌时配对, 翻出新牌面时继续探索
def guaranteed_action(pairs, singles, hidden, own, opponent):
    if pairs:
        return settle(pairs-1, singles, hidden, own-1, opponent)

    unknown = singles+2*hidden
    remaining = unknown-1

    result = Fraction(0)

    if singles:
        result += singles*settle(0, singles-1, hidden, own-1, opponent)

    explore = settle(0, singles, hidden-1, own-1, opponent)

    if singles:
        explore += singles*settle(1, singles, hidden-1, own, opponent)

    if hidden > 1:
        explore += 2*(hidden-1)*settle(0, singles+2, hidden-2, own, opponent)

    result += 2*hidden*explore/remaining

    return result/unknown


#====================直接得分收益====================
#比较确定得分与确定失配的价值差
def score_gradient(singles, hidden, own, opponent):
    scored = settle(0, singles-1, hidden, own-1, opponent)
    passed = settle(0, singles, hidden, own, opponent)

    return scored-passed


#====================统一胜负边界验证====================
#分别检查充分条件、必要条件及保证得分策略
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}
    ahead_rows = defaultdict(Counter)
    behind_rows = defaultdict(Counter)
    gradient_rows = defaultdict(Counter)

    #记录反例数量及最小规模的首个反例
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

                if singles+2*hidden <= 2:
                    continue

                deficit = hidden-pairs

                for own in range(1, size):
                    for opponent in range(1, size-own+1):
                        state = (pairs, singles, hidden, own, opponent)
                        exact = value(*state)
                        distance = opponent-own

                        counts["states"] += 1

                        #====================确定胜负====================
                        if exact == 1:
                            counts["win"] += 1
                        elif exact == 0:
                            counts["loss"] += 1
                        else:
                            counts["uncertain"] += 1

                        #====================领先与持平====================
                        if distance >= 0:
                            width = deficit-3*distance
                            row = ahead_rows[width]

                            row["states"] += 1
                            row["win"] += exact == 1
                            row["loss"] += exact == 0

                            if width <= 0:
                                counts["guaranteed_win"] += 1

                                check("win", exact == 1, state, exact)

                                strategy = guaranteed_action(*state)
                                check("strategy", strategy == 1, state, strategy)
                            else:
                                check("win_reverse", exact < 1, state, exact)

                            if exact == 0:
                                check("ahead_loss", False, state, exact)

                        #====================落后====================
                        else:
                            width = deficit-3*(-distance-1)
                            row = behind_rows[width]

                            row["states"] += 1
                            row["win"] += exact == 1
                            row["loss"] += exact == 0

                            if width <= 0:
                                counts["guaranteed_loss"] += 1

                                check("loss", exact == 0, state, exact)

                                actions = action_values(*state)
                                check(
                                    "loss_actions",
                                    all(number == 0 for number in actions.values()),
                                    state,
                                    max(actions.values())
                                )
                            else:
                                check("loss_reverse", exact > 0, state, exact)

                            if exact == 1:
                                check("behind_win", False, state, exact)

                        #====================直接得分收益====================
                        if pairs or not singles:
                            continue

                        change = score_gradient(singles, hidden, own, opponent)
                        width = hidden-3*abs(distance)

                        counts["gradient"] += 1

                        row = gradient_rows[width]
                        row["states"] += 1
                        row["positive"] += change > 0
                        row["zero"] += change == 0
                        row["negative"] += change < 0

                        check("score_positive", change >= 0, state, change)

                        if width <= -2:
                            counts["gradient_zero"] += 1
                            check("score_zero", change == 0, state, change)
                        else:
                            counts["gradient_strict"] += 1
                            check("score_strict", change > 0, state, change)

                        #进一步验证零值区域的具体胜率
                        if width <= -2:
                            passed = settle(0, singles, hidden, own, opponent)
                            scored = settle(0, singles-1, hidden, own-1, opponent)

                            expected = Fraction(int(distance > 0))

                            check("passed_boundary", passed == expected, state, passed)
                            check("scored_boundary", scored == expected, state, scored)

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"win={counts['win']}",
            f"loss={counts['loss']}",
            f"uncertain={counts['uncertain']}",
            f"guaranteed_win={counts['guaranteed_win']}",
            f"guaranteed_loss={counts['guaranteed_loss']}",
            f"zero={counts['gradient_zero']}",
            f"strict={counts['gradient_strict']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("ahead_width states win loss uncertain")

    for width, row in sorted(ahead_rows.items()):
        if -3 <= width <= 8:
            uncertain = row["states"]-row["win"]-row["loss"]
            print(width, row["states"], row["win"], row["loss"], uncertain)

    print()
    print("behind_width states win loss uncertain")

    for width, row in sorted(behind_rows.items()):
        if -3 <= width <= 8:
            uncertain = row["states"]-row["win"]-row["loss"]
            print(width, row["states"], row["win"], row["loss"], uncertain)

    print()
    print("gradient_width states positive zero negative")

    for width, row in sorted(gradient_rows.items()):
        if -6 <= width <= 8:
            print(
                width,
                row["states"],
                row["positive"],
                row["zero"],
                row["negative"]
            )

    print()
    print("condition state value")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)