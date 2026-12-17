#====================Classic玩家====================
#玩家通过观察公开牌面维护自己的牌桌信息。
#自动玩家根据策略生成候选位置，再完成探索或候选选择。
#遗忘机制只影响玩家掌握的信息，不改变真实牌桌。

from bisect import insort

from ..common import State, Player
from ..rng import RNG

from .algorithms.greedy import player_candidates


#====================玩家牌桌状态====================

class ClassicPlayerState(State):
    mode = "player"


#====================经典配对玩家接口====================

class ClassicPlayer(Player):
    #初始化玩家牌桌及配对目标
    def __init__(self, state: ClassicPlayerState, mode: str):
        super().__init__(state, mode)


#====================探索系统====================
#每个探索周期生成所有位置的随机排列。
#依次取出仍然合法的未知位置，排列耗尽后重新生成。

class Explore:
    #初始化探索范围及随机源
    def __init__(self, size, rng):
        self.size = 2*size
        self.rng = rng
        self.positions = []

    #从当前探索序列中选择一个合法未知位置
    def choose(self, candidates):
        available = set(candidates)

        if not available:
            raise ValueError("不存在未知候选位置")
        if min(available) < 1 or max(available) > self.size:
            raise ValueError("探索候选位置无效")

        while True:
            if not self.positions:
                self.positions = self.rng.permutation(self.size)

            position = self.positions.pop()

            if position in available:
                return position


#====================遗忘系统====================
#每个已知位置对应一条记忆记录。
#长期记忆通过P槽和D槽保存，短期记忆受到时间和概率限制。
#同一回合内重新观察或主动使用的信息不会立即遗忘。

class Forget:
    #初始化记忆容量、遗忘期限及遗忘概率
    def __init__(self, size, *, P_slots, D_slots, limit, probability):
        self.size = size
        self.P_slots = P_slots
        self.D_slots = D_slots

        if not 0 <= self.P_slots <= 2*size:
            raise ValueError("P槽数量非法")
        if not 0 <= self.D_slots <= 2*size:
            raise ValueError("D槽数量非法")
        if limit < 0 or not 0 <= probability <= 1:
            raise ValueError("遗忘参数非法")

        self.limit = limit
        self.probability = probability
        self.rng = None

        #位置是否被记忆、记忆类型及未刷新回合数
        self.memories = [False]*(2*size+1)
        self.types = [None]*(2*size+1)
        self.times = [0]*(2*size+1)

        #本回合已刷新的位置
        self.refreshed = set()

        #首次记录顺序及确定信息产生顺序
        self.order = {}
        self.recent = []

        #长期记忆槽
        self.p_memory = set()
        self.d_memory = set()

    #====================记忆管理====================

    #记录或刷新一个位置的记忆
    def remember(self, position):
        if not self.memories[position]:
            self.types[position] = "short"
            self.order[position] = None

        self.memories[position] = True
        self.times[position] = 0
        self.refreshed.add(position)

    #清除一个位置对应的全部记忆记录
    def discard(self, position):
        if position in self.recent:
            self.recent.remove(position)

        self.order.pop(position, None)
        self.p_memory.discard(position)
        self.d_memory.discard(position)
        self.refreshed.discard(position)

        self.memories[position] = False
        self.types[position] = None
        self.times[position] = 0

    #====================长期记忆分配====================
    #首先保留已有P槽信息。
    #随后将最新确定的信息优先分配至D槽。
    #最后按照首次记录顺序补足剩余P槽。

    #根据当前牌桌重新分配长期记忆槽
    def assign_slots(self, state):
        known_positions = {
            position
            for position in self.order
            if state.par[position] > 0
        }

        determined_positions = {
            position
            for position in known_positions
            if state.par[position] == position
        }

        #保留仍然有效的P槽
        self.p_memory &= known_positions

        #更新确定信息的产生顺序
        self.recent = [
            position
            for position in self.recent
            if position in determined_positions
        ]

        for position in self.order:
            if position in determined_positions and position not in self.recent:
                self.recent.append(position)

        #D槽优先保留最近确定的信息
        candidates = [
            position
            for position in reversed(self.recent)
            if position not in self.p_memory
        ]
        self.d_memory = set(candidates[:self.D_slots])

        #P槽优先保留较早记录的信息
        for position in self.order:
            if len(self.p_memory) >= self.P_slots:
                break

            if position in known_positions and position not in self.d_memory:
                self.p_memory.add(position)

        #同步所有已知位置的记忆类型
        for position in known_positions:
            self.types[position] = (
                "long"
                if position in self.p_memory or position in self.d_memory
                else "short"
            )

    #====================遗忘结算====================
    #长期记忆和本回合刷新过的记忆不参与遗忘。
    #其余记忆先检查保存期限，再进行概率遗忘。

    #更新短期记忆的保存时间并执行遗忘
    def age_memory(self):
        for position in range(1, 2*self.size+1):
            if self.types[position] != "short":
                continue
            if position in self.refreshed:
                continue

            self.times[position] += 1

            if self.times[position] > self.limit:
                self.discard(position)
                continue

            if self.probability and self.rng.random() < self.probability:
                self.discard(position)


