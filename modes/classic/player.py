"""Classic 玩家接口：公共观察行为，以及 IO / UI / Agent 输入方式。"""
from bisect import insort
from ..common import BoardState
from ..rng import RNG
from .config import PLAYER_DIFFICULTY

class ClassicPlayerState(BoardState):
    #====================初始化====================

    def __init__(self, size: int):
        super().__init__(
            size,
            [0]*(2*size+1),
            [0]*(2*size+1),
            tuple(i for i in range(1,size+1) for _ in range(2))
        )

class Explore:
    #====================初始化====================

    def __init__(self, size: int, rng: RNG):
        self.size = 2*size
        self.rng = rng
        self.positions = []

    #====================探索====================

    #第一张和第二张共用排列, 仅在耗尽时洗牌
    def choose(self, candidates: tuple[int,...]) -> int:
        available = set(candidates)
        if not available or min(available)<1 or max(available)>self.size:
            raise ValueError("探索候选位置无效")
        while True:
            if not self.positions:
                self.positions = self.rng.permutation(self.size)
            position = self.positions.pop()
            if position in available:
                return position

class Forget:
    #====================初始化====================

    #约定
    #memories表示当前位置是否存在记忆
    #types表示当前位置的记忆类型(long, short)
    #times表示当前位置距离上次更新经过的回合数
    #refreshed表示本轮已经更新的位置
    #order表示记忆首次写入顺序
    #recent表示D状态产生的先后顺序
    #P表示占用P_slots的位置
    #D表示占用D_slots的位置
    #P_slots表示普通长期记忆槽数量
    #D_slots表示确定信息专用记忆槽数量
    #limit表示短期记忆可保留的未更新回合数
    #prob表示短期记忆单次更新时的遗忘概率
    def __init__(self, size: int, slots: int | None = None, limit: int = 0,
                 prob: float = 0, seed: int | None = None, *,
                 P_slots: int | None = None, D_slots: int = 1):
        if slots is not None and P_slots is not None:
            raise ValueError("slots和P_slots不能同时指定")
        self.size = size
        self.P_slots = P_slots if P_slots is not None else (2 if slots is None else slots)
        self.D_slots = D_slots
        if not 0<=self.P_slots<=2*size or not 0<=D_slots<=2*size or limit<0 or not 0<=prob<=1:
            raise ValueError("遗忘参数超出范围")
        self.slots = self.P_slots+self.D_slots
        self.limit = limit
        self.prob = prob
        self.rng = RNG(seed)
        self.memories = [False]*(2*size+1)
        self.types = [None]*(2*size+1)
        self.times = [0]*(2*size+1)
        self.refreshed = set()
        self.order = {}
        self.recent = []
        self.P = set()
        self.D = set()

    #长期记忆数量
    @property
    def slot_cnt(self) -> int:
        return len(self.P)+len(self.D)

    #====================记忆操作====================

    #写入或刷新记忆
    def push(self, position: int) -> None:
        if not self.memories[position]:
            self.types[position] = "short"
            self.order[position] = None
        self.memories[position] = True
        self.times[position] = 0
        self.refreshed.add(position)

    #移除记忆
    def pop(self, position: int) -> None:
        if position in self.recent:
            self.recent.remove(position)
        self.order.pop(position,None)
        self.P.discard(position)
        self.D.discard(position)
        self.refreshed.discard(position)
        self.memories[position] = False
        self.types[position] = None
        self.times[position] = 0

    #====================槽位分配====================

    #同步状态并重新分配长期记忆槽
    def sync(self, state: ClassicPlayerState) -> None:
        known = {i for i in self.order if state.par[i]>0}
        current = {i for i in known if state.par[i]==i}

        #保留原有P槽
        self.P &= known

        #更新D产生顺序
        self.recent = [i for i in self.recent if i in current]
        for i in self.order:
            if i in current and i not in self.recent:
                self.recent.append(i)

        #分配D槽, 新记忆优先, 禁止P槽迁移
        candidates = [i for i in reversed(self.recent) if i not in self.P]
        self.D = set(candidates[:self.D_slots])

        #分配P槽, 旧记忆优先, 允许D借用
        for i in self.order:
            if len(self.P)>=self.P_slots:
                break
            if i in known and i not in self.D:
                self.P.add(i)

        #同步记忆类型
        for i in known:
            self.types[i] = "long" if i in self.P or i in self.D else "short"

    #====================记忆更新====================

    #仅结算本轮未刷新的短期记忆
    def update(self) -> None:
        for position in range(1,2*self.size+1):
            if self.types[position]!="short" or position in self.refreshed:
                continue
            self.times[position] += 1

            #超时遗忘
            if self.times[position]>self.limit:
                self.pop(position)
                continue

            #概率遗忘
            if self.prob and self.rng.random()<self.prob:
                self.pop(position)

