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
class Forget:
    #====================初始化====================
    #约定
    #memories表示当前位置是否存在记忆
    #types表示当前位置的记忆类型(long, short)
    #times表示当前位置距离上次访问经过的回合数
    #slots表示长期记忆槽位数
    #limit表示短期记忆可保留的未访问回合数
    #prob表示短期记忆单次更新时的遗忘概率
    def __init__(self, size: int, slots: int, limit: int, prob: float):
        if not 0 <= slots <= 2*size or limit < 0 or not 0 <= prob <= 1:
            raise ValueError("遗忘参数超出范围")
        self.size = size
        self.memories = [False]*(2*size+1)
        self.types = [None]*(2*size+1)
        self.times = [0]*(2*size+1)
        self.slots = slots
        self.slot_cnt = 0
        self.limit = limit
        self.prob = prob
    #====================记忆操作====================
    #写入记忆, 再次访问时允许转入空闲长期记忆槽
    def push(self, position: int) -> None:
        if self.types[position] != "long":
            if self.slot_cnt < self.slots:
                self.types[position] = "long"
                self.slot_cnt += 1
            else:
                self.types[position] = "short"
        self.memories[position] = True
        self.times[position] = 0
    #移除记忆
    def pop(self, position: int) -> None:
        if self.types[position] == "long":
            self.slot_cnt -= 1
        self.memories[position] = False
        self.types[position] = None
        self.times[position] = 0
    #====================记忆更新====================
    #每回合结算一次, 本轮访问和补全的位置不参与遗忘
    def update(self, position_first: int, position_second: int, completed: tuple[int,...] = (), matched: bool = False) -> None:
        current = completed if matched else (position_first,position_second)+completed
        #更新短期记忆
        for position in range(1,2*self.size+1):
            if self.types[position] != "short" or position in current:
                continue
            self.times[position] += 1
            #超时遗忘
            if self.times[position] > self.limit:
                self.pop(position)
                continue
            #概率遗忘
            if self.prob and random.random() < self.prob:
                self.pop(position)
        #记录本轮新增记忆
        for position in current:
            self.push(position)
class ClassicPlayer:
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str):
        self.state = state
        self.size = state.size
        self.mode = mode
    #====================操作====================
    #选择卡牌
    def choose_first(self, candidates: tuple[int,...]) -> int:
        pass
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int,...]) -> int:
        pass
    #接收卡牌
    def observe_first(self, position_first: int, value_first: int) -> None:
        self.state.update_first(position_first,value_first)
    def observe_second(self, position_first: int, position_second: int, value_second: int) -> None:
        self.state.update_second(position_first,position_second,value_second)
    #移除已配对牌组
    def remove(self, position_first: int, position_second: int) -> None:
        self.state.remove(position_first,position_second)
    #结束回合
    def finish_turn(self, position_first: int, position_second: int, matched: bool) -> None:
        if matched:
            self.remove(position_first,position_second)
class ClassicIOPlayer(ClassicPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str):
        super().__init__(state,mode)
    #====================操作====================
    #选择卡牌
    def choose_first(self, candidates: tuple[int,...]) -> int:
        return int(input(f"选择第一张牌(可选值{candidates}): "))
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int,...]) -> int:
        return int(input(f"选择第二张牌(可选值{candidates}): "))
class ClassicUIPlayer(ClassicPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str):
        super().__init__(state,mode)
    #====================操作====================
    #选择卡牌
    def choose_first(self, candidates: tuple[int,...]) -> None:
        pass
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int,...]) -> None:
        pass
