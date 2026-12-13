import math
import random

import pygame as pg

from functools import lru_cache

from .base import Scene
from ..resources import image, get_font
from ..resources import FONTS

from ..fonts import get_roman_font


# ==============================
# Colors
# ==============================

GOLD = (255, 208, 74)
WHITE = (255, 242, 220)
DIM = (225, 209, 239)
TITLE_SHADOW = (50, 16, 63)

# ==============================
# Menu
# ==============================

ITEMS = (
    "开始游戏",
    "新手教程",
    "联机大厅",
    "回放与统计",
    "系统设置"
)

ROMAN = (
    "\u2160",    # Ⅰ
    "\u2161",    # Ⅱ
    "\u2162",    # Ⅲ
    "\u2163",    # Ⅳ
    "\u2164",    # Ⅴ
)

def gradient(
    size: tuple[int, int],
    colors: list,
    vertical: bool = False
) -> pg.Surface:

    strip = pg.Surface(
        (len(colors), 1),
        pg.SRCALPHA
    )

    for i, color in enumerate(colors):

        strip.set_at((i, 0), color)

    if vertical:

        strip = pg.transform.rotate(
            strip,
            -90
        )

    return pg.transform.smoothscale(
        strip,
        size
    )

@lru_cache(maxsize=64)
def create_star(
    radius: int,
    color: tuple
) -> pg.Surface:

    aa = 4

    padding = 2

    size = radius * 2 + padding * 2

    surface = pg.Surface(
        (size * aa, size * aa),
        pg.SRCALPHA
    )

    center = (radius + padding) * aa

    r = radius * aa

    points = []

    # 四个方向的顶点
    tips = [
        (0, -1),
        (1, 0),
        (0, 1),
        (-1, 0)
    ]

    # 二次贝塞尔曲线控制点
    controls = [
        (0.16, -0.16),
        (0.16, 0.16),
        (-0.16, 0.16),
        (-0.16, -0.16)
    ]

    segments = 24

    for i in range(4):

        start = tips[i]

        control = controls[i]

        end = tips[(i + 1) % 4]

        for j in range(segments):

            t = j / segments

            u = 1 - t

            x = (
                u * u * start[0]
                + 2 * u * t * control[0]
                + t * t * end[0]
            )

            y = (
                u * u * start[1]
                + 2 * u * t * control[1]
                + t * t * end[1]
            )

            points.append(
                (
                    round(center + x * r),
                    round(center + y * r)
                )
            )

    pg.draw.polygon(
        surface,
        color,
        points
    )

    return pg.transform.smoothscale(
        surface,
        (size, size)
    )

def star(
    screen: pg.Surface,
    x: int,
    y: int,
    radius: int,
    color: tuple
):

    if radius <= 0:
        return

    surface = create_star(
        radius,
        color
    )

    rect = surface.get_rect(
        center=(x, y)
    )

    screen.blit(surface, rect)

