from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from math import ceil,cos,pi
import pygame as pg

from .base import Scene
from .ready_options import DIFFICULTIES
from ..resources import FONTS,ASSETS,scaled_image
from ..config import DESIGN_SIZE,GOLD
from modes.classic.loop import ClassicGame

#====================牌桌绘制====================

#基础颜色
CREAM = (255,241,209)
INK = (28,10,39)

#卡牌资源
CARDS = ASSETS/"cards"

#字体缓存
@lru_cache(maxsize=24)
def font(size):
    return pg.font.Font(str(FONTS/"SourceHanSerifSC-Bold.otf"),size)

#居中文字
def text(screen,string,x,y,size,color=CREAM):
    face = font(size)
    image = face.render(string,True,color)
    rect = image.get_rect(center=(x,y))
    screen.blit(face.render(string,True,INK),rect.move(1,2))
    screen.blit(image,rect)

#四角星
def star(screen,x,y,r):
    pg.draw.polygon(screen,GOLD,[
        (x,y-r),
        (x+2,y-2),
        (x+r,y),
        (x+2,y+2),
        (x,y+r),
        (x-2,y+2),
        (x-r,y),
        (x-2,y-2)
    ])

#全屏遮罩
def shade(screen,alpha):
    cover = pg.Surface(DESIGN_SIZE,pg.SRCALPHA)
    cover.fill((15,3,27,alpha))
    screen.blit(cover,(0,0))

#====================卡牌布局====================

