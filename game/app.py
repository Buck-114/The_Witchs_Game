import pygame as pg

from . import config
from . import resources

from .display import Display

from .scenes.base import Scene
from .scenes.main_menu import MainMenu


class App:

    def __init__(self):

        pg.init()

        self.display = Display()

        pg.display.set_caption(config.TITLE)

        pg.display.set_icon(
            resources.image("icon.png")
        )

        self.clock = pg.time.Clock()

        self.running = True

        self.scene: Scene | None = None

        self.change_scene(MainMenu(self))

    def change_scene(self, scene: Scene):

        if self.scene is not None:

            self.scene.on_exit()

        self.scene = scene

        self.scene.on_enter()

    def handle_event(self, event: pg.event.Event):

        if event.type == pg.QUIT:

            self.running = False

            return

        if event.type == pg.KEYDOWN:

            try:

                # 全屏切换
                if (
                    event.key == pg.K_RETURN
                    and event.mod & pg.KMOD_ALT
                ):

                    self.display.toggle_fullscreen()

                    return

                # 临时分辨率快捷键
                if pg.K_1 <= event.key <= pg.K_5:

                    index = event.key - pg.K_1

                    self.display.set_size(
                        config.WINDOW_SIZES[index]
                    )

                    return

            except pg.error as exc:

                print("显示模式切换失败", exc)

                return

        if self.scene is not None:

            self.scene.handle_event(event)

    def update(self, dt: float):

        if self.scene is not None:

            self.scene.update(dt)

    def draw(self):

        screen = self.display.begin()

        if self.scene is not None:

            self.scene.draw(screen)

        self.display.present()

    def run(self):

        try:

            while self.running:

                dt = self.clock.tick(
                    config.FPS
                ) / 1000

                dt = min(dt, 0.1)

                for event in pg.event.get():

                    self.handle_event(event)

                if not self.running:
                    break

                self.update(dt)

                self.draw()

        finally:

            if self.scene is not None:

                self.scene.on_exit()

            pg.quit()