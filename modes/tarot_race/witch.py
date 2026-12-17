#====================塔罗竞速魔女====================
#魔女独立维护真实牌桌及公开关联关系。
#亢奋时可能秘密交换配对失败的两张牌。
#疲倦时停止交换，永久疲倦后每回合发动启示。

from ..common import State

from .config import (
    FATIGUE_INITIAL,
    FATIGUE_INTERVAL,
    FATIGUE_DURATION,
    SWAP_RATE
)


#====================魔女真实牌桌====================
#val始终保存实际牌值。
#par记录真实牌桌对应的公开关联关系。
#unused记录尚未公开的剩余牌值。

class RaceWitchState(State):
    mode = "witch"

    #交换两个实际位置的牌值
    def swap(self, first, second):
        self.val[first], self.val[second] = (
            self.val[second],
            self.val[first]
        )


#====================塔罗竞速魔女====================

class RaceWitch:
    #====================初始化====================
    #初始牌序、秘密交换及启示分别使用独立随机源。

    #生成真实牌序并初始化魔女周期
    def __init__(self, size, root):
        values = [
            value
            for value in range(1, size+1)
            for _ in range(2)
        ]
        root.fork("deck").shuffle(values)

        self.state = RaceWitchState(size, [0]+values)

        #当前回合开始前的未知位置
        self._unknown = set()

        #独立随机源
        self.swap_rng = root.fork("swap")
        self.reveal_rng = root.fork("revelation")

        #魔女状态
        self.fatigue = 0
        self.cycle = 0
        self.rest = 0

    #====================公开状态====================
    #疲倦上限及启示节点根据已完成周期计算。
    #疲倦上限降至零后不再恢复亢奋状态。

    #返回当前周期的疲倦上限
    @property
    def limit(self):
        return max(
            0,
            FATIGUE_INITIAL-self.cycle//FATIGUE_INTERVAL
        )

    #返回当前周期的启示节点
    @property
    def revelation(self):
        return (self.limit+1)//2

    #判断是否已经永久疲倦
    @property
    def exhausted(self):
        return self.limit == 0

    #判断是否处于临时疲倦或永久疲倦状态
    @property
    def tired(self):
        return self.exhausted or self.rest > 0

    #====================回合开始====================
    #探索判定始终使用当前回合开始前的公开状态。

    #记录当前回合开始前的未知位置
    def start_turn(self):
        self._unknown = set(
            self.state.status_positions("U")
        )

    #检查指定位置在本回合开始时是否属于未知位置
    def was_unknown(self, position):
        return position in self._unknown

    #====================牌面展示====================
    #正常翻牌和启示均展示真实位置的牌值。
    #展示后同步更新魔女维护的公开关联关系。

    #展示实际牌值并更新真实牌桌状态
    def show(self, position):
        value = self.state.val[position]

        self.state.expose(position, value)
        self.state.complete()

        return value

    #====================启示====================
    #启示从所有U和P位置中等概率抽取一个位置。
    #确定位置和已移除位置不参与抽取。

    #选择本次启示的位置
    def reveal_random(self):
        candidates = tuple(
            position
            for position in self.state.active_positions()
            if self.state.status_at(position) in ("U", "P")
        )

        if candidates:
            return self.reveal_rng.choice(candidates)

        return None

    #====================周期结算====================
    #配对成功或临时疲倦持续时间耗尽时结束当前周期。
    #永久疲倦后冻结周期计数。

    #结束当前周期并清空临时状态
    def finish_cycle(self):
        if not self.exhausted:
            self.cycle += 1
            self.fatigue = 0
            self.rest = 0

    #====================回合结算====================
    #魔女独立处理移除、交换、探索判定及疲倦变化。
    #返回值只表示是否需要发动启示，不公开秘密交换结果。

    #结算当前回合并返回启示触发结果
    def finish_turn(self, first, second, matched):
        explored = (
            first in self._unknown
            or second in self._unknown
        )
        self._unknown.clear()

        #====================配对成功====================

        if matched:
            self.state.remove(first, second)

            trigger = self.exhausted
            self.finish_cycle()

            return trigger

        #====================永久疲倦====================
        #不再交换牌值，每回合尝试发动启示。

        if self.exhausted:
            return True

        #====================临时疲倦====================
        #保留两个确定位置，减少剩余持续时间。

        if self.rest > 0:
            self.rest -= 1

            if self.rest == 0:
                self.finish_cycle()

            return False

        #====================亢奋====================
        #建立关联关系，并按照固定概率秘密交换真实牌值。

        self.state.par[first] = second
        self.state.par[second] = first

        if self.swap_rng.random() < SWAP_RATE:
            self.state.swap(first, second)

        #本回合已经探索未知位置
        if explored:
            return False

        #积攒疲倦值
        self.fatigue += 1

        if self.fatigue == self.limit:
            self.rest = FATIGUE_DURATION

        #仅在疲倦值实际增加时检查启示节点
        return self.fatigue == self.revelation