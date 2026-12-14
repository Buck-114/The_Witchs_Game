"""Classic 玩家接口：公共观察行为，以及 IO / UI / Agent 输入方式。"""
import random
from bisect import insort

from ..common import *

class ClassicPlayerState(BoardState):
    #====================初始化====================
    def __init__(self, size: int):
        super().__init__(size, [0]*(2*size+1), [0]*(2*size+1), tuple(i
                                                               for i in range(1, size+1)
                                                               for _ in range(2)))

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

class ClassicPlayer:
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str, forget: Forget = None):
        self.state = state
        self.size = state.size
        self.mode = mode
        self.forget = forget if forget else Forget(self.size, 2*self.size, 0, 0)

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
        self.forget.update(position_first, position_second)

    #移除已配对牌组
    def remove(self, position_first: int, position_second: int) -> None:
        self.state.remove(position_first, position_second)
        self.forget.pop(position_first)
        self.forget.pop(position_second)

    #丢弃失效记忆
    def update_memory(self) -> None:
        for position in range(1, 2*self.state.size+1):
            if not self.forget.memories[position]:
                if self.state.par[position] == position:
                    self.state.forget(position)
                else:
                    partner = self.state.par[position]
                    self.state.forget(position)
                    self.state.forget(partner)

    #结束回合
    def finish_turn(self, position_first: int, position_second: int, matched: bool) -> None:
        if matched:
            self.remove(position_first, position_second)
        self.update_memory()
        

class ClassicIOPlayer(ClassicPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str):
        super().__init__(state, mode)

    #====================操作====================

    #选择牌
    def choose_first(self, candidates: tuple[int, ...]) -> int:
        return int(input(f"选择第一张牌(可选值{candidates}): "))
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int, ...]) -> int:
        return int(input(f"选择第二张牌(可选值{candidates}): "))

class ClassicUIPlayer(ClassicPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str):
        super().__init__(state, mode)

    #====================操作====================

    def choose_first(self, candidates: tuple[int, ...]) -> None:
        pass
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int, ...]) -> None:
        pass

class ClassicGreedyPlayer(ClassicPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str):
        super().__init__(state, mode)
        self.case = "caseN"
        self.positions = tuple(value
                               for value in range(1, self.state.size+1)
                               for _ in range(2))

    #====================操作====================

    def choose_case_first(self) -> None:
        positions = self.state.greedy_case_positions()
        cases = ("caseDxDx", "casePxyDxDy", "casePxyPxy", "casePxyDxPy", "casePxyDx", "casePxyPxPy", "casePxyPx", "caseN")
        for case in cases:
            if positions[case]:
                self.case = case
                self.positions = random.choice(positions[case])
                return

    def choose_case_second(self, position_first: int, value_first: int) -> None:
        positions = self.state.value_positions(value_first)
        if len(positions) == 1:
            self.case = "caseCxN"
            self.positions = (random.choice(self.state.status_positions("U")),)
        else:
            for position in positions:
                if position != position_first:
                    if self.state.status_at(position) == "D":
                        self.case = "caseCxDx"
                    else:
                        self.case = "caseCxPx"
                    self.positions = (position, )

    #选择卡牌
    def choose_first(self, candidates: tuple[int, ...]) -> int:
        self.choose_case_first()
        return self.positions[0]
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int, ...]) -> int:
        self.choose_case_second(position_first, value_first)
        return self.positions[0]

class ClassicStrongFullGreedyPlayer(ClassicGreedyPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState):
        super().__init__(state, mode="full")

    #====================重写====================

    #顺序差分
    def choose_case_first(self) -> None:
        positions = self.state.greedy_case_positions()
        cases = ("caseDxDx", "casePxyDxDy", "casePxyPxy", "casePxyPxPy", "casePxyPx", "caseN", "casePxyDxPy", "casePxyDx")
        for case in cases:
            if positions[case]:
                self.case = case
                self.positions = random.choice(positions[case])
                return
