#====================Classic魔女====================
#魔女维护完整的真实牌桌。
#每次翻牌时从合法等价位置中选择展示来源。
#普通魔女只在回合结束后尝试交换未配对的两张牌。

from ..common import State, Witch
from ..rng import RNG

from .algorithms.graph import build_layout
from .algorithms.greedy import single_reply, full_reply


#====================魔女真实牌桌====================

class ClassicWitchState(State):
    mode = "witch"

    #初始化真实牌序
    def __init__(self, size, values):
        super().__init__(size, values)

    #交换两个实际位置的牌值
    def swap(self, first_position, second_position):
        self.val[first_position], self.val[second_position] = (
            self.val[second_position],
            self.val[first_position]
        )


#====================经典配对魔女====================
#io表示控制台操作。
#ui表示图形界面操作。
#plain表示普通回合末交换。
#greedy表示根据当前状态图选择展示来源。

class ClassicWitch(Witch):
    #初始化魔女操作模式、概率参数及随机源
    def __init__(self, state, mode, seed = None,
                 kind = "greedy", rate = 0):

        super().__init__(state, mode)

        if mode not in ("single", "full"):
            raise ValueError("非法游戏目标")
        if kind not in ("plain", "greedy", "io", "ui"):
            raise ValueError("非法魔女模式")
        if not 0 <= rate <= 1:
            raise ValueError("非法概率")

        self.kind = kind
        self.rate = rate

        root = RNG(seed)
        self.seed = root.seed
        self.probability_rng = root.fork("gate")
        self.source_rng = root.fork("action")

        #记录实际发生的决策、随机选择及回合末交换次数
        self.decisions = 0
        self.blunders = 0
        self.swaps = 0

    #====================选择交换来源====================
    #只有一个合法位置时无需决策。
    #贪心模式先判断是否随机操作，再计算最优展示响应。
    #图上的响应最终需要映射回真实牌桌位置。

    #选择当前翻牌实际使用的牌值来源
    def choose_source(self, target_position, candidates, first = None):
        if len(candidates) == 1:
            return candidates[0]

        #真人操作
        if self.kind == "ui":
            raise ValueError("请指定交换位置")
        if self.kind == "io":
            return int(input(f"换牌位置{candidates} "))

        #普通魔女直接展示目标位置
        if self.kind == "plain":
            return target_position

        #随机操作
        self.decisions += 1

        if self.rate and self.probability_rng.random() < self.rate:
            self.blunders += 1
            return self.source_rng.choice(candidates)

        #将实际牌桌转换为标准状态图
        graph_key, position_moves = build_layout(self.state, first)
        action = position_moves[target_position][0]

        #根据游戏目标计算展示响应
        if self.mode == "single":
            reply = single_reply(graph_key, action)
        else:
            reply = full_reply(graph_key, action)

        #将图响应映射回合法交换来源
        for source_position in candidates:
            if position_moves[source_position] == (action, reply):
                return source_position

        raise ValueError(f"非法魔女响应 {action} {reply}")

    #====================统一展示====================
    #先执行真实牌值交换，再更新公开关联关系。

    #根据指定目标位置完成交换及展示
    def reveal(self, target_position, candidates, first = None):
        source_position = self.choose_source(
            target_position,
            candidates,
            first
        )

        if source_position not in candidates:
            raise ValueError("非法换牌位置")

        self.state.swap(target_position, source_position)
        card_value = self.show(target_position)

        if first is None:
            self.state.update_first(target_position, card_value)
        else:
            self.state.update_second(
                first,
                target_position,
                card_value
            )

        return card_value

    #====================翻牌接口====================

    #展示第一张牌
    def show_first(self, position_first, candidates):
        return self.reveal(position_first, candidates)

    #展示第二张牌
    def show_second(self, position_first, position_second, candidates):
        return self.reveal(
            position_second,
            candidates,
            position_first
        )

    #====================回合结算====================
    #配对成功时移除两张牌。
    #普通魔女在配对失败后按照指定概率交换两张牌。

    #结算本回合的移除及交换操作
    def finish_turn(self, position_first, position_second, matched):
        if matched:
            self.remove(position_first, position_second)
        elif self.kind == "plain":
            if self.rate and self.probability_rng.random() < self.rate:
                self.state.swap(position_first, position_second)
                self.swaps += 1


#====================魔女创建接口====================

#根据操作模式及概率参数创建魔女实例
def create_witch(state: ClassicWitchState, mode: str,
                 params = "greedy", seed = None) -> ClassicWitch:

    if isinstance(params, str):
        kind = params
        rate = 0
    else:
        kind, rate = params

    return ClassicWitch(
        state,
        mode,
        seed,
        kind,
        rate
    )