from ..common import *
from .player import *
from .witch import *

class RaceGame:
    #====================初始化====================

    # 传入玩家接口和魔女接口以及部分对局参数
    def __init__(self, size: int, player1: RacePlayer, player2: RacePlayer, witch: RaceWitch, goal: int):
        self.size=size
        self.player1=player1
        self.player2=player2
        self.witch=witch
        self.round=1
        self.goal=goal

    #====================结束判定====================

    def finished(self) -> bool:
        return (self.player1.score == self.goal or self.player2.score == self.goal)

    def winner(self) -> str:
        return (self.player1.name if self.player1.score == self.goal else self.player2.name)

    #====================单回合====================

    def play_turn(self) -> None:

        #回合头
        print(f"第{self.round}回合开始")

        #判断本回合行动玩家
        self.player=self.player1 if self.round%2==1 else self.player2
        print(f"轮到{self.player.name}行动")

        #向玩家请求第一个位置
        candidates=self.witch.state.active_positions()
        first=self.player.choose_first(candidates)
        print(f"玩家选择卡牌{first}")

        #向魔女请求第一个返回
        candidates=self.witch.state.equiv_positions(first)
        first_value=self.witch.show_first(first, candidates)

        #所有玩家接收第一个值
        self.player1.observe_first(first, first_value)
        self.player2.observe_first(first, first_value)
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
        self.player1.observe_second(first, second, second_value)
        self.player2.observe_second(first, second, second_value)
        print(f"{second}处的卡牌值为{second_value}")
    
        #判定是否成功配对
        matched = first_value == second_value
        print("配对成功" if matched else "配对失败")

        #移除成功配对并更新分数
        self.player1.finish_turn(first, second, matched)
        self.player2.finish_turn(first, second, matched)
        self.witch.finish_turn(first, second, matched)
        self.player.get_score(matched)
        

    #====================整局====================

    def run(self) -> None:
        while True:
            self.play_turn()
            if self.finished():
                break
            self.round += 1
        print(f"对局结束, 共用{self.round}回合")
        print(f"{self.winner()}胜出")


if __name__ == "__main__":
    n=12
    goal=2
    player1_state=RacePlayerState(n)
    player2_state=RacePlayerState(n)
    player1=RaceIOPlayer(player1_state, "玩家1", 0, goal)
    player2=RaceIOPlayer(player2_state, "玩家2", 0, goal)
    witch_state=RaceWitchState(n, [0]+[i
                                       for i in range(1, n+1)
                                       for _ in range(2)])
    witch=RaceWitch(witch_state, 0.5)
    game=RaceGame(n, player1, player2, witch, goal)
    game.run()