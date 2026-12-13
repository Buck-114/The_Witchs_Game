from typing import TYPE_CHECKING

import pygame as pg

if TYPE_CHECKING:
    from ..app import App

class Scene:

    def __init__(self, app: "App"):
        
        self.app = app

    @property
    def display(self):

        return self.app.display

    def on_enter(self):
        """进入场景时调用。"""

        pass

    def on_exit(self):
        """离开场景时调用。"""

        pass

    def handle_event(self, event: pg.event.Event):
        """处理输入事件。"""

        pass

    def update(self, dt: float):
        """更新场景状态。"""

        pass

    def draw(self, screen: pg.Surface):
        """绘制场景。"""

        raise NotImplementedError