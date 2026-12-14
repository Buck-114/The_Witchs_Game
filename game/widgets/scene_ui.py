import math
from functools import lru_cache

import pygame as pg

from ..resources import FONTS


#====================装饰线组件====================

@lru_cache(maxsize=8)
def divider(width=424):
    layer = pg.Surface((width, 1), pg.SRCALPHA)
    gold = (255, 208, 74)

    for x in range(width):
        alpha = round(220 * (1 - x / width))
        layer.set_at((x, 0), (*gold, alpha))

    return layer


#====================标题组件====================

@lru_cache(maxsize=4)
def heading(cn, en):
    layer = pg.Surface((480, 124), pg.SRCALPHA)

    #字体
    font = pg.font.Font(str(FONTS / "SourceHanSerifSC-Bold.otf"), 52)
    latin = pg.font.SysFont("georgia,timesnewroman,liberationserif", 16, bold=True)

    #颜色
    gold = (255, 208, 74)
    white = (255, 242, 220)
    shadow = (50, 16, 63)

    #文字间距
    def write(face, text, color, y, gap):
        x = 0

        for c in text:
            glyph = face.render(c, True, color)
            layer.blit(glyph, glyph.get_rect(midleft=(x, y)))
            x += glyph.get_width() + gap

    #中英文标题
    write(font, cn, shadow, 43, 7)
    write(font, cn, white, 40, 7)
    write(latin, en, gold, 88, 5)

    #装饰线
    layer.blit(divider(), (0, 114))

    return layer


#====================选项滚筒====================

class Roller:

    def __init__(self, online):
        #显示区域
        self.area = pg.Rect(100, 250, 480, 240 if online else 462)
        self.step = 48 if online else 66
        self.slots = self.area.h // self.step

        #滚动状态
        self.offset = 0.0
        self.target = 0

        #选中底纹
        self.bar = pg.Surface((480, self.step - 4), pg.SRCALPHA)

        for x in range(480):
            a = math.sin(math.pi * x / 479)

            pg.draw.line(self.bar, (168, 98, 220, int(105 * a)), (x, 0), (x, self.step - 5))

            for y in (0, self.step - 5):
                self.bar.set_at((x, y), (255, 209, 136, int(190 * a)))

    #====================滚动控制====================

    #跟随选中项
    def follow(self, count, selected, snap=False):
        self.target = max(0, min(selected - self.slots // 2, count - self.slots))

        if snap:
            self.offset = self.target

    #平滑滚动
    def update(self, dt):
        self.offset += (self.target - self.offset) * (1 - math.exp(-16 * dt))

        if abs(self.target - self.offset) < 0.002:
            self.offset = self.target

    #====================可见区域====================

    #获取可见选项
    def visible(self, count):
        top = self.area.y + max(0, self.slots - count) * self.step // 2
        first = max(0, math.floor(self.offset))

        for i in range(first, min(count, first + self.slots + 1)):
            y = top + round((i - self.offset) * self.step)
            rect = pg.Rect(100, y, 480, self.step)

            if rect.colliderect(self.area):
                yield i, rect

    #鼠标命中检测
    def hit(self, count, pos):
        if self.area.collidepoint(pos):
            for i, rect in self.visible(count):
                if rect.collidepoint(pos):
                    return i

        return None

#====================确认按钮组件====================

@lru_cache(maxsize=36)
def action_button(style, title, hover):
    surface = pg.Surface((290, 60), pg.SRCALPHA)

    #基础颜色
    gold = (255, 232, 168) if hover else (234, 186, 110)
    ink = (55, 22, 52)
    text = (255, 247, 222) if hover else (255, 222, 159)

    #四芒星
    def star(x, r, color):
        points = (
            (0, -r),
            (2, -2),
            (r, 0),
            (2, 2),
            (0, r),
            (-2, 2),
            (-r, 0),
            (-2, -2),
        )

        pg.draw.polygon(surface, color, [(x + a, 30 + b) for a, b in points])

    #金边徽章
    if style == "seal":
        background = (92, 44, 108) if hover else (55, 24, 69)

        for d, color in ((0, gold), (2, ink), (5, gold), (6, background)):
            points = (
                (d, 30),
                (22 + d, 2 + d),
                (267 - d, 2 + d),
                (289 - d, 30),
                (267 - d, 57 - d),
                (22 + d, 57 - d),
            )

            pg.draw.polygon(surface, color, points)

        for x in (33, 256):
            star(x, 9, gold)

    #渐变辉光
    elif style == "glow":
        opacity = 215 if hover else 135

        for x in range(290):
            k = math.sin(math.pi * x / 289)

            pg.draw.line(surface, (137, 66, 173, int(k * opacity)), (x, 3), (x, 56))

            for y in (2, 57):
                surface.set_at((x, y), (*gold, int(245 * k)))

        for x in (52, 237):
            star(x, 8, gold)

    #月牙按钮
    elif style == "moon":
        pg.draw.rect(surface, gold, (0, 3, 290, 54), border_radius=27)
        pg.draw.rect(surface, ink, (4, 7, 282, 46), 1, border_radius=23)

        pg.draw.circle(surface, ink, (42, 30), 12)
        pg.draw.circle(surface, gold, (47, 26), 11)

        star(248, 10, ink)
        text = ink

    else:
        raise ValueError(f"未知按钮样式：{style}")

    #按钮文字
    font = pg.font.Font(str(FONTS / "SourceHanSerifSC-Bold.otf"), 23)
    label = font.render(" ".join(title), True, text)

    surface.blit(label, label.get_rect(center=(145, 30)))

    return surface