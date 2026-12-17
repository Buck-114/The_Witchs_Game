#====================数量递推与分量图对拍====================
#比较完整价值, 第一张动作和两类半回合价值。
from collections import Counter

from tools.tarot_race.solve_permanent import (
    CD1,
    transitions,
    exact_value,
    generate_scores,
    action_values as graph_actions
)

from tools.tarot_race.solve_counts import (
    value,
    known_first,
    new_first,
    action_values as count_actions
)


#====================数量局面枚举====================
#枚举仅包含DD1, UD1, UU1的非平凡标准局面
def generate_counts(size):
    for pairs in range(size+1):
        for singles in range(size-pairs+1):
            hidden = size-pairs-singles

            if hidden == 0:
                continue

            if singles+2*hidden < 3:
                continue

            yield pairs, singles, hidden


#将数量状态转换为标准分量
def make_components(pairs, singles, hidden):
    return (
        (("DD", 1),)*pairs
        +(("UD", 1),)*singles
        +(("UU", 1),)*hidden
    )


#====================确定动作提取====================
#提取完整图中的MATCH和PASS动作价值
def determined_actions(components, own, opponent):
    result = {}

    for first, outcomes in transitions(components).items():
        if first[0] != "D":
            continue

        half = outcomes[0][0]
        values = graph_actions(half, own, opponent)

        for second, score in values.items():
            if second[0] != "D":
                continue

            name = "MATCH" if second == CD1 else "PASS"

            if name in result:
                assert result[name] == score

            result[name] = score

    return result


#====================半回合对拍====================
#根据第一张是否命中已有单牌选择对应数量递推
def check_second(components, pairs, singles, hidden, own, opponent, counts):
    outcomes = transitions(components)[("U",)]

    for half, score, probability in outcomes:
        if ("CD", 1) in half:
            expected = known_first(
                pairs, singles, hidden,
                own, opponent
            )
        else:
            #剩余两个未知位置可能已经自动补全
            expected = new_first(
                pairs, singles, hidden,
                own, opponent
            )

        actual = exact_value(half, own, opponent)

        counts["second"] += 1

        if actual != expected:
            counts["second_errors"] += 1

            if counts["second_errors"] <= 3:
                print(
                    "second_errors",
                    components, half,
                    own, opponent,
                    actual, expected
                )


#====================完整状态对拍====================
#独立比较回合开始价值及全部压缩动作
def check_state(pairs, singles, hidden, own, opponent, counts):
    components = make_components(pairs, singles, hidden)

    actual = exact_value(components, own, opponent)
    expected = value(pairs, singles, hidden, own, opponent)

    counts["states"] += 1

    if actual != expected:
        counts["value_errors"] += 1

        if counts["value_errors"] <= 3:
            print(
                "value_errors",
                components, own, opponent,
                actual, expected
            )

    original = graph_actions(components, own, opponent)
    graph = determined_actions(components, own, opponent)
    graph["U"] = original[("U",)]

    predicted = count_actions(
        pairs, singles, hidden,
        own, opponent
    )

    counts["actions"] += len(graph)

    if graph != predicted:
        counts["action_errors"] += 1

        if counts["action_errors"] <= 3:
            print(
                "action_errors",
                components, own, opponent,
                graph, predicted
            )

    check_second(
        components,
        pairs, singles, hidden,
        own, opponent, counts
    )


#====================指定规模验证====================
#逐个检查合法局面和目标距离
def verify(size):
    counts = Counter()

    for pairs, singles, hidden in generate_counts(size):
        counts["boards"] += 1

        for own, opponent in generate_scores(size):
            check_state(
                pairs, singles, hidden,
                own, opponent, counts
            )

    print(
        f"n={size} "
        f"boards={counts['boards']} "
        f"states={counts['states']} "
        f"actions={counts['actions']} "
        f"second={counts['second']}",
        flush = True
    )

    print(
        {
            name: counts[name]
            for name in (
                "value_errors",
                "action_errors",
                "second_errors"
            )
        },
        flush = True
    )


#====================运行入口====================
if __name__ == "__main__":
    for size in range(2, 11):
        verify(size)