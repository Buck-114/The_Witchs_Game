#====================永久疲倦临界状态====================
#研究落后状态下稳定资源距离必败边界的差距。
from collections import Counter
from fractions import Fraction

from tools.tarot_race.solve_permanent import (
    DD1, DD2, CD1,
    generate_components, valid_components, generate_scores,
    transitions, exact_value, action_values,
    guaranteed_values, stable_pairs
)


DD2_END = ("D", "DD", 2)
UD1_END = ("D", "UD", 1)
UNKNOWN = ("U",)


#====================反例记录====================
#每种错误只输出当前规模下的首个反例
def record_error(counts, name, components, own, opponent, actual, expected):
    if counts[name] == 0:
        print(
            name,
            components,
            own,
            opponent,
            actual,
            expected,
            flush = True
        )

    counts[name] += 1


#====================临界动作价值====================
#保底动作直接配对, 反向配对按成功概率折算价值
def predicted_value(components, action, guaranteed):
    if action in guaranteed:
        return guaranteed[action]

    if action == DD2_END:
        return guaranteed[DD2]/2

    if action == UD1_END and UNKNOWN in guaranteed:
        unknown = components.count(("UD", 1))
        return guaranteed[UNKNOWN]/unknown

    return Fraction(0)


#检查临界状态下每个第一张动作的完整价值
def check_first(components, own, opponent, counts):
    values = action_values(components, own, opponent)
    guaranteed = guaranteed_values(components, own, opponent)

    best = max(values.values())
    direct = max(guaranteed.values())

    counts["critical"] += 1

    if best > 0:
        counts["positive"] += 1

    if len(guaranteed) == 1:
        counts["unique"] += 1

    if best != direct:
        record_error(
            counts, "guaranteed_errors",
            components, own, opponent, direct, best
        )

    for action, actual in values.items():
        expected = predicted_value(components, action, guaranteed)

        counts["actions"] += 1

        if actual != expected:
            record_error(
                counts, "action_errors",
                components, own, opponent,
                (action, actual), expected
            )

    if DD2_END in values:
        counts["dd2"] += 1

        if values[DD2_END] != values[DD2]/2:
            record_error(
                counts, "dd2_errors",
                components, own, opponent,
                values[DD2_END], values[DD2]/2
            )


#====================临界后继检查====================
#失配或未减少稳定资源时, 对手应当处于确定必胜状态
def check_outcomes(components, own, opponent, counts):
    before = stable_pairs(components)

    halves = {
        child
        for outcomes in transitions(components).values()
        for child, score, probability in outcomes
    }

    for half in halves:
        for second, outcomes in transitions(half).items():
            for child, score, probability in outcomes:
                after = stable_pairs(child)

                if score == 1 and after == before-1:
                    continue

                counts["losing_outcomes"] += 1

                value = exact_value(child, opponent, own-score)

                if value != 1:
                    record_error(
                        counts, "outcome_errors",
                        components, own, opponent,
                        (half, second, child, value), 1
                    )


#====================边界距离研究====================
#统计不同稳定资源缺口下的保底配对性质
def check_distance(components, own, opponent, pairs, statistics):
    if own <= opponent or pairs == 0:
        return

    distance = 2*opponent-pairs

    if distance <= 0:
        return

    values = action_values(components, own, opponent)
    guaranteed = guaranteed_values(components, own, opponent)

    best = max(values.values())
    direct = max(guaranteed.values())

    statistics[(distance, "states")] += 1

    if best > 0:
        statistics[(distance, "positive")] += 1

    if direct < best:
        statistics[(distance, "errors")] += 1

    if DD2_END in values:
        statistics[(distance, "dd2")] += 1

        if values[DD2_END] != values[DD2]/2:
            statistics[(distance, "different")] += 1

        if values[DD2_END] > values[DD2]:
            statistics[(distance, "better")] += 1


#====================指定规模验证====================
#临界定理与其他距离的推广猜想分开统计
def verify(size, statistics):
    counts = Counter()

    for components in generate_components(size):
        if not valid_components(components):
            continue

        pairs = stable_pairs(components)

        if pairs == 0:
            continue

        for own, opponent in generate_scores(size):
            if own <= opponent:
                continue

            check_distance(
                components, own, opponent,
                pairs, statistics
            )

            if pairs != 2*opponent-1:
                continue

            check_first(components, own, opponent, counts)
            check_outcomes(components, own, opponent, counts)

    print(
        f"n={size} "
        f"critical={counts['critical']} "
        f"positive={counts['positive']} "
        f"unique={counts['unique']} "
        f"actions={counts['actions']} "
        f"dd2={counts['dd2']} "
        f"losing_outcomes={counts['losing_outcomes']}",
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "guaranteed_errors",
                "action_errors",
                "dd2_errors",
                "outcome_errors"
            )
        },
        flush = True
    )


#====================统计输出====================
#比较不同距离下的动作价值关系
def print_statistics(statistics):
    distances = sorted({
        distance for distance, name in statistics
    })

    print("distance states positive errors dd2 different better")

    for distance in distances:
        print(
            distance,
            statistics[(distance, "states")],
            statistics[(distance, "positive")],
            statistics[(distance, "errors")],
            statistics[(distance, "dd2")],
            statistics[(distance, "different")],
            statistics[(distance, "better")]
        )


#====================运行入口====================
if __name__ == "__main__":
    statistics = Counter()

    for size in range(2, 11):
        verify(size, statistics)

    print_statistics(statistics)