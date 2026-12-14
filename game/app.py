import os
#====================SDL配置====================
os.environ.setdefault("SDL_IME_SHOW_UI", "1")
import pygame as pg
from . import config
from . import resources
from .display import Display
from .scenes.base import Scene
from .scenes.main_menu import MainMenu
from .scenes.online_lobby import OnlineLobby
from .scenes.ready import Ready
from .scenes.table import Table
from .widgets.transition import Bats, Shift, Velvet
#====================应用程序====================
class App:
    def __init__(self):
        pg.init()
        #显示管理
        self.display = Display()
        pg.display.set_caption(config.TITLE)
        pg.display.set_icon(resources.image("icon.png"))
        #运行状态
        self.clock = pg.time.Clock()
        self.running = True
        #初始场景
        self.fx = None
        self.scene: Scene | None = None
        self.change_scene(MainMenu(self))
    #====================场景管理====================
    #场景快照
    def snapshot(self):
        surface = pg.Surface(self.display.target.get_size(), pg.SRCALPHA)
        self.scene.draw(surface)
        #虚拟画布适配
        if not self.display.adaptive:
            full = pg.Surface(self.display.window.get_size())
            full.fill(config.BACKGROUND)
            area = self.display.area
            full.blit(pg.transform.smoothscale(surface, area.size), area)
            return full
        return surface.convert()
    #场景切换
    def change_scene(self, scene: Scene):
        old = self.scene
        pair = (type(old), type(scene))
        #转场类型
        bats = MainMenu in pair and (Ready in pair or OnlineLobby in pair)
        velvet = pair == (Ready, Table)
        #旧场景快照
        if bats:
            before = self.snapshot()
        elif velvet:
            before = self.display.canvas.copy()
            old.draw(before)
        #退出旧场景
        if old is not None:
            old.on_exit()
        #进入新场景
        self.scene = scene
        scene.on_enter()
        #转场状态
        self.fx = None
        self.elapsed = 0.0
        self.fx_size = self.display.window.get_size()
        #夜蝠迁徙
        if bats:
            self.fx = Bats(before, self.snapshot(), isinstance(scene, MainMenu))
        #错层渐隐
        elif set(pair)=={OnlineLobby, Ready}:
            self.fx = Shift(old, scene, isinstance(scene, OnlineLobby))
        #正式开局
        elif velvet:
            after = self.display.canvas.copy()
            scene.draw(after)
            self.fx = Velvet(before,after)
    #====================事件处理====================
    def handle_event(self, event: pg.event.Event):
        #关闭窗口
        if event.type == pg.QUIT:
            self.running = False
            return
        #转场输入锁定
        if self.fx is not None:
            return
        #全局快捷键
        if event.type == pg.KEYDOWN:
            try:
                #全屏切换
                if event.key == pg.K_RETURN and event.mod & pg.KMOD_ALT:
                    self.display.toggle_fullscreen()
                    return
                #临时分辨率快捷键
                if pg.K_1 <= event.key <= pg.K_5 and not getattr(self.scene, "typing", False):
                    index = event.key-pg.K_1
                    self.display.set_size(config.WINDOW_SIZES[index])
                    return
            except pg.error as exc:
                print("显示模式切换失败", exc)
                return
        #场景事件
        if self.scene is not None:
            self.scene.handle_event(event)
    #====================场景更新====================
    def update(self, dt: float):
        #更新转场
        if self.fx is not None:
            self.elapsed += dt
            if self.elapsed < self.fx.duration and self.display.window.get_size()==self.fx_size:
                return
            self.fx = None
        #更新场景
        if self.scene is not None:
            self.scene.update(dt)
    #====================画面绘制====================
    def draw(self):
        #自适应窗口转场
        if isinstance(self.fx, Bats):
            self.fx.draw(self.display.window, self.elapsed)
            pg.display.flip()
            return
        #虚拟画布
        screen = self.display.begin()
        #场景转场
        if self.fx is not None:
            self.fx.draw(screen, self.elapsed)
        elif self.scene is not None:
            self.scene.draw(screen)
        self.display.present()
    #====================主循环====================
    def run(self):
        try:
            while self.running:
                #帧时间
                dt = self.clock.tick(config.FPS)/1000
                dt = min(dt, 0.1)
                #事件处理
                for event in pg.event.get():
                    self.handle_event(event)
                if not self.running:
                    break
                #更新及绘制
                self.update(dt)
                self.draw()
        finally:
            if self.scene is not None:
                self.scene.on_exit()
            pg.quit()