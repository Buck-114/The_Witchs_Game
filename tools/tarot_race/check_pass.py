#====================永久疲倦主动失配研究====================
#检查第二张确定失配动作等价性, 收集必须主动失配的局面。
from collections import Counter

from tools.tarot_race.solve_permanent import (
    CD1,
    generate_components, valid_components, generate_scores,
    transitions, action_values, exact_value,
    guaranteed_values, stable_pairs
)


#====================分量分类====================
#判断是否只包含UD1和UU1
def pure_unknown(components):
    return all(
        part in (("UD", 1), ("UU", 1))
        for part in components
    )


#生成简洁的分量名称
def component_name(components):
    counts = Counter(components)
    names = []

    for (kind, length), count in sorted(counts.items()):
        name = f"{kind}{length}"

        if count > 1:
            name += f"*{count}"

        names.append(name)

    return " ".join(names)


#====================第二张动作检查====================
#检查不同确定失配动作是否产生相同的完整后继概率分布
def check_second(components, seen, counts):
    for outcomes in transitions(components).values():
        for half, score, probability in outcomes:
            if half in seen:
                continue

            seen.add(half)

            misses = {
                action: outcomes
                for action, outcomes in transitions(half).items()
                if action[0] == "D" and action != CD1
            }

            if len(misses) < 2:
                continue

            counts["second"] += 1

            distributions = {
                frozenset(outcomes)
                for outcomes in misses.values()
            }

            if len(distributions) != 1:
                if counts["second_errors"] == 0:
                    print("second_errors", half, misses)

                counts["second_errors"] += 1


#====================确定失配价值====================
#提取任意一组合法的D+D失配动作
def pass_value(components, own, opponent):
    for first, outcomes in transitions(components).items():
        if first[0] != "D":
            continue

        half = outcomes[0][0]

        for second in transitions(half):
            if second[0] != "D" or second == CD1:
                continue

            return action_values(half, own, opponent)[second]

    return None


#提取直接完成DD1的价值
def match_value(components, own, opponent):
    action = ("D", "DD", 1)

    if action not in transitions(components):
        return None

    half = transitions(components)[action][0][0]

    return action_values(half, own, opponent)[CD1]


#====================主动失配检查====================
#比较主动失配与所有不确定位置首选动作及直接配对
def check_pass(components, own, opponent, counts, examples):
    skip = pass_value(components, own, opponent)

    if skip is None:
        return

    counts["pass_states"] += 1

    values = action_values(components, own, opponent)
    best = exact_value(components, own, opponent)
    match = match_value(components, own, opponent)

    alternatives = [
        value
        for action, value in values.items()
        if action[0] != "D"
    ]

    if match is not None:
        alternatives.append(match)

    alternative = max(alternatives, default = None)

    if alternative is not None:
        assert max(skip, alternative) == best
    else:
        assert skip == best

    pairs = stable_pairs(components)
    pure = pure_unknown(components)

    if pure:
        counts["pure"] += 1

    if pairs > 0:
        counts["stable"] += 1

        guaranteed = guaranteed_values(
            components, own, opponent
        )

        if skip > max(guaranteed.values()):
            if counts["pass_better_guaranteed"] == 0:
                print(
                    "pass_better_guaranteed",
                    components, own, opponent,
                    skip, guaranteed
                )

            counts["pass_better_guaranteed"] += 1

    if skip != best:
        return

    counts["optimal"] += 1

    if alternative is not None and skip <= alternative:
        return

    counts["required"] += 1

    if pure:
        counts["required_pure"] += 1

    if pairs > 0:
        counts["required_stable"] += 1

    if any(kind == "DD" for kind, length in components):
        counts["required_dd"] += 1

    if any(kind == "O" for kind, length in components):
        counts["required_loop"] += 1

    if own < opponent:
        counts["required_ahead"] += 1
    elif own == opponent:
        counts["required_equal"] += 1
    else:
        counts["required_behind"] += 1

    size = sum(length for kind, length in components)
    extra = size-own-opponent

    examples.append((
        size,
        components,
        own,
        opponent,
        extra,
        pairs,
        skip,
        alternative
    ))


#====================指定规模验证====================
#分量转移只检查一次, 动作价值枚举全部合法目标距离
def verify(size, examples):
    counts = Counter()
    seen = set()

    for components in generate_components(size):
        if not valid_components(components):
            continue

        check_second(components, seen, counts)

        for own, opponent in generate_scores(size):
            check_pass(
                components,
                own,
                opponent,
                counts,
                examples
            )

    print(
        f"n={size} "
        f"second={counts['second']} "
        f"second_errors={counts['second_errors']} "
        f"pass={counts['pass_states']} "
        f"optimal={counts['optimal']} "
        f"required={counts['required']}",
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "pure",
                "stable",
                "required_pure",
                "required_stable",
                "required_dd",
                "required_loop",
                "pass_better_guaranteed"
            )
        },
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "required_ahead",
                "required_equal",
                "required_behind"
            )
        },
        flush = True
    )


#====================反例输出====================
#完整输出所有必须主动失配的标准状态
def print_examples(examples):
    print()
    print("size components own opponent extra K PASS alternative")

    for size, components, own, opponent, extra, pairs, skip, alternative in examples:
        print(
            size,
            component_name(components),
            own,
            opponent,
            extra,
            pairs,
            skip,
            alternative
        )

    print()
    print("total", len(examples))


#====================运行入口====================
if __name__ == "__main__":
    examples = []

    for size in range(2, 11):
        verify(size, examples)

    print_examples(examples)