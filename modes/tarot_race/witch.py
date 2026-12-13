"""Classic 魔女接口：只提出交换决策，评测机执行真实交换。"""
import random

from ..common import *

class RaceWitchState(BoardState):
    #====================初始化====================
    def __init__(self, size: int, values: list[int]):
        super().__init__(size, values, [0]*(2*size+1), tuple(i 
                                                             for i in range(1, size+1)
                                                             for _ in range(2)))

    #====================换牌====================
    def swap(self, position_first: int, position_second: int) -> None:
        if position_first == position_second:
            return
        self.val[position_first], self.val[position_second] = self.val[position_second], self.val[position_first]

class RaceWitch:
    #====================初始化====================
    def __init__(self, state: RaceWitchState, probability: float):
        self.state = state
        self.prob = probability

    #====================操作====================
    
    #返回对应位置牌值
    def show(self, position: int) -> int:
        return self.state.val[position]

    def swap(self, position_first, position_second) -> None:
        if random.random() < self.prob:
            self.state.swap(position_first, position_second)

    #返回展示值
    def show_first(self, position_first: int, candidates: tuple[int, ...]) -> int:
        value_first = self.show(position_first)
        self.state.update_first(position_first, value_first)
        return value_first
    def show_second(self, position_first: int, position_second: int, candidates: tuple[int, ...]) -> int:
        value_second= self.show(position_second)
        self.state.update_second(position_first, position_second, value_second)
        return value_second

    #移除配对值
    def remove(self, position_first: int, position_second: int) -> None:
        self.state.remove(position_first, position_second)

    #结束回合
    def finish_turn(self, position_first: int, position_second: int, matched) -> None:
        if matched:
            self.remove(position_first, position_second)
        self.swap(position_first, position_second)