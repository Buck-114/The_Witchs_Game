#====================永久疲倦保底配对检查====================
#根据结算后的分数判定配对, 独立核对CD1判定。
from tests.tarot_race.test_permanent import guaranteed_values, replay
from modes.tarot_race.algorithms.graph import action_branches
from tools.tarot_race.solve_exact import solve_from


#====================保证得分动作====================
#筛选每个随机结果都能得分的第二张, 保留其中最高价值
def best_match(half, actions):
    player = half.current

    return max((
        actions[half][second]
        for second, outcomes in action_branches(half).items()
        if outcomes and all(
            child.scores[player] == half.scores[player]+1
            for child in outcomes
        )
    ), default = None)


#首张的每个分支都必须能保证得分, 第二张可以根据首张结果选择
def scoring_values(key, matches):
    result = {}

    for first, outcomes in action_branches(key).items():
        if all(matches[half] is not None for half in outcomes):
            result[first] = sum(
                probability*matches[half]
                for half, probability in outcomes.items()
            )

    return result


#====================残局对拍====================
#先完整求解, 再区分有无DD1统计保底配对的损失次数。
def verify(size, goal):
    initial, values, actions = solve_from(replay(size, goal))

    matches = {
        key: best_match(key, actions)
        for key in actions if key.components[0][0].startswith("C")
    }

    counts = {
        "有DD1": [0, 0],
        "无DD1": [0, 0]
    }

    for key in actions:
        if key in matches:
            continue

        scores = scoring_values(key, matches)
        assert scores == guaranteed_values(key, actions), (key, scores)

        if not scores:
            continue

        group = "有DD1" if ("DD", 1) in key.components else "无DD1"
        counts[group][0] += 1

        if max(scores.values()) < values[key]:
            counts[group][1] += 1
            print(key, scores, actions[key])

    print(size, goal, len(values), counts)
    print(actions[initial])


#====================运行入口====================
if __name__ == "__main__":
    for size, goal in ((21, 10), (22, 11), (22, 12)):
        verify(size, goal)