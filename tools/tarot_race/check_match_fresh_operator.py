#====================永久疲倦新牌面启示归约====================
#将单DD的新牌面PASS、MISS与EXPLORE统一表示为连续启示与得分修正
from collections import Counter, defaultdict
from fractions import Fraction
from functools import cache

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.solve_counts import action_values, settle, value


#====================启示算子====================
#保持行动方与目标距离不变, 连续执行指定次数的启示
@cache
def average(function, times, pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    if not times or unknown <= 2:
        return function(pairs, singles, hidden, own, opponent)

    total = Fraction(0)

    if singles:
        total += singles*average(
            function, times-1,
            pairs+1, singles-1, hidden, own, opponent
        )

    if hidden:
        total += 2*hidden*average(
            function, times-1,
            pairs, singles+1, hidden-1, own, opponent
        )

    return total/unknown


#====================基础差分====================
#返回指定次数启示后再额外启示一次的平均收益
def information(times, state):
    current = average(value, times, *state)
    following = average(value, times+1, *state)

    return following-current


#返回指定次数启示后直接行动相对于虚拟失配的平均优势
def action_advantage(times, state):
    current = average(value, times, *state)
    passed = average(settle, times, *state)

    return current-passed


#====================新牌面价值====================
#分别计算原始的PASS、MISS、探索成功及两类探索失败
def fresh_values(singles, hidden, own, opponent):
    remaining = singles+2*hidden-1

    passed = 1-value(
        1, singles+1, hidden-1, opponent, own
    )

    miss = settle(
        1, singles+1, hidden-1, own, opponent
    )

    success = settle(
        1, singles, hidden-1, own-1, opponent
    )

    hit = settle(
        2, singles, hidden-1, own, opponent
    )

    fresh = settle(
        1, singles+2, hidden-2, own, opponent
    )

    explore = (
        success+singles*hit+2*(hidden-1)*fresh
    )/remaining

    return passed, miss, success, hit, fresh, explore


#====================已有单牌收益====================
#比较启示、虚拟失配与直接命中已有单牌三种条件价值
def known_gain(singles, hidden, own, opponent):
    if not singles:
        return Fraction(0)

    reduced = (0, singles-1, hidden, own-1, opponent-1)

    extra_information = information(1, reduced)
    extra_pass = -action_advantage(1, reduced)

    return max(Fraction(0), extra_information, extra_pass)


#====================比例统计====================
#保留最大比例及对应局面
def record_ratio(maximum, name, gain, loss, state):
    if loss <= 0:
        return

    ratio = gain/loss

    if name not in maximum or ratio > maximum[name][0]:
        maximum[name] = (ratio, state)


#====================完整启示归约验证====================
#检查新牌面三个动作的连续启示恒等式
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    maximum = {}
    signs = Counter()
    rows = defaultdict(Counter)

    #记录候选性质的首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    for size in range(3, limit+1):
        counts = Counter()

        for hidden in range(2, size):
            singles = size-hidden-1
            unknown = singles+2*hidden
            remaining = unknown-1

            for own in range(2, size):
                for opponent in range(1, size-own+1):
                    state = (1, singles, hidden, own, opponent)

                    #====================对方仅差一分====================
                    if opponent == 1:
                        actions = action_values(*state)
                        counts["last"] += 1

                        check(
                            "last_unknown",
                            actions["U"] == 0,
                            state,
                            actions["U"]
                        )

                        check(
                            "last_pass",
                            settle(*state) == 0,
                            state,
                            settle(*state)
                        )

                        if boundary_value(*state) is None:
                            counts["last_uncertain"] += 1

                            check(
                                "last_strict",
                                actions["MATCH"] > 0,
                                state,
                                actions["MATCH"]
                            )

                        continue

                    counts["states"] += 1

                    #====================辅助局面====================
                    fresh_state = (
                        0, singles+1, hidden-1, own, opponent-1
                    )

                    scored_state = (
                        0, singles, hidden-1, own-1, opponent-1
                    )

                    values = fresh_values(
                        singles, hidden, own, opponent
                    )

                    passed, miss, success, hit, fresh, explore = values

                    #====================连续启示价值====================
                    first = average(value, 1, *fresh_state)
                    second = average(value, 2, *fresh_state)
                    third = average(value, 3, *fresh_state)

                    bonus = action_advantage(2, scored_state)

                    predicted_explore = third+bonus/remaining

                    check(
                        "pass_identity",
                        passed == first,
                        state,
                        passed-first
                    )

                    check(
                        "miss_identity",
                        miss == second,
                        state,
                        miss-second
                    )

                    check(
                        "success_identity",
                        success == average(value, 2, *scored_state),
                        state,
                        success-average(value, 2, *scored_state)
                    )

                    check(
                        "hit_identity",
                        hit == average(settle, 2, *scored_state),
                        state,
                        hit-average(settle, 2, *scored_state)
                    )

                    check(
                        "bonus_identity",
                        success-hit == bonus,
                        state,
                        success-hit-bonus
                    )

                    check(
                        "explore_identity",
                        explore == predicted_explore,
                        state,
                        explore-predicted_explore
                    )

                    check(
                        "bonus_positive",
                        bonus >= 0,
                        state,
                        bonus
                    )

                    #====================非确定区域====================
                    if boundary_value(*state) is not None:
                        continue

                    counts["uncertain"] += 1

                    matched = 1-value(
                        0, singles+1, hidden-1, opponent, own-1
                    )

                    #====================基础差分====================
                    margin = matched-first

                    first_information = second-first
                    second_information = third-second
                    correction = bonus/remaining

                    additional = second_information+correction

                    fresh_gain = max(
                        Fraction(0),
                        first_information,
                        first_information+additional
                    )

                    gain = known_gain(
                        singles, hidden, own, opponent
                    )

                    loss = margin-fresh_gain

                    check(
                        "margin_positive",
                        margin > 0,
                        state,
                        margin
                    )

                    check(
                        "loss_positive",
                        loss > 0,
                        state,
                        loss
                    )

                    check(
                        "loss_identity",
                        loss == matched-max(passed, miss, explore),
                        state,
                        loss-(matched-max(passed, miss, explore))
                    )

                    #====================统一补偿====================
                    weighted_gain = singles*gain
                    weighted_loss = 2*hidden*loss

                    check(
                        "joint",
                        weighted_gain < weighted_loss,
                        state,
                        weighted_loss-weighted_gain
                    )

                    check(
                        "half_joint",
                        weighted_gain <= hidden*loss,
                        state,
                        hidden*loss-weighted_gain
                    )

                    #====================尝试分离正收益====================
                    positive_information = (
                        max(Fraction(0), first_information)
                        +max(Fraction(0), second_information)
                    )

                    separated = positive_information+correction

                    check(
                        "separated_margin",
                        separated <= margin,
                        state,
                        margin-separated
                    )

                    check(
                        "separated_joint",
                        weighted_gain <= hidden*(margin-separated),
                        state,
                        hidden*(margin-separated)-weighted_gain
                    )

                    check(
                        "correction_bound",
                        correction <= margin,
                        state,
                        margin-correction
                    )

                    check(
                        "information_bound",
                        positive_information <= margin,
                        state,
                        margin-positive_information
                    )

                    #====================比例记录====================
                    record_ratio(
                        maximum, "joint",
                        weighted_gain, weighted_loss, state
                    )

                    record_ratio(
                        maximum, "fresh_gain",
                        fresh_gain, margin, state
                    )

                    record_ratio(
                        maximum, "information",
                        positive_information, margin, state
                    )

                    record_ratio(
                        maximum, "correction",
                        correction, margin, state
                    )

                    record_ratio(
                        maximum, "separated",
                        separated, margin, state
                    )

                    record_ratio(
                        maximum, "total",
                        weighted_gain+hidden*fresh_gain,
                        hidden*margin, state
                    )

                    #====================符号分布====================
                    condition = (
                        first_information > 0,
                        second_information > 0,
                        bonus > 0
                    )

                    signs[condition] += 1

                    if first_information > 0:
                        counts["first_positive"] += 1

                    if second_information > 0:
                        counts["second_positive"] += 1

                    if bonus > 0:
                        counts["bonus_positive"] += 1

                    if fresh_gain > 0:
                        counts["fresh_positive"] += 1

                    if gain > 0:
                        counts["known_positive"] += 1

                    row = rows[own-opponent]

                    row["states"] += 1
                    row["first"] += first_information > 0
                    row["second"] += second_information > 0
                    row["bonus"] += bonus > 0
                    row["fresh"] += fresh_gain > 0
                    row["known"] += gain > 0

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"uncertain={counts['uncertain']}",
            f"last={counts['last_uncertain']}",
            f"first={counts['first_positive']}",
            f"second={counts['second_positive']}",
            f"bonus={counts['bonus_positive']}",
            f"fresh={counts['fresh_positive']}",
            f"known={counts['known_positive']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("first_positive second_positive bonus_positive states")

    for condition, count in sorted(signs.items()):
        print(*condition, count)

    print()
    print("comparison maximum decimal state")

    for name, (ratio, state) in maximum.items():
        print(name, ratio, float(ratio), state)

    print()
    print("difference states first second bonus fresh known")

    for distance, row in sorted(rows.items()):
        print(
            distance,
            row["states"],
            row["first"],
            row["second"],
            row["bonus"],
            row["fresh"],
            row["known"]
        )

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)