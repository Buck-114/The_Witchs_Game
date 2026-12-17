#====================反向配对动作研究====================
#比较先翻确定位置和先翻不确定位置的价值差异。
from collections import Counter
from fractions import Fraction

from tools.tarot_race.solve_permanent import (
    DD2, CD1,
    generate_components, valid_components, generate_scores,
    transitions, action_values, exact_value,
    guaranteed_values, stable_pairs
)


DD2_END = ("D", "DD", 2)
UD1_END = ("D", "UD", 1)
UNKNOWN = ("U",)


#====================反例输出====================
#限制每类异常的输出数量
def record(counts, name, components, own, opponent, *details):
    if counts[name] < 10:
        print(
            name,
            components,
            own,
            opponent,
            *details,
            flush = True
        )

    counts[name] += 1


#====================DD2第二张分析====================
#按照后继是否得分查找唯一可以配对的第二张动作
def match_action(half):
    result = []

    for action, outcomes in transitions(half).items():
        if any(score for child, score, probability in outcomes):
            result.append(action)

    if len(result) != 1:
        raise ValueError(f"配对动作数量异常 {half} {result}")

    return result[0]


#分别计算尝试配对成功和失败的条件价值
def match_details(half, own, opponent, action):
    success = Fraction(0)
    failure = Fraction(0)
    success_rate = Fraction(0)
    failure_rate = Fraction(0)

    for child, score, probability in transitions(half)[action]:
        if score >= own:
            value = Fraction(1)
        else:
            value = 1-exact_value(child, opponent, own-score)

        if score:
            success += probability*value
            success_rate += probability
        else:
            failure += probability*value
            failure_rate += probability

    assert success_rate == Fraction(1, 2)
    assert failure_rate == Fraction(1, 2)

    return success/success_rate, failure/failure_rate


#====================DD2反向动作====================
#检查反向动作上下界, 分析额外价值来自失配还是其他动作
def check_dd2(components, own, opponent, values, guaranteed, counts):
    direct = guaranteed[DD2]
    reverse = values[DD2_END]
    forward = values[DD2]

    counts["dd2"] += 1

    if reverse > forward:
        record(
            counts, "dd2_better",
            components, own, opponent,
            reverse, forward
        )

    if reverse < direct/2:
        record(
            counts, "dd2_lower_errors",
            components, own, opponent,
            reverse, direct
        )

    if direct != forward:
        record(
            counts, "dd2_second_errors",
            components, own, opponent,
            direct, forward
        )

    if reverse == direct/2:
        counts["dd2_half"] += 1
        return

    counts["dd2_extra"] += 1

    outcomes = transitions(components)[DD2_END]

    assert len(outcomes) == 1

    half = outcomes[0][0]
    second_values = action_values(half, own, opponent)
    action = match_action(half)

    success, failure = match_details(
        half, own, opponent, action
    )

    attempt = second_values[action]

    alternative = max(
        (
            value for second, value in second_values.items()
            if second != action
        ),
        default = Fraction(0)
    )

    assert success == direct
    assert attempt == (success+failure)/2
    assert reverse == max(attempt, alternative)

    if failure > 0:
        counts["positive_failure"] += 1

    if alternative > attempt:
        counts["prefer_alternative"] += 1

    if own < opponent:
        stage = "领先"
    elif own == opponent:
        stage = "持平"
    else:
        stage = "落后"

    counts[stage+"extra"] += 1

    if own > opponent:
        pairs = stable_pairs(components)
        distance = 2*opponent-pairs

        if distance > 0:
            record(
                counts, "behind_extra",
                components, own, opponent,
                "K", pairs,
                "h", distance,
                "success", success,
                "failure", failure,
                "attempt", attempt,
                "alternative", alternative,
                "reverse", reverse
            )


#====================UD1反向动作====================
#当全部未知位置均属于UD1时, 比较两种选牌顺序
def check_ud1(components, own, opponent, values, guaranteed, counts):
    unknown = components.count(("UD", 1))

    direct = guaranteed[UNKNOWN]
    reverse = values[UD1_END]
    forward = values[UNKNOWN]

    counts["ud1"] += 1

    if reverse > forward:
        record(
            counts, "ud1_better",
            components, own, opponent,
            reverse, forward
        )

    if reverse < direct/unknown:
        record(
            counts, "ud1_lower_errors",
            components, own, opponent,
            reverse, direct, unknown
        )

    if direct != forward:
        record(
            counts, "ud1_second_errors",
            components, own, opponent,
            direct, forward
        )

    if reverse == direct/unknown:
        counts["ud1_exact"] += 1
    else:
        counts["ud1_extra"] += 1

    pairs = stable_pairs(components)

    if own > opponent and pairs == 2*opponent-1:
        counts["ud1_critical"] += 1

        if reverse != direct/unknown:
            record(
                counts, "ud1_critical_errors",
                components, own, opponent,
                reverse, direct, unknown
            )


#====================指定规模验证====================
#只枚举存在对应反向配对动作的分量组合
def verify(size):
    counts = Counter()

    for components in generate_components(size):
        if not valid_components(components):
            continue

        unknown = sum(kind.count("U") for kind, length in components)
        singles = components.count(("UD", 1))

        has_dd2 = ("DD", 2) in components
        has_ud1 = unknown > 0 and unknown == singles

        if not has_dd2 and not has_ud1:
            continue

        for own, opponent in generate_scores(size):
            values = action_values(components, own, opponent)
            guaranteed = guaranteed_values(components, own, opponent)

            if has_dd2:
                check_dd2(
                    components, own, opponent,
                    values, guaranteed, counts
                )

            if has_ud1:
                check_ud1(
                    components, own, opponent,
                    values, guaranteed, counts
                )

    print(f"n={size}", flush = True)

    print(
        {
            name: counts[name]
            for name in (
                "dd2", "dd2_half", "dd2_extra",
                "positive_failure", "prefer_alternative",
                "领先extra", "持平extra", "落后extra"
            )
        },
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "ud1", "ud1_exact", "ud1_extra",
                "ud1_critical"
            )
        },
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "dd2_better",
                "dd2_lower_errors",
                "dd2_second_errors",
                "ud1_better",
                "ud1_lower_errors",
                "ud1_second_errors",
                "ud1_critical_errors"
            )
        },
        flush = True
    )


#====================运行入口====================
if __name__ == "__main__":
    for size in range(2, 11):
        verify(size)