#根据牌组大小生成卡牌位置
def layout(n):
    rows = 1 if n<=3 else 2 if n<=8 else 3 if n<=15 else 4
    cols = ceil(2*n/rows)

    #卡牌间距
    gap = 18 if rows<4 else 14

    #卡牌尺寸
    h = min(
        310,
        (664-(rows-1)*gap)//rows,
        int((1200-(cols-1)*18)/cols*405/230)
    )
    w = round(h*230/405)

    #中心间距
    dx = w+min(40,(1200-cols*w)//(cols-1))
    dy = h+gap

    #按行居中排列
    grid = {}
    for k in range(2*n):
        row,col = divmod(k,cols)
        count = min(cols,2*n-row*cols)
        rect = pg.Rect(0,0,w,h)
        rect.center = (
            720+(2*col-count+1)*dx//2,
            467+(2*row-rows+1)*dy//2
        )
        grid[k+1] = rect

    return grid

#====================牌桌场景====================

class Table(Scene):
    #====================初始化====================

    def __init__(self, app, previous, mode, config):
        super().__init__(app)

        #场景引用
        self.previous = previous
        self.mode = mode
        self.config = dict(config)

        #身份
        self.witch = mode=="witch"

        #对局状态
        self.game = None
        self.job = None
        self.paused = False

        #底部操作区域
        self.buttons = [
            pg.Rect(x-88,824,176,58)
            for x in (414,618,822,1026)
        ]

    #进入场景
    def on_enter(self):
        self.display.adaptive = False

        #背景
        self.bg = scaled_image(
            "game_bg.png", 
            DESIGN_SIZE
        )

        #其他模式暂时保留原有牌桌
        if self.mode not in ("classic","witch"):
            return

        c = self.config

        #创建对局
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.game = ClassicGame.from_config(c,self.witch)

        #卡牌布局
        self.grid = layout(c["n"])

        #游戏配置
        self.assist = c.get("assist",False)
        self.delay = c.get("obs_time",1.2)
        self.reaction = c.get("reaction",3)
        self.strict = c.get("strict",False)

        #动画状态
        self.age = {}
        self.cursor = 0
        self.hand = []
        self.elapsed = 0
        self.target = None
        self.choices = ()

        #加载卡牌
        size = self.grid[1].size
        deck = "tarot" if c.get("deck") else "simple"

        def load(path):
            return pg.transform.smoothscale(
                pg.image.load(str(path)).convert_alpha(),
                size
            )

        self.back = load(CARDS/"backs/simple.png")
        self.faces = {
            i:load(CARDS/"faces"/deck/f"{i-1:02d}.png")
            for i in range(1,c["n"]+1)
        }

        #初始阶段
        self.phase("think" if self.witch else "choose")

    #退出场景
    def on_exit(self):
        if self.game:
            self.pool.shutdown(wait=False,cancel_futures=True)

    #====================对局时序====================

    #切换阶段
    def phase(self,name):
        self.state = name
        self.timer = 0

    #翻牌
    def flip(self,i):
        self.hand.append(i)
        self.age[i] = 0
        self.phase("flip")

    #选择卡牌
    def choose(self,i):
        #玩家模式
        if self.state=="choose" and i in self.game.available():
            self.phase("search")
            self.job = self.pool.submit(self.game.reveal,i)

        #魔女模式
        elif self.state=="swap" and i in self.choices:
            self.game.reveal(self.target,i)
            self.flip(self.target)
            self.target = None
            self.choices = ()

    #阶段更新
    def update(self,dt):
        if not self.game or self.paused or self.state=="over":
            return

        g = self.game
        self.timer += dt
        self.elapsed += dt

        #独立卡牌计时
        for i in self.age:
            self.age[i] += dt

        #魔女搜索完成
        if self.state=="search" and self.job.done():
            self.job.result()
            self.flip(next(reversed(g.opened)))

        #玩家Bot选牌
        elif self.state=="think" and self.timer>=.65:
            self.target = g.pick()
            self.choices = g.board.equiv_positions(self.target)
            self.phase("swap")

        #魔女超时或无其他候选
        elif self.state=="swap" and (
            self.timer>=self.reaction or len(self.choices)==1
        ):
            self.choose(self.target)

        #翻牌动画结束
        elif self.state=="flip" and self.timer>=.26:
            if len(self.hand)==2:
                self.matched = len(set(g.opened.values()))==1
                self.phase("look")
            else:
                self.phase("think" if self.witch else "choose")

        #观察结束
        elif self.state=="look" and self.timer>=self.delay:
            self.phase("close")

        #回合结算
        elif self.state=="close" and self.timer>=.32:
            g.settle()
            self.hand.clear()
            self.age.clear()
            self.phase(
                "over" if g.finished()
                else "think" if self.witch
                else "choose"
            )

    #====================输入====================

    #底部按钮操作
    def action(self,k):
        if self.state=="over" and k>=2:
            return

        #返回准备
        if k==0:
            self.app.change_scene(self.previous)

        #重新开始
        elif k==1:
            self.app.change_scene(
                Table(self.app,self.previous,self.mode,self.config)
            )

        #辅助记忆
        elif k==2:
            self.assist = not self.assist

        #暂停
        elif k==3 and self.state!="over":
            self.paused = not self.paused

    #事件处理
    def handle_event(self,event):
        #返回
        if event.type==pg.KEYDOWN and event.key==pg.K_ESCAPE:
            self.app.change_scene(self.previous)
            return

        if not self.game:
            return

        #键盘操作
        if event.type==pg.KEYDOWN:
            keys = {
                pg.K_r:1,
                pg.K_m:2,
                pg.K_SPACE:3
            }

            if event.key in keys:
                self.action(keys[event.key])

            elif event.key==pg.K_RETURN and self.state=="over":
                self.action(1)

            elif not self.paused:
                options = (
                    self.choices
                    if self.state=="swap"
                    else self.game.available()
                )

                if self.state not in ("choose","swap"):
                    return

                #键盘选牌
                if event.key in (pg.K_LEFT,pg.K_RIGHT,pg.K_UP,pg.K_DOWN):
                    step = -1 if event.key in (pg.K_LEFT,pg.K_UP) else 1
                    self.cursor = (
                        options[(options.index(self.cursor)+step)%len(options)]
                        if self.cursor in options
                        else options[0]
                    )

                #确认选择
                elif event.key==pg.K_RETURN and self.cursor in options:
                    self.choose(self.cursor)

        #鼠标移动
        if event.type==pg.MOUSEMOTION:
            self.cursor = 0

        #鼠标点击
        if event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            pos = self.display.to_ui(event.pos)

            if pos is None:
                return

            #按钮判定
            for k,r in enumerate(self.buttons):
                if r.collidepoint(pos):
                    self.action(k)
                    return

            #卡牌判定
            if not self.paused:
                for i,r in self.grid.items():
                    if r.collidepoint(pos):
                        self.choose(i)
                        return

    #====================卡牌绘制====================

    def draw_card(self, screen, i, rect, mouse, player = None, opened = None):
        g = self.game
        r = rect.copy()

        #卡牌状态
        visible = i in self.hand

        allowed = (
            self.state=="choose" and not visible
            or self.state=="swap" and i in self.choices
        )

        hover = (
            allowed and not self.paused
            and (i==self.cursor if self.cursor else r.collidepoint(mouse))
        )

        focus = i==self.target

        #悬浮效果
        if hover or focus:
            r.y -= 6

        width = 1
        face = visible

        #翻开动画
        if visible and self.state=="flip" and i==self.hand[-1]:
            width = cos(pi*min(1,self.timer/.26))
            face = width<0

        #闭合或消除动画
        if visible and self.state=="close":
            t = min(1,self.timer/.32)
            width = 1-t*t if self.matched else cos(pi*t)
            face = self.matched or width>0

        #默认牌背
        img = self.back

        #牌面
        if face:
            values = g.opened if opened is None else opened
            img = self.faces[values[i]]

            #严格观察模式
            if self.strict:
                k = min(1,max(0,2*(self.age[i]-.26)/self.delay-1))
                img = img.copy()
                img.fill(
                    (255,255,255,int(255*(1-k))),
                    special_flags=pg.BLEND_RGBA_MULT
                )

        #魔女模式不可选位置弱化
        if self.state=="swap" and not allowed and not visible:
            img = img.copy()
            img.set_alpha(105)

        #动画矩形
        box = r.copy()
        box.width = max(1,int(r.w*abs(width)))
        box.center = r.center

        if self.state=="close" and self.matched and visible:
            box.height = max(1,int(r.h*width))
            box.centery = r.centery

        #卡牌阴影
        pg.draw.rect(
            screen,
            (24,6,25),
            box.move(2,4),
            border_radius=6
        )

        #选中高亮
        if hover or focus or (
            visible and self.state=="look" and self.matched
        ):
            pg.draw.rect(
                screen,
                CREAM if hover else GOLD,
                box.inflate(7,7),
                3,
                border_radius=7
            )

        #绘制卡牌
        if box.size!=r.size:
            screen.blit(pg.transform.smoothscale(img,box.size),box)
        else:
            screen.blit(img,box)

        #魔女目标位置
        if focus:
            star(screen,r.centerx,r.top-8,10)
            pg.draw.rect(
                screen,
                GOLD,
                r.inflate(12,12),
                1,
                border_radius=10
            )

        if visible:
            return

        #====================辅助记忆====================

        s = g.player.state if player is None else player.state
        mark = ""

        #魔女视角显示真实值
        if self.witch:
            mark = str(g.board.val[i])

        #玩家视角显示推断信息
        elif self.assist and s.par[i]>0:
            j = s.par[i]
            offset = int(bool(self.config.get("deck")))

            if j==i:
                mark = str(s.val[i]-offset)
            else:
                mark = "/".join(
                    map(str,sorted((s.val[i]-offset,s.val[j]-offset)))
                )

        #魔女辅助位置编号
        if self.witch and self.assist:
            text(screen,str(i),r.centerx,r.top+14,13)

        #魔女情报
        if mark and self.witch:
            text(
                screen,
                mark,
                r.centerx,
                r.centery+r.h//4,
                min(36,r.h//6),
                CREAM if allowed else (170,145,162)
            )

        #玩家辅助标记
        elif mark:
            h = max(17,min(30,r.h//6))
            pg.draw.rect(
                screen,
                INK,
                (r.x+4,r.centery+r.h//4-h//2,r.w-8,h),
                border_radius=3
            )
            text(
                screen,
                mark,
                r.centerx,
                r.centery+r.h//4,
                min(h-3,max(12,r.w//4)),
                GOLD
            )

        #魔女辅助认知状态
        if self.witch and self.assist and s.par[i]>0:
            hint = "确定" if s.par[i]==i else f"配 {s.par[i]}"
            text(screen,hint,r.centerx,r.bottom-15,14)

    #====================场景绘制====================

    def draw(self,screen):
        screen.blit(self.bg,(0,0))

        if not self.game:
            return

        g = self.game
        mouse = self.display.to_ui(pg.mouse.get_pos()) or (-1,-1)

        #绘制牌组
        for i in g.board.active_positions():
            self.draw_card(screen,i,self.grid[i],mouse)

        #====================顶部信息====================

        #月亮图标
        moon = pg.Surface((68,68),pg.SRCALPHA)
        pg.draw.circle(moon,GOLD,(30,35),24)
        pg.draw.circle(moon,(0,0,0,0),(40,27),23)
        star(moon,45,24,9)
        star(moon,55,39,4)
        screen.blit(moon,(45,30))

        #模式名称
        text(
            screen,
            "魔女视角" if self.witch else "塔罗配对",
            188,45,30
        )

        #配对方式及难度
        name = "单次配对" if g.mode=="single" else "完全配对"
        text(
            screen,
            f"{name}  ·  {DIFFICULTIES[g.level]}",
            188,85,17,GOLD
        )

        #对局统计
        t = int(self.elapsed)
        goal = 1 if g.mode=="single" else g.size

        for x,key,value in (
            (1110,"回 合",str(g.round)),
            (1220,"已 配 对",f"{g.size-g.active} / {goal}"),
            (1340,"用 时",f"{t//60:02}:{t%60:02}")
        ):
            text(screen,key,x,39,16,GOLD)
            text(screen,value,x,76,25)

        #====================状态提示====================

        #状态文字
        msg = {
            "choose":"请选择第二张牌" if self.hand else "请选择第一张牌",
            "think":"对手正在选牌",
            "search":"魔女正在思考",
            "flip":"揭示牌面",
            "look":"配对成功" if getattr(self,"matched",False) else "配对失败",
            "close":"回合结算",
            "swap":"点击换牌，超时保留原牌",
            "over":"对局结束"
        }[self.state]

        #观察及反应倒计时
        if self.state in ("look","swap"):
            duration = self.delay if self.state=="look" else self.reaction
            left = max(0,duration-self.timer)

            pg.draw.line(
                screen,
                (113,69,99),
                (610,100),
                (775,100),
                3
            )

            end = 610+round(165*left/duration)

            pg.draw.line(
                screen,
                GOLD,
                (610,100),
                (end,100),
                3
            )

            star(screen,end,100,5)
            text(screen,f"{left:.1f} s",821,97,17,GOLD)

        #居中提示
        text(screen,msg,720,57,30)

        #两侧装饰线
        for sign in (-1,1):
            x = 720+sign*190
            pg.draw.line(
                screen,
                (179,120,84),
                (x,59),
                (x+sign*88,59)
            )
            star(screen,x,59,7)
            star(screen,x+sign*92,59,4)

        #====================暂停与结算====================

        if self.paused or self.state=="over":
            shade(screen,185)

            text(
                screen,
                "暂 停" if self.paused else "对 局 结 束",
                720,350,54,GOLD
            )

            note = (
                "按空格继续"
                if self.paused
                else f"共用 {g.round} 回合    ·    {t//60:02}:{t%60:02}    ·    回车再来一局"
            )

            text(screen,note,720,438,25)

        #====================底部操作====================

        labels = (
            "Esc   返回准备",
            "R   重新开始",
            "M   辅助 "+("开" if self.assist else "关"),
            "空格   "+("继续" if self.paused else "暂停")
        )

        for k,r in enumerate(self.buttons):
            if self.state=="over" and k>=2:
                continue

            hot = r.collidepoint(mouse)
            key,title = labels[k].split("   ",1)

            color = (
                GOLD if hot or k==2 and self.assist
                else (229,203,216)
            )

            #按键边框
            box = pg.Rect(0,0,51 if len(key)>1 else 32,30)
            box.center = r.centerx-51,r.centery

            pg.draw.rect(
                screen,
                GOLD if hot else (165,117,121),
                box,
                1,
                border_radius=6
            )

            #按键文字
            text(screen,key,*box.center,15,GOLD)

            #操作文字
            text(screen,title,r.centerx+29,r.centery,19,color)