class MainMenu(Scene):

    def on_enter(self):

        self.display.adaptive = True

        # 当前选中项
        self.index = 0

        # 鼠标按下时的菜单项
        self.down = None

        # 场景运行时间
        self.time = 0.0

        # 各菜单项的高亮程度
        self.fade = [
            1.0 if i == self.index else 0.0
            for i in range(len(ITEMS))
        ]

        # 星光粒子
        self.stars = [

            (
                random.random(),                 # 初始横坐标
                random.random(),                 # 初始纵坐标
                random.uniform(0.012, 0.038),    # 上浮速度
                random.uniform(0.6, 1.5),        # 摆动频率
                random.uniform(0, math.tau),     # 初始相位
                random.uniform(0.8, 2.2)         # 粒子半径
            )

            for _ in range(45)
        ]

        self.resize()

    def p(self, value: float) -> int:

        return max(
            1,
            round(value * self.s)
        )

    def resize(self):

        self.size = self.display.window.get_size()

        w, h = self.size

        self.s = min(
            w / 1440,
            h / 900
        )

        p = self.p

        # 菜单左侧锚点
        self.x = round(w * 0.065)

        # 垂直居中偏移
        self.y = round(
            (h - 900 * self.s) / 2
        )

        # 菜单点击区域
        self.rows = [

            pg.Rect(
                self.x,
                self.y + p(392 + i * 69),
                p(432),
                p(62)
            )

            for i in range(len(ITEMS))
        ]

        # 切换分辨率时取消按下状态
        self.down = None

        self.create_background()

        self.create_menu_bar()

        self.prepare_type()

        self.create_static_ui()

    def create_background(self):

        w, h = self.size

        src = image("intro_bg_high.png")

        # 保持窗口宽高比
        crop = pg.Rect(
            0, 0, w, h
        ).fit(src.get_rect())

        # 稍微放大原始背景
        crop.size = (
            max(1, round(crop.w * 0.935)),
            max(1, round(crop.h * 0.935))
        )

        # 以上方居中为取景基准
        crop.midtop = (
            src.get_width() // 2,
            0
        )

        # 保留原始像素风格
        self.bg = pg.transform.scale(
            src.subsurface(crop),
            self.size
        )

        # 底部暗色渐变
        bottom = gradient(
            (w, max(1, round(h * 0.35))),
            [
                (22, 6, 32, 0),
                (22, 6, 32, 217)
            ],
            vertical=True
        )

        self.bg.blit(
            bottom,
            (0, h - bottom.get_height())
        )

        # 左侧紫色渐变
        left = gradient(
            self.size,
            [
                (16, 5, 31, 247),
                (33, 13, 64, 222),
                (49, 17, 70, 89),
                (57, 21, 86, 60),
                (66, 25, 102, 37)
            ]
        )

        self.bg.blit(left, (0, 0))

    def text(
        self,
        screen: pg.Surface,
        value: str,
        size: int,
        x: int,
        y: int,
        color: tuple,
        gap: int = 0,
        bold: bool = False,
        right: bool = False
    ):

        font = get_font(
            self.p(size),
            bold
        )

        spacing = round(gap * self.s)

        if right:

            width = sum(
                font.size(char)[0]
                for char in value
            )

            width += max(
                0,
                len(value) - 1
            ) * spacing

            x -= width

        for char in value:

            glyph = font.render(
                char,
                True,
                color
            )

            rect = glyph.get_rect(
                midleft=(x, y)
            )

            screen.blit(glyph, rect)

            x += glyph.get_width() + spacing

    def create_static_ui(self):

        w, h = self.size

        p = self.p

        # 中文标题阴影
        shadow = self.title.copy()

        shadow.fill(
            TITLE_SHADOW,
            special_flags=pg.BLEND_RGB_MULT
        )

        # 中文标题本体
        title = self.title.copy()

        title.fill(
            WHITE,
            special_flags=pg.BLEND_RGB_MULT
        )

        # 合并标题和阴影
        self.title_layer = pg.Surface(
            (
                title.get_width(),
                title.get_height() + p(4)
            ),
            pg.SRCALPHA
        )

        self.title_layer.blit(
            shadow,
            (0, p(4))
        )

        self.title_layer.blit(
            title,
            (0, 0)
        )

        # 金色分隔线
        self.divider = gradient(
            (p(424), p(1)),
            [
                (*GOLD, 220),
                (*GOLD, 0)
            ]
        )

        # 底部文字区域
        self.footer = pg.Surface(
            (w, p(64)),
            pg.SRCALPHA
        )

        self.text(
            self.footer,
            "THE WITCH’S GAME",
            16,
            p(27),
            p(38),
            DIM,
            gap=2
        )

        self.text(
            self.footer,
            "↑ ↓ 选择    ·    Enter 确认    ·    Esc 退出",
            16,
            w - p(30),
            p(38),
            DIM,
            right=True
        )

    def create_menu_bar(self):

        self.bar = gradient(
            self.rows[0].size,
            [
                (171, 109, 227, 97),
                (171, 109, 227, 0)
            ]
        )

    def draw_menu(self, screen: pg.Surface):

        p = self.p

        for i, rect in enumerate(self.rows):

            # 入场进度
            enter = self.enter_progress(
                0.60 + i * 0.12,
                0.55
            )

            if enter <= 0:
                continue

            # 选中进度
            hover = self.fade[i]

            # 当前菜单项独立图层
            layer = pg.Surface(
                rect.size,
                pg.SRCALPHA
            )

            cy = rect.height // 2

            # ==========================
            # 选中背景
            # ==========================

            if hover > 0.01:

                self.bar.set_alpha(
                    round(255 * hover)
                )

                layer.blit(
                    self.bar,
                    (0, 0)
                )

                # 左侧金线
                pg.draw.line(
                    layer,
                    (*GOLD, round(255 * hover)),
                    (0, 0),
                    (0, rect.height - 1),
                    p(2)
                )

                # 平滑四芒星
                star(
                    layer,
                    rect.width - p(36),
                    cy,
                    p(10 * hover),
                    GOLD
                )

            # ==========================
            # 选中水平移动
            # ==========================

            offset = round(
                12 * hover * self.s
            )

            # ==========================
            # Unicode 罗马数字
            # ==========================

            number = self.nums[i]

            number_rect = number.get_rect(
                center=(
                    p(39) + offset,
                    cy
                )
            )

            layer.blit(
                number,
                number_rect
            )

            # ==========================
            # 菜单文字
            # ==========================

            normal = self.labels[i]

            gold = self.gold_labels[i]

            text_rect = normal.get_rect(
                midleft=(
                    p(76) + offset,
                    cy
                )
            )

            layer.blit(
                normal,
                text_rect
            )

            if hover > 0.001:

                gold.set_alpha(
                    round(255 * hover)
                )

                layer.blit(
                    gold,
                    text_rect
                )

            # ==========================
            # 整体入场
            # ==========================

            layer.set_alpha(
                round(255 * enter)
            )

            slide = round(
                32 * (1 - enter) * self.s
            )

            screen.blit(
                layer,
                (
                    rect.x - slide,
                    rect.y
                )
            )

    def draw_stars(self, screen: pg.Surface):

        w, h = self.size

        for u, v, speed, frequency, phase, radius in self.stars:

            angle = self.time * frequency + phase

            # 水平摆动
            x = round(
                u * w
                + math.sin(angle) * 12 * self.s
            )

            # 向上漂浮，超出顶部后从底部重新出现
            y = round(
                (
                    (v - self.time * speed + 0.03)
                    % 1.06
                    - 0.03
                ) * h
            )

            r = self.p(radius)

            # 呼吸亮度
            alpha = round(
                110 + 65 * math.sin(angle)
            )

            # 淡金色和淡紫色
            color = (
                (255, 220, 157)
                if phase < math.pi
                else (215, 177, 255)
            )

            extent = r * 4

            glow = pg.Surface(
                (extent * 2 + 1, extent * 2 + 1),
                pg.SRCALPHA
            )

            center = (extent, extent)

            # 外层光晕
            pg.draw.circle(
                glow,
                (*color, alpha // 10),
                center,
                r * 4
            )

            # 中层光晕
            pg.draw.circle(
                glow,
                (*color, alpha // 3),
                center,
                r * 2
            )

            # 中心光点
            pg.draw.circle(
                glow,
                (*color, alpha),
                center,
                r
            )

            screen.blit(
                glow,
                (x - extent, y - extent)
            )

    def hit(
        self,
        pos: tuple[int, int]
    ) -> int | None:

        for i, rect in enumerate(self.rows):

            if rect.collidepoint(pos):

                return i

        return None

    def activate(self):

        match self.index:

            case 0:

                self.start_game()

            case 1:

                self.tutorial()

            case 2:

                self.lobby()

            case 3:

                self.records()

            case 4:

                self.settings()

    def handle_event(self, event: pg.event.Event):

        if self.size != self.display.window.get_size():

            self.resize()
        # 点击或按确认键跳过入场动画
        if self.time < 1.70:

            if (
                event.type == pg.MOUSEBUTTONDOWN
                and event.button == 1
            ):

                self.time = 1.70

                self.down = None

                return

            if event.type == pg.KEYDOWN:

                if event.key in (
                    pg.K_RETURN,
                    pg.K_KP_ENTER,
                    pg.K_SPACE
                ):

                    self.time = 1.70

                    self.down = None

                    return
                
        # ==========================
        # 键盘输入
        # ==========================

        if event.type == pg.KEYDOWN:

            self.down = None

            if event.key == pg.K_UP:

                self.index = (
                    self.index - 1
                ) % len(ITEMS)

            elif event.key == pg.K_DOWN:

                self.index = (
                    self.index + 1
                ) % len(ITEMS)

            elif event.key in (
                pg.K_RETURN,
                pg.K_KP_ENTER
            ):

                self.activate()

            elif event.key == pg.K_ESCAPE:

                self.app.running = False

        # ==========================
        # 鼠标移动
        # ==========================

        elif event.type == pg.MOUSEMOTION:

            index = self.hit(event.pos)

            if index is not None:

                self.index = index

        # ==========================
        # 鼠标按下
        # ==========================

        elif (
            event.type == pg.MOUSEBUTTONDOWN
            and event.button == 1
        ):

            self.down = self.hit(event.pos)

            if self.down is not None:

                self.index = self.down

        # ==========================
        # 鼠标松开
        # ==========================

        elif (
            event.type == pg.MOUSEBUTTONUP
            and event.button == 1
        ):

            index = self.down

            self.down = None

            if (
                index is not None
                and index == self.hit(event.pos)
            ):

                self.index = index

                self.activate()

        # ==========================
        # 窗口失去焦点
        # ==========================

        elif event.type == pg.WINDOWFOCUSLOST:

            self.down = None

    def update(self, dt: float):

        if self.size != self.display.window.get_size():

            self.resize()

        self.time += dt

        # 选中动画
        factor = 1 - math.exp(-16 * dt)

        for i in range(len(ITEMS)):

            target = (
                1.0 if i == self.index
                else 0.0
            )

            self.fade[i] += (
                target - self.fade[i]
            ) * factor

            if abs(
                target - self.fade[i]
            ) < 0.001:

                self.fade[i] = target

    def draw(self, screen: pg.Surface):

        # 背景
        screen.blit(
            self.bg,
            (0, 0)
        )

        # 随机漂浮粒子
        self.draw_stars(screen)

        # 中文标题、英文标题、分隔线
        self.draw_title(screen)

        # 五个菜单项
        self.draw_menu(screen)

        # 底部操作提示
        self.draw_footer(screen)

    def render_text(
        self,
        font: pg.font.Font,
        value: str,
        spacing: int = 0,
        foil: bool = False
    ) -> pg.Surface:

        glyphs = [
            font.render(
                char,
                True,
                (255, 255, 255)
            )
            for char in value
        ]

        gap = round(spacing * self.s)

        width = sum(
            glyph.get_width()
            for glyph in glyphs
        )

        width += gap * (len(glyphs) - 1)

        height = max(
            glyph.get_height()
            for glyph in glyphs
        )

        result = pg.Surface(
            (max(1, width), max(1, height)),
            pg.SRCALPHA
        )

        x = 0

        for glyph in glyphs:

            result.blit(glyph, (x, 0))

            x += glyph.get_width() + gap

        # 裁剪字体上下空白
        bounds = result.get_bounding_rect()

        if bounds.width and bounds.height:

            result = result.subsurface(
                bounds
            ).copy()

        # 烫金效果
        if foil:

            result.fill(
                GOLD,
                special_flags=pg.BLEND_RGB_MULT
            )

        return result

    def prepare_type(self):

        p = self.p

        # ==========================
        # 中文标题字体
        # ==========================

        title_font = pg.font.Font(
            str(FONTS / "SourceHanSerifSC-Bold.otf"),
            p(81)
        )

        # ==========================
        # 英文标题字体
        # ==========================

        english_font = pg.font.SysFont(
            "georgia,timesnewroman,liberationserif",
            p(18),
            bold=True
        )

        # ==========================
        # 罗马数字字体
        # ==========================

        roman_font = pg.font.SysFont(
            "georgia,timesnewroman,liberationserif",
            p(25),
            italic=True
        )

        # ==========================
        # 普通菜单字体
        # ==========================

        menu_font = get_font(p(26))

        # 中文标题
        self.title = self.render_text(
            title_font,
            "魔女的游戏",
            spacing=8
        )

        # 英文标题
        self.subtitle = self.render_text(
            english_font,
            "THE WITCH’S GAME",
            spacing=6,
            foil=True
        )

        # 罗马数字
        roman_font = get_roman_font(
            p(25)
        )

        self.nums = []

        for number in ROMAN:

            glyph = roman_font.render(
                number,
                True,
                GOLD
            )

            self.nums.append(glyph)

        # 普通菜单文字
        self.labels = [

            self.render_text(
                menu_font,
                name,
                spacing=6
            )

            for name in ITEMS
        ]

        # 选中菜单文字
        self.gold_labels = [

            self.render_text(
                menu_font,
                name,
                spacing=6,
                foil=True
            )

            for name in ITEMS
        ]

        # 普通文字着色
        for label in self.labels:

            label.fill(
                WHITE,
                special_flags=pg.BLEND_RGB_MULT
            )

    def enter_progress(
        self,
        delay: float,
        duration: float
    ) -> float:

        t = (self.time - delay) / duration

        t = max(0.0, min(1.0, t))

        return 1 - (1 - t) ** 3

    def draw_title(self, screen: pg.Surface):

        p = self.p

        x = self.x

        y = self.y

        # ==========================
        # 中文标题
        # ==========================

        progress = self.enter_progress(
            0.0,
            0.85
        )

        offset = round(
            24 * (1 - progress) * self.s
        )

        self.title_layer.set_alpha(
            round(255 * progress)
        )

        title_rect = self.title_layer.get_rect(
            midleft=(
                x,
                y + p(188) + offset
            )
        )

        screen.blit(
            self.title_layer,
            title_rect
        )

        # ==========================
        # 英文标题
        # ==========================

        progress = self.enter_progress(
            0.25,
            0.65
        )

        offset = round(
            14 * (1 - progress) * self.s
        )

        self.subtitle.set_alpha(
            round(255 * progress)
        )

        subtitle_rect = self.subtitle.get_rect(
            midleft=(
                x + p(3),
                y + p(266) + offset
            )
        )

        screen.blit(
            self.subtitle,
            subtitle_rect
        )

        # ==========================
        # 分隔线展开
        # ==========================

        progress = self.enter_progress(
            0.40,
            0.70
        )

        width = round(
            self.divider.get_width() * progress
        )

        if width > 0:

            screen.blit(
                self.divider,
                (
                    x,
                    y + p(307)
                ),
                area=pg.Rect(
                    0,
                    0,
                    width,
                    self.divider.get_height()
                )
            )

    def draw_footer(self, screen: pg.Surface):

        progress = self.enter_progress(
            1.15,
            0.55
        )

        self.footer.set_alpha(
            round(255 * progress)
        )

        screen.blit(
            self.footer,
            (
                0,
                self.size[1] - self.footer.get_height()
            )
        )