class ClassicPlayer:
    #====================初始化====================

    def __init__(self, state: ClassicPlayerState, mode: str):
        self.state = state
        self.size = state.size
        self.mode = mode

    #====================操作====================

    #选择第一张牌
    def choose_first(self, candidates: tuple[int,...]) -> int:
        pass

    #选择第二张牌
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int,...]) -> int:
        pass

    #接收第一张牌
    def observe_first(self, position_first: int, value_first: int) -> None:
        self.state.update_first(position_first,value_first)

    #接收第二张牌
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

    #选择第一张牌
    def choose_first(self, candidates: tuple[int,...]) -> int:
        return int(input(f"选择第一张牌(可选值{candidates}): "))

    #选择第二张牌
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int,...]) -> int:
        return int(input(f"选择第二张牌(可选值{candidates}): "))

class ClassicUIPlayer(ClassicPlayer):
    #====================初始化====================

    def __init__(self, state: ClassicPlayerState, mode: str):
        super().__init__(state,mode)

    #====================操作====================

    #选择第一张牌
    def choose_first(self, candidates: tuple[int,...]) -> None:
        pass

    #选择第二张牌
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int,...]) -> None:
        pass

class ClassicAgentPlayer(ClassicPlayer):
    #====================初始化====================

    def __init__(self, state: ClassicPlayerState, mode: str, forget: Forget | None = None):
        super().__init__(state,mode)
        if forget is not None and forget.size!=self.size:
            raise ValueError("记忆模型与牌组大小不一致")
        self.forget = forget
        if self.forget is not None:
            self.remember_known()
            self.forget.sync(self.state)
            self.forget.refreshed.clear()

    #====================接收卡牌====================

    #同步主动翻牌、被动解除配对和自动补全
    def refresh(self, position: int, partner: int) -> None:
        if self.forget is None:
            return
        self.forget.push(position)
        if partner>0 and partner!=position:
            self.forget.push(partner)
        self.remember_known()

    #接收第一张牌
    def observe_first(self, position_first: int, value_first: int) -> None:
        partner = self.state.partner_ind(position_first)
        super().observe_first(position_first,value_first)
        self.refresh(position_first,partner)

    #接收第二张牌
    def observe_second(self, position_first: int, position_second: int, value_second: int) -> None:
        partner = self.state.partner_ind(position_second)
        super().observe_second(position_first,position_second,value_second)
        self.refresh(position_second,partner)

    #====================遗忘====================

    #记录当前已知但尚未记忆的位置
    def remember_known(self) -> None:
        if self.forget is None:
            return
        for position in self.state.active_positions():
            if self.state.par[position]>0 and not self.forget.memories[position]:
                self.forget.push(position)

    #遗忘一个位置和其配对的所有信息并将值放回未访问
    def drop(self, position: int) -> None:
        if self.forget is None or not 1<=position<=2*self.size:
            return
        partner = self.state.partner_ind(position)
        if partner<=0:
            return
        positions = (position,) if partner==position else (position,partner)
        for pos in positions:
            insort(self.state.unused,self.state.val[pos])
            self.state.val[pos],self.state.par[pos] = 0,0
            self.forget.pop(pos)

    #丢弃失效记忆
    def update_memory(self) -> None:
        if self.forget is None:
            return
        for position in self.state.active_positions():
            if self.state.par[position]>0 and not self.forget.memories[position]:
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

        #分配长期记忆槽
        self.forget.sync(self.state)

        #结算短期记忆遗忘
        self.forget.update()

        #同步遗忘及自动补全
        self.update_memory()

        #清空本轮刷新记录
        self.forget.refreshed.clear()

