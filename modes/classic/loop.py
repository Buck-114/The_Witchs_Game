from ..rng import RNG
from .player import *
from .witch import *

class ClassicGame:
    #====================初始化====================

    def __init__(self, size: int, player: ClassicPlayer, witch: ClassicWitch, mode: str = "single"):
        self.size = size
        self.player = player
        self.witch = witch
        self.mode = mode
        self.round = 1
        self.active = size

    #====================结束判定====================

    def finished(self) -> bool:
        return self.active != self.size if self.mode == "single" else self.active == 0

    #====================单回合====================

    def play_turn(self) -> None:
        print(f"第{self.round}回合开始")
        state = self.witch.state
        #翻开第一张牌
        first = self.player.choose_first(state.active_positions())
        first_value = self.witch.show_first(first,state.equiv_positions(first))
        self.player.observe_first(first,first_value)
        print(f"{first}处的卡牌值为{first_value}")
        #翻开第二张牌
        candidates = tuple(i for i in state.active_positions() if i != first)
        second = self.player.choose_second(first,first_value,candidates)
        second_value = self.witch.show_second(first,second,state.equiv_positions(second))
        self.player.observe_second(first,second,second_value)
        print(f"{second}处的卡牌值为{second_value}")
        #回合结算
        matched = first_value == second_value
        print("配对成功" if matched else "配对失败")
        if matched:
            self.active -= 1
        self.player.finish_turn(first,second,matched)
        self.witch.finish_turn(first,second,matched)

    #====================整局====================

    def run(self) -> None:
        while True:
            self.play_turn()
            if self.finished():
                break
            self.round += 1
        print(f"对局结束, 共用{self.round}回合")

#====================测试对局====================

def create_game(n: int, mode: str, seed: int, difficulty: dict | None = None, strong: bool = False) -> ClassicGame:
    if strong and (mode != "full" or difficulty is not None):
        raise ValueError("强Bot仅支持完全配对和完全记忆")
    #初始化随机源
    root = RNG(seed)
    #生成牌组
    values = [i for i in range(1,n+1) for _ in range(2)]
    root.fork("deck").shuffle(values)
    #创建玩家
    state = ClassicPlayerState(n)
    if strong:
        player = ClassicStrongFullGreedyPlayer(state,seed=seed)
    elif difficulty is None:
        player = ClassicGreedyPlayer(state,mode,seed=seed)
    else:
        player = ClassicGreedyPlayer.from_difficulty(state,mode,seed=seed,**difficulty)
    #创建魔女
    witch = ClassicEvaluationWitch(ClassicWitchState(n,[0]+values),mode,seed)
    witch.rng = root.fork("witch")
    #创建对局
    return ClassicGame(n,player,witch,mode)

if __name__ == "__main__":
    n = 8
    games = 100
    total = 0
    for seed in range(games):
        game = create_game(n,"full",seed,strong=True)
        game.run()
        total += game.round
    print(total/games)