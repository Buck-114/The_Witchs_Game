#====================塔罗竞速====================
#双方独立观察同一次展示, 魔女负责真实牌序和周期结算。
from ..rng import RNG
from .player import RacePlayer, RaceView, create_player
from .witch import RaceWitch


class RaceGame:
    #====================创建对局====================
    #玩家编号为0和1, 默认第一名玩家先手
    def __init__(self, size: int, player1: RacePlayer, player2: RacePlayer,
                 witch: RaceWitch, goal: int, first = 0, *,
                 destiny = (), destiny_score = 2):
        if size < 1 or not 1 <= goal <= size:
            raise ValueError("目标分数必须在1至牌对数之间")
        if first not in (0, 1):
            raise ValueError("非法先手编号")

        if type(destiny_score) is not int or destiny_score < 1:
            raise ValueError("命运牌分值必须为正整数")

        destiny = tuple(destiny)
        if any(type(value) is not int or not 1 <= value <= size for value in destiny):
            raise ValueError("非法命运牌面")
        if len(set(destiny)) != len(destiny):
            raise ValueError("命运牌面不能重复")

        self.destiny = tuple(sorted(destiny))
        self.destiny_score = destiny_score
        self.active = size

        states = (player1.state, player2.state, witch.state)
        if len({id(state) for state in states}) != 3:
            raise ValueError("三方必须独立维护牌桌")
        if any(state.size != size for state in states):
            raise ValueError("牌桌大小不一致")

        self.size = size
        self.players = (player1, player2)
        self.witch = witch
        self.goal = goal
        self.seed = None

        self.current = first
        self.scores = [0, 0]
        self.round = 1
        self.opened = {}
        self.last_revelation = None

    #根据种子创建双方和魔女, first为None时随机决定先手
    @classmethod
    def create(cls, size = 12, goal = None, seed = None, *,
               player1 = "random", player2 = "random", first = 0,
               destiny_count = 0, destiny_score = 2):
        if type(destiny_count) is not int or not 0 <= destiny_count <= size:
            raise ValueError("命运牌数量必须在0至牌对数之间")

        root = RNG(seed)

        if goal is None:
            goal = max(1, size//2)
        if first is None:
            first = root.fork("first").randrange(2)

        #独立抽取命运牌面, 不影响原有牌序和交换
        destiny = root.fork("destiny").permutation(size)[:destiny_count] if destiny_count else ()

        game = cls(
            size,
            create_player(size, player1, root.fork("player1")),
            create_player(size, player2, root.fork("player2")),
            RaceWitch(size, root),
            goal,
            first,
            destiny = destiny,
            destiny_score = destiny_score
        )

        game.seed = root.seed
        return game

    #====================公开信息====================
    #先达到目标或牌桌耗尽时结束
    def finished(self):
        return max(self.scores) >= self.goal or self.active == 0

    #返回胜者编号, 平局返回None
    def winner(self):
        if not self.finished():
            raise RuntimeError("对局尚未结束")
        if self.scores[0] == self.scores[1]:
            return None

        return 0 if self.scores[0] > self.scores[1] else 1

    #复制公共信息, 不向玩家传入真实牌序
    def view(self):
        witch = self.witch

        return RaceView(
            self.round, tuple(self.scores), self.current,
            self.goal, witch.fatigue, witch.limit, witch.rest, witch.cycle,
            tuple(self.opened.items()), self.last_revelation,
            bool(self.opened) and witch.was_unknown(next(iter(self.opened))),
            self.destiny, self.destiny_score
        )

    #排除已消除位置及当前回合已翻位置
    def available(self):
        if self.finished() or len(self.opened) == 2:
            return ()

        return tuple(
            position for position in self.witch.state.active_positions()
            if position not in self.opened
        )

    #====================选牌与观察====================
    #只请求决策, 不执行翻牌
    def pick(self):
        candidates = self.available()

        if not candidates:
            raise RuntimeError("当前不能选牌")

        return self.players[self.current].choose(self.view(), candidates)

    #普通翻牌和启示共用单张观察逻辑
    def _observe(self, position):
        value = self.witch.show(position)

        for player in self.players:
            player.observe(position, value)

        return value

    #翻开一张牌, 首次翻牌前记录本回合的未知位置
    def reveal(self, position):
        if type(position) is not int or position not in self.available():
            raise ValueError("当前不能翻开该位置")

        if not self.opened:
            self.witch.start_turn()

        value = self._observe(position)
        self.opened[position] = value

        return value

    #====================回合结算====================
    #先结算配对和魔女状态, 再公开启示, 最后切换行动方
    def settle(self):
        if len(self.opened) != 2:
            raise RuntimeError("需要先翻开两张牌")

        first, second = self.opened
        matched = self.opened[first] == self.opened[second]
        witch = self.witch
        self.last_revelation = None

        #先锁定本回合的交换权限, 避免跨阶段时使用下一回合的规则
        hidden = not matched and not witch.tired
        trigger = witch.finish_turn(first, second, matched)

        for player in self.players:
            player.finish_turn(first, second, matched, hidden)

        #剩余牌对数量与得分分别维护
        if matched:
            self.active -= 1
            value = self.opened[first]
            self.scores[self.current] += self.destiny_score if value in self.destiny else 1

        self.opened.clear()

        #终局无需继续触发启示和切换行动方
        if not self.finished():
            if trigger:
                position = witch.reveal_random()
                if position is not None:
                    self.last_revelation = (position, self._observe(position))

            self.current = 1-self.current
            self.round += 1

        return matched

    #====================自动运行====================
    #允许从已经翻开第一张牌的状态继续
    def play_turn(self):
        if self.finished():
            raise RuntimeError("对局已经结束")

        while len(self.opened) < 2:
            self.reveal(self.pick())

        return self.settle()

    #回合限制仅用于测试, 超时不判平局
    def run(self, max_turns = None):
        while not self.finished():
            if max_turns is not None and self.round > max_turns:
                raise TimeoutError("达到测试回合上限")

            self.play_turn()

        return self.winner()


#====================控制台对局====================
#逐张显示公开结果, 双方都能看到启示和魔女进度
def console(game):
    if game.destiny:
        print(f"命运牌 {game.destiny}, 每对 {game.destiny_score} 分")

    while not game.finished():
        witch = game.witch

        if witch.exhausted:
            phase = "永久疲倦"
        elif witch.tired:
            phase = f"疲倦剩余{witch.rest}回合"
        else:
            phase = f"亢奋 {witch.fatigue}/{witch.limit} 启示点{witch.revelation}"

        print(f"第{game.round}回合 玩家{game.current+1} {phase}")

        while len(game.opened) < 2:
            position = game.pick()
            print(f"位置{position} 翻出{game.reveal(position)}")

        matched = game.settle()
        print("配对成功" if matched else "配对失败", game.scores)

        if game.last_revelation:
            position, value = game.last_revelation
            print(f"启示 位置{position} 牌值{value}")

    winner = game.winner()
    print("平局" if winner is None else f"玩家{winner+1}获胜")


if __name__ == "__main__":
    console(RaceGame.create(12, 2, 114, player1 = "io"))