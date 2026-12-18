#====================永久疲倦连续配对交换====================
#研究双方连续直接配对后, 两次提前启示对探索策略的影响
from collections import Counter
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.solve_counts import action_values, settle, value


#====================连续启示====================
#保留原有单牌与启示新增单牌的区别
def double_reveal(pairs, singles, hidden):
    unknown = singles+2*hidden
    denominator = unknown*(unknown-1)

    if singles >= 2:
        probability = Fraction(singles*(singles-1), denominator)
        yield "known_known", probability, (pairs, singles-2, hidden, singles-2)

    if singles:
        probability = Fraction(4*singles*hidden, denominator)
        yield "known_fresh", probability, (pairs-1, singles, hidden-1, singles-1)

    if hidden:
        probability = Fraction(2*hidden, denominator)
        yield "same_fresh", probability, (pairs-1, singles, hidden-1, singles)

    if hidden >= 2:
        probability = Fraction(4*hidden*(hidden-1), denominator)
        yield "different_fresh", probability, (pairs-2, singles+2, hidden-2, singles)


#====================原始探索策略====================
#命中已有单牌时直接配对, 翻出新牌面后分别确定失配或继续探索
def original_values(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden
    remaining = unknown-1

    known = Fraction(0)
    if singles:
        known = settle(pairs, singles-1, hidden, own-1, opponent)

    miss = settle(pairs, singles+1, hidden-1, own, opponent)

    explore = settle(pairs, singles, hidden-1, own-1, opponent)

    if singles:
        explore += singles*settle(
            pairs+1, singles, hidden-1, own, opponent
        )

    if hidden > 1:
        explore += 2*(hidden-1)*settle(
            pairs, singles+2, hidden-2, own, opponent
        )

    explore /= remaining

    fixed_miss = (singles*known+2*hidden*miss)/unknown
    fixed_explore = (singles*known+2*hidden*explore)/unknown

    return fixed_miss, fixed_explore


#====================提前启示后的探索====================
#第一张只在命中原有单牌时直接配对
#命中新增单牌时按原先未知牌面的策略继续操作
def delayed_values(pairs, singles, hidden, original, own, opponent):
    unknown = singles+2*hidden
    remaining = unknown-1
    added = singles-original

    fixed_miss = Fraction(0)
    fixed_explore = Fraction(0)

    #命中原有单牌
    if original:
        matched = settle(pairs, singles-1, hidden, own-1, opponent)

        fixed_miss += original*matched
        fixed_explore += original*matched

    #命中提前启示产生的单牌
    if added:
        missed = settle(pairs+1, singles-1, hidden, own, opponent)
        fixed_miss += added*missed

        explored = Fraction(0)

        if singles > 1:
            explored += (singles-1)*settle(
                pairs+2, singles-2, hidden, own, opponent
            )

        if hidden:
            explored += 2*hidden*settle(
                pairs+1, singles, hidden-1, own, opponent
            )

        fixed_explore += added*explored/remaining

    #命中尚未启示的新牌面
    if hidden:
        missed = settle(pairs, singles+1, hidden-1, own, opponent)
        fixed_miss += 2*hidden*missed

        explored = settle(pairs, singles, hidden-1, own-1, opponent)

        if singles:
            explored += singles*settle(
                pairs+1, singles, hidden-1, own, opponent
            )

        if hidden > 1:
            explored += 2*(hidden-1)*settle(
                pairs, singles+2, hidden-2, own, opponent
            )

        fixed_explore += 2*hidden*explored/remaining

    return fixed_miss/unknown, fixed_explore/unknown


#====================连续配对交换验证====================
#仅考虑至少存在两个DD且尚未确定胜负的局面
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    minimum = {}

    #记录候选性质的首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    #记录最小价值差
    def record(name, state, number):
        if name not in minimum or number < minimum[name][0]:
            minimum[name] = (number, state)

    for size in range(2, limit+1):
        counts = Counter()

        for pairs in range(2, size):
            for hidden in range(1, size-pairs+1):
                singles = size-pairs-hidden

                for own in range(1, size):
                    for opponent in range(1, size-own+1):
                        state = (pairs, singles, hidden, own, opponent)

                        if boundary_value(*state) is not None:
                            continue

                        counts["states"] += 1

                        actions = action_values(*state)
                        match = actions["MATCH"]
                        passed = actions["PASS"]

                        original_miss, original_explore = original_values(*state)

                        probability_sum = Fraction(0)

                        direct = Fraction(0)
                        delayed_miss = Fraction(0)
                        delayed_explore = Fraction(0)
                        delayed_pass = Fraction(0)

                        #====================枚举连续启示====================
                        for branch, probability, board in double_reveal(
                            pairs, singles, hidden
                        ):
                            current_pairs, current_singles, current_hidden, original = board

                            current = (
                                current_pairs,
                                current_singles,
                                current_hidden,
                                own-1,
                                opponent-1
                            )

                            counts["branches"] += 1
                            probability_sum += probability

                            optimal = value(*current)
                            direct += probability*optimal

                            check(
                                "deficit",
                                current_hidden-current_pairs == hidden-pairs,
                                state,
                                board
                            )

                            #====================延迟探索====================
                            missed, explored = delayed_values(
                                current_pairs,
                                current_singles,
                                current_hidden,
                                original,
                                own-1,
                                opponent-1
                            )

                            delayed_miss += probability*missed
                            delayed_explore += probability*explored

                            check(
                                "local_miss",
                                optimal >= missed,
                                (state, branch),
                                optimal-missed
                            )

                            check(
                                "local_explore",
                                optimal >= explored,
                                (state, branch),
                                optimal-explored
                            )

                            if optimal > missed:
                                counts["strict_miss"] += 1

                            if optimal > explored:
                                counts["strict_explore"] += 1

                            #====================延迟确定失配====================
                            delayed = settle(*current)
                            delayed_pass += probability*delayed

                            if current_pairs+current_singles >= 2:
                                check(
                                    "local_pass",
                                    optimal >= delayed,
                                    (state, branch),
                                    optimal-delayed
                                )
                            else:
                                counts["virtual_pass"] += 1

                                check(
                                    "virtual_pass",
                                    optimal >= delayed,
                                    (state, branch),
                                    optimal-delayed
                                )

                        #====================连续配对恒等式====================
                        check("probability", probability_sum == 1, state, probability_sum)
                        check("direct", direct == match, state, direct-match)

                        check(
                            "original",
                            max(original_miss, original_explore) == actions["U"],
                            state,
                            max(original_miss, original_explore)-actions["U"]
                        )

                        #====================交换前后价值====================
                        miss_difference = delayed_miss-original_miss
                        explore_difference = delayed_explore-original_explore
                        pass_difference = delayed_pass-passed

                        check("miss_identity", miss_difference == 0, state, miss_difference)
                        check("explore_identity", explore_difference == 0, state, explore_difference)
                        check("pass_identity", pass_difference == 0, state, pass_difference)

                        check("miss_bound", miss_difference >= 0, state, miss_difference)
                        check("explore_bound", explore_difference >= 0, state, explore_difference)
                        check("pass_bound", pass_difference >= 0, state, pass_difference)

                        record("miss", state, miss_difference)
                        record("explore", state, explore_difference)
                        record("pass", state, pass_difference)

                        if miss_difference > 0:
                            counts["miss_positive"] += 1

                        if explore_difference > 0:
                            counts["explore_positive"] += 1

                        #====================最终最优性====================
                        check(
                            "match",
                            match == max(actions.values()),
                            state,
                            match-max(actions.values())
                        )

                        check(
                            "strict",
                            match > max(passed, actions["U"]),
                            state,
                            match-max(passed, actions["U"])
                        )

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"branches={counts['branches']}",
            f"miss_positive={counts['miss_positive']}",
            f"explore_positive={counts['explore_positive']}",
            f"virtual_pass={counts['virtual_pass']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("comparison minimum state")

    for name, (number, state) in minimum.items():
        print(name, number, state)

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)