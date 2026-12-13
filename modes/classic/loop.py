"""Classic 同步对局框架，供 IO / Agent 使用；具体过程由你实现。

魔女直接修改自己的 state，评测机读取它，不另存真实牌桌。
窗口需要分步提交输入，暂不在这里实现窗口控制器。
"""
from ..common import *
from .player import *
from .witch import *

class ClassicGame:
    #====================初始化====================

    # 传入玩家接口和魔女接口以及部分对局参数
    def __init__(self, size: int, player: ClassicPlayer, witch: ClassicWitch, mode: str = "single"):
        self.size=size
        self.player=player
        self.witch=witch
        self.mode=mode
        self.round=1
        self.active=size

    #====================结束判定====================

    def finished(self) -> bool:
        if self.mode=="single":
            return self.active != self.size
        else:
            return self.active == 0

    #====================单回合====================

    def play_turn(self) -> None:

        #回合头
        print(f"第{self.round}回合开始")

        #向玩家请求第一个位置
        candidates=self.witch.state.active_positions()
        first=self.player.choose_first(candidates)
        print(f"玩家选择卡牌{first}")

        #向魔女请求第一个返回
        candidates=self.witch.state.equiv_positions(first)
        first_value=self.witch.show_first(first, candidates)

        #玩家接收第一个值
        self.player.observe_first(first, first_value)
        print(f"{first}处的卡牌值为{first_value}")

        #向玩家请求第二个位置
        candidates=tuple(position 
                         for position in self.witch.state.active_positions()
                         if position != first)
        second=self.player.choose_second(first, first_value, candidates)
        print(f"玩家选择卡牌{second}")

        #向魔女请求第二个返回
        candidates=self.witch.state.equiv_positions(second)
        second_value=self.witch.show_second(first, second, candidates)

        #玩家接收第二个值
        self.player.observe_second(first, second, second_value)
        print(f"{second}处的卡牌值为{second_value}")

    
        #判定是否成功配对
        matched = first_value == second_value
        print("配对成功" if matched else "配对失败")

        #先更新剩余对数并判断终局，再统一结算双方状态
        if matched:
            self.active -= 1

        self.player.finish_turn(first, second, matched)
        self.witch.finish_turn(first, second, matched)
        

    #====================整局====================

    def run(self) -> None:
        while True:
            self.play_turn()
            if self.finished():
                break
            self.round += 1
        print(f"对局结束, 共用{self.round}回合")


# 创建两侧 state、IOPlayer/IOWitch 和 ClassicJudge，然后调用 run()。
# 从项目根目录启动：python -m modes.classic.loop
if __name__ == "__main__":
    tot=0
    round=100
    cnt=0

    for i in range(round):
        n = 8
        mode = "full"
        player_state=ClassicPlayerState(n)
        player=ClassicGreedyPlayer(player_state, mode)
        ioplayer=ClassicIOPlayer(player_state, mode)
        strongplayer=ClassicStrongFullGreedyPlayer(player_state)
        witch_state=ClassicWitchState(n, [0]+[i 
                                        for i in range(1, n+1)
                                        for _ in range(2)])
        witch=ClassicEvaluationWitch(witch_state, mode)
        iowitch=ClassicIOWitch(witch_state, mode)
        game=ClassicGame(n, strongplayer, witch, mode)
        game.run()
        tot+=game.round
        if game.round == ((5*n-1)//2 if mode == "full" else (n+1)//2+3):
            cnt+=1
    print(tot/round)
    print(cnt)