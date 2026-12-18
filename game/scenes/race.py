#========== 塔罗竞速牌桌 ==========
import pygame as pg

from .table import CARDS, GOLD, Table, layout, text
from modes.tarot_race.loop import RaceGame


#========== 塔罗竞速场景 ==========
class RaceTable(Table):
    # 初始化本地人机对局
    def __init__(self, app, previous, config):
        super().__init__(app, previous, "tarot_race", config)

        self.size = config["n"]
        self.delay = config["obs_time"]
        self.assist = config["assist"]
        self.names = ("玩家", "贪心 Bot")

    #========== 场景初始化 ==========

    # 复用经典牌桌背景及布局
    def on_enter(self):
        super().on_enter()

        self.grid = layout(self.size)
        self.faces = {}

        # 加载卡牌资源
        for value in range(self.size+1):
            path = (
                f"faces/simple/{value-1:02d}.png"
                if value else "backs/simple.png"
            )

            image = pg.image.load(str(CARDS/path)).convert_alpha()

            self.faces[value] = pg.transform.smoothscale(
                image,
                self.grid[1].size
            )

        self.back = self.faces.pop(0)

        self.start()

    # 竞速模式没有经典模式的后台任务
    def on_exit(self):
        self.game = None

    #========== 对局初始化 ==========

    # 根据准备界面配置创建对局并重置动画
    def start(self, seed = None):
        self.game = RaceGame.create(
            self.size,
            goal = self.config["g"],
            seed = seed,
            player1 = "ui",
            player2 = "bot",
            destiny_count = self.config["s"],
            initial_limit = self.config["M"]
        )

        # 校验准备页配置与实际魔女状态
        witch = self.game.witch

        if witch.limit != self.config["M"] or witch.tired != (self.config["M"] == 0):
            raise RuntimeError(
                f"魔女初始上限未生效, 设置 {self.config['M']}, 实际 {witch.limit}"
            )

        # 经典牌桌动画状态
        self.hand = []
        self.age = {}
        self.cursor = 0
        self.target = None
        self.strict = False
        self.matched = False
        self.paused = False

        # 魔女启示状态
        self.revelation = {}

        # 初始操作提示
        self.message = (
            "永久疲倦 · 禁止交换 · 每回合启示"
            if witch.exhausted else "等待首张翻牌"
        )

        self.phase("choose")

    # 判断是否允许真人翻牌
    def waiting(self):
        return self.state == "choose" and not self.paused

    #========== 翻牌处理 ==========

    # 记录翻牌前的公开信息并启动经典翻牌动画
    def reveal(self, position):
        game = self.game
        name = self.names[game.current]
        state = game.players[game.current].state

        # 获取翻牌前的位置类型
        kind = {
            "U": "探索",
            "P": "翻关联牌",
            "D": "翻已知牌"
        }[state.status_at(position)]

        # 更新实际对局及双方记忆
        game.reveal(position)

        # 启动经典翻牌动画
        self.flip(position)

        # 更新操作提示
        self.message = (
            f"{name}  ·  第 {len(game.opened)} 张"
            f"  ·  {kind}  ·  {position} 号"
        )

    #========== 回合结算 ==========

    # 收牌完成后结算, 魔女启示单独展示
    def finish_close(self):
        game = self.game

        self.hand.clear()
        self.age.clear()

        # 启示动画结束时不重复结算
        if self.revelation:
            self.revelation.clear()

        # 正常回合结算
        else:
            first, second = game.opened
            name = self.names[game.current]
            exhausted = game.witch.exhausted

            # 执行配对、计分、交换及魔女状态更新
            result = "配对得分" if game.settle() else "失配"

            self.message = (
                f"{name}  ·  {first} 号与 {second} 号"
                f"  ·  {result}"
            )

            # 永久疲倦但不存在可启示位置
            if exhausted and not game.finished() and not game.last_revelation:
                self.message += "    启示无可选位置"

            # 播放魔女启示动画
            if game.last_revelation:
                position, value = game.last_revelation

                self.message += f"    魔女启示 · {position} 号位"

                self.revelation[position] = value
                self.matched = False

                self.flip(position)
                return

        # 进入终局或下一回合
        if game.finished():
            self.phase("over")
        else:
            self.phase("think" if game.current else "choose")

    #========== 动画时序 ==========

    # 推进一个动画阶段
    def advance(self):
        game = self.game

        # Bot完成决策
        if self.state == "think":
            self.reveal(game.pick())

        # 翻牌动画结束
        elif self.state == "flip":
            if self.revelation or len(self.hand) == 2:
                self.matched = len(set(game.opened.values())) == 1
                self.phase("look")
            else:
                self.phase("think" if game.current else "choose")

        # 观察时间结束
        elif self.state == "look":
            self.phase("close")

        # 收牌动画结束
        elif self.state == "close":
            self.finish_close()

    # 使用经典牌桌的翻开及收牌时长
    def update(self, dt):
        if self.paused or self.state in ("choose", "over"):
            return

        self.timer += dt

        # 各阶段持续时间
        duration = {
            "think": 0.85,
            "flip": 0.26,
            "look": self.delay,
            "close": 0.32
        }

        if self.timer >= duration[self.state]:
            self.advance()

    #========== 输入处理 ==========

    # 处理键盘操作及真人选牌
    def handle_event(self, event):
        if event.type == pg.KEYDOWN:

            # 返回准备界面
            if event.key == pg.K_ESCAPE:
                self.app.change_scene(self.previous)

            # 暂停或继续
            elif event.key == pg.K_SPACE:
                self.paused = not self.paused

            # 单步执行
            elif event.key == pg.K_RIGHT:
                self.paused = True
                self.advance()

            # 使用相同种子重新开始
            elif event.key == pg.K_r:
                self.start(self.game.seed)

            # 随机新局
            elif event.key == pg.K_n:
                self.start()

            # 切换辅助记忆
            elif event.key == pg.K_m:
                self.assist = not self.assist

        # 仅在真人选牌阶段允许点击
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 1 and self.waiting():
            point = self.display.to_ui(event.pos)

            for position in self.game.available():
                if point and self.grid[position].collidepoint(point):
                    self.reveal(position)
                    return

    #========== 场景绘制 ==========

    # 复用经典牌桌动画与玩家辅助记忆
    def draw(self, screen):
        game = self.game

        screen.blit(self.bg, (0, 0))

        # 始终使用真人玩家的观察状态
        player = game.players[0]
        mouse = self.display.to_ui(pg.mouse.get_pos()) or (-1, -1)

        #========== 卡牌绘制 ==========

        # 直接调用Classic卡牌绘制函数
        for position in player.state.active_positions():
            self.draw_card(
                screen,
                position,
                self.grid[position],
                mouse,
                player,
                self.revelation or game.opened
            )

        #========== 魔女启示 ==========

        # 启示位置独立高亮, 不依赖辅助记忆
        if self.revelation:
            position = next(iter(self.revelation))

            pg.draw.rect(
                screen,
                (105, 235, 210),
                self.grid[position].inflate(8, 8),
                3,
                7
            )

        #========== 命运牌信息 ==========

        # 在牌桌两侧公开命运牌面
        if game.destiny:
            text(
                screen,
                "命运 ×2",
                60,
                158,
                19,
                GOLD
            )

            for index, value in enumerate(sorted(game.destiny)):
                column, row = divmod(index, 11)

                text(
                    screen,
                    str(value),
                    60+1320*column,
                    205+50*row,
                    23,
                    GOLD
                )

        #========== 双方比分 ==========

        # 当前行动方使用金色高亮
        for index, name in enumerate(self.names):
            color = GOLD if index == game.current else (220, 207, 225)

            text(
                screen,
                f"{name}    {game.scores[index]} / {game.goal}",
                280+880*index,
                48,
                32,
                color
            )

        #========== 魔女状态 ==========
        view = game.view()

        # 亢奋状态
        phase = f"亢奋 {view.fatigue}/{view.limit}"

        # 永久疲倦
        if not view.limit:
            phase = "永久疲倦"

        # 临时疲倦
        elif view.rest:
            phase = f"疲倦剩余 {view.rest} 回合"

        title = f"第 {game.round} 回合    {phase}"

        # 终局显示胜者
        if game.finished():
            winner = game.winner()

            title = (
                "平局"
                if winner is None else self.names[winner]+" 获胜"
            )

        # 回合及魔女信息
        text(
            screen,
            title,
            720,
            48,
            29,
            GOLD
        )

        # 当前操作提示
        text(
            screen,
            self.message,
            720,
            102,
            23
        )

        #========== 实际对局参数 ==========

        # 显示实际生效的参数
        text(
            screen,
            f"n {self.size}    g {game.goal}"
            f"    s {len(game.destiny)}    M {view.initial_limit}",
            280,
            102,
            18
        )

        #========== 底部操作提示 ==========

        # 当前动画阶段
        status = {
            "choose": "点击选牌",
            "think": "Bot 选牌",
            "flip": "翻牌",
            "look": "观察",
            "close": "收牌",
            "over": "已结束"
        }[self.state]

        # 魔女启示阶段
        if self.revelation:
            status = "魔女启示"

        # 暂停状态
        if self.paused and self.state != "over":
            status = "已暂停"

        memory = "开" if self.assist else "关"

        text(
            screen,
            f"{status}    空格 暂停或继续    右方向键 单步"
            f"    M 记忆 {memory}    R 同牌重开"
            f"    N 新局    Esc 返回",
            720,
            849,
            21
        )