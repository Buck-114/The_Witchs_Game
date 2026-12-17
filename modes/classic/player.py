from bisect import insort

from ..common import State,Player
from ..rng import RNG
from .greedy import options


#====================经典配对玩家状态====================

class ClassicPlayerState(State):
    mode = "player"

#====================经典配对玩家接口====================

class ClassicPlayer(Player):
    def __init__(self, state: ClassicPlayerState, mode: str):
        super().__init__(state, mode)


#====================探索系统====================

class Explore:
    def __init__(self, size, rng):
        self.size = 2*size
        self.rng = rng
        self.positions = []

    def choose(self, candidates):
        available = set(candidates)

        if not available:
            raise ValueError("不存在未知候选位置")
        if min(available) < 1 or max(available) > self.size:
            raise ValueError("探索候选位置无效")

        while True:
            if not self.positions:
                self.positions = self.rng.permutation(
                    self.size
                )
            position = self.positions.pop()

            if position in available:
                return position


class Forget:
    def __init__(self, size, *, P_slots, D_slots, limit, prob):
        self.size = size

        self.P_slots = P_slots
        self.D_slots = D_slots

        if not 0<=self.P_slots<=2*size:
            raise ValueError("P槽数量非法")
        if not 0<=self.D_slots<=2*size:
            raise ValueError("D槽数量非法")
        if limit<0 or not 0<=prob<=1:
            raise ValueError("遗忘参数非法")

        self.limit = limit
        self.prob = prob

        self.rng = None

        self.memories = [False]*(2*size+1)
        self.types = [None]*(2*size+1)
        self.times = [0]*(2*size+1)

        self.refreshed = set()

        self.order = {}
        self.recent = []

        self.P = set()
        self.D = set()

    #====================记忆管理====================

    def push(self, position):
        if not self.memories[position]:
            self.types[position] = "short"
            self.order[position] = None

        self.memories[position] = True
        self.times[position] = 0

        self.refreshed.add(position)

    def pop(self, position):
        if position in self.recent:
            self.recent.remove(position)

        self.order.pop(position, None)

        self.P.discard(position)
        self.D.discard(position)

        self.refreshed.discard(position)

        self.memories[position] = False
        self.types[position] = None
        self.times[position] = 0

    #====================记忆槽分配====================

    def sync(self,state):
        known = {
            i for i in self.order
            if state.par[i]>0
        }

        current = {
            i for i in known
            if state.par[i]==i
        }

        #保留P槽
        self.P &= known

        #更新确定信息产生顺序
        self.recent = [
            i for i in self.recent
            if i in current
        ]

        for i in self.order:
            if i in current and i not in self.recent:
                self.recent.append(i)

        #D槽优先保留新确定信息
        candidates = [
            i for i in reversed(self.recent)
            if i not in self.P
        ]

        self.D = set(
            candidates[:self.D_slots]
        )

        #P槽优先保留旧信息
        for i in self.order:
            if len(self.P)>=self.P_slots:
                break

            if i in known and i not in self.D:
                self.P.add(i)

        #同步类型
        for i in known:
            self.types[i] = (
                "long"
                if i in self.P or i in self.D
                else "short"
            )

    #====================遗忘结算====================

    def update(self):
        for i in range(1,2*self.size+1):
            if self.types[i]!="short":
                continue

            if i in self.refreshed:
                continue

            self.times[i] += 1

            if self.times[i]>self.limit:
                self.pop(i)
                continue

            if self.prob and self.rng.random()<self.prob:
                self.pop(i)


#====================控制台玩家====================

class ClassicIOPlayer(ClassicPlayer):
    def choose_first(self, candidates):
        return int(
            input(f"选择第一张牌{candidates} ")
        )

    def choose_second(self, position_first, value_first, candidates):
        return int(
            input(f"第一张牌为{value_first}，选择第二张牌{candidates} ")
        )


#====================图形界面玩家====================

class ClassicUIPlayer(ClassicPlayer):
    #选牌由UI负责
    def choose_first(self, candidates):
        raise RuntimeError("等待玩家选择第一张牌")

    def choose_second(self, position_first, value_first, candidates):
        raise RuntimeError("等待玩家选择第二张牌")


#====================Agent玩家====================

