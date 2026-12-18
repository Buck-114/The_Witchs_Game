#====================永久疲倦单DD统一比较====================
#将直接配对、确定失配与两种探索策略按第一次未知位置揭示进行分解
from collections import Counter, defaultdict
from fractions import Fraction

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.check_match_compensation import branch_values
from tools.tarot_race.solve_counts import action_values, settle, value


#====================启示后价值====================
#分别计算直接配对与确定失配后, 两种启示结果的条件价值
def reveal_values(singles, hidden, own, opponent):
    match_known = Fraction(0)
    pass_known = Fraction(0)

    if singles:
        match_known = 1-value(
            1, singles-1, hidden, opponent, own-1
        )

        pass_known = 1-value(
            2, singles-1, hidden, opponent, own
        )

    match_fresh = 1-value(
        0, singles+1, hidden-1, opponent, own-1
    )

    pass_fresh = 1-value(
        1, singles+1, hidden-1, opponent, own
    )

    return match_known, match_fresh, pass_known, pass_fresh


#====================基础差分====================
#比较直接获得一分并增加对方目标距离与正常行动的价值
def score_margin(pairs, singles, hidden, own, opponent):
    scored = settle(pairs, singles, hidden, own-1, opponent+1)
    current = value(pairs, singles, hidden, own, opponent)

    return scored-current


#====================极值统计====================
#记录最大补偿比例与对应局面
def record_ratio(maximum, name, gain, loss, state):
    if loss <= 0:
        return

    ratio = gain/loss

    if name not in maximum or ratio > maximum[name][0]:
        maximum[name] = (ratio, state)


#记录最小价值差与对应局面
def record_minimum(minimum, name, number, state):
    if name not in minimum or number < minimum[name][0]:
        minimum[name] = (number, state)


