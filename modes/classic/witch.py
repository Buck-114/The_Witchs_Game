from ..common import State,Witch
from ..rng import RNG

from .graph import layout
from .greedy import single_witch,witch


#====================魔女真实状态====================

class ClassicWitchState(State):
    real = True

    def __init__(self,size,values):
        super().__init__(size,values)

    def swap(self,a,b):
        self.val[a],self.val[b] = (
            self.val[b],
            self.val[a]
        )


#====================魔女====================

class ClassicWitch(Witch):
    def __init__(self,state,mode,seed=None,kind="greedy",rate=0):
        super().__init__(state,mode)

        if mode not in ("single","full"):
            raise ValueError("非法游戏目标")

        if kind not in ("plain","greedy","io","ui"):
            raise ValueError("非法魔女模式")

        if not 0<=rate<=1:
            raise ValueError("非法概率")

        self.kind = kind
        self.rate = rate

        root = RNG(seed)

        self.seed = root.seed

        self.gate = root.fork("gate")
        self.action = root.fork("action")

        #实验统计
        self.decisions = 0
        self.blunders = 0
        self.swaps = 0

    #====================选择交换来源====================

    def choose_source(self,pos,choices,first=None):
        #唯一合法位置
        if len(choices)==1:
            return choices[0]

        #图形界面
        if self.kind=="ui":
            raise ValueError("请指定交换位置")

        #控制台
        if self.kind=="io":
            return int(
                input(f"换牌位置{choices} ")
            )

        #普通模式
        if self.kind=="plain":
            return pos

        #====================贪心模式====================

        self.decisions += 1

        #随机失误
        if self.rate and self.gate.random()<self.rate:
            self.blunders += 1

            return self.action.choice(choices)

        #构建状态图
        key,moves = layout(
            self.state,
            first
        )

        action = moves[pos][0]

        #根据游戏目标选择策略
        if self.mode=="single":
            reply = single_witch(key,action)
        else:
            reply = witch(key,action)

        #映射实际位置
        for i in choices:
            if moves[i]==(action,reply):
                return i

        raise ValueError(
            f"非法魔女响应 {action} {reply}"
        )

    #====================统一展示====================

    def reveal(self,pos,choices,first=None):
        source = self.choose_source(
            pos,
            choices,
            first
        )

        if source not in choices:
            raise ValueError("非法换牌位置")

        self.state.swap(pos,source)

        x = self.show(pos)

        if first is None:
            self.state.update_first(pos,x)
        else:
            self.state.update_second(first,pos,x)

        return x

    #====================翻牌接口====================

    def show_first(self,i,choices):
        return self.reveal(i,choices)

    def show_second(self,a,b,choices):
        return self.reveal(b,choices,a)

    #====================回合结算====================

    def finish_turn(self,a,b,matched):
        if matched:
            self.remove(a,b)

        elif self.kind=="plain":
            if self.rate and self.gate.random()<self.rate:
                self.state.swap(a,b)

                self.swaps += 1


#兼容现有实验工具
ClassicGreedyWitch = ClassicWitch


#====================魔女创建接口====================

def create_witch(state: ClassicWitchState,mode: str,
                 params="greedy",seed=None) -> ClassicWitch:

    if isinstance(params,str):
        kind = params
        rate = 0

    else:
        kind,rate = params

    return ClassicWitch(
        state,
        mode,
        seed,
        kind,
        rate
    )