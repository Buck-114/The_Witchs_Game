#========== 塔罗竞速玩家 ==========
from dataclasses import dataclass

from ..common import State
from .algorithms.greedy import choose_position
from .config import FATIGUE_INITIAL


#========== 玩家牌桌状态 ==========
class RacePlayerState(State):
    mode = "player"


#========== 回合信息 ==========
@dataclass(frozen = True)
class RaceView:
    turn: int
    scores: tuple[int, int]
    current: int
    goal: int
    fatigue: int
    limit: int
    rest: int
    cycle: int
    opened: tuple[tuple[int, int], ...]
    last_revelation: tuple[int, int] | None
    first_explored: bool = False
    destiny: tuple[int, ...] = ()
    destiny_score: int = 2
    initial_limit: int = FATIGUE_INITIAL


#========== 玩家接口 ==========
class RacePlayer:
    # 初始化玩家独立牌桌
    def __init__(self, state: RacePlayerState):
        self.state = state

    # 根据自身牌桌及公开信息选择合法位置
    def choose(self, view: RaceView, candidates: tuple[int, ...]) -> int:
        raise NotImplementedError

    # 观察指定位置并执行自动补全
    def observe(self, position, value):
        self.state.expose(position, value)
        self.state.complete()

    # 根据公开结算结果更新玩家牌桌
    def finish_turn(self, first, second, matched, hidden):
        if matched:
            self.state.remove(first, second)
        elif hidden:
            self.state.par[first] = second
            self.state.par[second] = first


#========== 贪心玩家 ==========
class RaceBot(RacePlayer):
    # 根据玩家记忆及公开信息选择合法位置
    def choose(self, view, candidates):
        return choose_position(self.state, view, candidates)


#========== 随机玩家 ==========
class RaceRandomPlayer(RacePlayer):
    # 初始化玩家牌桌及独立随机源
    def __init__(self, state, rng):
        super().__init__(state)

        self.rng = rng

    # 等概率选择一个合法位置
    def choose(self, view, candidates):
        return self.rng.choice(candidates)


#========== 控制台玩家 ==========
class RaceIOPlayer(RacePlayer):
    # 读取并检查玩家输入的位置
    def choose(self, view, candidates):
        while True:
            try:
                position = int(
                    input(f"玩家{view.current+1} 选牌 {candidates} ")
                )

                if position in candidates:
                    return position

            except ValueError:
                pass

            print("请选择合法位置")


#========== 图形界面玩家 ==========
class RaceUIPlayer(RacePlayer):
    # 真人翻牌由界面直接提交
    def choose(self, view, candidates):
        raise RuntimeError("等待界面提交翻牌位置")


#========== 玩家创建接口 ==========

# 根据策略创建独立玩家实例
def create_player(size, strategy, rng):
    if isinstance(strategy, RacePlayer):
        return strategy

    state = RacePlayerState(size)

    if strategy == "bot":
        return RaceBot(state)

    if strategy == "random":
        return RaceRandomPlayer(state, rng)

    if strategy == "io":
        return RaceIOPlayer(state)

    if strategy == "ui":
        return RaceUIPlayer(state)

    raise ValueError("非法玩家类型")