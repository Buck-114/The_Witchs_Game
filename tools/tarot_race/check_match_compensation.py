#====================永久疲倦直接配对补偿====================
#研究探索成功的额外收益能否被探索失败的损失统一抵消
from collections import Counter, defaultdict
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.solve_counts import action_values, settle


#====================动作分支====================
#计算直接配对、两种探索成功及所有合法失配分支的价值
def branch_values(pairs, singles, hidden, own, opponent):
    match = settle(pairs-1, singles, hidden, own-1, opponent)

    known = match
    if singles:
        known = settle(pairs, singles-1, hidden, own-1, opponent)

    success = settle(pairs, singles, hidden-1, own-1, opponent)

    failures = {}
    failures["M"] = settle(pairs, singles+1, hidden-1, own, opponent)

    if pairs+singles >= 2:
        failures["P"] = settle(pairs, singles, hidden, own, opponent)

    if singles:
        failures["B"] = settle(pairs+1, singles, hidden-1, own, opponent)

    if hidden > 1:
        failures["C"] = settle(pairs, singles+2, hidden-2, own, opponent)

    return match, known, success, failures


#====================补偿比例====================
#记录收益相对于损失的最大比例及对应局面
def record_ratio(maximum, name, gain, loss, state):
    if loss <= 0:
        return

    ratio = gain/loss

    if name not in maximum or ratio > maximum[name][0]:
        maximum[name] = (ratio, state)


#====================统一补偿验证====================
#仅研究存在现成配对的非确定胜负区域
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    maximum = {}
    best_failures = Counter()
    signs = Counter()
    differences = defaultdict(Counter)

    #记录候选不等式的错误次数及首个反例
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

                        row = differences[own-opponent]
                        row["states"] += 1

                        match, known, success, failures = branch_values(*state)

                        #====================得分收益====================
                        known_difference = known-match
                        success_difference = success-match

                        known_gain = max(Fraction(0), known_difference)
                        success_gain = max(Fraction(0), success_difference)

                        if known_gain:
                            counts["known"] += 1

                        if success_gain:
                            counts["success"] += 1

                        if known_gain and success_gain:
                            counts["both"] += 1

                        if singles:
                            signs[known_difference > 0, success_difference > 0] += 1

                            check(
                                "same_sign",
                                known_difference*success_difference >= 0,
                                state,
                                known_difference*success_difference
                            )

                            check(
                                "gain_order",
                                known_gain <= success_gain,
                                state,
                                known_gain-success_gain
                            )

                        #====================失分代价====================
                        losses = {
                            name: match-number
                            for name, number in failures.items()
                        }

                        minimum_loss = min(losses.values())

                        check("positive_loss", minimum_loss > 0, state, minimum_loss)

                        best = "".join(sorted(
                            name
                            for name, loss in losses.items()
                            if loss == minimum_loss
                        ))

                        best_failures[best] += 1

                        for first in losses:
                            for second in losses:
                                if first >= second:
                                    continue

                                difference = losses[first]-losses[second]

                                check(
                                    f"{first}_le_{second}",
                                    difference <= 0,
                                    state,
                                    difference
                                )

                                check(
                                    f"{first}_ge_{second}",
                                    difference >= 0,
                                    state,
                                    difference
                                )

                        #====================确定失配补偿====================
                        known_total = singles*known_gain
                        miss_total = 2*hidden*losses["M"]
                        minimum_total = 2*hidden*minimum_loss

                        check(
                            "miss_exact",
                            known_total < miss_total,
                            state,
                            miss_total-known_total
                        )

                        check(
                            "miss_minimum",
                            known_total < minimum_total,
                            state,
                            minimum_total-known_total
                        )

                        record_ratio(
                            maximum, "miss_exact",
                            known_total, miss_total, state
                        )

                        record_ratio(
                            maximum, "miss_minimum",
                            known_total, minimum_total, state
                        )

                        #====================连续探索补偿====================
                        hit_loss = losses.get("B", Fraction(0))
                        fresh_loss = losses.get("C", Fraction(0))

                        known_cost = singles*remaining*known_gain
                        success_cost = 2*hidden*success_gain
                        total_gain = known_cost+success_cost

                        hit_total = 2*hidden*singles*hit_loss
                        fresh_total = 4*hidden*(hidden-1)*fresh_loss
                        total_loss = hit_total+fresh_total

                        common_loss = 2*hidden*(unknown-2)*minimum_loss

                        check(
                            "explore_positive_part",
                            total_gain < total_loss,
                            state,
                            total_loss-total_gain
                        )

                        check(
                            "explore_minimum",
                            total_gain < common_loss,
                            state,
                            common_loss-total_gain
                        )

                        if total_gain >= common_loss:
                            counts["minimum_errors"] += 1
                            row["minimum_errors"] += 1

                        if total_gain >= total_loss:
                            counts["positive_errors"] += 1
                            row["positive_errors"] += 1

                        record_ratio(
                            maximum, "explore_positive_part",
                            total_gain, total_loss, state
                        )

                        record_ratio(
                            maximum, "explore_minimum",
                            total_gain, common_loss, state
                        )

                        #====================分别补偿====================
                        if singles:
                            check(
                                "known_hit",
                                known_cost <= hit_total,
                                state,
                                hit_total-known_cost
                            )

                            record_ratio(
                                maximum, "known_hit",
                                known_cost, hit_total, state
                            )

                        if hidden > 1:
                            check(
                                "success_fresh",
                                success_cost <= fresh_total,
                                state,
                                fresh_total-success_cost
                            )

                            record_ratio(
                                maximum, "success_fresh",
                                success_cost, fresh_total, state
                            )

                        #====================仅使用探索失败的最小代价====================
                        explore_losses = [
                            loss
                            for name, loss in losses.items()
                            if name in ("B", "C")
                        ]

                        explore_loss = min(explore_losses)
                        explore_total = 2*hidden*(unknown-2)*explore_loss

                        check(
                            "explore_local",
                            total_gain < explore_total,
                            state,
                            explore_total-total_gain
                        )

                        record_ratio(
                            maximum, "explore_local",
                            total_gain, explore_total, state
                        )

                        #====================精确动作对拍====================
                        signed_gain = (
                            singles*remaining*known_difference
                            +2*hidden*success_difference
                        )

                        signed_miss = (
                            miss_total
                            -singles*known_difference
                        )

                        signed_explore = (
                            total_loss-signed_gain
                        )/remaining

                        actions = action_values(*state)
                        exact = unknown*(match-actions["U"])

                        check(
                            "identity",
                            min(signed_miss, signed_explore) == exact,
                            state,
                            exact
                        )

                        check("strict", exact > 0, state, exact)

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"known={counts['known']}",
            f"success={counts['success']}",
            f"both={counts['both']}",
            f"minimum_errors={counts['minimum_errors']}",
            f"positive_errors={counts['positive_errors']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("best_failures")
    print(dict(best_failures))

    print()
    print("known_better success_better states")

    for condition, count in sorted(signs.items()):
        print(*condition, count)

    print()
    print("comparison maximum decimal state")

    for name, (ratio, state) in maximum.items():
        print(name, ratio, float(ratio), state)

    print()
    print("difference states minimum_errors positive_errors")

    for distance, row in sorted(differences.items()):
        print(
            distance,
            row["states"],
            row["minimum_errors"],
            row["positive_errors"]
        )

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)