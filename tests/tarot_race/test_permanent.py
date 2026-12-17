#====================永久疲倦配对对拍====================
#从正常开局重放反例, 比较指定配对和所有保底配对的价值。
from fractions import Fraction

from modes.tarot_race.algorithms.graph import action_branches
from modes.tarot_race.loop import RaceGame
from tests.tarot_race.test_graph import layout
from tools.tarot_race.solve_exact import EXHAUSTED, pair_value, solve_from


#====================反例重放====================
#只记录实际翻牌位置, 不修改牌序、分数或魔女状态。
MOVES = {
    22: [
        (2, 12), (2, 12), (14, 38), (9, 25), (10, 23), (42, 44),
        (13, 15), (24, 31), (17, 29), (32, 33), (26, 28), (4, 8),
        (35, 40), (16, 36), (19, 22), (7, 18), (20, 3), (39, 5),
        (3, 5), (37, 1), (34, 11), (34, 37)
    ],
    21: [
        (7, 10), (7, 10), (15, 8), (17, 33), (2, 36), (26, 32),
        (5, 41), (9, 34), (14, 20), (29, 39), (27, 37), (1, 11),
        (3, 12), (18, 30), (24, 25), (28, 42), (16, 19), (22, 40),
        (4, 13), (23, 21), (31, 38), (23, 31)
    ]
}


#重放至双方各得8分且刚进入永久疲倦的回合开始
def replay(size, goal):
    game = RaceGame.create(size, goal, 114)

    for first, second in MOVES[size]:
        game.reveal(first)
        game.reveal(second)
        game.settle()

    key, positions = layout(game)
    assert key.scores == (8, 8) and key.cycle == EXHAUSTED
    return key


#====================保证得分动作====================
#首张的每个结果都必须能接CD1, 第二张固定配对。
def guaranteed_values(key, actions):
    result = {}

    for first, branches in action_branches(key).items():
        if all(("CD", 1) in half.components for half in branches):
            result[first] = sum(
                probability*actions[half][("D", "CD", 1)]
                for half, probability in branches.items()
            )

    return result


#====================完整残局检查====================
#保留所有合法动作求出最优值, 再统计两种策略各自的损失次数。
def verify(size, goal, expected, winning):
    initial, values, actions = solve_from(replay(size, goal))

    assert pair_value(initial, actions) == expected
    assert guaranteed_values(initial, actions)[winning] == values[initial] == 1

    checked = direct_errors = guaranteed_errors = 0

    for key in actions:
        if key.components[0][0].startswith("C") or ("DD", 1) not in key.components:
            continue

        checked += 1
        direct_errors += pair_value(key, actions) < values[key]
        guaranteed_errors += max(guaranteed_values(key, actions).values()) < values[key]

    print(size, len(values), checked, direct_errors, guaranteed_errors)
    print(actions[initial])


#====================运行入口====================
if __name__ == "__main__":
    verify(22, 11, Fraction(59, 60), ("P", "DD", 2, 1))
    verify(21, 10, Fraction(15, 16), ("O", 1))