#====================Race实际牌桌与概率图对拍====================
#每个标准状态保留一份实际对局。
#逐位置枚举所有等价牌值来源、交换结果及启示目标。
#将实际后继概率分布与纯图计算结果进行比较。

from collections import Counter, deque
from copy import deepcopy
from fractions import Fraction

from modes.tarot_race.loop import RaceGame

from modes.tarot_race.algorithms.graph import (
    action_branches,
    race_layout
)


#====================三方图编码检查====================

#读取三方独立牌桌并检查标准状态及动作映射
def layout(game):
    view = game.view()

    result = race_layout(
        game.players[0].state,
        view
    )

    for actor in (game.players[1], game.witch):
        key, positions = race_layout(
            actor.state,
            view
        )

        assert key == result[0]

        assert {
            action: set(group)
            for action, group in positions.items()
        } == {
            action: set(group)
            for action, group in result[1].items()
        }

    return result


#====================确定性随机源====================
#测试时依次指定每一种交换分支及启示位置。
#避免通过大量随机采样近似计算后继概率。

class FixedChoice:
    #记录指定候选下标及实际候选数量
    def __init__(self, index):
        self.index = index
        self.count = 1

    #按照指定下标返回启示位置
    def choice(self, candidates):
        self.count = len(candidates)

        return candidates[self.index]

    #分别模拟秘密交换及不交换
    def random(self):
        return self.index


#====================实际操作转移====================
#未知位置枚举全部未知来源。
#关联位置枚举两个等价来源。
#第二张牌展示后继续枚举魔女交换及启示结果。

#返回指定实际位置的全部后继对局及概率
def outcomes(game, position):
    sources = game.witch.state.equiv_positions(position)

    for source in sources:
        shown = deepcopy(game)

        #调整为当前枚举的隐藏牌序
        shown.witch.state.swap(position, source)

        #执行实际翻牌
        shown.reveal(position)

        #第一张牌直接生成半回合状态
        if len(shown.opened) == 1:
            yield shown, Fraction(1, len(sources))
            continue

        #第二张牌继续枚举交换分支
        for swap in (0, 1):
            index = 0

            while True:
                child = deepcopy(shown)

                child.witch.swap_rng = FixedChoice(swap)

                choice = FixedChoice(index)
                child.witch.reveal_rng = choice

                child.settle()

                #未发动启示时choice.count保持为1
                probability = Fraction(
                    1,
                    len(sources)*2*choice.count
                )

                yield child, probability

                index += 1

                if index == choice.count:
                    break


#====================完整可达状态对拍====================
#从初始状态出发遍历全部可达标准状态。
#同一个标准动作下的每个实际位置都需要独立验证。

#验证指定牌对数量的全部可达状态
def verify(size):
    initial = RaceGame.create(
        size,
        size,
        114
    )

    queue = deque([initial])
    seen = {layout(initial)[0]}

    checked = 0

    while queue:
        game = queue.popleft()

        key, positions = layout(game)
        branches = action_branches(key)

        #检查纯图动作集合
        assert positions.keys() == branches.keys()

        #检查实际合法位置是否完整
        assert sorted(
            sum(positions.values(), [])
        ) == list(game.available())

        #检查每个动作对应的全部实际位置
        for action, group in positions.items():
            for position in group:
                actual = Counter()

                for child, probability in outcomes(game, position):
                    result = layout(child)[0]

                    actual[result] += probability

                    if result not in seen:
                        seen.add(result)
                        queue.append(child)

                #比较完整后继概率分布
                assert actual == branches[action], (
                    key,
                    position,
                    actual,
                    branches[action]
                )

                checked += 1

    print(
        size,
        len(seen),
        checked,
        flush = True
    )


#====================测试入口====================

if __name__ == "__main__":
    for size in range(1, 4):
        verify(size)