#====================控制台玩家====================
#通过控制台直接输入所选位置。

class ClassicIOPlayer(ClassicPlayer):
    #读取第一张牌的位置
    def choose_first(self, candidates):
        return int(input(f"选择第一张牌{candidates} "))

    #读取第二张牌的位置
    def choose_second(self, position_first, value_first, candidates):
        return int(
            input(f"第一张牌为{value_first}，选择第二张牌{candidates} ")
        )


#====================图形界面玩家====================
#选牌操作由界面直接传入对局流程。
#玩家实例仍然负责观察及维护公开牌桌。

class ClassicUIPlayer(ClassicPlayer):
    #等待界面指定第一张牌
    def choose_first(self, candidates):
        raise RuntimeError("等待玩家选择第一张牌")

    #等待界面指定第二张牌
    def choose_second(self, position_first, value_first, candidates):
        raise RuntimeError("等待玩家选择第二张牌")


#====================自动玩家====================
#自动玩家可以使用完全记忆或有限记忆。
#有限记忆玩家需要在观察及结算过程中同步记忆模型。

class ClassicAgentPlayer(ClassicPlayer):
    #初始化玩家及可选的记忆模型
    def __init__(self, state, mode, forget = None):
        super().__init__(state, mode)

        if forget is not None and forget.size != self.size:
            raise ValueError("记忆模型与牌组大小不一致")

        self.forget = forget

        if self.forget is not None:
            self.remember_known()
            self.forget.assign_slots(self.state)
            self.forget.refreshed.clear()

    #====================记忆刷新====================
    #自动补全产生的新信息同样需要计入记忆模型。
    #已存在的记忆不会因为自动检查而重复刷新。

    #登记尚未进入记忆模型的已知位置
    def remember_known(self):
        if self.forget is None:
            return

        for position in self.state.active_positions():
            if self.state.par[position] > 0 and not self.forget.memories[position]:
                self.forget.remember(position)

    #刷新翻开位置及其原有关联位置
    def refresh(self, position, partner):
        if self.forget is None:
            return

        self.forget.remember(position)

        if partner > 0 and partner != position:
            self.forget.remember(partner)

        self.remember_known()

    #====================观察====================
    #翻牌可能解除原有关联，因此需要提前保存原关联位置。

    #观察第一张牌并刷新相关记忆
    def observe_first(self, position_first, value_first):
        partner_first = self.state.par[position_first]

        super().observe_first(position_first, value_first)
        self.refresh(position_first, partner_first)

    #观察第二张牌并刷新相关记忆
    def observe_second(self, position_first, position_second, value_second):
        partner_second = self.state.par[position_second]

        super().observe_second(
            position_first,
            position_second,
            value_second
        )
        self.refresh(position_second, partner_second)

    #====================遗忘处理====================
    #确定牌可以单独遗忘。
    #关联牌的两个位置必须一并遗忘，避免保留不完整的关联信息。

    #遗忘指定位置及其关联位置
    def forget_group(self, position):
        if self.forget is None:
            return

        partner = self.state.par[position]

        if partner <= 0:
            return

        positions = (
            (position,)
            if position == partner
            else (position, partner)
        )

        for target_position in positions:
            insort(
                self.state.unused,
                self.state.val[target_position]
            )

            self.state.val[target_position] = 0
            self.state.par[target_position] = 0
            self.forget.discard(target_position)

    #将记忆模型中的遗忘结果同步至玩家牌桌
    def update_memory(self):
        if self.forget is None:
            return

        for position in self.state.active_positions():
            if self.state.par[position] > 0 and not self.forget.memories[position]:
                self.forget_group(position)

        self.state.complete()
        self.remember_known()

    #====================回合结算====================

    #移除成功配对的位置及对应记忆
    def remove(self, position_first, position_second):
        super().remove(position_first, position_second)

        if self.forget is not None:
            self.forget.discard(position_first)
            self.forget.discard(position_second)

    #先结算配对，再分配记忆槽并执行遗忘
    def finish_turn(self, position_first, position_second, matched):
        super().finish_turn(position_first, position_second, matched)

        if self.forget is None:
            return

        self.forget.assign_slots(self.state)
        self.forget.age_memory()
        self.update_memory()

        self.forget.refreshed.clear()


