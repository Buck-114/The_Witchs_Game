#====================永久疲倦精确求解====================
#仅研究无命运牌且目标分数不超过初始牌对数一半的局面。
from collections import Counter
from fractions import Fraction
from functools import cache

from modes.tarot_race.algorithms.graph import RaceKey, action_branches
from tools.tarot_race.solve_exact import EXHAUSTED


DD1 = ("D", "DD", 1)
DD2 = ("P", "DD", 2, 1)
CD1 = ("D", "CD", 1)


#====================分量枚举====================
#按字典序生成总牌对数固定的分量组合
def generate_components(size, minimum = ("", 0)):
    if size == 0:
        yield ()
        return

    for kind in ("DD", "O", "UD", "UU"):
        start = 2 if kind == "O" else 1

        for length in range(start, size+1):
            part = (kind, length)

            if part < minimum:
                continue

            for remaining in generate_components(size-length, part):
                yield (part,)+remaining


#标准局面不存在未补全的单个或两个未知位置
def valid_components(components):
    unknown = sum(kind.count("U") for kind, length in components)

    return unknown not in (1, 2)


#枚举双方距离目标的分数
def generate_scores(size):
    for own in range(1, size):
        for opponent in range(1, size-own+1):
            yield own, opponent


#====================分量转移缓存====================
#使用不会在单次结算中达到的目标分数提取纯分量转移
@cache
def transitions(components):
    key = RaceKey(
        components,
        (0, 0),
        0,
        2,
        EXHAUSTED
    )

    result = {}

    for action, outcomes in action_branches(key).items():
        result[action] = tuple(
            (child.components, child.scores[0], probability)
            for child, probability in outcomes.items()
        )

    return result


#====================精确价值函数====================
#根据当前选牌阶段计算所有动作价值
def action_values(components, own, opponent):
    second = components[0][0].startswith("C")
    result = {}

    for action, outcomes in transitions(components).items():
        expected = Fraction(0)

        for child, score, probability in outcomes:
            if not second:
                value = exact_value(child, own, opponent)
            elif score >= own:
                value = Fraction(1)
            else:
                value = 1-exact_value(child, opponent, own-score)

            expected += probability*value

        result[action] = expected

    return result


#全确定残局直接交替得分, 其他状态保留全部合法动作
@cache
def exact_value(components, own, opponent):
    if own <= 0:
        return Fraction(1)

    if opponent <= 0:
        return Fraction(0)

    if not components:
        raise ValueError("当前目标约束下不应出现未达到目标的空牌桌")

    if all(part in (("DD", 1), ("CD", 1)) for part in components):
        return Fraction(int(own <= opponent))

    return max(action_values(components, own, opponent).values())


#====================保底配对====================
#要求第一张的每个随机结果都能够接CD1
def guaranteed_values(components, own, opponent):
    result = {}

    for action, outcomes in transitions(components).items():
        if not all(("CD", 1) in child for child, score, probability in outcomes):
            continue

        expected = Fraction(0)

        for child, score, probability in outcomes:
            values = action_values(child, own, opponent)
            expected += probability*values[CD1]

        result[action] = expected

    return result


#====================解析边界====================
#计算当前稳定得分资源数量
def stable_pairs(components):
    pairs = (
        components.count(("DD", 1))
        +2*components.count(("DD", 2))
    )

    unknown = sum(kind.count("U") for kind, length in components)
    singles = components.count(("UD", 1))

    if unknown == singles:
        pairs += singles

    return pairs


#根据稳定得分资源判断确定胜负
def guaranteed_value(components, own, opponent):
    pairs = stable_pairs(components)

    if own <= opponent and pairs >= 2*own-1:
        return Fraction(1)

    if own > opponent and pairs >= 2*opponent:
        return Fraction(0)

    return None


#====================反例记录====================
#每种猜想仅输出当前规模下的首个反例
def record_error(counts, name, components, own, opponent, actual, best):
    if counts[name] == 0:
        print(
            name,
            components,
            own,
            opponent,
            actual,
            best,
            flush = True
        )

    counts[name] += 1


#====================回合开始检查====================
#比较解析边界、保底配对和不同分量的优先级
def check_start(components, own, opponent, counts):
    best = exact_value(components, own, opponent)
    expected = guaranteed_value(components, own, opponent)

    counts["states"] += 1

    if expected is not None:
        counts["boundary"] += 1

        if expected != best:
            record_error(
                counts, "boundary_errors",
                components, own, opponent, expected, best
            )

    guaranteed = guaranteed_values(components, own, opponent)

    if not guaranteed:
        return

    counts["guaranteed"] += 1
    direct = max(guaranteed.values())

    if direct < best:
        record_error(
            counts, "guaranteed_errors",
            components, own, opponent, direct, best
        )

    if DD1 not in guaranteed or DD2 not in guaranteed:
        return

    counts["comparison"] += 1

    first = guaranteed[DD1]
    second = guaranteed[DD2]

    if own <= opponent and second < first:
        record_error(
            counts, "ahead_errors",
            components, own, opponent, second, first
        )

    if own > opponent and first < second:
        record_error(
            counts, "behind_errors",
            components, own, opponent, first, second
        )


#====================半回合检查====================
#检查存在CD1时直接配对是否最优
def check_second(components, own, opponent, counts):
    halves = {
        child
        for outcomes in transitions(components).values()
        for child, score, probability in outcomes
        if ("CD", 1) in child
    }

    for half in halves:
        counts["second"] += 1

        values = action_values(half, own, opponent)
        direct = values[CD1]
        best = max(values.values())

        if direct < best:
            record_error(
                counts, "second_errors",
                half, own, opponent, direct, best
            )


#====================全组合枚举====================
#不同分量和分数分别检查, 统计覆盖数量和反例数量
def verify(size):
    counts = Counter()

    for components in generate_components(size):
        if not valid_components(components):
            continue

        counts["boards"] += 1

        for own, opponent in generate_scores(size):
            check_start(components, own, opponent, counts)
            check_second(components, own, opponent, counts)

    print(
        f"n={size} "
        f"boards={counts['boards']} "
        f"states={counts['states']} "
        f"boundary={counts['boundary']} "
        f"guaranteed={counts['guaranteed']} "
        f"comparison={counts['comparison']} "
        f"second={counts['second']}",
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "boundary_errors",
                "guaranteed_errors",
                "ahead_errors",
                "behind_errors",
                "second_errors"
            )
        },
        flush = True
    )

    print(exact_value.cache_info(), flush = True)


#====================运行入口====================
if __name__ == "__main__":
    for size in range(2, 11):
        verify(size)