import os

#====================SDL配置====================

os.environ.setdefault("SDL_IME_SHOW_UI", "1")

import pygame as pg

from . import config
from . import resources
from .display import Display
from .scenes.base import Scene
from .scenes.main_menu import MainMenu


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
        self.scene: Scene | None = None
        self.change_scene(MainMenu(self))

    #====================场景管理====================

    def change_scene(self, scene: Scene):
        if self.scene is not None:
            self.scene.on_exit()

        self.scene = scene
        self.scene.on_enter()

    #====================事件处理====================

    def handle_event(self, event: pg.event.Event):
        #关闭窗口
        if event.type == pg.QUIT:
            self.running = False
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
                    index = event.key - pg.K_1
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
        if self.scene is not None:
            self.scene.update(dt)

    #====================画面绘制====================

    def draw(self):
        screen = self.display.begin()

        if self.scene is not None:
            self.scene.draw(screen)

        self.display.present()

    #====================主循环====================

    def run(self):
        try:
            while self.running:
                #帧时间
                dt = self.clock.tick(config.FPS) / 1000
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