class ClassicAgentPlayer(ClassicPlayer):
    def __init__(self, state, mode, forget=None):
        super().__init__(state, mode)

        if forget is not None and forget.size!=self.size:
            raise ValueError("记忆模型与牌组大小不一致")

        self.forget = forget

        if self.forget is not None:
            self.remember_known()
            self.forget.sync(self.state)
            self.forget.refreshed.clear()

    #====================记忆刷新====================

    def remember_known(self):
        if self.forget is None:
            return

        for i in self.state.active_positions():
            if self.state.par[i] > 0 and not self.forget.memories[i]:
                self.forget.push(i)

    def refresh(self, position, partner):
        if self.forget is None:
            return

        self.forget.push(position)

        if partner > 0 and partner != position:
            self.forget.push(partner)

        self.remember_known()

    #====================观察====================

    def observe_first(self, position_first, value_first):
        partner_first = self.state.par[position_first]

        super().observe_first(position_first, value_first)

        self.refresh(position_first, partner_first)

    def observe_second(self, position_first, position_second, value_second):
        partner_second = self.state.par[position_second]

        super().observe_second(position_first, position_second, value_second)

        self.refresh(position_second, partner_second)

    #====================遗忘====================

    def drop(self, position):
        if self.forget is None:
            return

        partner = self.state.par[position]

        if partner <= 0:
            return

        positions = (position, ) if position==partner else (position, partner)

        for pos in positions:
            insort(
                self.state.unused,
                self.state.val[pos]
            )

            self.state.val[pos] = 0
            self.state.par[pos] = 0

            self.forget.pop(pos)

    def update_memory(self):
        if self.forget is None:
            return

        for i in self.state.active_positions():
            if self.state.par[i] > 0 and not self.forget.memories[i]:
                self.drop(i)

        self.state.complete()

        self.remember_known()

    #====================结算====================

    def remove(self, position_first, position_second):
        super().remove(position_first, position_second)

        if self.forget is not None:
            self.forget.pop(position_first)
            self.forget.pop(position_second)

    def finish_turn(self, position_first, position_second, matched):
        super().finish_turn(position_first, position_second, matched)

        if self.forget is None:
            return

        self.forget.sync(self.state)
        self.forget.update()

        self.update_memory()

        self.forget.refreshed.clear()


#====================Case贪心玩家====================

class ClassicGreedyPlayer(ClassicAgentPlayer):
    strategy = "classic"

    def __init__(self,state,mode,forget=None,*,seed=None):
        super().__init__(state,mode,forget)

        root = RNG(seed)

        self.seed = root.seed
        self.rng = root.fork("player")

        self.explore = Explore(
            state.size,
            root.fork("explore")
        )

        if forget is not None:
            forget.rng = root.fork("forget")

        self.case = ""
        self.positions = ()

    #====================关联记忆刷新====================

    def refresh_case(self):
        if self.forget is None:
            return

        s = self.state

        values = {
            s.val[i] for i in self.positions
        }

        for i in s.active_positions():
            if s.par[i]>0 and s.val[i] in values:
                self.forget.push(i)

                if s.par[i]!=i:
                    self.forget.push(s.par[i])

    #====================统一选牌====================

    def choose(self,choices,first=None):
        case,groups = options(
            self.state,
            self.strategy,
            first
        )

        self.case = case

        #探索未知位置
        if groups is None:
            unknown = tuple(
                i for i in choices
                if self.state.par[i]==0
            )

            pos = self.explore.choose(unknown)

            self.positions = (pos,)

        #选择已知牌组
        else:
            available = set(choices)

            candidates = tuple(
                group for group in groups
                if group[0] in available
            )

            if not candidates:
                raise ValueError(
                    f"不存在合法候选位置 {case}"
                )

            self.positions = self.rng.choice(candidates)

            self.refresh_case()

        return self.positions[0]

    def choose_first(self,choices):
        return self.choose(choices)

    def choose_second(self,a,x,choices):
        return self.choose(choices,a)


#====================图贪心玩家====================

class ClassicGraphPlayer(ClassicGreedyPlayer):
    strategy = "graph"

    def __init__(self,state,*,seed=None):
        super().__init__(
            state,
            "full",
            seed=seed
        )


#====================玩家创建接口====================

def create_player(state: ClassicPlayerState,mode: str,
                  params="classic",seed=None) -> ClassicPlayer:

    #控制台玩家
    if params=="io":
        return ClassicIOPlayer(state,mode)

    #图形界面玩家
    if params=="ui":
        return ClassicUIPlayer(state,mode)

    #图贪心
    if params=="graph":
        if mode!="full":
            raise ValueError("图贪心仅支持完全配对")

        return ClassicGraphPlayer(
            state,
            seed=seed
        )

    #完全记忆Case贪心
    if params=="classic":
        return ClassicGreedyPlayer(
            state,
            mode,
            seed=seed
        )

    #带遗忘的Case贪心
    if not isinstance(params,tuple) or len(params)!=4:
        raise ValueError("非法玩家策略")

    p,d,limit,prob = params

    forget = Forget(
        state.size,
        P_slots=min(p,2*state.size),
        D_slots=min(d,2*state.size),
        limit=limit,
        prob=prob
    )

    return ClassicGreedyPlayer(
        state,
        mode,
        forget,
        seed=seed
    )