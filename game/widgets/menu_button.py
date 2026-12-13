import math
from collections.abc import Callable

import pygame as pg

from .. import config
from .. import resources

def lerp_color(
    start: tuple, 
    end: tuple, 
    t: float
) -> tuple:

    return tuple(
        round(a + (b - a) * t)
        for a, b in zip(start, end)
    )

class MenuButton:

    def __init__(
        self, 
        text: str, 
        callback: Callable[[], None], 
        delay: float = 0.0
    ):

        self.text = text
        self.callback = callback
        self.delay = delay
        self.rect = pg.Rect(0, 0, 0, 0)
        self.scale = 1.0
        self.elapsed = 0.0
        self.hovered = False
        self.pressed = False
        self.hover_progress = 0.0
        self.enter_progress = 0.0

    def set_layout(
        self,
        x: int,
        y: int,
        scale: float
    ):

        self.scale = scale
        self.rect = pg.Rect(
            x,
            y,
            round(340 * scale),
            round(64 * scale)
        )

    def handle_event(
        self,
        event: pg.event.Event,
        pos: tuple[int, int] | None
    ):

        if self.enter_progress < 1.0:
            return

        inside = (
            pos is not None
            and self.rect.collidepoint(pos)
        )

        if event.type == pg.MOUSEBUTTONDOWN:
            if event.button == 1:
                self.pressed = inside

        elif event.type == pg.MOUSEBUTTONUP:
            if event.button == 1:
                activate = self.pressed and inside
                self.pressed = False
                if activate:
                    self.callback()

        elif event.type == pg.WINDOWFOCUSLOST:
            self.pressed = False

    def update(
        self,
        dt: float,
        mouse_pos: tuple[int, int] | None
    ):

        self.elapsed += dt

        progress = (
            self.elapsed - self.delay
        ) / config.MENU_BUTTON_DURATION

        progress = max(0.0, min(1.0, progress))

        # Ease Out Cubic
        self.enter_progress = 1 - (1 - progress) ** 3

        # 判断悬停
        self.hovered = (
            self.enter_progress >= 1.0
            and mouse_pos is not None
            and self.rect.collidepoint(mouse_pos)
        )

        target = 1.0 if self.hovered else 0.0

        # 平滑趋近目标值
        factor = 1 - math.exp(-12 * dt)

        self.hover_progress += (
            target - self.hover_progress
        ) * factor

        if abs(target - self.hover_progress) < 0.001:
            self.hover_progress = target

    def draw(self, screen: pg.Surface):

        if self.enter_progress <= 0:
            return

        s = self.scale

        hover = self.hover_progress

        enter = self.enter_progress

        width = max(1, round(400 * s))

        height = max(1, round(80 * s))

        layer = pg.Surface(
            (width, height),
            pg.SRCALPHA
        )

        # 入场与悬停位移
        offset = round(
            (-32 * (1 - enter) + 16 * hover) * s
        )

        if self.pressed and self.hovered:
            offset += round(3 * s)

        # 颜色过渡
        color = lerp_color(
            config.MENU_TEXT,
            config.MENU_GOLD_LIGHT,
            hover
        )

        diamond_color = lerp_color(
            config.MENU_GOLD_DARK,
            config.MENU_GOLD_LIGHT,
            hover
        )

        cy = height // 2

        cx = round(14 * s)

        radius = max(2, round((5 + 2 * hover) * s))

        # 菱形装饰
        points = [
            (cx, cy - radius),
            (cx + radius, cy),
            (cx, cy + radius),
            (cx - radius, cy)
        ]

        pg.draw.polygon(
            layer,
            diamond_color,
            points,
            max(1, round(s))
        )

        if hover > 0.5:

            pg.draw.polygon(
                layer,
                diamond_color,
                points
            )

        # 文字
        font_size = max(1, round(32 * s))

        font = resources.get_font(font_size)

        text = font.render(
            self.text,
            True,
            color
        )

        text_rect = text.get_rect(
            midleft=(round(42 * s), cy)
        )

        layer.blit(text, text_rect)

        # 右侧延伸装饰线
        if hover > 0.01:

            start_x = text_rect.right + round(20 * s)

            end_x = start_x + round(85 * s * hover)

            line_color = (
                *config.MENU_GOLD,
                round(210 * hover)
            )

            pg.draw.line(
                layer,
                line_color,
                (start_x, cy),
                (end_x, cy),
                max(1, round(s))
            )

            r = max(1, round(3 * s))

            pg.draw.polygon(
                layer,
                line_color,
                [
                    (end_x, cy - r),
                    (end_x + r, cy),
                    (end_x, cy + r),
                    (end_x - r, cy)
                ]
            )

        # 整体淡入
        layer.set_alpha(round(255 * enter))

        screen.blit(
            layer,
            (
                self.rect.x + offset,
                self.rect.centery - cy
            )
        )