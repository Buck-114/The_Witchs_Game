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
        from ..scenes.main_menu import HALF
        #显示区域
        self.area = pg.Rect(100, 250, 480, 240 if online else 462)
        self.step = 2*HALF
        #滚动状态
        self.offset = 0.0
        self.target = 0
        #选中底纹
        self.bar = pg.Surface((480, self.step-6), pg.SRCALPHA)
        bottom = self.bar.get_height()-1
        for x in range(480):
            a = math.sin(math.pi*x/479)
            pg.draw.line(self.bar, (168, 98, 220, int(105*a)), (x, 0), (x, bottom))
            for y in (0, bottom):
                self.bar.set_at((x, y), (255, 209, 136, int(190*a)))
    #====================滚动控制====================
    #跟随选中项
    def follow(self, count, selected, snap=False):
        self.target = selected
        if snap:
            self.offset = selected
    #平滑滚动
    def update(self, dt):
        from ..scenes.main_menu import wheel_step
        self.offset = wheel_step(self.offset, self.target, dt)
    #====================棱面计算====================
    #可见棱面
    def faces(self, count):
        from ..scenes.main_menu import wheel_face
        if not count:
            return
        n = min(count, 7)
        first = math.floor(self.offset-(n-1)/2+0.5)
        for k in range(first, first+n):
            face = wheel_face(k-self.offset, self.area.centery, 1.0)
            if face:
                top, bottom, _, _, alpha = face
                rect = pg.Rect(100, round(top), 480, round(bottom)-round(top))
                #短列表边缘淡出
                if n % 2:
                    alpha *= min(1, max(0, (n/2-abs(k-self.offset))*2))
                if alpha and rect.colliderect(self.area):
                    yield k, rect, alpha
    #可见配置项
    def visible(self, count):
        for k, rect, alpha in self.faces(count):
            yield k % count, rect
    #鼠标命中检测
    def hit(self, count, pos):
        if self.area.collidepoint(pos):
            for i, rect in self.visible(count):
                if rect.collidepoint(pos):
                    return i
        return None
    
#====================月相按钮组件====================
@lru_cache(maxsize=1)
def moon_font():
    return pg.font.Font(str(FONTS / "SourceHanSerifSC-Bold.otf"), 22)

def moon_button(title, hover, phase):
    from random import Random
    rng = Random(114)
    layer = pg.Surface((290, 60), pg.SRCALPHA)
    #动画进度
    t = phase / 24
    k_moon = t*t*(3 - 2*t)
    #基础颜色
    gold = (255, 237, 197) if hover else (255, 198 + round(15*k_moon), 110 + round(25*k_moon))
    mist = (116, 38, 198)
    color = (255, 255, 245) if hover else (255, 237, 195)
    #星云
    for i in range(40, 0, -1):
        k = i / 40
        alpha = int((210 if hover else 145) * (1 - k) ** 1.4)
        pg.draw.ellipse(layer, (*mist, alpha), (145 - 140*k, 30 - 30*k, 280*k, 60*k))
    #静态星尘
    for _ in range(165):
        x = rng.randrange(10, 280)
        y = round(rng.gauss(30, 9))
        if 4 <= y <= 55 and (abs(x - 145) > 61 or abs(y - 30) > 14):
            layer.set_at((x, y), (*gold, rng.randint(65, 255)))
    #星轨
    for side in (-1, 1):
        points = [(145 + side*x, 30 + side*(20 - (x - 32)**2 / 250)) for x in range(85)]
        pg.draw.aalines(layer, (*gold, 190), False, points)
    #月相图层
    art = pg.Surface((870, 180), pg.SRCALPHA)
    pg.draw.circle(art, gold, (159, 90), 42)
    #月影
    shift = round(52*k_moon)
    pg.draw.circle(art, (0, 0, 0, 0), (174 + shift, 78 - shift), 38)
    #满月印记
    fade = max(0, (phase - 16) / 8)
    if fade:
        pg.draw.circle(art, (*gold, round(175*fade)), (159, 90), 53, 2)
        ink = pg.Color(*gold).lerp((68, 24, 60, 255), fade)
        pg.draw.lines(art, ink, False, [(136, 89), (153, 106), (183, 73)], 9)
    #星座连线
    stars = [(218, 44, 3), (229, 30, 5), (243, 27, 3), (257, 17, 7)]
    pg.draw.lines(art, (*gold, 200), False, [(3*x, 3*y) for x, y, _ in stars], 2)
    #四芒星
    for x, y, r in stars + [(72, 20, 3), (29, 34, 2)]:
        shape = [(0,-r), (1,-1), (r,0), (1,1), (0,r), (-1,1), (-r,0), (-1,-1)]
        pg.draw.polygon(art, gold, [(3*(x+a), 3*(y+b)) for a, b in shape])
    #柔光
    icons = pg.transform.smoothscale(art, layer.get_size())
    for scale, alpha in ((8, 180), (4, 140), (2, 100)):
        size = (290 // scale, 60 // scale)
        halo = pg.transform.smoothscale(icons, size)
        halo = pg.transform.smoothscale(halo, layer.get_size())
        halo.set_alpha(alpha if hover else alpha // 2)
        layer.blit(halo, (0, 0))
    layer.blit(icons, (0, 0))
    #按钮文字
    label = moon_font().render(" ".join(title), True, color)
    layer.blit(label, label.get_rect(center=(145, 30)))
    return layer

#====================确认按钮组件====================
@lru_cache(maxsize=128)
def action_button(style, title, hover, phase=None):
    #月相按钮
    if style in ("moon", "ready"):
        if phase is None:
            phase = 24 if style == "ready" else 0
        return moon_button(title, hover, phase)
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
    else:
        raise ValueError(f"未知按钮样式：{style}")
    #按钮文字
    font = pg.font.Font(str(FONTS / "SourceHanSerifSC-Bold.otf"), 23)
    label = font.render(" ".join(title), True, text)
    surface.blit(label, label.get_rect(center=(145, 30)))
    return surface

#====================动态星尘组件====================
def draw_dust(screen, rect, clock, phase):
    for i in range(24):
        #粒子位置
        x = 19 + i*17 % 63 + (169 if i % 2 else 0)
        y = 30 + 17*math.sin(clock + i*2.4)
        #粒子亮度
        light = (1 - phase/24)*(0.5 + 0.5*math.cos(clock*2 + i))
        if light > 0.15:
            px = rect.x + x + round(3*math.cos(clock + i))
            py = rect.y + round(y)
            #颜色混合
            base = screen.get_at((px, py))
            screen.set_at((px, py), base.lerp((255, 210, 135, 255), light))