#====================永久疲倦选牌顺序研究====================
#检查确定位置后置定理, 研究主动失配是否需要保留。
from collections import Counter
from fractions import Fraction

from tools.tarot_race.solve_permanent import (
    CD1, DD1,
    generate_components, valid_components, generate_scores,
    transitions, exact_value, action_values, stable_pairs
)


#====================异常记录====================
#限制每类异常的输出数量
def record(counts, name, components, own, opponent, *details):
    if counts[name] < 5:
        print(
            name,
            components,
            own,
            opponent,
            *details,
            flush = True
        )

    counts[name] += 1


#====================确定位置动作====================
#第一张翻开D时不会产生随机结果
def determined_half(components, action):
    outcomes = transitions(components)[action]

    assert len(outcomes) == 1

    half, score, probability = outcomes[0]

    assert score == 0
    assert probability == 1

    return half


#提取两个确定位置产生的直接配对和主动失配价值
def determined_values(components, own, opponent, counts):
    matches = set()
    passes = set()

    for first in transitions(components):
        if first[0] != "D":
            continue

        half = determined_half(components, first)
        values = action_values(half, own, opponent)

        for second, value in values.items():
            if second[0] != "D":
                counts["removed"] += 1
                continue

            if second == CD1:
                matches.add(value)
            else:
                passes.add(value)

    assert len(matches) <= 1
    assert len(passes) <= 1

    match = next(iter(matches), None)
    skip = next(iter(passes), None)

    return match, skip


#====================动作压缩====================
#保留所有不确定位置首选动作, 合并确定位置之间的配对与失配
def check_order(components, own, opponent, counts):
    values = action_values(components, own, opponent)
    best = exact_value(components, own, opponent)

    assert best == max(values.values())

    match, skip = determined_values(
        components, own, opponent, counts
    )

    reduced = {
        action: value
        for action, value in values.items()
        if action[0] != "D"
    }

    if match is not None:
        reduced[("MATCH",)] = match

    without_pass = max(reduced.values(), default = None)

    if skip is not None:
        reduced[("PASS",)] = skip

    compressed = max(reduced.values())

    counts["states"] += 1
    counts["original_actions"] += len(values)
    counts["reduced_actions"] += len(reduced)

    if compressed != best:
        record(
            counts, "order_errors",
            components, own, opponent,
            best, compressed, values, reduced
        )

    if skip is None:
        return

    counts["pass_states"] += 1

    if skip > 0:
        counts["pass_positive"] += 1

    if skip == best:
        counts["pass_optimal"] += 1

    if without_pass is None or skip > without_pass:
        record(
            counts, "pass_required",
            components, own, opponent,
            skip, without_pass, values
        )

    if match is not None:
        counts["match_pass"] += 1

        if skip > match:
            record(
                counts, "pass_better_match",
                components, own, opponent,
                skip, match
            )

    if stable_pairs(components) > 0:
        counts["stable_pass"] += 1

        if skip == best and best > 0:
            counts["stable_pass_optimal"] += 1

    if own < opponent:
        stage = "领先"
    elif own == opponent:
        stage = "持平"
    else:
        stage = "落后"

    if skip == best and best > 0:
        counts[stage+"PASS"] += 1


#====================指定规模验证====================
#只检查至少存在一个确定位置的非平凡局面
def verify(size):
    counts = Counter()

    for components in generate_components(size):
        if not valid_components(components):
            continue

        if not any("D" in kind for kind, length in components):
            continue

        counts["boards"] += 1

        for own, opponent in generate_scores(size):
            check_order(
                components, own, opponent, counts
            )

    print(
        f"n={size} "
        f"boards={counts['boards']} "
        f"states={counts['states']} "
        f"original={counts['original_actions']} "
        f"reduced={counts['reduced_actions']} "
        f"removed={counts['removed']}",
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "order_errors",
                "pass_states",
                "pass_positive",
                "pass_optimal",
                "pass_required"
            )
        },
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "match_pass",
                "pass_better_match",
                "stable_pass",
                "stable_pass_optimal",
                "领先PASS",
                "持平PASS",
                "落后PASS"
            )
        },
        flush = True
    )


#====================运行入口====================
if __name__ == "__main__":
    for size in range(2, 11):
        verify(size)