class ClassicGreedyPlayer(ClassicAgentPlayer):
    #====================初始化====================

    cases = ("caseDxDx","casePxyDxDy","casePxyPxy","casePxyDxPy","casePxyDx","casePxyPxPy","casePxyPx","caseN")

    def __init__(self, state: ClassicPlayerState, mode: str, forget: Forget | None = None, *, seed: int | None = None):
        super().__init__(state,mode,forget)
        root = RNG(seed)
        self.seed = root.seed
        self.rng = root.fork("player")
        self.explore = Explore(self.size,root.fork("explore"))
        if forget is not None and seed is not None:
            forget.rng = root.fork("forget")
        self.case = "caseN"
        self.positions = ()

    #====================难度接口====================

    #根据记忆参数创建玩家
    @classmethod
    def from_difficulty(cls, state: ClassicPlayerState, mode: str, *,
                        slots: int | None = None, P_slots: int | None = None,
                        D_slots: int = 1, limit: int = 0, prob: float = 0,
                        seed: int | None = None):
        forget = Forget(state.size,slots,limit,prob,P_slots=P_slots,D_slots=D_slots)
        return cls(state,mode,forget,seed=RNG(seed).seed)

    #====================记忆刷新====================

    #刷新选中Case涉及的牌值及其配对位置
    def refresh_case(self) -> None:
        if self.forget is None:
            return
        state = self.state
        values = {state.val[i] for i in self.positions if state.par[i]>0}
        for i in state.active_positions():
            if state.par[i]>0 and state.val[i] in values:
                self.forget.push(i)
                if state.par[i]!=i:
                    self.forget.push(state.par[i])

    #====================操作====================

    #选择第一张牌的策略
    def choose_case_first(self) -> None:
        positions = self.state.greedy_case_positions()
        for case in self.cases:
            if not positions[case]:
                continue
            self.case = case
            if case=="caseN":
                self.positions = (self.explore.choose(self.state.status_positions("U")),)
            else:
                self.positions = self.rng.choice(positions[case])
                self.refresh_case()
            return
        raise RuntimeError("不存在可执行的贪心策略")

    #选择第二张牌的策略
    def choose_case_second(self, position_first: int, value_first: int) -> None:
        for pos in self.state.value_positions(value_first):
            if pos!=position_first:
                self.case = "caseCxDx" if self.state.status_at(pos)=="D" else "caseCxPx"
                self.positions = (pos,)
                self.refresh_case()
                return
        self.case = "caseCxN"
        self.positions = (self.explore.choose(self.state.status_positions("U")),)

    #选择第一张牌
    def choose_first(self, candidates: tuple[int,...]) -> int:
        self.choose_case_first()
        if self.positions[0] not in candidates:
            raise ValueError(f"非法选牌位置 {self.positions[0]}")
        return self.positions[0]

    #选择第二张牌
    def choose_second(self, position_first: int, value_first: int, candidates: tuple[int,...]) -> int:
        self.choose_case_second(position_first,value_first)
        if self.positions[0] not in candidates:
            raise ValueError(f"非法选牌位置 {self.positions[0]}")
        return self.positions[0]

class ClassicStrongFullGreedyPlayer(ClassicGreedyPlayer):
    #====================初始化====================

    cases = ("caseDxDx","casePxyDxDy","casePxyPxy","casePxyPxPy","casePxyPx","caseN","casePxyDxPy","casePxyDx")

    def __init__(self, state: ClassicPlayerState, *, seed: int | None = None):
        super().__init__(state,"full",seed=seed)

    #====================难度接口====================

    #强Bot固定完全记忆
    @classmethod
    def from_difficulty(cls, state: ClassicPlayerState, mode: str, **kwargs):
        raise ValueError("强Bot固定使用完全记忆")

    def choose_case_second(self, position_first: int, value_first: int) -> None:
        for pos in self.state.value_positions(value_first):
            if pos!=position_first:
                if self.state.status_at(pos)=="D":
                    self.case = "caseCxDx"
                    self.positions = (pos,)
                elif self.case=="caseN" and self.state.status_positions("U"):
                    # 第一张牌来自caseN探索时继续探索U，避免落入caseCxPx；
                    # 其他case沿既有P组结构处理，保证PxyPxy/PxyPx等判定不被破坏。
                    self.case = "caseCxN"
                    self.positions = (self.explore.choose(self.state.status_positions("U")),)
                else:
                    self.case = "caseCxPx"
                    self.positions = (pos,)
                self.refresh_case()
                return
        self.case = "caseCxN"
        self.positions = (self.explore.choose(self.state.status_positions("U")),)