#====================统一补偿验证====================
#重点检查所有非确定单DD局面
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    maximum = {}
    minimum = {}
    combinations = Counter()
    differences = defaultdict(Counter)

    #记录每条候选性质的首个反例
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

            if unknown <= 3:
                continue

            for own in range(2, size):
                for opponent in range(1, size-own+1):
                    state = (1, singles, hidden, own, opponent)

                    revealed = reveal_values(
                        singles, hidden, own, opponent
                    )

                    match_known, match_fresh, pass_known, pass_fresh = revealed

                    #====================PASS归纳关系====================
                    if singles:
                        reduced_known = 1-settle(
                            1, singles-1, hidden, opponent-1, own
                        )

                        check(
                            "pass_known_identity",
                            pass_known == reduced_known,
                            state,
                            pass_known-reduced_known
                        )

                    reduced_fresh = 1-settle(
                        0, singles+1, hidden-1, opponent-1, own
                    )

                    check(
                        "pass_fresh_identity",
                        pass_fresh == reduced_fresh,
                        state,
                        pass_fresh-reduced_fresh
                    )

                    #====================无DD基础差分====================
                    margin = score_margin(
                        0, singles+1, hidden-1, opponent, own-1
                    )

                    counts["margin"] += 1

                    check(
                        "margin_identity",
                        margin == match_fresh-pass_fresh,
                        state,
                        margin-(match_fresh-pass_fresh)
                    )

                    check(
                        "margin_positive",
                        margin >= 0,
                        state,
                        margin
                    )

                    if boundary_value(*state) is not None:
                        continue

                    counts["states"] += 1
                    row = differences[own-opponent]
                    row["states"] += 1

                    #====================动作价值====================
                    match, known, success, failures = branch_values(*state)

                    passed = settle(1, singles, hidden, own, opponent)

                    miss = failures["M"]
                    hit = failures.get("B", Fraction(0))
                    fresh = failures.get("C", Fraction(0))

                    explore = (
                        success+singles*hit+2*(hidden-1)*fresh
                    )/remaining

                    #====================启示分解恒等式====================
                    reconstructed_match = (
                        singles*match_known+2*hidden*match_fresh
                    )/unknown

                    reconstructed_pass = (
                        singles*pass_known+2*hidden*pass_fresh
                    )/unknown

                    check(
                        "match_identity",
                        match == reconstructed_match,
                        state,
                        match-reconstructed_match
                    )

                    check(
                        "pass_identity",
                        passed == reconstructed_pass,
                        state,
                        passed-reconstructed_pass
                    )

                    #====================已有单牌最大收益====================
                    known_options = {"Q": match_known}

                    if singles:
                        known_options["P"] = pass_known
                        known_options["K"] = known

                    best_known = max(known_options.values())
                    known_gain = best_known-match_known

                    #====================新牌面最小损失====================
                    fresh_options = {
                        "P": pass_fresh,
                        "M": miss,
                        "E": explore
                    }

                    best_fresh = max(fresh_options.values())
                    fresh_loss = match_fresh-best_fresh

                    known_names = "".join(
                        name
                        for name, number in known_options.items()
                        if number == best_known
                    )

                    fresh_names = "".join(
                        name
                        for name, number in fresh_options.items()
                        if number == best_fresh
                    )

                    combinations[known_names, fresh_names] += 1

                    #====================统一补偿====================
                    gain = singles*known_gain
                    loss = 2*hidden*fresh_loss
                    difference = loss-gain

                    check("fresh_positive", fresh_loss > 0, state, fresh_loss)
                    check("joint", difference > 0, state, difference)

                    record_minimum(minimum, "fresh_loss", fresh_loss, state)
                    record_minimum(minimum, "joint", difference, state)

                    record_ratio(maximum, "joint", gain, loss, state)

                    if gain > 0:
                        counts["gain"] += 1
                        row["gain"] += 1

                    if difference <= 0:
                        counts["joint_errors"] += 1
                        row["joint_errors"] += 1

                    for factor in (2, 3, 4):
                        check(
                            f"joint_{factor}",
                            factor*gain <= loss,
                            state,
                            loss-factor*gain
                        )

                    #====================六种交叉补偿====================
                    #允许已有单牌与新牌面分别采用不同策略
                    if singles:
                        for known_name in ("P", "K"):
                            current_gain = singles*max(
                                Fraction(0),
                                known_options[known_name]-match_known
                            )

                            for fresh_name, number in fresh_options.items():
                                current_loss = 2*hidden*(match_fresh-number)

                                name = f"{known_name}_{fresh_name}"

                                check(
                                    name,
                                    current_gain < current_loss,
                                    state,
                                    current_loss-current_gain
                                )

                                record_ratio(
                                    maximum,
                                    name,
                                    current_gain,
                                    current_loss,
                                    state
                                )

                    #====================最终对拍====================
                    actions = action_values(*state)

                    actual_best = max(passed, actions["U"])

                    upper = (
                        singles*best_known+2*hidden*best_fresh
                    )/unknown

                    check(
                        "upper_bound",
                        upper >= actual_best,
                        state,
                        upper-actual_best
                    )

                    check(
                        "upper_identity",
                        unknown*(match-upper) == difference,
                        state,
                        difference
                    )

                    check(
                        "strict",
                        match > actual_best,
                        state,
                        match-actual_best
                    )

                    if match > upper:
                        counts["strict_upper"] += 1
                        row["strict_upper"] += 1

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"margin={counts['margin']}",
            f"gain={counts['gain']}",
            f"strict_upper={counts['strict_upper']}",
            f"joint_errors={counts['joint_errors']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("combination states")

    for combination, count in sorted(combinations.items()):
        print(*combination, count)

    print()
    print("comparison maximum decimal state")

    for name, (ratio, state) in maximum.items():
        print(name, ratio, float(ratio), state)

    print()
    print("comparison minimum state")

    for name, (number, state) in minimum.items():
        print(name, number, state)

    print()
    print("difference states gain strict errors")

    for distance, row in sorted(differences.items()):
        print(
            distance,
            row["states"],
            row["gain"],
            row["strict_upper"],
            row["joint_errors"]
        )

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)