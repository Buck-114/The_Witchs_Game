"""Classic 玩家接口：公共观察行为，以及 IO / UI / Agent 输入方式。"""
import random

from ..common import *
from bisect import insort

class RacePlayerState(BoardState):
    #====================初始化====================
    def __init__(self, size: int, fate: int):
        super().__init__(size, [0]*(2*size+1), [0]*(2*size+1), tuple(i
                                                               for i in range(1, size+1)
                                                               for _ in range(2)))
        self.fate = fate

    #====================遗忘====================

    #遗忘一个位置和其配对的所有信息并将值放回未访问
    def forget(self, position: int) -> None:
        partner = self.partner_ind(position)
        if partner == position:
            insort(self.unused, self.val[position])
            self.val[position], self.par[position] = 0, 0
        else:
            insort(self.unused, self.val[position])
            insort(self.unused, self.val[partner])
            self.val[position], self.par[position] = 0, 0
            self.val[partner], self.par[partner] = 0, 0

class RacePlayer:
    #====================初始化====================
    def __init__(self, state: RacePlayerState, name: str, score: int, goal: int):
        self.state = state
        self.name = name
        self.score = score
        self.goal = goal

    #====================操作====================

    #选择卡牌
    def choose_first(self, candidates: tuple[int, ...]) -> int:
        pass
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int, ...]) -> int:
        pass

    #接收卡牌
    def observe_first(self, position_first: int, value_first: int) -> None:
        self.state.update_first(position_first, value_first)
    def observe_second(self, position_first: int, position_second: int, value_second: int) -> None:
        self.state.update_second(position_first, position_second, value_second)

    #得分
    def get_score(self, matched: bool) -> None:
        if matched:
            self.score += 1

    #移除已配对牌组
    def remove(self, position_first: int, position_second: int) -> None:
        self.state.remove(position_first, position_second)

    #结束回合
    def finish_turn(self, position_first: int, position_second: int, matched: bool) -> None:
        if matched:
            self.remove(position_first, position_second)

class RaceIOPlayer(RacePlayer):
    #====================初始化====================
    def __init__(self, state: RacePlayerState, name: str, score: int, goal: int):
        super().__init__(state, name, score, goal)

    #====================操作====================

    #选择牌
    def choose_first(self, candidates: tuple[int, ...]) -> int:
        return int(input(f"选择第一张牌(可选值{candidates}): "))
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int, ...]) -> int:
        return int(input(f"选择第二张牌(可选值{candidates}): "))

class RaceUIPlayer(RacePlayer):

    #====================初始化====================

    def __init__(self, state: RacePlayerState, name: str, score: int, goal: int):
        super().__init__(state, name, score, goal)

    #====================操作====================

    def choose_first(self, candidates: tuple[int, ...]) -> None:
        pass
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int, ...]) -> None:
        pass

class RaceRandomPlayer(RacePlayer):

    #====================初始化====================

    def __init__(self, state: RacePlayerState, name: str, score: int, goal: int):
        super().__init__(state, name, score, goal)

    #====================操作====================

    #选择牌
    def choose_first(self, candidates: tuple[int, ...]) -> int:
        return random.choice(candidates)
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int, ...]) -> int:
        return random.choice(candidates)