class ClassicAgentPlayer(ClassicPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str, forget: Forget | None = None):
        super().__init__(state,mode)
        if forget is not None and forget.size != self.size:
            raise ValueError("记忆模型与牌组大小不一致")
        self.forget = forget
        if self.forget is not None:
            self.remember_known()
    #====================遗忘====================
    #记录当前已知但尚未记忆的位置
    def remember_known(self) -> None:
        if self.forget is None:
            return
        for position in self.state.active_positions():
            if self.state.par[position] > 0 and not self.forget.memories[position]:
                self.forget.push(position)
    #遗忘一个位置和其配对的所有信息并将值放回未访问
    def drop(self, position: int) -> None:
        if self.forget is None or not 1 <= position <= 2*self.size:
            return
        partner = self.state.partner_ind(position)
        if partner <= 0:
            return
        positions = (position,) if partner == position else (position,partner)
        for pos in positions:
            insort(self.state.unused,self.state.val[pos])
            self.state.val[pos],self.state.par[pos] = 0,0
            self.forget.pop(pos)
    #丢弃失效记忆
    def update_memory(self) -> None:
        if self.forget is None:
            return
        for position in self.state.active_positions():
            if self.state.par[position] > 0 and not self.forget.memories[position]:
                self.drop(position)
        #尝试补全并记录推断产生的记忆
        self.state.complete()
        self.remember_known()
    #====================回合结算====================
    #移除已配对牌组
    def remove(self, position_first: int, position_second: int) -> None:
        super().remove(position_first,position_second)
        if self.forget is not None:
            self.forget.pop(position_first)
            self.forget.pop(position_second)
    #结束回合
    def finish_turn(self, position_first: int, position_second: int, matched: bool) -> None:
        super().finish_turn(position_first,position_second,matched)
        if self.forget is None:
            return
        #获取本轮自动补全的位置
        completed = tuple(i for i in self.state.active_positions()
                          if i not in (position_first,position_second)
                          and self.state.par[i] > 0
                          and not self.forget.memories[i])
        #更新遗忘状态
        self.forget.update(position_first,position_second,completed,matched)
        self.update_memory()
class ClassicGreedyPlayer(ClassicAgentPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState, mode: str, forget: Forget | None = None):
        super().__init__(state,mode,forget)
        self.case = "caseN"
        self.positions = ()
    #====================难度接口====================
    #根据记忆参数创建玩家
    @classmethod
    def from_difficulty(cls, state: ClassicPlayerState, mode: str, *, slots: int, limit: int, prob: float):
        return cls(state,mode,Forget(state.size,slots,limit,prob))
    #====================操作====================
    #选择第一张牌的策略
    def choose_case_first(self) -> None:
        positions = self.state.greedy_case_positions()
        cases = ("caseDxDx","casePxyDxDy","casePxyPxy","casePxyDxPy","casePxyDx","casePxyPxPy","casePxyPx","caseN")
        for case in cases:
            if positions[case]:
                self.case = case
                self.positions = random.choice(positions[case])
                return
        raise RuntimeError("不存在可执行的贪心策略")
    #选择第二张牌的策略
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
                    self.positions = (position,)
                    return
    #选择卡牌
    def choose_first(self, candidates: tuple[int,...]) -> int:
        self.choose_case_first()
        if self.positions[0] not in candidates:
            raise ValueError(f"非法选牌位置 {self.positions[0]}")
        return self.positions[0]
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int,...]) -> int:
        self.choose_case_second(position_first,value_first)
        if self.positions[0] not in candidates:
            raise ValueError(f"非法选牌位置 {self.positions[0]}")
        return self.positions[0]
class ClassicStrongFullGreedyPlayer(ClassicGreedyPlayer):
    #====================初始化====================
    def __init__(self, state: ClassicPlayerState):
        super().__init__(state,mode="full")
    #====================难度接口====================
    #强Bot固定完全记忆
    @classmethod
    def from_difficulty(cls, state: ClassicPlayerState, mode: str, **kwargs):
        raise ValueError("强Bot固定使用完全记忆, 请直接传入玩家状态")
    #====================重写====================
    #顺序差分
    def choose_case_first(self) -> None:
        positions = self.state.greedy_case_positions()
        cases = ("caseDxDx","casePxyDxDy","casePxyPxy","casePxyPxPy","casePxyPx","caseN","casePxyDxPy","casePxyDx")
        for case in cases:
            if positions[case]:
                self.case = case
                self.positions = random.choice(positions[case])
                return
        raise RuntimeError("不存在可执行的贪心策略")