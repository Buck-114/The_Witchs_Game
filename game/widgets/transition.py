import math
from random import Random
import pygame as pg
from .velvet import Velvet
#====================公共计算====================
#平滑插值
def ease(t):
    t = max(0,min(1,t))
    return t*t*(3-2*t)
#透明度混合
def blend(dst, src, alpha, pos=(0,0)):
    src.set_alpha(round(255*alpha))
    dst.blit(src,pos)
#====================夜蝠迁徙====================
class Bats:
    duration = .8
    def __init__(self, old, new, back):
        self.old, self.new, self.back = old,new,back
        #蝙蝠生成
        rng = Random(66)
        self.bats = sorted(
            (
                rng.uniform(7,42),
                rng.uniform(-130,130),
                rng.uniform(-65,465),
                rng.random()*6.28
            )
            for _ in range(180)
        )
        #过渡遮罩
        w,h = old.get_size()
        self.veil = pg.Surface((max(2,w//3),h),pg.SRCALPHA)
        for x in range(self.veil.get_width()):
            a = math.exp(-((2*x/self.veil.get_width()-1)*2.4)**2)
            pg.draw.line(
                self.veil,
                (16,3,31,round(252*a)),
                (x,0),(x,h)
            )
    #绘制转场
    def draw(self, screen, t):
        w,h = screen.get_size()
        sx,sy = w/640,h/400
        p = 1100*t/self.duration-230
        screen.blit(self.old,(0,0))
        #场景交替
        for y in range(0,h,6):
            x = round(sx*(p+35*math.sin(y/sy/80+5*t)))
            if self.back:
                x = w-x
            start,end = (max(0,x),w) if self.back else (0,min(w,x))
            if end>start:
                screen.blit(
                    self.new,
                    (start,y),
                    (start,y,end-start,6)
                )
            screen.blit(
                self.veil,
                (x-self.veil.get_width()//2,y),
                (0,y,self.veil.get_width(),6)
            )
        #蝙蝠群
        for r,dx,y,q in self.bats:
            y += 26*math.sin(q+9*t)
            x = p+dx+35*math.sin(y/80+5*t)
            if self.back:
                x = 640-x
            #振翅动画
            f = math.sin(23*t+q)
            wing = [
                (0,.34),
                (.23,.09),
                (.42,.16),
                (.53,-.02),
                (.73,.03),
                (1,-.5-.46*f),
                (.57,-.37-.28*f),
                (.13,-.07),
                (.09,-.27),
                (0,-.15)
            ]
            pts = [
                (sx*(x+s*r*u),sy*(y+r*(v+.14*u*s)))
                for s in (1,-1)
                for u,v in (wing if s==1 else wing[::-1])
            ]
            pg.draw.polygon(
                screen,
                (int(49-r),4,int(78-1.3*r)),
                pts
            )
#====================错层渐隐====================
class Shift:
    duration = .56
    def __init__(self, old, new, back):
        self.bg = old.bg,new.bg.copy()
        self.sign = -1 if back else 1
        self.layers = []
        #界面分层
        for scene in (old,new):
            ui = pg.Surface(scene.bg.get_size(),pg.SRCALPHA)
            scene.draw_ui(ui)
            self.layers.append([
                ui.subsurface((0,y,650,h))
                for y,h in (
                    (0,144),
                    (144,360),
                    (504,264),
                    (768,132)
                )
            ])
    #绘制转场
    def draw(self, screen, t):
        p = t/self.duration
        #背景渐变
        screen.blit(self.bg[0],(0,0))
        blend(screen,self.bg[1],ease(p))
        #界面错层
        for j,layers in enumerate(self.layers):
            for i,layer in enumerate(layers):
                a = ease((p-.06*i-.34*j)/.48)
                if i==2:
                    a = ease(p)
                opacity = a if j else 1-a
                x = 0 if i==2 else round(self.sign*(2*j-1)*80*(1-opacity))
                blend(screen,layer,opacity,(x,layer.get_offset()[1]))