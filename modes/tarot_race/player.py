#====================塔罗竞速玩家====================
#每名玩家独立维护自己的牌桌状态。
#双方接收相同的公开观察结果，分别完成信息更新。
#玩家决策只能使用自身状态及当前公开对局信息。

from dataclasses import dataclass

from ..common import State


#====================玩家牌桌状态====================
#玩家只记录已经观察或能够推断出的牌值。
#未知位置不保存真实牌面。

class RacePlayerState(State):
    mode = "player"


#====================回合信息====================
#双方共享公开规则和计分信息, 各自维护独立的观察牌桌。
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


#====================玩家接口====================
#玩家独立完成牌面观察及回合结算。
#具体玩家通过重写choose方法实现不同的操作模式。

class RacePlayer:
    #初始化玩家牌桌
    def __init__(self, state: RacePlayerState):
        self.state = state

    #====================玩家选牌====================
    #第一张决策时opened为空。
    #第二张决策时opened包含第一张牌的位置及牌值。

    #根据自身牌桌及对局信息选择合法位置
    def choose(self, view: RaceView, candidates: tuple[int, ...]) -> int:
        raise NotImplementedError

    #====================牌面观察====================
    #正常翻牌和魔女启示共用单张观察逻辑。
    #翻开关联位置时，同时确定原关联位置的牌值。

    #观察指定位置并执行自动补全
    def observe(self, position, value):
        self.state.expose(position, value)
        self.state.complete()

    #====================回合结算====================
    #配对成功时移除两个位置。
    #亢奋阶段配对失败时建立关联关系。
    #疲倦阶段配对失败时保留两个确定位置。

    #根据公开结算结果更新玩家牌桌
    def finish_turn(self, first, second, matched, hidden):
        if matched:
            self.state.remove(first, second)
        elif hidden:
            self.state.par[first] = second
            self.state.par[second] = first


#====================随机玩家====================
#从全部合法位置中随机选择一张牌。
#主要用于基础规则测试及后续策略对照。

class RaceRandomPlayer(RacePlayer):
    #初始化玩家牌桌及独立随机源
    def __init__(self, state, rng):
        super().__init__(state)

        self.rng = rng

    #等概率选择一个合法位置
    def choose(self, view, candidates):
        return self.rng.choice(candidates)


#====================控制台玩家====================
#通过控制台输入实际翻牌位置。
#非法输入不会消耗行动机会。

class RaceIOPlayer(RacePlayer):
    #读取并检查玩家输入的位置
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


#====================图形界面玩家====================
#真人翻牌操作由界面直接提交给对局流程。
#玩家实例仍然负责观察牌面及维护自身状态。

class RaceUIPlayer(RacePlayer):
    #等待界面提交翻牌位置
    def choose(self, view, candidates):
        raise RuntimeError("等待界面提交翻牌位置")


#====================玩家创建接口====================
#不同玩家分别创建独立的RacePlayerState。
#允许直接传入自定义玩家实例，方便后续接入Bot。

def create_player(size, strategy, rng):
    if isinstance(strategy, RacePlayer):
        return strategy

    state = RacePlayerState(size)

    if strategy == "random":
        return RaceRandomPlayer(state, rng)

    if strategy == "io":
        return RaceIOPlayer(state)

    if strategy == "ui":
        return RaceUIPlayer(state)

    raise ValueError("非法玩家类型")