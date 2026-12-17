#====================Classic对局流程====================
#每回合由玩家依次选择两张牌，魔女决定实际展示结果。
#每次展示后同步玩家观察信息，两张牌全部公开后统一结算。
#对局流程通过ClassicPlayer和ClassicWitch接口驱动双方操作。

from ..rng import RNG

from .config import difficulty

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

    #绑定双方实例并初始化对局状态
    def __init__(self, size: int,
                 player: ClassicPlayer,
                 witch: ClassicWitch,
                 mode: str = "full"):

        if mode not in ("single", "full"):
            raise ValueError("非法游戏目标")

        self.size = size
        self.mode = mode

        self.player = player
        self.witch = witch
        self.board = witch.state

        #回合数、剩余牌对数及当前公开牌面
        self.round = 1
        self.active = size
        self.opened = {}

        #对局配置信息
        self.seed = None
        self.level = None
        self.human_witch = None

    #====================创建对局====================
    #使用独立随机源生成牌组及双方策略。
    #同一随机种子下，初始牌序不受双方策略影响。

    #根据牌对数量和双方策略创建完整对局
    @classmethod
    def create(cls, pair_count: int, mode: str, seed = None, *,
               player = "classic", witch = "greedy"):

        if pair_count < 1:
            raise ValueError("牌对数量必须为正数")
        if mode not in ("single", "full"):
            raise ValueError("非法游戏目标")

        root = RNG(seed)

        #生成并打乱初始牌组
        values = [
            card_value
            for card_value in range(1, pair_count+1)
            for _ in range(2)
        ]
        root.fork("deck").shuffle(values)

        #玩家初始时无法获知任何牌值
        player_state = ClassicPlayerState(pair_count)
        witch_state = ClassicWitchState(pair_count, [0]+values)

        #分别创建双方实例
        player_agent = create_player(
            player_state,
            mode,
            player,
            root.seed
        )
        witch_agent = create_witch(
            witch_state,
            mode,
            witch,
            root.seed
        )

        game = cls(pair_count, player_agent, witch_agent, mode)
        game.seed = root.seed

        return game

    #====================界面配置====================
    #根据界面配置决定真人控制的一方。
    #另一方使用对应难度的自动策略。

    #根据界面配置创建对局
    @classmethod
    def from_config(cls, config: dict, human_witch: bool):
        pair_count = config["n"]
        mode = config["pairing"]
        level = config["difficulty"]

        player_params, witch_params = difficulty(mode, level)

        if human_witch:
            witch_params = "ui"
        else:
            player_params = "ui"

        game = cls.create(
            pair_count,
            mode,
            config.get("seed"),
            player = player_params,
            witch = witch_params
        )

        game.level = level
        game.human_witch = human_witch

        return game

    #====================状态查询====================

    #根据配对目标判断对局是否结束
    def finished(self) -> bool:
        if self.mode == "single":
            return self.active < self.size
        return self.active == 0

    #返回尚未移除且本回合未翻开的位置
    def available(self) -> tuple[int, ...]:
        return tuple(
            position
            for position in self.board.active_positions()
            if position not in self.opened
        )

    #====================玩家选牌====================
    #根据当前已经翻开的牌数，调用对应的玩家决策接口。

    #请求玩家选择下一张牌
    def pick(self) -> int:
        if self.finished():
            raise ValueError("对局已经结束")
        if len(self.opened) >= 2:
            raise ValueError("当前回合尚未结算")

        candidates = self.available()

        if not self.opened:
            return self.player.choose_first(candidates)

        first_position, first_value = next(iter(self.opened.items()))

        return self.player.choose_second(
            first_position,
            first_value,
            candidates
        )

    #====================魔女展示====================
    #根据当前位置的公开状态确定合法交换来源。
    #真人魔女由外部指定来源，自动魔女自行选择来源。

    #翻开指定位置并同步双方牌桌状态
    def reveal(self, position: int, source: int | None = None) -> int:
        if self.finished():
            raise ValueError("对局已经结束")
        if len(self.opened) >= 2:
            raise ValueError("当前回合尚未结算")
        if position not in self.available():
            raise ValueError("非法翻牌位置")

        #检查真人角色与操作权限
        if self.human_witch is not None:
            if self.human_witch != (source is not None):
                raise ValueError("换牌来源与角色不符")

        #确定合法交换来源
        candidates = self.board.equiv_positions(position)

        if source is not None:
            if source not in candidates:
                raise ValueError("非法换牌位置")
            candidates = (source,)

        #展示第一张牌
        if not self.opened:
            value = self.witch.show_first(position, candidates)
            self.player.observe_first(position, value)

        #展示第二张牌
        else:
            first_position = next(iter(self.opened))

            value = self.witch.show_second(
                first_position,
                position,
                candidates
            )
            self.player.observe_second(
                first_position,
                position,
                value
            )

        self.opened[position] = value

        return value

    #====================回合结算====================
    #根据公开牌值判断配对结果。
    #双方分别执行自己的回合结算逻辑。

    #结算当前回合并返回配对是否成功
    def settle(self) -> bool:
        if len(self.opened) != 2:
            raise ValueError("需要翻开两张牌")

        first_position, second_position = self.opened

        matched = (
            self.opened[first_position] ==
            self.opened[second_position]
        )

        self.player.finish_turn(
            first_position,
            second_position,
            matched
        )
        self.witch.finish_turn(
            first_position,
            second_position,
            matched
        )

        self.active -= int(matched)
        self.opened.clear()

        if not self.finished():
            self.round += 1

        return matched

    #====================自动对局====================

    #自动完成当前回合剩余操作
    def play_turn(self) -> bool:
        if self.finished():
            raise ValueError("对局已经结束")

        while len(self.opened) < 2:
            position = self.pick()
            self.reveal(position)

        return self.settle()

    #自动运行完整对局并返回总回合数
    def run(self) -> int:
        while not self.finished():
            self.play_turn()

        return self.round


#====================控制台对局====================

#通过控制台逐回合展示对局过程
def console(game: ClassicGame) -> int:
    while not game.finished():
        print(f"第{game.round}回合开始")

        first_position = game.pick()
        first_value = game.reveal(first_position)
        print(f"{first_position}处的卡牌值为{first_value}")

        second_position = game.pick()
        second_value = game.reveal(second_position)
        print(f"{second_position}处的卡牌值为{second_value}")

        matched = game.settle()
        print("配对成功" if matched else "配对失败")

    print(f"对局结束，共用{game.round}回合")

    return game.round


#====================测试入口====================

if __name__ == "__main__":
    for strategy in ("classic", "graph"):
        game = ClassicGame.create(
            22,
            "full",
            114,
            player = strategy,
            witch = "greedy"
        )

        print(strategy, game.run())