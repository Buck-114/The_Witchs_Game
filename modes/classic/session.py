from ..rng import RNG
from .loop import ClassicGame
from .player import ClassicPlayerState,ClassicUIPlayer,ClassicGreedyPlayer,ClassicStrongFullGreedyPlayer
from .witch import ClassicWitchState,ClassicEvaluationWitch

#====================难度参数====================

PLAYER = {
    "single":((2,0,0,0),(2,0,1,.5),(2,0,1,0),(4,0,0,0),None),
    "full":((2,0,0,0),(2,1,1,0),(4,1,1,0),None,"strong")
}
RATES = (0,.5,.5,.2,0)

#====================对局控制====================

class Session(ClassicGame):
    def __init__(self, config, human_witch):
        n = config["n"]
        mode = config["pairing"]
        self.level = config["difficulty"]
        self.human_witch = human_witch
        root = RNG(config.get("seed"))
        self.seed = root.seed
        self.gate = root.fork("gate")
        self.action = root.fork("action")
        values = [i for i in range(1,n+1) for _ in range(2)]
        root.fork("deck").shuffle(values)
        state = ClassicPlayerState(n)
        params = PLAYER[mode][self.level]
        if not human_witch:
            player = ClassicUIPlayer(state,mode)
        elif params=="strong":
            player = ClassicStrongFullGreedyPlayer(state,seed=self.seed)
        elif params is None:
            player = ClassicGreedyPlayer(state,mode,seed=self.seed)
        else:
            p,d,limit,prob = params
            player = ClassicGreedyPlayer.from_difficulty(state,mode,P_slots=p,D_slots=d,limit=limit,prob=prob,seed=self.seed)
        witch = ClassicEvaluationWitch(ClassicWitchState(n,[0]+values),mode,self.seed)
        witch.rng = root.fork("witch")
        super().__init__(n,player,witch,mode)
        self.board = witch.state
        self.opened = {}

    #可选位置
    def available(self):
        return tuple(i for i in self.board.active_positions() if i not in self.opened)

    #玩家Bot选牌
    def pick(self):
        if self.opened:
            i,x = next(iter(self.opened.items()))
            return self.player.choose_second(i,x,self.available())
        return self.player.choose_first(self.available())

    #魔女决策及公开牌面
    def reveal(self, i, source=None):
        if self.finished() or len(self.opened)>=2 or i not in self.available():
            raise ValueError("无效翻牌")
        choices = self.board.equiv_positions(i)
        if self.human_witch:
            if source not in choices:
                raise ValueError("无效换牌")
        elif self.level<2:
            source = i
        elif len(choices)>1 and self.gate.random()<RATES[self.level]:
            source = self.action.choice(choices)
        first = next(iter(self.opened),None)
        if source is not None:
            self.board.swap(i,source)
            value = self.witch.show(i)
            if first is None:
                self.board.update_first(i,value)
            else:
                self.board.update_second(first,i,value)
        elif first is None:
            value = self.witch.show_first(i,choices)
        else:
            value = self.witch.show_second(first,i,choices)
        if first is None:
            self.player.observe_first(i,value)
        else:
            self.player.observe_second(first,i,value)
        self.opened[i] = value

    #双方统一结算
    def settle(self):
        a,b = self.opened
        matched = self.opened[a]==self.opened[b]
        if not matched and not self.human_witch and self.level==1 and self.gate.random()<.5:
            self.board.swap(a,b)
        self.player.finish_turn(a,b,matched)
        self.witch.finish_turn(a,b,matched)
        self.active -= int(matched)
        self.opened.clear()
        if not self.finished():
            self.round += 1
