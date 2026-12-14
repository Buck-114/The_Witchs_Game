"""主菜单。"""
import math
import random
from functools import lru_cache

import pygame as pg

from .base import Scene
from ..fonts import get_font
from ..resources import ASSETS, FONTS, image

#====================全局配置====================
GOLD = (255, 208, 74)
WHITE = (255, 242, 220)
DIM = (225, 209, 239)
TITLE_SHADOW = (50, 16, 63)

#一级分类
ITEMS = (
    ("tutorial", "新手教程"),
    ("solo", "单人玩法"),
    ("multi", "多人玩法"),
    ("online", "联机大厅"),
    ("collection", "收藏与装扮"),
    ("archive", "回放与统计"),
    ("settings", "游戏设置"),
    ("quit", "退出游戏")
)

#滚筒几何参数
STEP = math.tau/24
HALF = 40
RADIUS = HALF/math.tan(STEP/2)
FOCAL = 420
INTRO = 1.87
#魔女立绘
WITCH_WIDTH = 0.50
WITCH_RIGHT = 84
WITCH_TOP = 0
WITCH_BOTTOM = 52
WITCH_FADE = 96
#渐变遮罩
def gradient(size, colors, vertical=False):
    strip = pg.Surface((len(colors), 1), pg.SRCALPHA)
    for i, color in enumerate(colors):
        strip.set_at((i, 0), color)
    if vertical:
        strip = pg.transform.rotate(strip, -90)
    return pg.transform.smoothscale(strip, size)

#====================滚筒公共计算====================
#平滑滚动
def wheel_step(pos, target, dt):
    pos += (target-pos)*(1-math.exp(-14*dt))
    return target if abs(target-pos) < 0.002 else pos
#棱面投影
def wheel_face(d, cy, scale):
    c, s = math.cos(d*STEP), math.sin(d*STEP)
    #剔除背向观察者的棱面
    if (FOCAL+RADIUS)*c <= RADIUS:
        return
    #棱面深度
    depth = FOCAL+RADIUS*(1-c)
    y = RADIUS*s
    #上下边界投影
    top = cy+scale*FOCAL*(y-HALF*c)/(depth-HALF*s)
    bottom = cy+scale*FOCAL*(y+HALF*c)/(depth+HALF*s)
    #边缘淡出
    alpha = max(0, 1-(abs(d)/3.5)**2)
    if bottom-top >= 1 and alpha:
        return top, bottom, c, s, alpha

