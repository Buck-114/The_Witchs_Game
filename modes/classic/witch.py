"""Classic 魔女接口：只提出交换决策，评测机执行真实交换。"""
import random

from ..common import *
from .config import WITCH_DIFFICULTY

class ClassicWitchState(BoardState):
    #====================初始化====================
    def __init__(self, size: int, values: list[int]):
        super().__init__(size, values, [0]*(2*size+1), tuple(i 
                                                             for i in range(1, size+1)
                                                             for _ in range(2)))

    #====================重写====================
    
    #信息充足时补全配对状态值
    def complete(self) -> None:
        count = len(self.unused)
        if count not in (1, 2):
            return

        unknown = self.status_positions("U")
        #仅剩余一个数时补全为D
        if count == 1:
            position, = unknown
            self.par[position] = position
        #仅剩余两个数时补全为P
        else:
            first, second = unknown
            self.par[first], self.par[second] = second, first

        self.unused.clear()

    def copy(self) -> "ClassicWitchState":
        state = ClassicWitchState(self.size, self.val)
        state.par = list(self.par)
        state.unused = list(self.unused)
        return state

    #====================换牌====================
    def swap(self, position_first: int, position_second: int) -> None:
        if position_first == position_second:
            return
        self.val[position_first], self.val[position_second] = self.val[position_second], self.val[position_first]

class ClassicWitch:
    #====================初始化====================
    def __init__(self, state: ClassicWitchState, mode: str):
        self.state = state
        self.mode = mode

    #====================操作====================
    
    #返回对应点值
    def show(self, position: int) -> int:
        return self.state.val[position]

    #选择展示值
    def show_first(self, position_first: int, candidates: tuple[int, ...]) -> int:
        pass
    def show_second(self, position_first: int, position_second: int, candidates: tuple[int, ...]) -> int:
        pass

    #移除已配对牌组
    def remove(self, position_first, position_second) -> None:
        self.state.remove(position_first, position_second)

    #回合结束
    def finish_turn(self, first, second, matched):
        if matched:
            self.remove(first, second)

class ClassicIOWitch(ClassicWitch):
    #====================初始化====================
    def __init__(self, state: ClassicWitchState, mode: str):
        super().__init__(state, mode)

    #====================操作====================

    #展示第一张牌
    def show_first(self, position_first: int, candidates: tuple[int, ...]) -> int:
        position_swap = int(input(f"选择与{position_first}交换的牌(可选值{candidates}): "))
        self.state.swap(position_first, position_swap)
        value_first=self.show(position_first)
        self.state.update_first(position_first, value_first)
        return value_first

    #展示第二张牌
    def show_second(self, position_first: int, position_second: int, candidates: tuple[int, ...]) -> int:
        position_swap = int(input(f"选择与{position_second}交换的牌(可选值{candidates}): "))
        self.state.swap(position_second, position_swap)
        value_second=self.show(position_second)
        self.state.update_second(position_first, position_second, value_second)
        return value_second



class ClassicUIWitch(ClassicWitch):
    def __init__(self, state, mode):
        super().__init__(state, mode)

    def show_first(self, position_first, candidates):
        return super().show_first(position_first, candidates)

    def show_second(self, position_first, position_second, candidates):
        return super().show_second(position_first, position_second, candidates)

