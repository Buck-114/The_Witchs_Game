#====================永久疲倦胜负边界====================
from fractions import Fraction

from modes.tarot_race.loop import RaceGame
from tests.tarot_race.test_graph import layout
from tests.tarot_race.test_permanent import replay, guaranteed_values
from tools.tarot_race.solve_exact import EXHAUSTED, solve_from


#====================反例重放====================
#重放后手落后一分的局面
def replay_behind():
    game = RaceGame.create(23, 11, 2)

    moves = (
        (23, 11), (1, 24), (5, 28), (8, 15), (18, 36),
        (26, 44), (4, 19), (29, 42), (14, 27), (12, 20),
        (35, 37), (10, 25), (2, 9), (34, 46), (13, 41),
        (22, 40), (21, 33), (6, 16), (30, 32), (3, 39),
        (1, 11)
    )

    for first, second in moves:
        game.reveal(first)
        game.reveal(second)
        game.settle()

    return layout(game)[0]


#====================稳定得分资源====================
#计算双方可以共同使用的确定牌对数下界
def stable_pairs(components):
    return (
        components.count(("DD", 1))
        +components.count(("O", 1))
        +2*components.count(("DD", 2))
    )


#判断现有确定牌对能否支持一方连续得分至获胜
def guaranteed_value(key):
    if key.finished or key.cycle < EXHAUSTED:
        return None
    if key.components[0][0].startswith("C"):
        return None

    own = key.goal-key.scores[key.current]
    opponent = key.goal-key.scores[1-key.current]
    pairs = stable_pairs(key.components)

    if own <= opponent and pairs >= 2*own-1:
        return Fraction(1)

    if own > opponent and pairs >= 2*opponent:
        return Fraction(0)

    return None


#====================精确图对拍====================
#同时检查解析胜负和每一种保底配对动作
def verify(initial):
    initial, values, actions = solve_from(initial)

    counts = [0, 0]
    checked = 0

    for key in actions:
        expected = guaranteed_value(key)
        if expected is None:
            continue

        scores = guaranteed_values(key, actions)

        assert values[key] == expected, (key, values[key], expected)
        assert scores and all(
            score == expected for score in scores.values()
        ), (key, scores)

        counts[int(expected)] += 1
        checked += len(scores)

    print(len(values), counts[1], counts[0], checked)

    return guaranteed_values(initial, actions)


#====================运行入口====================
if __name__ == "__main__":
    verify(replay(21, 10))
    verify(replay(22, 10))

    tied = replay(22, 11)
    behind = replay_behind()

    assert tied.components == behind.components

    print(verify(tied))
    print(verify(behind))