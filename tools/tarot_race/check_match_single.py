#====================永久疲倦单个现成配对====================
#研究恰好存在一个DD时的交换差分与无DD后继局面
from collections import Counter, defaultdict
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.check_match_compensation import branch_values
from tools.tarot_race.solve_counts import action_values, settle, value


#====================比例与极值====================
#保留最大补偿比例及对应局面
def record_ratio(maximum, name, gain, loss, state):
    if loss <= 0:
        return

    ratio = gain/loss

    if name not in maximum or ratio > maximum[name][0]:
        maximum[name] = (ratio, state)


#保留最小价值差及对应局面
def record_minimum(minimum, name, number, state):
    if name not in minimum or number < minimum[name][0]:
        minimum[name] = (number, state)


#====================无现成配对后继局面====================
#直接配对后启示翻出新牌面, 计算对方所有可选动作
def following_actions(singles, hidden, own, opponent):
    state = (0, singles+1, hidden-1, opponent, own-1)

    if hidden <= 1 or singles+2*hidden-1 <= 2:
        return {"BOUNDARY": value(*state)}

    return action_values(*state)


#====================单个现成配对验证====================
#分别比较直接配对、确定失配与两种固定探索策略
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    maximum = {}
    minimum = {}
    differences = defaultdict(Counter)
    widths = defaultdict(Counter)
    following = Counter()

    #记录候选性质的首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    for size in range(3, limit+1):
        counts = Counter()

        for hidden in range(1, size):
            singles = size-hidden-1
            unknown = singles+2*hidden
            remaining = unknown-1

            if unknown <= 2:
                continue

            for own in range(1, size):
                for opponent in range(1, size-own+1):
                    state = (1, singles, hidden, own, opponent)

                    #====================虚拟确定失配====================
                    #即使只有一个已知牌面, 也检查假设允许跳过回合的价值
                    if not singles:
                        counts["virtual"] += 1

                        match = settle(0, singles, hidden, own-1, opponent)
                        passed = settle(1, singles, hidden, own, opponent)

                        check(
                            "virtual_pass",
                            match >= passed,
                            state,
                            match-passed
                        )

                    if boundary_value(*state) is not None:
                        continue

                    counts["states"] += 1

                    distance = own-opponent
                    width = hidden-1-3*abs(distance)

                    difference_row = differences[distance]
                    width_row = widths[width]

                    for row in (difference_row, width_row):
                        row["states"] += 1

                    #====================所有动作价值====================
                    match, known, success, failures = branch_values(*state)

                    passed = settle(1, singles, hidden, own, opponent)

                    miss = failures["M"]
                    hit = failures.get("B", Fraction(0))
                    fresh = failures.get("C", Fraction(0))

                    explore = (
                        success+singles*hit+2*(hidden-1)*fresh
                    )/remaining

                    if not singles:
                        counts["empty"] += 1

                    #====================启示分支====================
                    reveal_known = Fraction(0)

                    if singles:
                        reveal_known = 1-value(
                            1, singles-1, hidden, opponent, own-1
                        )

                    reveal_fresh = 1-value(
                        0, singles+1, hidden-1, opponent, own-1
                    )

                    reconstructed = (
                        singles*reveal_known+2*hidden*reveal_fresh
                    )/unknown

                    check(
                        "match_identity",
                        match == reconstructed,
                        state,
                        match-reconstructed
                    )

                    #====================交换价值差====================
                    known_difference = Fraction(0)

                    if singles:
                        known_difference = reveal_known-known

                    miss_difference = reveal_fresh-miss
                    explore_difference = reveal_fresh-explore
                    pass_difference = match-passed

                    record_minimum(minimum, "pass", pass_difference, state)
                    record_minimum(minimum, "miss", miss_difference, state)
                    record_minimum(minimum, "explore", explore_difference, state)

                    if singles:
                        record_minimum(minimum, "known", known_difference, state)

                    check("pass", pass_difference >= 0, state, pass_difference)
                    check("miss", miss_difference >= 0, state, miss_difference)
                    check("explore", explore_difference >= 0, state, explore_difference)

                    check("strict_pass", pass_difference > 0, state, pass_difference)
                    check("strict_miss", miss_difference > 0, state, miss_difference)
                    check("strict_explore", explore_difference > 0, state, explore_difference)

                    if known_difference < 0:
                        counts["negative"] += 1

                        for row in (difference_row, width_row):
                            row["negative"] += 1

                    if miss_difference == 0:
                        counts["miss_equal"] += 1

                    if explore_difference == 0:
                        counts["explore_equal"] += 1

                    #====================加权补偿====================
                    known_gain = max(Fraction(0), -singles*known_difference)

                    miss_loss = 2*hidden*miss_difference
                    explore_loss = 2*hidden*explore_difference

                    record_ratio(maximum, "miss", known_gain, miss_loss, state)
                    record_ratio(maximum, "explore", known_gain, explore_loss, state)

                    for factor in (2, 3, 4):
                        check(
                            f"miss_{factor}",
                            factor*known_gain <= miss_loss,
                            state,
                            miss_loss-factor*known_gain
                        )

                        check(
                            f"explore_{factor}",
                            factor*known_gain <= explore_loss,
                            state,
                            explore_loss-factor*known_gain
                        )

                    #====================对方动作展开====================
                    responses = following_actions(
                        singles, hidden, own, opponent
                    )

                    best = max(responses.values())

                    check(
                        "following_identity",
                        reveal_fresh == 1-best,
                        state,
                        reveal_fresh-(1-best)
                    )

                    for action, number in responses.items():
                        if number == best:
                            following[action] += 1

                        response_miss = 1-number-miss
                        response_explore = 1-number-explore

                        check(
                            f"{action}_miss",
                            response_miss >= 0,
                            state,
                            response_miss
                        )

                        check(
                            f"{action}_explore",
                            response_explore >= 0,
                            state,
                            response_explore
                        )

                        record_minimum(
                            minimum,
                            f"{action}_miss",
                            response_miss,
                            state
                        )

                        record_minimum(
                            minimum,
                            f"{action}_explore",
                            response_explore,
                            state
                        )

                    #====================最终动作对拍====================
                    fixed_miss = (
                        singles*known_difference+miss_loss
                    )/unknown

                    fixed_explore = (
                        singles*known_difference+explore_loss
                    )/unknown

                    actions = action_values(*state)
                    exact = actions["MATCH"]-actions["U"]

                    check(
                        "identity",
                        min(fixed_miss, fixed_explore) == exact,
                        state,
                        exact
                    )

                    check("strict", exact > 0, state, exact)

                    if fixed_miss > 0 and fixed_explore > 0:
                        counts["strict"] += 1

                    for row in (difference_row, width_row):
                        row["miss_positive"] += miss_difference > 0
                        row["explore_positive"] += explore_difference > 0

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"empty={counts['empty']}",
            f"negative={counts['negative']}",
            f"strict={counts['strict']}",
            f"virtual={counts['virtual']}",
            f"miss_equal={counts['miss_equal']}",
            f"explore_equal={counts['explore_equal']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("following")
    print(dict(following))

    print()
    print("comparison maximum decimal state")

    for name, (ratio, state) in maximum.items():
        print(name, ratio, float(ratio), state)

    print()
    print("comparison minimum state")

    for name, (number, state) in minimum.items():
        print(name, number, state)

    print()
    print("difference states negative miss_positive explore_positive")

    for distance, row in sorted(differences.items()):
        print(
            distance,
            row["states"],
            row["negative"],
            row["miss_positive"],
            row["explore_positive"]
        )

    print()
    print("width states negative miss_positive explore_positive")

    for width, row in sorted(widths.items()):
        print(
            width,
            row["states"],
            row["negative"],
            row["miss_positive"],
            row["explore_positive"]
        )

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)