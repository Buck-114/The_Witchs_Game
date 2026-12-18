#====================永久疲倦单DD补偿边界====================
#研究得分修正的零值条件与统一补偿后的剩余价值
from collections import Counter, defaultdict
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.check_match_fresh_operator import (
    action_advantage,
    average,
    information,
    known_gain
)
from tools.tarot_race.solve_counts import value


#====================统一补偿分量====================
#分别计算基础优势、已有单牌收益、连续启示收益及得分修正
def compensation(singles, hidden, own, opponent):
    remaining = singles+2*hidden-1

    fresh_state = (
        0, singles+1, hidden-1, own, opponent-1
    )

    scored_state = (
        0, singles, hidden-1, own-1, opponent-1
    )

    matched = 1-value(
        0, singles+1, hidden-1, opponent, own-1
    )

    margin = matched-average(value, 1, *fresh_state)

    first = information(1, fresh_state)
    second = information(2, fresh_state)

    bonus = action_advantage(2, scored_state)
    correction = bonus/remaining

    known = known_gain(
        singles, hidden, own, opponent
    )

    return margin, known, first, second, correction


#====================比例统计====================
#记录最大比例及对应局面
def record_maximum(maximum, name, numerator, denominator, state):
    if denominator <= 0:
        return

    ratio = numerator/denominator

    if name not in maximum or ratio > maximum[name][0]:
        maximum[name] = (ratio, state)


#记录最小值及对应局面
def record_minimum(minimum, name, number, state):
    if name not in minimum or number < minimum[name][0]:
        minimum[name] = (number, state)


#====================边界与剩余量验证====================
#仅检查双方至少差两分且存在单个DD的非确定局面
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    maximum = {}
    minimum = {}

    widths = defaultdict(Counter)
    differences = defaultdict(Counter)

    #记录候选性质的首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    for size in range(4, limit+1):
        counts = Counter()

        for hidden in range(2, size):
            singles = size-hidden-1

            for own in range(2, size):
                for opponent in range(2, size-own+1):
                    state = (1, singles, hidden, own, opponent)

                    if boundary_value(*state) is not None:
                        continue

                    counts["states"] += 1

                    distance = own-opponent
                    width = hidden-3*distance

                    margin, known, first, second, correction = compensation(
                        singles, hidden, own, opponent
                    )

                    first_gain = max(Fraction(0), first)
                    second_gain = max(Fraction(0), second)

                    known_cost = singles*known/hidden
                    information_cost = first_gain+second_gain

                    total_cost = known_cost+information_cost+correction
                    residual = margin-total_cost

                    #====================得分修正边界====================
                    expected_zero = hidden <= 3*distance

                    check(
                        "bonus_boundary",
                        (correction == 0) == expected_zero,
                        state,
                        correction
                    )

                    check(
                        "bonus_positive",
                        correction >= 0,
                        state,
                        correction
                    )

                    if correction == 0:
                        counts["zero"] += 1

                        check("zero_first", first <= 0, state, first)
                        check("zero_second", second <= 0, state, second)
                        check("zero_known", known == 0, state, known)
                        check("zero_total", total_cost == 0, state, total_cost)

                    else:
                        counts["positive"] += 1

                    #====================统一补偿剩余量====================
                    check("margin_positive", margin > 0, state, margin)
                    check("residual", residual >= 0, state, residual)
                    check("strict_residual", residual > 0, state, residual)

                    if residual > 0:
                        counts["strict"] += 1

                    if total_cost == 0:
                        counts["free"] += 1

                    #====================候选比例上界====================
                    check(
                        "quarter_correction",
                        4*correction <= margin,
                        state,
                        margin-4*correction
                    )

                    check(
                        "half_known",
                        2*known_cost <= margin,
                        state,
                        margin-2*known_cost
                    )

                    check(
                        "half_first",
                        2*first_gain <= margin,
                        state,
                        margin-2*first_gain
                    )

                    check(
                        "half_second",
                        2*second_gain <= margin,
                        state,
                        margin-2*second_gain
                    )

                    check(
                        "bonus_residual",
                        correction <= residual,
                        state,
                        residual-correction
                    )

                    check(
                        "known_residual",
                        known_cost <= residual,
                        state,
                        residual-known_cost
                    )

                    #====================相对比例====================
                    record_maximum(
                        maximum, "known",
                        known_cost, margin, state
                    )

                    record_maximum(
                        maximum, "first",
                        first_gain, margin, state
                    )

                    record_maximum(
                        maximum, "second",
                        second_gain, margin, state
                    )

                    record_maximum(
                        maximum, "information",
                        information_cost, margin, state
                    )

                    record_maximum(
                        maximum, "correction",
                        correction, margin, state
                    )

                    record_maximum(
                        maximum, "total",
                        total_cost, margin, state
                    )

                    if correction > 0:
                        record_maximum(
                            maximum, "bonus_residual",
                            correction, residual, state
                        )

                    if known_cost > 0:
                        record_maximum(
                            maximum, "known_residual",
                            known_cost, residual, state
                        )

                    record_minimum(
                        minimum, "margin",
                        margin, state
                    )

                    record_minimum(
                        minimum, "residual",
                        residual, state
                    )

                    if margin > 0:
                        record_minimum(
                            minimum, "relative_residual",
                            residual/margin, state
                        )

                    #====================分组统计====================
                    for row in (widths[width], differences[distance]):
                        row["states"] += 1
                        row["zero"] += correction == 0
                        row["known"] += known > 0
                        row["first"] += first > 0
                        row["second"] += second > 0
                        row["free"] += total_cost == 0
                        row["strict"] += residual > 0

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"zero={counts['zero']}",
            f"positive={counts['positive']}",
            f"free={counts['free']}",
            f"strict={counts['strict']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("comparison maximum decimal state")

    for name, (ratio, state) in maximum.items():
        print(name, ratio, float(ratio), state)

    print()
    print("comparison minimum decimal state")

    for name, (number, state) in minimum.items():
        print(name, number, float(number), state)

    print()
    print("width states zero known first second free strict")

    for width, row in sorted(widths.items()):
        print(
            width,
            row["states"],
            row["zero"],
            row["known"],
            row["first"],
            row["second"],
            row["free"],
            row["strict"]
        )

    print()
    print("difference states zero known first second free strict")

    for distance, row in sorted(differences.items()):
        print(
            distance,
            row["states"],
            row["zero"],
            row["known"],
            row["first"],
            row["second"],
            row["free"],
            row["strict"]
        )

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)