class MainMenu(Scene):
    #====================初始化====================

    #场景生命周期

    def on_enter(self):
        self.display.adaptive = True
        self.down = None

        #首次进入
        if not hasattr(self, "target"):
            self.time = 0.0
            self.target = 0
            self.position = 0.0
            self.stars = [self.create_particle() for _ in range(45)]
            self.resize()
            return

        #返回主菜单
        self.time = max(self.time, INTRO)
        self.position = float(self.target)

        if self.size != self.display.window.get_size():
            self.resize()

    def on_exit(self):
        self.down = None

    #设计尺寸转换
    def p(self, value: float) -> int:
        return max(1, round(value*self.s))

    def resize(self):
        self.size = w, h = self.display.window.get_size()
        self.s = min(w/1440, h/900)
        self.x = round(w*0.1)
        self.y = round((h-900*self.s)/2)
        self.down = None
        self.create_background()
        self.create_title()
        self.create_menu()
        self.create_witch()
        self.create_footer()

    #入场缓动
    def enter_progress(self, delay: float, duration: float) -> float:
        t = max(0.0, min(1.0, (self.time-delay)/duration))
        return 1-(1-t)**3

    #====================背景与光点====================
    def create_background(self):
        w, h = self.size
        src = image("intro_bg_high.png")
        crop = pg.Rect(0, 0, w, h).fit(src.get_rect())
        crop.size = max(1, round(crop.w*0.935)), max(1, round(crop.h*0.935))
        crop.midtop = (src.get_width()//2, 0)
        self.bg = pg.transform.scale(src.subsurface(crop), self.size)
        #底部和左侧遮罩
        bottom = gradient((w, max(1, round(h*0.35))), [(22, 6, 32, 0), (22, 6, 32, 217)], True)
        self.bg.blit(bottom, (0, h-bottom.get_height()))
        left = gradient(self.size, [(16, 5, 31, 247), (33, 13, 64, 222), (49, 17, 70, 89),
                                    (57, 21, 86, 60), (66, 25, 102, 37)])
        self.bg.blit(left, (0, 0))

    #初始坐标、上浮速度、摆动频率、相位、半径
    @staticmethod
    def create_particle():
        return (random.random(), random.random(), random.uniform(0.012, 0.038),
                random.uniform(0.6, 1.5), random.uniform(0, math.tau), random.uniform(0.8, 2.2))

    def draw_stars(self, screen):
        w, h = self.size
        for u, v, speed, frequency, phase, radius in self.stars:
            wave = math.sin(self.time*frequency+phase)
            x = round(u*w+wave*12*self.s)
            y = round(((v-self.time*speed+0.03)%1.06-0.03)*h)
            r = self.p(radius)
            alpha = round(110+65*wave)
            color = (255, 220, 157) if phase < math.pi else (215, 177, 255)
            #外层光晕、中层光晕、中心光点
            glow = pg.Surface((8*r+1, 8*r+1), pg.SRCALPHA)
            for size, a in ((4*r, alpha//10), (2*r, alpha//3), (r, alpha)):
                pg.draw.circle(glow, (*color, a), (4*r, 4*r), size)
            screen.blit(glow, (x-4*r, y-4*r))

    #====================标题与分隔线====================
    #标题和菜单文字共用字间距与裁边逻辑
    def render_text(self, font, value, spacing, color):
        glyphs = [font.render(c, True, "white") for c in value]
        gap = round(spacing*self.s)
        width = sum(g.get_width() for g in glyphs)+gap*(len(glyphs)-1)
        height = max(g.get_height() for g in glyphs)
        result = pg.Surface((width, height), pg.SRCALPHA)
        x = 0
        for glyph in glyphs:
            result.blit(glyph, (x, 0))
            x += glyph.get_width()+gap
        result = result.subsurface(result.get_bounding_rect()).copy()
        result.fill(color, special_flags=pg.BLEND_RGB_MULT)
        return result

    def create_title(self):
        p = self.p
        #中文标题与投影
        font = pg.font.Font(str(FONTS/"SourceHanSerifSC-Bold.otf"), p(81))
        title = self.render_text(font, "魔女的游戏", 8, WHITE)
        shadow = self.render_text(font, "魔女的游戏", 8, TITLE_SHADOW)
        self.title_layer = pg.Surface((title.get_width(), title.get_height()+p(4)), pg.SRCALPHA)
        self.title_layer.blit(shadow, (0, p(4)))
        self.title_layer.blit(title, (0, 0))
        #英文标题与分隔线
        font = pg.font.SysFont("georgia,timesnewroman,liberationserif", p(18), bold=True)
        self.subtitle = self.render_text(font, "THE WITCH’S GAME", 6, GOLD)
        self.divider = gradient((p(424), p(1)), [(*GOLD, 220), (*GOLD, 0)])

    def draw_title(self, screen):
        p = self.p
        #中英文标题依次上移淡入
        for layer, x, y, distance, delay, duration in (
            (self.title_layer, self.x, 188, 24, 0.00, 0.85),
            (self.subtitle, self.x+p(3), 266, 14, 0.25, 0.65)
        ):
            progress = self.enter_progress(delay, duration)
            offset = round(distance*(1-progress)*self.s)
            layer.set_alpha(round(255*progress))
            screen.blit(layer, layer.get_rect(midleft=(x, self.y+p(y)+offset)))
        #分隔线向右展开
        width = round(self.divider.get_width()*self.enter_progress(0.40, 0.70))
        if width:
            screen.blit(self.divider, (self.x, self.y+p(307)), (0, 0, width, self.divider.get_height()))

    #====================菜单滚筒====================
    def create_menu(self):
        p = self.p
        self.center = self.x+p(216), self.y+p(561)
        #中央选中底纹
        self.bar = gradient((p(432), p(74)), [(171, 109, 227, 0),
                                               (171, 109, 227, 85),
                                               (171, 109, 227, 0)])
        #使用两倍分辨率生成原始文字
        font = get_font(p(64))
        self.labels = [self.render_text(font, name, 12, WHITE) for _, name in ITEMS]
        self.gold = [self.render_text(font, name, 12, GOLD) for _, name in ITEMS]
        #静止状态投影缓存
        self.cache = {}

    #四芒星的四条边分别使用二次贝塞尔曲线
    @staticmethod
    @lru_cache(maxsize=64)
    def create_star(radius: int):
        size = 2*radius+4
        surface = pg.Surface((4*size, 4*size), pg.SRCALPHA)
        center = 2*size
        tips = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        controls = [(0.16, -0.16), (0.16, 0.16), (-0.16, 0.16), (-0.16, -0.16)]
        points = []
        for i, start in enumerate(tips):
            end = tips[(i+1)%4]
            for j in range(24):
                t = j/24
                u = 1-t
                points.append(tuple(round(center+4*radius*(u*u*a+2*u*t*b+t*t*c))
                                    for a, b, c in zip(start, controls[i], end)))
        pg.draw.polygon(surface, GOLD, points)
        return pg.transform.smoothscale(surface, (size, size))

    #可见棱面
    def faces(self):
        cx, cy = self.center
        first = math.floor(self.position)
        for k in range(first-3, first+5):
            face = wheel_face(k-self.position, cy, self.s)
            if face:
                top, bottom, c, s, alpha = face
                enter = self.enter_progress(0.60+0.12*(k-first+3), 0.55)
                x = cx-round(32*(1-enter)*self.s)
                if enter:
                    yield k, x, top, bottom, c, s, alpha*enter

    #由屏幕纵坐标反求棱面局部高度和透视比例
    def inverse(self, y, c, s):
        v = (y-self.center[1])/(self.s*FOCAL)
        depth = FOCAL+RADIUS*(1-c)
        h = (v*depth-RADIUS*s)/(c-v*s)
        return h, FOCAL/(depth+h*s)

    #逐扫描线进行文字透视投影
    def project(self, k, top, bottom, c, s):
        i = k%len(ITEMS)
        focus = max(0, 1-abs(k-self.position))
        #中央文字逐渐变为金色
        src = self.labels[i].copy()
        if focus:
            self.gold[i].set_alpha(round(255*focus))
            src.blit(self.gold[i], (0, 0))
        #两倍超采样
        w, h = src.get_size()
        height = max(1, round(bottom)-round(top))
        layer = pg.Surface((w+4, height*2), pg.SRCALPHA)
        for j in range(2*height):
            #反向计算对应的原始文字扫描线
            y = top+(j+0.5)*(bottom-top)/(2*height)
            local, scale = self.inverse(y, c, s)
            row = int(h/2+2*self.s*local)
            if 0 <= row < h:
                width = min(w+4, max(1, round(w*scale)))
                line = src.subsurface((0, row, w, 1))
                line = pg.transform.smoothscale(line, (width, 1))
                layer.blit(line, ((w+4-width)//2, j))
        return pg.transform.smoothscale(layer, ((w+4)//2, height))

    def draw_menu(self, screen):
        cx, cy = self.center
        p = self.p
        #固定中央选中区域
        self.bar.set_alpha(round(255*self.enter_progress(0.96, 0.55)))
        screen.blit(self.bar, self.bar.get_rect(center=self.center))
        #两侧金色刻度与四芒星
        if self.time >= 0.96:
            for sign in (-1, 1):
                y = cy+sign*p(37)
                for side in (-1, 1):
                    pg.draw.line(screen, (151, 112, 66), (cx+side*p(116), y), (cx+side*p(192), y))
                star = self.create_star(p(8))
                screen.blit(star, star.get_rect(center=(cx+sign*p(168), cy)))
        #绘制可见棱面
        for k, x, top, bottom, c, s, alpha in self.faces():
            key = (k%len(ITEMS), k-self.position)
            layer = self.cache.get(key)
            if layer is None:
                layer = self.project(k, top, bottom, c, s)
                if self.position == self.target:
                    self.cache[key] = layer
            layer.set_alpha(round(255*alpha))
            screen.blit(layer, layer.get_rect(midtop=(x, round(top))))

    #====================魔女立绘====================
    def create_witch(self):
        w, h = self.size
        p = self.p
        src = image(str(ASSETS/"witch_wave.png"))
        #根据中文标题确定立绘上沿
        title = self.title_layer.get_rect(midleft=(self.x, self.y+p(188)))
        top = title.top+self.title_layer.get_bounding_rect().top
        top += round(WITCH_TOP*self.s)
        #计算右侧可用区域
        width = max(1, round((w-title.right)*WITCH_WIDTH))
        height = max(1, h-p(WITCH_BOTTOM)-top)
        area = pg.Rect(0, 0, width, height)
        #保持原始比例并靠右对齐
        rect = src.get_rect().fit(area)
        rect.topright = (w-p(WITCH_RIGHT), top)
        self.witch = pg.transform.smoothscale(src, rect.size)
        self.witch_rect = rect
        #底部透明渐隐
        fade = min(rect.h, p(WITCH_FADE))
        for i in range(fade):
            alpha = round(255*i/fade)
            self.witch.fill((255, 255, 255, alpha),
                            (0, rect.h-1-i, rect.w, 1),
                            special_flags=pg.BLEND_RGBA_MULT)

    def draw_witch(self, screen):
        #从右侧滑入并淡入
        progress = self.enter_progress(0.30, 1.10)
        if progress <= 0:
            return
        offset = round(36*(1-progress)*self.s)
        self.witch.set_alpha(round(255*progress))
        screen.blit(self.witch, self.witch_rect.move(offset, 0))

    #====================底部提示====================
    def create_footer(self):
        p = self.p
        w = self.size[0]
        self.footer = pg.Surface((w, p(64)), pg.SRCALPHA)
        font = get_font(p(16))
        #左侧游戏名与右侧操作提示
        hint = "↑ ↓ / 滚轮选择    ·    Enter 确认    ·    Esc 退出"
        right = w-p(30)-sum(font.size(c)[0] for c in hint)
        for value, x, gap in (("THE WITCH’S GAME", p(27), round(2*self.s)), (hint, right, 0)):
            for c in value:
                glyph = font.render(c, True, DIM)
                self.footer.blit(glyph, glyph.get_rect(midleft=(x, p(38))))
                x += glyph.get_width()+gap

    def draw_footer(self, screen):
        self.footer.set_alpha(round(255*self.enter_progress(1.15, 0.55)))
        screen.blit(self.footer, (0, self.size[1]-self.footer.get_height()))

    #====================场景绘制====================
    def draw(self, screen: pg.Surface):
        screen.blit(self.bg, (0, 0))
        self.draw_stars(screen)
        self.draw_title(screen)
        self.draw_menu(screen)
        self.draw_witch(screen)
        self.draw_footer(screen)

    #====================菜单交互====================
    #根据实际棱面投影判断点击位置
    def hit(self, pos):
        for k, x, top, bottom, c, s, alpha in self.faces():
            if top <= pos[1] < bottom:
                _, scale = self.inverse(pos[1], c, s)
                if abs(pos[0]-x) <= 216*self.s*scale:
                    return k
        return None

    #====================菜单功能入口====================

    def activate(self):
        key, name = ITEMS[self.target % len(ITEMS)]

        #本地玩法
        if key in ("solo", "multi"):
            from .ready import Ready

            self.app.change_scene(Ready(self.app, self, group=key))
            return

        #联机大厅
        if key == "online":
            from .online_lobby import OnlineLobby

            self.app.change_scene(OnlineLobby(self.app, self))
            return

        #退出游戏
        if key == "quit":
            self.app.running = False
            return

        #其他功能
        print(key, name)
        
    def handle_event(self, event):
        if self.size != self.display.window.get_size():
            self.resize()
        click = event.type == pg.MOUSEBUTTONDOWN and event.button == 1
        key = event.key if event.type == pg.KEYDOWN else None
        #跳过入场
        if self.time < INTRO and (click or key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE)):
            self.time = INTRO
            self.down = None
            return
        if key in (pg.K_UP, pg.K_DOWN, pg.K_RIGHT) or event.type == pg.MOUSEWHEEL:
            self.time = max(self.time, INTRO)
        if key is not None or event.type in (pg.MOUSEWHEEL, pg.WINDOWFOCUSLOST):
            self.down = None
        #键盘与滚轮选择
        if key == pg.K_ESCAPE:
            self.app.running = False
        elif key in (pg.K_UP, pg.K_DOWN):
            self.target += 1 if key == pg.K_DOWN else -1
        elif event.type == pg.MOUSEWHEEL:
            self.target -= event.y
        elif key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_RIGHT):
            self.activate()
        #鼠标选择
        elif click:
            self.down = self.hit(event.pos)
        elif event.type == pg.MOUSEBUTTONUP and event.button == 1:
            i, self.down = self.down, None
            if i is None or i != self.hit(event.pos):
                return
            if i == self.target and self.position == self.target:
                self.activate()
            else:
                self.target = i

    def update(self, dt):
        if self.size != self.display.window.get_size():
            self.resize()
        self.time += dt
        #滚筒平滑转动
        self.position = wheel_step(self.position, self.target, dt)

