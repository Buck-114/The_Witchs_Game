from ..rng import RNG

from .config import difficulty as get_difficulty

from .player import (
    ClassicPlayer,
    ClassicPlayerState,
    create_player
)

from .witch import (
    ClassicWitch,
    ClassicWitchState,
    create_witch
)


#====================经典配对====================

class ClassicGame:
    #====================初始化====================

    def __init__(self,size: int,
                 player: ClassicPlayer,
                 witch: ClassicWitch,
                 mode: str = "full"):

        if mode not in ("single","full"):
            raise ValueError("非法游戏目标")

        self.size = size
        self.mode = mode

        self.player = player
        self.witch = witch

        self.board = witch.state

        #对局状态
        self.round = 1
        self.active = size
        self.opened = {}

        #配置信息
        self.seed = None
        self.level = None
        self.human_witch = None

    #====================创建对局====================

    @classmethod
    def create(cls,n: int,mode: str,seed=None,
               difficulty=None,strong=False,*,
               player=None,witch=("greedy",0)):

        if n<1:
            raise ValueError("牌对数量必须为正数")

        if mode not in ("single","full"):
            raise ValueError("非法游戏目标")

        #兼容原来的测试接口
        if sum((
            strong,
            difficulty is not None,
            player is not None
        ))>1:
            raise ValueError("重复指定玩家策略")

        if player is None:
            player = "graph" if strong else difficulty

        #初始化随机源
        root = RNG(seed)

        #生成牌组
        values = [
            x
            for x in range(1,n+1)
            for _ in range(2)
        ]

        root.fork("deck").shuffle(values)

        #初始化双方状态
        player_state = ClassicPlayerState(n)

        witch_state = ClassicWitchState(
            n,
            [0]+values
        )

        #创建玩家
        p = create_player(
            player_state,
            mode,
            player,
            root.seed
        )

        #创建魔女
        w = create_witch(
            witch_state,
            mode,
            witch,
            root.seed
        )

        #创建对局
        game = cls(n,p,w,mode)

        game.seed = root.seed

        return game

    #====================界面配置====================

    @classmethod
    def from_config(cls,config: dict,human_witch: bool):
        n = config["n"]
        mode = config["pairing"]
        level = config["difficulty"]

        #获取难度参数
        p,w = get_difficulty(mode,level)

        #真人控制魔女
        if human_witch:
            w = "ui"

        #真人控制玩家
        else:
            p = "ui"

        game = cls.create(
            n,
            mode,
            config.get("seed"),
            player=p,
            witch=w
        )

        game.level = level
        game.human_witch = human_witch

        return game

    #====================状态查询====================

    #判断游戏是否结束
    def finished(self) -> bool:
        if self.mode=="single":
            return self.active<self.size

        return self.active==0

    #返回当前可选位置
    def available(self) -> tuple[int,...]:
        return tuple(
            i for i in self.board.active_positions()
            if i not in self.opened
        )

    #====================玩家选牌====================

    def pick(self) -> int:
        if self.finished():
            raise ValueError("对局已经结束")

        if len(self.opened)>=2:
            raise ValueError("当前回合尚未结算")

        candidates = self.available()

        #选择第一张牌
        if not self.opened:
            return self.player.choose_first(
                candidates
            )

        #选择第二张牌
        first,value = next(
            iter(self.opened.items())
        )

        return self.player.choose_second(
            first,
            value,
            candidates
        )

    #====================魔女展示====================

    def reveal(self,position: int,source: int | None = None) -> int:
        if self.finished():
            raise ValueError("对局已经结束")

        if len(self.opened)>=2:
            raise ValueError("当前回合尚未结算")

        if position not in self.available():
            raise ValueError("非法翻牌位置")

        #检查界面操作权限
        if self.human_witch is not None:
            if self.human_witch!=(source is not None):
                raise ValueError("换牌来源与角色不符")

        #合法交换位置
        candidates = self.board.equiv_positions(
            position
        )

        #外部指定交换来源
        if source is not None:
            if source not in candidates:
                raise ValueError("非法换牌位置")

            candidates = (source,)

        #====================第一张====================

        if not self.opened:
            value = self.witch.show_first(
                position,
                candidates
            )

            self.player.observe_first(
                position,
                value
            )

        #====================第二张====================

        else:
            first = next(iter(self.opened))

            value = self.witch.show_second(
                first,
                position,
                candidates
            )

            self.player.observe_second(
                first,
                position,
                value
            )

        #记录公开牌面
        self.opened[position] = value

        return value

    #====================回合结算====================

    def settle(self) -> bool:
        if len(self.opened)!=2:
            raise ValueError("需要翻开两张牌")

        first,second = self.opened

        #配对判定
        matched = (
            self.opened[first]==self.opened[second]
        )

        #双方结算
        self.player.finish_turn(
            first,
            second,
            matched
        )

        self.witch.finish_turn(
            first,
            second,
            matched
        )

        #更新剩余牌对数
        self.active -= int(matched)

        #清空当前翻牌
        self.opened.clear()

        #进入下一回合
        if not self.finished():
            self.round += 1

        return matched

    #====================自动单回合====================

    def play_turn(self) -> bool:
        if self.finished():
            raise ValueError("对局已经结束")

        while len(self.opened)<2:
            position = self.pick()

            self.reveal(position)

        return self.settle()

    #====================自动完整对局====================

    def run(self) -> int:
        while not self.finished():
            self.play_turn()

        return self.round


#====================兼容原有创建接口====================

create_game = ClassicGame.create
Session = ClassicGame.from_config


#====================控制台对局====================

def console(game: ClassicGame) -> int:
    while not game.finished():
        print(f"第{game.round}回合开始")

        #第一张
        first = game.pick()

        x = game.reveal(first)

        print(f"{first}处的卡牌值为{x}")

        #第二张
        second = game.pick()

        y = game.reveal(second)

        print(f"{second}处的卡牌值为{y}")

        #回合结算
        matched = game.settle()

        print(
            "配对成功"
            if matched
            else "配对失败"
        )

    print(f"对局结束，共用{game.round}回合")

    return game.round


#====================测试入口====================

if __name__=="__main__":
    for strategy in ("classic","graph"):
        game = ClassicGame.create(
            22,
            "full",
            114,
            player=strategy,
            witch="greedy"
        )

        print(strategy,game.run())