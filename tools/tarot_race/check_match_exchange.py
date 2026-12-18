#====================永久疲倦直接配对交换====================
#将直接配对后的启示与第一张探索使用同一随机事件进行分解
from collections import Counter
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.check_match_compensation import branch_values
from tools.tarot_race.solve_counts import action_values, known_first, settle, value


#====================启示分支====================
#直接配对后分别考虑启示命中已有单牌与新牌面
def reveal_values(pairs, singles, hidden, own, opponent):
    known = Fraction(0)

    if singles:
        known = 1-value(pairs, singles-1, hidden, opponent, own-1)

    fresh = 1-value(pairs-1, singles+1, hidden-1, opponent, own-1)

    return known, fresh


#====================比例记录====================
#保留每种补偿比例的最大值及对应局面
def record_ratio(maximum, name, gain, loss, state):
    if loss <= 0:
        return

    ratio = gain/loss

    if name not in maximum or ratio > maximum[name][0]:
        maximum[name] = (ratio, state)


#====================交换性质验证====================
#比较相同随机分支下直接配对与探索的价值
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}
    maximum = {}

    #记录候选不等式与首个反例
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
                remaining = unknown-1

                if unknown <= 2:
                    continue

                for own in range(1, size):
                    for opponent in range(1, size-own+1):
                        state = (pairs, singles, hidden, own, opponent)

                        if boundary_value(*state) is not None:
                            continue

                        counts["states"] += 1

                        #====================动作价值====================
                        match, known, success, failures = branch_values(*state)

                        miss = failures["M"]
                        hit = failures.get("B", Fraction(0))
                        fresh = failures.get("C", Fraction(0))

                        explore = (
                            success+singles*hit+2*(hidden-1)*fresh
                        )/remaining

                        reveal_known, reveal_fresh = reveal_values(*state)

                        #====================启示恒等式====================
                        reconstructed = (
                            singles*reveal_known+2*hidden*reveal_fresh
                        )/unknown

                        check(
                            "reveal_identity",
                            reconstructed == match,
                            state,
                            reconstructed-match
                        )

                        known_difference = Fraction(0)

                        if singles:
                            counts["known"] += 1
                            known_difference = reveal_known-known

                            check(
                                "known_exchange",
                                known_difference >= 0,
                                state,
                                known_difference
                            )

                            if known_difference < 0:
                                counts["known_negative"] += 1

                        miss_difference = reveal_fresh-miss
                        explore_difference = reveal_fresh-explore

                        check("miss_exchange", miss_difference >= 0, state, miss_difference)
                        check("explore_exchange", explore_difference >= 0, state, explore_difference)

                        if miss_difference < 0:
                            counts["miss_negative"] += 1

                        if explore_difference < 0:
                            counts["explore_negative"] += 1

                        #====================交换后的加权差分====================
                        known_term = singles*known_difference
                        miss_term = 2*hidden*miss_difference
                        explore_term = 2*hidden*explore_difference

                        fixed_miss = known_term+miss_term
                        fixed_explore = known_term+explore_term

                        actions = action_values(*state)
                        exact = unknown*(match-actions["U"])

                        check(
                            "exchange_identity",
                            min(fixed_miss, fixed_explore) == exact,
                            state,
                            exact
                        )

                        check("fixed_miss", fixed_miss > 0, state, fixed_miss)
                        check("fixed_explore", fixed_explore > 0, state, fixed_explore)

                        #====================已知牌动作顺序交换====================
                        if singles:
                            other = settle(pairs+1, singles-1, hidden, own, opponent)

                            known_first_value = (
                                known+(singles-1)*other+2*hidden*miss
                            )/unknown

                            unknown_first_value = (
                                singles*known+2*hidden*miss
                            )/unknown

                            order_difference = unknown_first_value-known_first_value

                            check(
                                "order_identity",
                                unknown*order_difference == (singles-1)*(known-other),
                                state,
                                order_difference
                            )

                            check(
                                "order_bound",
                                order_difference >= 0,
                                state,
                                order_difference
                            )

                            check(
                                "known_action",
                                known == known_first(*state),
                                state,
                                known-other
                            )

                        #====================统一二分之一补偿====================
                        known_gain = max(Fraction(0), known-match)
                        success_gain = max(Fraction(0), success-match)

                        miss_gain = singles*known_gain
                        miss_loss = 2*hidden*(match-miss)

                        explore_gain = (
                            singles*remaining*known_gain
                            +2*hidden*success_gain
                        )

                        explore_loss = Fraction(0)

                        if singles:
                            explore_loss += 2*hidden*singles*(match-hit)

                        if hidden > 1:
                            explore_loss += 4*hidden*(hidden-1)*(match-fresh)

                        check(
                            "half_miss",
                            2*miss_gain <= miss_loss,
                            state,
                            miss_loss-2*miss_gain
                        )

                        check(
                            "half_explore",
                            2*explore_gain <= explore_loss,
                            state,
                            explore_loss-2*explore_gain
                        )

                        record_ratio(maximum, "miss", miss_gain, miss_loss, state)
                        record_ratio(maximum, "explore", explore_gain, explore_loss, state)

                        #====================交换补偿比例====================
                        if known_term < 0:
                            record_ratio(maximum, "exchange_miss", -known_term, miss_term, state)
                            record_ratio(maximum, "exchange_explore", -known_term, explore_term, state)

                            check(
                                "exchange_half_miss",
                                -2*known_term <= miss_term,
                                state,
                                miss_term+2*known_term
                            )

                            check(
                                "exchange_half_explore",
                                -2*known_term <= explore_term,
                                state,
                                explore_term+2*known_term
                            )

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"known={counts['known']}",
            f"known_negative={counts['known_negative']}",
            f"miss_negative={counts['miss_negative']}",
            f"explore_negative={counts['explore_negative']}"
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
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)