class ClassicEvaluationWitch(ClassicWitch):
    def __init__(self, state, mode: str, seed=None):
        super().__init__(state, mode)
        self.rng = random.Random(seed)
        self.mode = mode
        if mode == "single":
            self.weights = (
                1.890861073780022,
                0.0,
                -0.0785714176467507,
                0.02992566906166468,
                0.05153731566696179,
                -0.22835663768948028,
                -0.06364613490018235,
                -0.12433967860780332,
                0.048421708653956716,
                -0.061818898687275164,
                -0.11760414394793267,
                -0.013397190033283213,
            )
        else:
            self.weights = (
                -0.33978390478827253,
                -0.0017669782731060124,
                0.10236889079313344,
                0.6735554664327851,
                1.177090530227471,
                0.7969463295126715,
                -0.02614789437187691,
                0.18547045576734747,
                0.058915738638625086,
                0.06267746621062131,
                0.24205996728857995,
                0.12159320484924281,
            )
    def evaluate(self, state: BoardState) -> float:
        features = state.feature_vector()
        return sum(feature * weight
                   for feature, weight in zip(features, self.weights, strict=True))


    #对于节点: player选出position_second后, 魔女可以选择position_swap使得结束后ev最大: evMax
    #对于节点: witch选出position_swap_first后, 玩家可以选择position_second使得evMax最小: evMinMax
    #对于节点: player选出position_first后, 魔女可以选择position_swap使得结束后evMinMax最大: evMaxMinMax
    def evaluate_Max(self, position_first: int, position_second: int, candidates_swap_second: tuple[int, ...], state: ClassicWitchState = None, evMinMax: float = float("inf")) -> tuple[float, int]:
        if not candidates_swap_second:
            raise ValueError("No second-swap candidates")
        candidates_swap_second = list(candidates_swap_second)
        self.rng.shuffle(candidates_swap_second)
        evMax = -float("inf")
        pos = candidates_swap_second[0]

        #获得state
        if state == None:
            state=self.state.copy()

        #对所有可能交换点枚举
        for position_swap_second in candidates_swap_second:

            #获得一个state副本并在其上更新状态
            state_test = state.copy()
            state_test.swap(position_second, position_swap_second)
            state_test.update_second(position_first, position_second, state_test.val[position_second])
            matched = state_test.val[position_first] == state_test.val[position_second]
            if matched:
                state_test.remove(position_first, position_second)

            #获得估值
            if (matched and self.mode == "single") or not state_test.active_positions():
                ev = 0.0
            else:
                ev = self.evaluate(state_test)

            #更新evMax和极值点
            if ev > evMax:
                evMax = ev
                pos = position_swap_second

            #Beta剪枝
            if ev >= evMinMax:
                break                
        return (evMax, pos)

    def evaluate_MaxMinMax(self, position_first: int, candidates_swap_first: tuple[int, ...]) -> tuple[float, int]:
        if not candidates_swap_first:
            raise ValueError("No first-swap candidates")
        candidates_swap_first = list(candidates_swap_first)
        self.rng.shuffle(candidates_swap_first)
        evMaxMinMax = -float("inf")
        pos = candidates_swap_first[0]

        #枚举position_swap_first
        for position_swap_first in candidates_swap_first:
            
            #获得一个state副本并在其上更新状态
            state = self.state.copy()
            state.swap(position_first, position_swap_first)
            state.update_first(position_first, state.val[position_first])

            #获得position_second候选点
            candidates_choose_second = [position
                                         for position in state.active_positions()
                                         if position != position_first]
            self.rng.shuffle(candidates_choose_second)

            if not candidates_choose_second:
                raise ValueError("No second-card candidates")
            evMinMax = float("inf")

            #枚举position_second
            for position_second in candidates_choose_second:
                
                #获得position_swap_second候选点
                candidates_swap_second = state.equiv_positions(position_second)

                #调用并返回evMax
                evMax, _ = self.evaluate_Max(position_first, position_second, candidates_swap_second, state, evMinMax)

                #更新evMinMax
                if evMax < evMinMax:
                    evMinMax = evMax

                #Alpha剪枝
                if evMinMax <= evMaxMinMax:
                    break
            #更新evMaxMinMax和极值点
            if evMinMax > evMaxMinMax:
                evMaxMinMax = evMinMax
                pos = position_swap_first
        return (evMaxMinMax, pos)

    def show_first(self, position_first, candidates):
        _, position_swap = self.evaluate_MaxMinMax(position_first, candidates)
        self.state.swap(position_first, position_swap)
        value_first=self.show(position_first)
        self.state.update_first(position_first, value_first)
        return value_first

    def show_second(self, position_first: int, position_second: int, candidates: tuple[int, ...]) -> int:
        _, position_swap = self.evaluate_Max(position_first, position_second, candidates)
        self.state.swap(position_second, position_swap)
        value_second=self.show(position_second)
        self.state.update_second(position_first, position_second, value_second)
        return value_second
