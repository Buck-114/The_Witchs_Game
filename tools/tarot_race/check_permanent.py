#====================永久疲倦结构检查====================
#复用精确价值函数, 检查稳定资源和确定得分动作的结构。
from collections import Counter
from fractions import Fraction

from tools.tarot_race.solve_permanent import (
    DD1, DD2, CD1,
    generate_components, valid_components, generate_scores,
    transitions, exact_value, action_values,
    guaranteed_values, guaranteed_value, stable_pairs
)


#====================稳定资源检查====================
#一次完整回合最多因成功配对损失一个稳定得分资源
def check_stability(components, counts):
    before = stable_pairs(components)

    if before == 0:
        return

    for first, first_outcomes in transitions(components).items():
        for half, _, first_probability in first_outcomes:
            for second, second_outcomes in transitions(half).items():
                for child, score, second_probability in second_outcomes:
                    after = stable_pairs(child)
                    counts["transitions"] += 1

                    if after >= before-score:
                        continue

                    if counts["stability_errors"] == 0:
                        print(
                            "stability_errors",
                            components, first, half, second,
                            child, score, before, after,
                            flush = True
                        )

                    counts["stability_errors"] += 1


#====================确定得分动作分类====================
#根据分量结构直接预测能够保证得分的第一张动作
def predicted_actions(components):
    result = set()

    if ("DD", 1) in components:
        result.add(DD1)

    if ("DD", 2) in components:
        result.add(DD2)

    unknown = sum(kind.count("U") for kind, length in components)
    singles = components.count(("UD", 1))

    if unknown and unknown == singles:
        result.add(("U",))

    return result


#通过第一张全部可能结果检查实际保底配对动作
def actual_actions(components):
    result = set()

    for action, outcomes in transitions(components).items():
        if all(("CD", 1) in child for child, score, probability in outcomes):
            result.add(action)

    return result


#比较纯结构判断与精确图给出的保证得分动作
def check_actions(components, counts):
    predicted = predicted_actions(components)
    actual = actual_actions(components)

    counts["action_boards"] += 1

    if predicted == actual:
        return

    if counts["action_errors"] < 10:
        print(
            "action_errors",
            components,
            "missing", actual-predicted,
            "extra", predicted-actual,
            flush = True
        )

    counts["action_errors"] += 1


#====================解析边界检查====================
#比较扩展稳定得分资源和完整精确价值
def check_boundary(components, own, opponent, counts):
    expected = guaranteed_value(components, own, opponent)

    if expected is None:
        return

    counts["boundary"] += 1

    best = exact_value(components, own, opponent)

    if expected == best:
        return

    if counts["boundary_errors"] == 0:
        print(
            "boundary_errors",
            components, own, opponent,
            expected, best,
            flush = True
        )

    counts["boundary_errors"] += 1


#====================配对优先级分类====================
#分别记录当前领先、持平和落后的严格动作优先级
def check_priority(components, own, opponent, counts, priority):
    if ("DD", 1) not in components or ("DD", 2) not in components:
        return

    guaranteed = guaranteed_values(components, own, opponent)

    first = guaranteed[DD1]
    second = guaranteed[DD2]

    if first == second:
        counts["equal"] += 1
        return

    if own < opponent:
        stage = "领先"
    elif own == opponent:
        stage = "持平"
    else:
        stage = "落后"

    preferred = "DD1" if first > second else "DD2"

    counts[stage+preferred] += 1

    size = sum(length for kind, length in components)
    extra = size-own-opponent
    difference = opponent-own

    priority[(difference, extra, preferred)] += 1


#====================指定规模验证====================
#分量性质只检查一次, 价值性质需要枚举目标分数
def verify(size, priority):
    counts = Counter()

    for components in generate_components(size):
        if not valid_components(components):
            continue

        counts["boards"] += 1

        check_stability(components, counts)
        check_actions(components, counts)

        for own, opponent in generate_scores(size):
            counts["states"] += 1

            check_boundary(components, own, opponent, counts)
            check_priority(components, own, opponent, counts, priority)

    print(
        f"n={size} "
        f"boards={counts['boards']} "
        f"states={counts['states']} "
        f"transitions={counts['transitions']} "
        f"boundary={counts['boundary']}",
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "stability_errors",
                "action_errors",
                "boundary_errors"
            )
        },
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "领先DD1", "领先DD2",
                "持平DD1", "持平DD2",
                "落后DD1", "落后DD2",
                "equal"
            )
        },
        flush = True
    )


#====================优先级统计====================
#按当前分差和剩余额外牌对数量统计严格优先级
def print_priority(priority):
    groups = sorted({
        (difference, extra)
        for difference, extra, preferred in priority
    })

    print("difference extra DD1 DD2")

    for difference, extra in groups:
        first = priority[(difference, extra, "DD1")]
        second = priority[(difference, extra, "DD2")]

        print(difference, extra, first, second)


#====================运行入口====================
if __name__ == "__main__":
    priority = Counter()

    for size in range(2, 11):
        verify(size, priority)

    print_priority(priority)