#====================Case贪心玩家====================
#算法负责确定优先操作的候选组。
#玩家负责从等价候选组中选择实际位置，并维护相关记忆。

class ClassicGreedyPlayer(ClassicAgentPlayer):
    strategy = "classic"

    #初始化贪心玩家及各自独立的随机源
    def __init__(self, state, mode, forget = None, *, seed = None):
        super().__init__(state, mode, forget)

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
    #主动使用某组信息进行决策时，同时刷新相关同值牌及关联牌。

    #刷新当前候选组涉及的所有已知位置
    def refresh_case(self):
        if self.forget is None:
            return

        state = self.state

        values = {
            state.val[position]
            for position in self.positions
        }

        for position in state.active_positions():
            partner = state.par[position]

            if partner > 0 and state.val[position] in values:
                self.forget.remember(position)

                if partner != position:
                    self.forget.remember(partner)

    #====================统一选牌====================
    #候选组为None时，进入未知位置探索。
    #存在已知候选组时，在合法候选组之间随机选择。

    #根据当前策略及首张位置选择实际翻牌位置
    def choose(self, candidates, first = None):
        case, groups = player_candidates(
            self.state,
            self.strategy,
            first
        )
        self.case = case

        #探索未知位置
        if groups is None:
            unknown_positions = tuple(
                position
                for position in candidates
                if self.state.par[position] == 0
            )

            position = self.explore.choose(unknown_positions)
            self.positions = (position,)

        #选择已知候选组
        else:
            available = set(candidates)

            candidate_groups = tuple(
                group
                for group in groups
                if group[0] in available
            )

            if not candidate_groups:
                raise ValueError(f"不存在合法候选位置 {case}")

            self.positions = self.rng.choice(candidate_groups)
            self.refresh_case()

        return self.positions[0]

    #选择第一张牌
    def choose_first(self, candidates):
        return self.choose(candidates)

    #根据第一张牌的位置选择第二张牌
    def choose_second(self, position_first, value_first, candidates):
        return self.choose(candidates, position_first)


#====================图贪心玩家====================
#图贪心与Case贪心共用实际位置选择流程。
#区别仅在于候选动作的生成方式。

class ClassicGraphPlayer(ClassicGreedyPlayer):
    strategy = "graph"

    #初始化完全配对图贪心玩家
    def __init__(self, state, *, seed = None):
        super().__init__(state, "full", seed = seed)


#====================玩家创建接口====================

#根据操作模式及记忆参数创建玩家实例
def create_player(state: ClassicPlayerState, mode: str,
                  params = "classic", seed = None) -> ClassicPlayer:

    #真人玩家
    if params == "io":
        return ClassicIOPlayer(state, mode)
    if params == "ui":
        return ClassicUIPlayer(state, mode)

    #完全记忆图贪心
    if params == "graph":
        if mode != "full":
            raise ValueError("图贪心仅支持完全配对")

        return ClassicGraphPlayer(state, seed = seed)

    #完全记忆Case贪心
    if params == "classic":
        return ClassicGreedyPlayer(state, mode, seed = seed)

    #有限记忆Case贪心
    if not isinstance(params, tuple) or len(params) != 4:
        raise ValueError("非法玩家策略")

    p_slots, d_slots, limit, probability = params

    forget = Forget(
        state.size,
        P_slots = min(p_slots, 2*state.size),
        D_slots = min(d_slots, 2*state.size),
        limit = limit,
        probability = probability
    )

    return ClassicGreedyPlayer(
        state,
        mode,
        forget,
        seed = seed
    )