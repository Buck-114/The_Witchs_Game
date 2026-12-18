#====================永久疲倦直接配对研究====================
#研究存在现成配对时, 直接配对相对于其他动作的价值差
from collections import Counter, defaultdict
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.solve_counts import action_values, known_first, new_first, settle


#====================翻出新牌面====================
#计算确定失配、探索成功与两种探索失败的价值
def fresh_values(pairs, singles, hidden, own, opponent):
    remaining = singles+2*hidden-1

    miss = settle(pairs, singles+1, hidden-1, own, opponent)
    success = settle(pairs, singles, hidden-1, own-1, opponent)

    known = Fraction(0)
    fresh = Fraction(0)

    if singles:
        known = settle(pairs+1, singles, hidden-1, own, opponent)

    if hidden > 1:
        fresh = settle(pairs, singles+2, hidden-2, own, opponent)

    explore = (success+singles*known+2*(hidden-1)*fresh)/remaining

    return miss, explore, success, known, fresh


#====================差分记录====================
#记录正负数量及对应的最大值和最小值
def record(groups, minimum, maximum, name, state, number):
    if number > 0:
        groups[name]["positive"] += 1
    elif number < 0:
        groups[name]["negative"] += 1
    else:
        groups[name]["zero"] += 1

    if name not in minimum or number < minimum[name][0]:
        minimum[name] = (number, state)

    if name not in maximum or number > maximum[name][0]:
        maximum[name] = (number, state)


#====================直接配对验证====================
#只研究尚未确定胜负且存在现成配对的局面
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    groups = defaultdict(Counter)
    minimum = {}
    maximum = {}
    differences = defaultdict(Counter)

    #记录每条候选性质的首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    for size in range(2, limit+1):
        counts = Counter()

        for pairs in range(1, size):
            for hidden in range(1, size-pairs+1):
                singles = size-pairs-hidden
                unknown = singles+2*hidden

                if unknown <= 2:
                    continue

                for own in range(1, size):
                    for opponent in range(1, size-own+1):
                        state = (pairs, singles, hidden, own, opponent)

                        if boundary_value(*state) is not None:
                            continue

                        counts["states"] += 1
                        row = differences[own-opponent]
                        row["states"] += 1

                        #====================第一张价值====================
                        actions = action_values(*state)

                        match = actions["MATCH"]
                        unknown_value = actions["U"]
                        unknown_difference = match-unknown_value

                        record(groups, minimum, maximum, "U", state, unknown_difference)

                        check("match", match == max(actions.values()), state, unknown_difference)
                        check("unknown", unknown_difference >= 0, state, unknown_difference)

                        if unknown_difference == 0:
                            counts["unknown_equal"] += 1
                            row["unknown_equal"] += 1

                        #至少存在两种已知牌面时才能确定失配
                        if "PASS" in actions:
                            counts["pass"] += 1

                            passed = actions["PASS"]
                            pass_difference = match-passed

                            record(groups, minimum, maximum, "PASS", state, pass_difference)

                            check("pass", pass_difference >= 0, state, pass_difference)
                            check("strict_pass", pass_difference > 0, state, pass_difference)

                            if pass_difference == 0:
                                counts["pass_equal"] += 1
                                row["pass_equal"] += 1

                        #====================命中已有单牌====================
                        known = match
                        known_difference = Fraction(0)

                        if singles:
                            counts["known"] += 1

                            known = settle(pairs, singles-1, hidden, own-1, opponent)
                            known_difference = match-known

                            record(groups, minimum, maximum, "K", state, known_difference)

                            check("known_action", known == known_first(*state), state, known_difference)
                            check("known_bound", known_difference >= 0, state, known_difference)

                            if known_difference < 0:
                                counts["known_better"] += 1
                                row["known_better"] += 1

                        #====================翻出新牌面====================
                        miss, explore, success, hit, fresh = fresh_values(*state)

                        miss_difference = match-miss
                        explore_difference = match-explore
                        success_difference = match-success

                        record(groups, minimum, maximum, "M", state, miss_difference)
                        record(groups, minimum, maximum, "E", state, explore_difference)
                        record(groups, minimum, maximum, "success", state, success_difference)

                        if singles:
                            record(groups, minimum, maximum, "hit", state, match-hit)

                        if hidden > 1:
                            record(groups, minimum, maximum, "fresh", state, match-fresh)

                        check("new_action", max(miss, explore) == new_first(*state), state, explore-miss)
                        check("miss_bound", miss_difference >= 0, state, miss_difference)
                        check("explore_bound", explore_difference >= 0, state, explore_difference)
                        check("success_bound", success_difference >= 0, state, success_difference)

                        if miss_difference < 0:
                            counts["miss_better"] += 1
                            row["miss_better"] += 1

                        if explore_difference < 0:
                            counts["explore_better"] += 1
                            row["explore_better"] += 1

                        #====================加权差分====================
                        known_term = singles*known_difference
                        miss_term = 2*hidden*miss_difference
                        explore_term = 2*hidden*explore_difference

                        fixed_miss = known_term+miss_term
                        fixed_explore = known_term+explore_term

                        record(groups, minimum, maximum, "fixed_miss", state, fixed_miss)
                        record(groups, minimum, maximum, "fixed_explore", state, fixed_explore)

                        check("fixed_miss", fixed_miss >= 0, state, fixed_miss)
                        check("fixed_explore", fixed_explore >= 0, state, fixed_explore)

                        check(
                            "identity",
                            min(fixed_miss, fixed_explore) == unknown*unknown_difference,
                            state,
                            unknown_difference
                        )

                        #====================严格最优性====================
                        check("strict_unknown", unknown_difference > 0, state, unknown_difference)

                        if all(match > number for action, number in actions.items() if action != "MATCH"):
                            counts["strict"] += 1
                            row["strict"] += 1

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"strict={counts['strict']}",
            f"pass={counts['pass']}",
            f"known_better={counts['known_better']}",
            f"miss_better={counts['miss_better']}",
            f"explore_better={counts['explore_better']}",
            f"pass_equal={counts['pass_equal']}",
            f"unknown_equal={counts['unknown_equal']}"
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
    print("term minimum state")

    for name, (number, state) in minimum.items():
        print(name, number, state)

    print()
    print("difference states strict K M E pass_equal unknown_equal")

    for distance, row in sorted(differences.items()):
        print(
            distance,
            row["states"],
            row["strict"],
            row["known_better"],
            row["miss_better"],
            row["explore_better"],
            row["pass_equal"],
            row["unknown_equal"]
        )

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)