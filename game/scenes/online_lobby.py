from collections import deque

import pygame as pg

from .base import Scene
from .ready_options import ONLINE_MODES
from ..config import DESIGN_SIZE, GOLD
from ..resources import FONTS, image
from ..widgets.scene_ui import heading, divider


#====================场景配置====================

#游戏模式
MODES = (
    ("duel", "双人对战"),
    ("race", "塔罗竞速"),
    ("fate", "命运对战"),
)

#基础颜色
WHITE = (255, 242, 220)
MUTED = (210, 186, 222)
GOLD_DIM = (157, 103, 98)

#面板颜色
PANEL = (29, 12, 45, 220)
PANEL_ACTIVE = (85, 38, 86, 225)

#边框颜色
BORDER = (118, 78, 109)
BORDER_ACTIVE = (168, 109, 99)

#聊天配置
CHAT_LIMIT = 160
CHAT_HISTORY = 200
CHAT_VISIBLE = 4

#确认按键
ENTER = (pg.K_RETURN, pg.K_KP_ENTER)


#====================联机大厅====================

class OnlineLobby(Scene):

    def __init__(self, app, previous, on_mode=None, on_send=None):
        super().__init__(app)

        #场景引用
        self.previous = previous

        #外部接口
        self.on_mode = on_mode
        self.on_send = on_send

        #模式选择
        self.selected = 0

        #聊天状态
        self.typing = False
        self.draft = ""
        self.composing = ""
        self.scroll = 0
        self.lines = deque(maxlen=CHAT_HISTORY)

        #输入法状态
        self.ime_rect = None
        self.ime_start = 0
        self.ime_length = 0
        self.cursor_time = 0

        #资源缓存
        self.fonts = {}

        #初始化场景
        self.build_layout()
        self.build_background()

        #本地调试
        if self.on_send is None:
            self.receive("系统", "当前为本地预览，消息仅自己可见。")

    #====================场景生命周期====================

    #进入场景
    def on_enter(self):
        self.display.adaptive = False
        self.focus(False)

    #离开场景
    def on_exit(self):
        self.focus(False)
        self.display.adaptive = True

    #====================布局初始化====================

    def build_layout(self):
        #游戏模式按钮
        self.buttons = [
            pg.Rect(100, 222 + 91 * i, 480, 78)
            for i in range(len(MODES))
        ]

        #聊天区域
        self.history = pg.Rect(100, 555, 480, 154)
        self.field = pg.Rect(100, 709, 390, 56)
        self.send = pg.Rect(490, 709, 90, 56)

        #返回按钮
        self.back = pg.Rect(100, 785, 150, 50)

    #====================背景初始化====================

    def build_background(self):
        #背景图片
        src = image("online_bg.png")
        self.bg = pg.transform.smoothscale(src, DESIGN_SIZE)

        #左侧渐变遮罩
        shade = pg.Surface((800, DESIGN_SIZE[1]), pg.SRCALPHA)

        for x in range(800):
            alpha = min(130, (800 - x) // 2)
            pg.draw.line(shade, (13, 3, 25, alpha), (x, 0), (x, DESIGN_SIZE[1] - 1))

        self.bg.blit(shade, (0, 0))

    #====================字体管理====================

    def font(self, size):
        if size not in self.fonts:
            path = FONTS / "SourceHanSerifSC-Bold.otf"
            self.fonts[size] = pg.font.Font(str(path), size)

        return self.fonts[size]

    #====================输入框管理====================

    #切换输入状态
    def focus(self, active):
        if self.typing == active:
            return

        self.typing = active
        self.composing = ""
        self.ime_start = 0
        self.ime_length = 0
        self.ime_rect = None

        if active:
            self.reset_cursor()
            pg.key.start_text_input()
            self.place_ime()
        else:
            pg.key.stop_text_input()

    #重置光标
    def reset_cursor(self):
        self.cursor_time = pg.time.get_ticks()

    #输入文字布局
    def input_layout(self):
        font = self.font(18)
        value = self.draft + self.composing
        width = font.size(value)[0]

        available = self.field.w - 38
        offset = max(0, width - available)

        x = self.field.x + 18 - offset
        cursor_x = x + width

        return value, x, cursor_x

    #输入法候选框位置
    def place_ime(self):
        if not self.typing:
            return

        area = self.display.area
        width, height = DESIGN_SIZE

        _, _, cursor_x = self.input_layout()

        x = area.x + round(cursor_x * area.w / width)
        y = area.y + round((self.field.top - 10) * area.h / height)

        rect = pg.Rect(x, y, 2, 1)

        if rect != self.ime_rect:
            pg.key.set_text_input_rect(rect)
            self.ime_rect = rect

    #====================聊天管理====================

    #接收消息
    def receive(self, nick, message):
        content = f"{nick}　{message}".replace("\x00", "")[:256]
        font = self.font(18)
        line = ""

        #自动换行
        for char in content:
            if char == "\n" or font.size(line + char)[0] > 442:
                self.lines.append(line)
                line = ""

            if char != "\n":
                line += char

        if line:
            self.lines.append(line)

        self.scroll = 0

    #发送消息
    def submit(self):
        text = self.draft.strip()

        if not text or self.composing:
            return

        if self.on_send is not None:
            self.on_send(text)
        else:
            self.receive("我", text)

        self.draft = ""

    #滚动聊天记录
    def scroll_chat(self, delta):
        maximum = max(0, len(self.lines) - CHAT_VISIBLE)
        self.scroll = max(0, min(maximum, self.scroll + delta))

    #====================模式管理====================

    #选择游戏模式
    def choose(self, index):
        self.selected = index
        key, name = MODES[index]

        if self.on_mode is not None:
            self.on_mode(key)
            return

        from .ready import Ready

        mode = ONLINE_MODES[key]
        self.app.change_scene(Ready(self.app, self, group="online", mode=mode))

    #返回主菜单
    def return_menu(self):
        self.app.change_scene(self.previous)

    #====================事件处理====================

    def handle_event(self, event):
        #窗口失去焦点
        if event.type == pg.WINDOWFOCUSLOST:
            self.focus(False)

        #输入法编辑
        elif event.type == pg.TEXTEDITING and self.typing:
            self.composing = event.text
            self.ime_start = event.start
            self.ime_length = event.length
            self.reset_cursor()

        #文本输入
        elif event.type == pg.TEXTINPUT and self.typing:
            self.draft = (self.draft + event.text)[:CHAT_LIMIT]
            self.composing = ""
            self.ime_start = 0
            self.ime_length = 0
            self.reset_cursor()

        #键盘操作
        elif event.type == pg.KEYDOWN:
            self.handle_key(event)

        #聊天滚动
        elif event.type == pg.MOUSEWHEEL:
            pos = self.display.to_ui(pg.mouse.get_pos())

            if pos is not None and self.history.collidepoint(pos):
                self.scroll_chat(event.y)

        #鼠标点击
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            self.handle_click(event.pos)

    #====================键盘操作====================

    def handle_key(self, event):
        key = event.key

        #退出输入或返回
        if key == pg.K_ESCAPE:
            if self.typing:
                self.focus(False)
            else:
                self.return_menu()
            return

        #聊天输入
        if self.typing:
            if self.composing:
                return

            if key == pg.K_BACKSPACE:
                self.draft = self.draft[:-1]
                self.reset_cursor()
            elif key in ENTER:
                self.submit()
                self.reset_cursor()
            elif key == pg.K_TAB:
                self.focus(False)

            return

        #模式选择
        if key == pg.K_UP:
            self.selected = (self.selected - 1) % len(MODES)
        elif key == pg.K_DOWN:
            self.selected = (self.selected + 1) % len(MODES)
        elif key in ENTER:
            self.choose(self.selected)

        #进入聊天
        elif key == pg.K_TAB:
            self.focus(True)

    #====================鼠标操作====================

    def handle_click(self, position):
        pos = self.display.to_ui(position)

        if pos is None:
            return

        #发送按钮
        if self.send.collidepoint(pos):
            self.submit()
            self.focus(True)
            return

        #输入框
        self.focus(self.field.collidepoint(pos))

        #返回按钮
        if self.back.collidepoint(pos):
            self.return_menu()
            return

        #游戏模式
        for i, rect in enumerate(self.buttons):
            if rect.collidepoint(pos):
                self.choose(i)
                return

    #====================基础绘制====================

    #文字
    def draw_text(self, screen, value, size, x, y, color=WHITE, anchor="midleft"):
        surface = self.font(size).render(value, True, color)
        rect = surface.get_rect(**{anchor: (x, y)})
        screen.blit(surface, rect)

    #面板
    def draw_panel(self, screen, rect, active=False):
        layer = pg.Surface(rect.size, pg.SRCALPHA)
        layer.fill(PANEL_ACTIVE if active else PANEL)
        screen.blit(layer, rect)

        pg.draw.rect(screen, GOLD if active else BORDER, rect, 1)

        if active:
            pg.draw.rect(screen, BORDER_ACTIVE, rect.inflate(-8, -8), 1)

    #分区标题
    def draw_section(self, screen, title, y):
        points = (
            (100, y),
            (107, y - 8),
            (114, y),
            (107, y + 8),
        )

        pg.draw.polygon(screen, GOLD, points)
        self.draw_text(screen, title, 21, 130, y, GOLD)
        pg.draw.line(screen, GOLD_DIM, (235, y), (580, y))

    #====================标题绘制====================

    def draw_title(self, screen):
        screen.blit(heading("联机大厅", "ONLINE LOBBY"), (100, 28))

    #====================游戏模式绘制====================

    def draw_modes(self, screen, mouse):
        self.draw_section(screen, "游戏模式", 191)

        numbers = ("I", "II", "III")

        for i, rect in enumerate(self.buttons):
            active = i == self.selected
            hover = rect.collidepoint(mouse)
            y = rect.centery

            #按钮背景
            self.draw_panel(screen, rect, active or hover)

            #模式序号
            self.draw_text(screen, numbers[i], 22, 145, y, GOLD, "center")

            #模式名称
            self.draw_text(screen, MODES[i][1], 26, 190, y)

            #选择状态
            state = "已选择" if active else "选择"
            color = GOLD if active else MUTED

            self.draw_text(screen, state, 17, 550, y, color, "midright")

    #====================聊天记录绘制====================
    def draw_history(self, screen, title="大厅聊天"):
        self.draw_section(screen, title, 525)
        #渐隐背景
        if not hasattr(self, "chat_shade"):
            shade = pg.Surface((64, 32), pg.SRCALPHA)
            for x in range(64):
                for y in range(32):
                    a = min(1, x/10, (63-x)/10, y/6, (31-y)/6)
                    shade.set_at((x, y), (17, 4, 32, round(158*a)))
            self.chat_shade = pg.transform.smoothscale(shade, (580, 260))
        screen.blit(self.chat_shade, (50, 530))
        #可见消息范围
        end = len(self.lines)-self.scroll
        start = max(0, end-CHAT_VISIBLE)
        visible = list(self.lines)[start:end]
        #聊天内容
        for i, line in enumerate(visible):
            self.draw_text(screen, line, 18, 118, 579+i*34, MUTED)
        #滚动提示
        if self.scroll:
            self.draw_text(screen, f"上翻 {self.scroll} 行", 15, 580, 525, GOLD, "midright")

    #====================聊天输入绘制====================
    def draw_input(self, screen, mouse):
        #输入提示
        hover = self.send.collidepoint(mouse)
        line = divider(480).copy()
        line.set_alpha(220 if self.typing else 95)
        screen.blit(line, self.field.topleft)
        #发送按钮
        self.draw_text(screen, "发送", 19, 535, 737, WHITE if hover else GOLD, "center")
        #文字布局
        value, x, cursor_x = self.input_layout()
        y = self.field.centery
        font = self.font(18)
        #输入区域裁剪
        clip = screen.get_clip()
        screen.set_clip(self.field.inflate(-28, -8))
        #已确认文字
        if self.draft:
            self.draw_text(screen, self.draft, 18, x, y, WHITE)
        #输入法组合文字
        if self.composing:
            start = x+font.size(self.draft)[0]
            end = start+font.size(self.composing)[0]
            self.draw_text(screen, self.composing, 18, start, y, GOLD)
            pg.draw.line(screen, GOLD, (start, y+14), (end, y+14), 1)
        #占位文字
        if not value and not self.typing:
            self.draw_text(screen, "输入消息…", 18, x, y, MUTED)
        #输入光标
        if self.typing:
            elapsed = pg.time.get_ticks()-self.cursor_time
            visible = elapsed < 1000 or (elapsed-1000)%1600 < 1000
            if visible or self.composing:
                pg.draw.line(screen, GOLD, (cursor_x+2, y-11), (cursor_x+2, y+11), 2)
        screen.set_clip(clip)
        #更新输入法位置
        if self.typing:
            self.place_ime()

    #====================底部绘制====================

    def draw_footer(self, screen, mouse):
        #返回按钮
        hover = self.back.collidepoint(mouse)
        color = WHITE if hover else GOLD

        self.draw_text(screen, "‹  返回主菜单", 19, 100, 810, color)

        #操作提示
        hint = "Enter 发送   Esc 退出输入" if self.typing else "Tab 聊天   Esc 返回"

        self.draw_text(screen, hint, 16, 580, 810, MUTED, "midright")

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
        #界面内容
        self.draw_title(screen)
        self.draw_modes(screen, mouse)
        self.draw_history(screen)
        self.draw_input(screen, mouse)
        self.draw_footer(screen, mouse)