import pygame as pg
from .base import Scene
from ..config import DESIGN_SIZE
from ..resources import scaled_image
#====================牌桌预览====================
class Table(Scene):
    def __init__(self, app, previous, mode, config):
        super().__init__(app)
        #场景引用
        self.previous = previous
        #对局配置
        self.mode = mode
        self.config = config
    #进入场景
    def on_enter(self):
        self.display.adaptive = False
        self.bg = scaled_image("game_bg.png", DESIGN_SIZE)
    #事件处理
    def handle_event(self, event):
        if event.type==pg.KEYDOWN and event.key==pg.K_ESCAPE:
            self.app.change_scene(self.previous)
    #场景绘制
    def draw(self, screen):
        screen.blit(self.bg, (0, 0))