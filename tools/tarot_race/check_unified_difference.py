#====================永久疲倦统一价值差====================
#研究无现成配对时, 第一张与第二张决策的价值差分解
from collections import Counter, defaultdict
from fractions import Fraction

from tools.tarot_race.solve_counts import action_values, known_first, new_first, settle


#====================第二张价值分解====================
#分别计算放弃成功的损失与避免两种失败的收益
def second_terms(singles, hidden, own, opponent):
    remaining = singles+2*hidden-1

    miss = settle(0, singles+1, hidden-1, own, opponent)
    success = settle(0, singles, hidden-1, own-1, opponent)
    known = settle(1, singles, hidden-1, own, opponent)

    fresh = miss
    if hidden > 1:
        fresh = settle(0, singles+2, hidden-2, own, opponent)

    loss = success-miss
    known_gain = miss-known
    fresh_gain = miss-fresh

    benefit = singles*known_gain+2*(hidden-1)*fresh_gain
    difference = benefit-loss

    explore = (success+singles*known+2*(hidden-1)*fresh)/remaining

    return miss, explore, loss, known_gain, fresh_gain, benefit, difference


#====================第一张价值分解====================
#先假定翻出新牌面后确定失配, 再补上继续探索带来的额外价值
def first_terms(singles, hidden, own, opponent, miss, explore):
    passed = settle(0, singles, hidden, own, opponent)
    known = settle(0, singles-1, hidden, own-1, opponent)

    known_difference = passed-known
    fresh_difference = passed-miss

    direct = singles*known_difference+2*hidden*fresh_difference
    correction = 2*hidden*max(Fraction(0), explore-miss)
    difference = direct-correction

    return known_difference, fresh_difference, direct, correction, difference


#====================符号统计====================
#记录正数、零与负数数量, 并保留每种符号的首个局面
def record(groups, examples, name, number, state):
    if number > 0:
        sign = "positive"
    elif number < 0:
        sign = "negative"
    else:
        sign = "zero"

    groups[name][sign] += 1
    examples.setdefault((name, sign), (state, number))


#====================统一性质验证====================
#只研究无现成配对且至少存在一个已知单牌的局面
def scan(limit):
    totals = Counter()
    groups = defaultdict(Counter)
    examples = {}
    errors = Counter()
    failures = {}
    widths = defaultdict(Counter)

    #记录错误数量与首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            failures.setdefault(name, (state, number))
        else:
            errors[name] += 0

    for size in range(2, limit+1):
        counts = Counter()

        for hidden in range(1, size):
            singles = size-hidden

            for own in range(1, size):
                for opponent in range(1, size-own+1):
                    state = (0, singles, hidden, own, opponent)
                    distance = own-opponent
                    width = hidden-3*abs(distance)
                    remaining = singles+2*hidden-1
                    unknown = remaining+1

                    counts["states"] += 1
                    actions = action_values(*state)

                    #====================第二张====================
                    terms = second_terms(singles, hidden, own, opponent)
                    miss, explore, loss, known_gain, fresh_gain, benefit, difference = terms

                    optimal = new_first(*state)
                    record(groups, examples, "loss", loss, state)
                    record(groups, examples, "known_gain", known_gain, state)
                    record(groups, examples, "benefit", benefit, state)

                    if hidden > 1:
                        record(groups, examples, "fresh_gain", fresh_gain, state)
                        record(groups, examples, "gain_order", known_gain-fresh_gain, state)

                    check("second_identity", difference == remaining*(miss-explore), state, difference)
                    check("second_value", optimal == max(miss, explore), state, optimal)
                    check("success_bound", loss >= 0, state, loss)
                    check("known_bound", known_gain >= 0, state, known_gain)
                    check("fresh_bound", fresh_gain >= 0, state, fresh_gain)
                    check("gain_order", known_gain >= fresh_gain, state, known_gain-fresh_gain)

                    widths[width]["states"] += 1

                    if difference > 0:
                        counts["miss"] += 1
                        widths[width]["miss"] += 1
                        check("miss_width", width >= 3, state, difference)
                    elif difference < 0:
                        counts["explore"] += 1
                    else:
                        counts["equal"] += 1

                    #分差边界外分别检查两个失败分支
                    if width < 3:
                        known_total = singles*known_gain
                        fresh_total = 2*(hidden-1)*fresh_gain

                        check("outer_known", known_total <= loss, state, known_total-loss)
                        check("outer_fresh", fresh_total <= loss, state, fresh_total-loss)
                        check("outer_total", benefit <= loss, state, benefit-loss)

                        if benefit > 0:
                            counts["outer_positive"] += 1

                    if singles < 2:
                        continue

                    #====================第一张====================
                    counts["first"] += 1
                    terms = first_terms(singles, hidden, own, opponent, miss, explore)
                    known_difference, fresh_difference, direct, correction, first_difference = terms

                    known = settle(0, singles-1, hidden, own-1, opponent)
                    exact = actions["PASS"]-actions["U"]

                    record(groups, examples, "pass_known", known_difference, state)
                    record(groups, examples, "pass_fresh", fresh_difference, state)
                    record(groups, examples, "direct", direct, state)

                    check("known_value", known == known_first(*state), state, known)
                    check("first_identity", first_difference == unknown*exact, state, first_difference)
                    check("pass_known_bound", known_difference <= 0, state, known_difference)
                    check("pass_fresh_bound", fresh_difference >= 0, state, fresh_difference)

                    if direct > 0:
                        counts["direct"] += 1
                        widths[width]["direct"] += 1

                        if first_difference <= 0:
                            counts["reversed"] += 1

                    if first_difference > 0:
                        counts["pass"] += 1
                        widths[width]["pass"] += 1

                        check("pass_width", width >= 3, state, first_difference)
                        check("pass_singles", singles <= hidden, state, first_difference)

                        if difference < 0:
                            counts["special"] += 1

                    #检查外围条件能否直接由未修正价值差证明
                    if width < 3:
                        check("outer_direct", direct <= 0, state, direct)

                    if singles > hidden:
                        check("singles_direct", direct <= 0, state, direct)

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"miss={counts['miss']}",
            f"pass={counts['pass']}",
            f"direct={counts['direct']}",
            f"reversed={counts['reversed']}",
            f"special={counts['special']}",
            f"outer_positive={counts['outer_positive']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("term positive zero negative")
    for name, result in groups.items():
        print(name, result["positive"], result["zero"], result["negative"])

    print()
    print("width states miss direct pass")
    for width, result in sorted(widths.items()):
        if width >= -3:
            print(width, result["states"], result["miss"], result["direct"], result["pass"])

    print()
    print("condition state difference")
    for name, (state, number) in failures.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)