import pygame as pg

from .base import Scene
from .ready_options import GROUPS, TITLES, options
from ..config import DESIGN_SIZE, GOLD
from ..resources import FONTS, image
from ..widgets.scene_ui import Roller, heading, divider, action_button, draw_dust


#====================界面配置====================

#基础颜色
WHITE = (255, 242, 220)
MUTED = (210, 186, 222)
GOLD_DIM = (157, 103, 98)
DISABLED = (112, 91, 125)
BORDER = (118, 78, 109)

#按钮样式
BUTTON_STYLE = "moon"

#开关颜色
SWITCH_ON = (122, 76, 137)
SWITCH_OFF = (57, 38, 74)

#选项分类
CYCLE_KEYS = ("pairing", "strict", "deck", "assist")
NUMBER_KEYS = ("n", "obs_time", "reaction", "players")
DIFFICULTY_KEYS = ("difficulty", "player_bot", "witch_bot")

#操作按键
ENTER = (pg.K_RETURN, pg.K_KP_ENTER)

#长按设置
HOLD_DELAY = 0.35
HOLD_INTERVAL = 0.09


#====================准备场景====================

class Ready(Scene):

    def __init__(self, app, previous, group="solo", mode=None, on_start=None, on_ready=None):
        super().__init__(app)

        if group not in GROUPS:
            raise ValueError(f"未知玩法分类：{group}")

        #场景引用
        self.previous = previous
        self.group = group
        self.online = group == "online"
        self.modes = GROUPS[group]

        #外部接口
        self.on_start = on_start
        self.on_ready = on_ready

        #当前玩法
        self.mode = mode or self.modes[0]

        if self.mode not in self.modes:
            raise ValueError(f"{self.mode} 不属于 {group}")

        #配置状态
        self.settings = {}
        self.rows = []
        self.selected = 0
        self.ready = False

        #月相动画
        self.moon_time = 0.0
        self.dust_time = 0.0

        #聊天组件
        self.chat = previous if self.online else None

        #长按状态
        self.hold = None
        self.hold_time = 0.0

        #提示信息
        self.message = ""
        self.message_time = 0.0

        #资源缓存
        self.fonts = {}

        #初始化场景
        self.build_background()
        self.build_layout()
        self.load_mode(self.mode)


    #====================场景属性====================

    #输入状态
    @property
    def typing(self):
        return self.chat is not None and self.chat.typing

    #当前配置
    @property
    def config(self):
        return self.settings[self.mode]

    #====================场景生命周期====================

    def on_enter(self):
        self.display.adaptive = False
        self.stop_hold()

        if self.chat is not None:
            self.chat.focus(False)

    def on_exit(self):
        self.stop_hold()

        if self.chat is not None:
            self.chat.focus(False)

    #====================背景初始化====================

    def build_background(self):
        #背景图片
        src = image("ready_bg.png")
        self.bg = pg.transform.smoothscale(src, DESIGN_SIZE)

        #左侧渐变遮罩
        shade = pg.Surface((800, DESIGN_SIZE[1]), pg.SRCALPHA)

        for x in range(800):
            alpha = min(145, (800 - x) // 2)
            pg.draw.line(shade, (13, 3, 25, alpha), (x, 0), (x, DESIGN_SIZE[1] - 1))

        self.bg.blit(shade, (0, 0))

    #====================布局初始化====================

    def build_layout(self):
        #模式选择
        self.mode_rect = pg.Rect(100, 151, 480, 56)
        self.mode_left = pg.Rect(100, 151, 60, 56)
        self.mode_right = pg.Rect(520, 151, 60, 56)

        #配置滚筒
        self.roller = Roller(self.online)

        #底部按钮
        self.back = pg.Rect(100, 777, 145, 56)
        self.confirm = pg.Rect(290, 774, 290, 60)

    #选项箭头
    def option_arrows(self, rect):
        left = pg.Rect(302, rect.top, 46, rect.h)
        right = pg.Rect(528, rect.top, 46, rect.h)

        return left, right

    #====================资源管理====================

    #字体缓存
    def font(self, size):
        if size not in self.fonts:
            path = FONTS / "SourceHanSerifSC-Bold.otf"
            self.fonts[size] = pg.font.Font(str(path), size)

        return self.fonts[size]

    #====================玩法管理====================

    #载入玩法
    def load_mode(self, mode):
        self.stop_hold()
        self.mode = mode
        self.selected = 0
        self.message = ""
        self.message_time = 0.0
        self.ready = False

        if mode not in self.settings:
            self.settings[mode] = {}

        self.refresh_options()

    # 刷新配置项
    def refresh_options(self):
        players = self.config.get("players", 2)
        size = self.config.get("n", 12)

        self.rows = options(
            self.mode,
            self.online,
            players,
            size
        )

        for key, name, values, labels, default in self.rows:
            if self.config.get(key) not in values:
                self.config[key] = default

        self.selected = max(0, min(self.selected, len(self.rows)-1))
        self.roller.follow(len(self.rows), self.selected, True)

    #切换玩法
    def change_mode(self, delta):
        if self.online or self.ready:
            return

        index = self.modes.index(self.mode)
        index = (index + delta) % len(self.modes)

        self.load_mode(self.modes[index])

    #恢复默认配置
    def reset_options(self):
        if self.ready or not self.rows:
            return

        self.stop_hold()
        self.settings[self.mode] = {}
        self.selected = 0
        self.refresh_options()
        self.notify("已恢复默认配置")

    #====================配置管理====================

    #选择配置项
    def select_option(self, index):
        if not self.rows or self.ready:
            return
        count = len(self.rows)
        self.roller.follow(count, self.roller.target+index-self.selected)
        self.selected = index % count

    # 调整指定配置项
    def adjust(self, index, delta):
        if self.ready or not 0 <= index < len(self.rows):
            return

        key, name, values, labels, default = self.rows[index]
        current = values.index(self.config[key])

        # 循环选项
        if key in CYCLE_KEYS:
            target = (current+delta)%len(values)
        else:
            target = max(0, min(len(values)-1, current+delta))

        if current == target:
            return

        self.config[key] = values[target]

        # 调整牌对数时同步限制目标和命运牌数
        if key == "n" and self.mode == "tarot_race" and not self.online:
            size = values[target]
            goal = self.config["g"]

            self.config["g"] = (
                size//2
                if goal == values[current]//2
                else min(goal, size)
            )

            self.config["s"] = min(self.config["s"], size)

            self.refresh_options()

        # 人数变化
        if key == "players":
            self.refresh_options()

    #导出配置
    def export_config(self):
        result = {key: self.config[key] for key, _, _, _, _ in self.rows}

        #命运对战人机难度
        if self.mode == "fate_battle" and not self.online:
            count = result["players"] - 1
            result["bots"] = [result.pop(f"bot{i}") for i in range(count)]

        return result

    #====================长按管理====================

    #开始长按
    def start_hold(self, index, delta):
        if self.ready or not 0 <= index < len(self.rows):
            return

        self.stop_hold()
        self.adjust(index, delta)

        key = self.rows[index][0]

        if key in CYCLE_KEYS:
            return

        self.hold = (index, delta)
        self.hold_time = HOLD_DELAY

    #停止长按
    def stop_hold(self):
        self.hold = None
        self.hold_time = 0.0

    #更新长按
    def update_hold(self, dt):
        if self.hold is None:
            return

        index, delta = self.hold

        if index >= len(self.rows) or self.ready or self.typing:
            self.stop_hold()
            return

        #鼠标位置
        pos = self.display.to_ui(pg.mouse.get_pos())

        if pos is None:
            self.stop_hold()
            return

        #检查箭头位置
        rects = dict(self.roller.visible(len(self.rows)))
        rect = rects.get(index)

        if rect is None:
            self.stop_hold()
            return

        left, right = self.option_arrows(rect)
        arrow = left if delta < 0 else right

        if not arrow.collidepoint(pos):
            self.stop_hold()
            return

        #连续调整
        self.hold_time -= dt

        if self.hold_time <= 0:
            self.adjust(index, delta)
            self.hold_time = HOLD_INTERVAL

    #========== 确认操作 ==========
    def confirm_action(self):
        self.stop_hold()
        config = self.export_config()

        # 联机准备
        if self.online:
            self.ready = not self.ready
            if self.on_ready is not None:
                self.on_ready(self.mode, config, self.ready)
            else:
                state = "已准备" if self.ready else "已取消准备"
                self.chat.receive("系统", state)
            return

        # 本地开始
        if self.on_start is not None:
            self.on_start(self.mode, config)
        elif self.mode == "tarot_race":
            from .race import RaceTable
            self.app.change_scene(RaceTable(self.app, self, config))
        else:
            from .table import Table
            self.app.change_scene(Table(self.app, self, self.mode, config))

    #返回上一场景
    def go_back(self):
        if self.online and self.ready and self.on_ready is not None:
            self.on_ready(self.mode, self.export_config(), False)

        self.ready = False
        self.app.change_scene(self.previous)

    #临时提示
    def notify(self, message):
        self.message = message
        self.message_time = 2.5

    #====================事件处理====================

    def handle_event(self, event):
        #窗口失去焦点
        if event.type == pg.WINDOWFOCUSLOST:
            self.stop_hold()

            if self.chat is not None:
                self.chat.focus(False)

            return

        #聊天输入
        if self.chat is not None and event.type in (pg.TEXTINPUT, pg.TEXTEDITING):
            self.chat.handle_event(event)
            return

        #键盘操作
        if event.type == pg.KEYDOWN:
            self.handle_key(event)
            return

        #鼠标按下
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            self.handle_click(event.pos)
            return

        #鼠标释放
        if event.type == pg.MOUSEBUTTONUP and event.button == 1:
            self.stop_hold()
            return

        #鼠标滚轮
        if event.type == pg.MOUSEWHEEL:
            self.handle_wheel(event.y)

    #====================键盘操作====================

    def handle_key(self, event):
        key = event.key

        #聊天输入
        if self.typing:
            self.chat.handle_key(event)
            return

        #返回
        if key == pg.K_ESCAPE:
            self.go_back()
            return

        #确认
        if key in ENTER:
            self.confirm_action()
            return

        #进入聊天
        if key == pg.K_TAB and self.chat is not None:
            self.stop_hold()
            self.chat.focus(True)
            return

        if self.ready:
            return

        #模式切换
        if key == pg.K_q:
            self.change_mode(-1)
        elif key == pg.K_e:
            self.change_mode(1)

        #恢复默认
        elif key == pg.K_r:
            self.reset_options()

        #配置选择
        elif key == pg.K_UP:
            self.stop_hold()
            self.select_option(self.selected - 1)
        elif key == pg.K_DOWN:
            self.stop_hold()
            self.select_option(self.selected + 1)

        #配置调整
        elif key == pg.K_LEFT:
            self.adjust(self.selected, -1)
        elif key == pg.K_RIGHT:
            self.adjust(self.selected, 1)

        #快速定位
        elif key == pg.K_HOME:
            self.select_option(0)
        elif key == pg.K_END:
            self.select_option(len(self.rows) - 1)

    #====================鼠标操作====================

    def handle_click(self, position):
        pos = self.display.to_ui(position)

        if pos is None:
            return

        self.stop_hold()

        #聊天区域
        if self.chat is not None:
            if self.chat.send.collidepoint(pos):
                self.chat.submit()
                self.chat.focus(True)
                self.chat.reset_cursor()
                return

            self.chat.focus(self.chat.field.collidepoint(pos))

            if self.typing:
                return

        #返回按钮
        if self.back.collidepoint(pos):
            self.go_back()
            return

        #确认按钮
        if self.confirm.collidepoint(pos):
            self.confirm_action()
            return

        if self.ready:
            return

        #模式切换
        if not self.online:
            if self.mode_left.collidepoint(pos):
                self.change_mode(-1)
                return

            if self.mode_right.collidepoint(pos):
                self.change_mode(1)
                return

        #滚筒选项
        index = self.roller.hit(len(self.rows), pos)
        if index is None:
            return
        for k, rect, _ in self.roller.faces(len(self.rows)):
            if k % len(self.rows) != index:
                continue
            #非中央选项滚动至中央
            if index != self.selected or self.roller.offset != self.roller.target:
                self.roller.target = k
                self.selected = index
                return
            #中央选项
            left, right = self.option_arrows(rect)
            key = self.rows[index][0]
            #左右箭头
            if left.collidepoint(pos):
                self.start_hold(index, -1)
            elif right.collidepoint(pos):
                self.start_hold(index, 1)
            #开关点击
            elif key == "assist" and 390 <= pos[0] <= 485:
                self.adjust(index, 1)
            #选中配置
            else:
                self.select_option(index)
            return

    #滚轮操作
    def handle_wheel(self, delta):
        pos = self.display.to_ui(pg.mouse.get_pos())

        if pos is None:
            return

        #聊天记录
        if self.chat is not None and self.chat.history.collidepoint(pos):
            self.chat.scroll_chat(delta)
            return

        if self.ready or self.typing:
            return

        self.stop_hold()

        #模式切换
        if self.mode_rect.collidepoint(pos):
            self.change_mode(-delta)
            return

        #滚筒选择
        if self.roller.area.collidepoint(pos):
            self.select_option(self.selected - delta)

    #====================场景更新====================

    def update(self, dt):
        #月相动画
        delta = dt if self.online and self.ready else -dt
        self.moon_time = min(0.35, max(0.0, self.moon_time + delta))
        self.dust_time += dt*(1 - self.moon_time/0.35)

        #滚筒动画
        if self.hold is None:
            self.roller.update(dt)

        #临时提示
        if self.message_time > 0:
            self.message_time -= dt

            if self.message_time <= 0:
                self.message = ""

        #长按操作
        self.update_hold(dt)

    #====================基础绘制====================

    #文字
    def draw_text(self, screen, value, size, x, y, color=WHITE, anchor="midleft"):
        surface = self.font(size).render(value, True, color)
        rect = surface.get_rect(**{anchor: (x, y)})
        screen.blit(surface, rect)

    #左右箭头
    def draw_arrow(self, screen, rect, direction, mouse, enabled=True):
        x, y = rect.center
        hover = rect.collidepoint(mouse)

        if not enabled:
            color = DISABLED
        elif hover:
            color = WHITE
        else:
            color = GOLD

        points = (
            (x - direction * 4, y - 7),
            (x + direction * 3, y),
            (x - direction * 4, y + 7),
        )

        pg.draw.lines(screen, color, False, points, 3)

    #====================标题绘制====================
    def draw_title(self, screen, mouse):
        #标题高度占比
        ratio = 3/7
        #上下装饰线
        header = heading("对局准备", "GAME SETUP")
        screen.blit(header, (100, 18))
        top = 18+header.get_bounding_rect().bottom-1
        y = 228 if self.rows else 224
        center = (self.mode_rect.centerx, (top+y)//2)
        #玩法标题
        height = max(1, round((y-top)*ratio))
        width = self.mode_right.left-self.mode_left.right
        key = (self.mode, height, width)
        if not hasattr(self, "mode_titles"):
            self.mode_titles = {}
        if key not in self.mode_titles:
            text = self.font(height).render(TITLES[self.mode], True, GOLD)
            ink = text.subsurface(text.get_bounding_rect())
            scale = min(height/ink.get_height(), width/ink.get_width())
            size = (round(ink.get_width()*scale), round(ink.get_height()*scale))
            self.mode_titles[key] = pg.transform.smoothscale(ink, size)
        title = self.mode_titles[key]
        screen.blit(title, title.get_rect(center=center))
        #模式切换
        self.mode_rect.centery = self.mode_left.centery = self.mode_right.centery = center[1]
        if not self.online:
            self.draw_arrow(screen, self.mode_left, -1, mouse)
            self.draw_arrow(screen, self.mode_right, 1, mouse)
        #无配置项
        if not self.rows:
            screen.blit(divider(), (100, y))
            return
        #配置分区
        points = (
            (100, y),
            (107, y-8),
            (114, y),
            (107, y+8),
        )
        pg.draw.polygon(screen, GOLD, points)
        self.draw_text(screen, "游戏配置", 21, 130, y, GOLD)
        #装饰线
        pg.draw.line(screen, GOLD_DIM, (235, y), (504, y))
        #配置序号
        count = f"{self.selected+1:02d} / {len(self.rows):02d}"
        self.draw_text(screen, count, 17, 580, y, MUTED, "midright")

    #====================难度组件====================

    def draw_difficulty(self, screen, value, count, label, y, active):
        #难度名称
        color = GOLD if active else MUTED
        self.draw_text(screen, label, 17, 437, y - 8, color, "center")

        #难度刻度
        gap = 13
        start = 437 - (count - 1) * gap // 2

        for i in range(count):
            x = start + i * gap
            cy = y + 12

            points = (
                (x, cy - 4),
                (x + 4, cy),
                (x, cy + 4),
                (x - 4, cy),
            )

            if i <= value:
                pg.draw.polygon(screen, color, points)
            else:
                pg.draw.polygon(screen, DISABLED, points, 1)

    #====================开关组件====================

    def draw_switch(self, screen, value, y, active):
        rect = pg.Rect(408, y - 11, 58, 22)

        #开关底色
        background = SWITCH_ON if value else SWITCH_OFF
        border = GOLD if active else BORDER

        pg.draw.rect(screen, background, rect, border_radius=11)
        pg.draw.rect(screen, border, rect, 1, border_radius=11)

        #滑块
        x = rect.right - 12 if value else rect.left + 12
        color = GOLD if value and not self.ready else MUTED

        pg.draw.circle(screen, color, (x, y), 7)

    #====================配置值绘制====================

    def draw_value(self, screen, row, rect, active):
        key, name, values, labels, default = row
        current = values.index(self.config[key])
        label = labels[current]

        y = rect.centery
        color = GOLD if active else MUTED

        #辅助记忆
        if key == "assist":
            self.draw_switch(screen, self.config[key], y, active)
            return

        #难度选项
        if key in DIFFICULTY_KEYS or key.startswith("bot"):
            self.draw_difficulty(screen, current, len(values), label, y, active)
            return

        #数字选项
        if key in NUMBER_KEYS:
            size = 23 if active else 20
            self.draw_text(screen, label, size, 437, y, color, "center")
            return

        #枚举选项
        size = 20 if active else 18
        self.draw_text(screen, label, size, 437, y, color, "center")

    #====================配置行绘制====================
    def draw_row(self, screen, index, rect, mouse):
        row = self.rows[index]
        key, name, values, labels, default = row
        current = values.index(self.config[key])
        selected = index == self.selected
        active = selected and not self.ready
        y = rect.centery
        #选中标记
        if selected:
            points = (
                (111, y-5),
                (116, y),
                (111, y+5),
                (106, y),
            )
            pg.draw.polygon(screen, GOLD if not self.ready else MUTED, points)
        #选项名称
        color = WHITE if active else MUTED
        size = 21 if active else 19
        self.draw_text(screen, name, size, 132, y, color)
        #配置值
        self.draw_value(screen, row, rect, active)
        #左右箭头
        if active:
            left_rect, right_rect = self.option_arrows(rect)
            cycle = key in CYCLE_KEYS
            left = cycle or current > 0
            right = cycle or current < len(values)-1
            self.draw_arrow(screen, left_rect, -1, mouse, left)
            self.draw_arrow(screen, right_rect, 1, mouse, right)

    #====================滚筒绘制====================
    def draw_options(self, screen, mouse):
        #愚者之旅
        if self.mode == "fool_journey":
            self.draw_journey(screen)
            return
        if not self.rows:
            return
        #滚筒裁剪
        wheel = self.roller
        clip = screen.get_clip()
        screen.set_clip(wheel.area)
        #中央选中底纹
        if not self.ready:
            screen.blit(wheel.bar, wheel.bar.get_rect(center=wheel.area.center))
        #配置项图层
        layer = pg.Surface((580, wheel.step), pg.SRCALPHA)
        for k, rect, alpha in wheel.faces(len(self.rows)):
            layer.fill((0, 0, 0, 0))
            row = pg.Rect(100, 0, 480, wheel.step)
            #鼠标坐标转换
            if rect.collidepoint(mouse):
                local_mouse = (mouse[0], mouse[1]-rect.top)
            else:
                local_mouse = (-1, -1)
            #绘制原始配置项
            self.draw_row(layer, k % len(self.rows), row, local_mouse)
            #棱面透视压缩
            face = pg.transform.smoothscale(layer.subsurface(row), rect.size)
            face.set_alpha(round(255*alpha))
            screen.blit(face, rect)
        screen.set_clip(clip)

    #滚动提示
    def draw_scroll_hint(self, screen, count):
        area = self.roller.area
        x = area.right - 1

        #上方存在隐藏选项
        if self.roller.offset > 0.01:
            y = area.top + 7
            points = ((x - 10, y + 5), (x - 5, y), (x, y + 5))
            pg.draw.lines(screen, GOLD_DIM, False, points, 2)

        #下方存在隐藏选项
        if self.roller.offset < count - self.roller.slots - 0.01:
            y = area.bottom - 7
            points = ((x - 10, y - 5), (x - 5, y), (x, y - 5))
            pg.draw.lines(screen, GOLD_DIM, False, points, 2)

    #====================愚者之旅绘制====================

    def draw_journey(self, screen):
        self.draw_text(screen, "旅途即将开始", 27, 340, 316, GOLD, "center")

        controls = (
            ("移动", "W A S D"),
            ("连射", "J"),
            ("格挡 / 减速", "K"),
            ("命运组", "U"),
        )

        for i, (name, key) in enumerate(controls):
            y = 392 + i * 58

            self.draw_text(screen, name, 20, 142, y)
            self.draw_text(screen, key, 20, 530, y, GOLD, "midright")

            if i < len(controls) - 1:
                pg.draw.line(screen, BORDER, (142, y + 29), (530, y + 29))

        self.draw_text(screen, "本模式使用固定开局配置", 17, 340, 660, MUTED, "center")

    #====================聊天绘制====================

    def draw_chat(self, screen, mouse):
        if self.chat is None:
            return

        self.chat.draw_history(screen, "房间聊天")
        self.chat.draw_input(screen, mouse)

    #====================确认按钮绘制====================
    def draw_confirm(self, screen, mouse):
        hover = self.confirm.collidepoint(mouse)
        #单人模式
        if not self.online:
            title = "开始游戏"
            style = BUTTON_STYLE
        #已准备
        elif self.ready:
            title = "取消准备" if hover else "已准备"
            style = "ready"
        #未准备
        else:
            title = "确认准备"
            style = BUTTON_STYLE
        #月相进度
        phase = round(24*self.moon_time/0.35)
        #按钮绘制
        button = action_button(style, title, hover, phase)
        screen.blit(button, self.confirm)
        #动态星尘
        if style in ("moon", "ready") and phase < 24:
            draw_dust(screen, self.confirm, self.dust_time, phase)

    #====================底部绘制====================

    def draw_footer(self, screen, mouse):
        #返回按钮
        hover = self.back.collidepoint(mouse)
        color = WHITE if hover else GOLD
        title = "‹ 返回大厅" if self.online else "‹ 返回主菜单"

        self.draw_text(screen, title, 19, self.back.x, self.back.centery, color)

        #确认按钮
        self.draw_confirm(screen, mouse)

        #操作提示
        if self.message:
            hint = self.message
        elif self.typing:
            hint = "Enter 发送    Esc 退出输入"
        elif self.ready:
            hint = "已准备    Enter 取消准备    Tab 聊天"
        elif self.online:
            hint = "Tab 聊天    Enter 准备    Esc 返回"
        elif self.mode == "fool_journey":
            hint = "Q E 切换模式    Enter 开始    Esc 返回"
        else:
            hint = "Q E 切换模式    方向键调整    R 重置"

        self.draw_text(screen, hint, 15, 340, 857, MUTED, "center")

    #====================场景绘制====================
    def draw(self, screen):
        #背景
        screen.blit(self.bg, (0, 0))
        self.draw_ui(screen)
    #前景图层
    def draw_ui(self, screen):
        #鼠标位置
        mouse = self.display.to_ui(pg.mouse.get_pos())
        if mouse is None:
            mouse = (-1, -1)
        #场景内容
        self.draw_title(screen, mouse)
        self.draw_options(screen, mouse)
        self.draw_chat(screen, mouse)
        self.draw_footer(screen, mouse)