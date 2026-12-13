import pygame as pg
from . import config

class Display:

    #====================初始化====================

    def __init__(self):

        #是否全屏
        self.fullscreen = False

        #窗口尺寸
        self.windowed = config.WINDOW_SIZE

        #创建窗口
        self.window = pg.display.set_mode(
            self.windowed, 
            pg.RESIZABLE
        )

        #创建虚拟画布
        self.canvas = pg.Surface(
            config.DESIGN_SIZE, 
            pg.SRCALPHA
        )

        #是否使用自适应布局
        self.adaptive = False

    #====================分辨率设置====================

    def set_size(self, size: tuple[int, int]) -> None:

        if not self.fullscreen:

            self.window = pg.display.set_mode(
                size, 
                pg.RESIZABLE
            )

        self.windowed = size

    #====================全屏切换====================

    def toggle_fullscreen(self) -> None:

        if self.fullscreen:

            self.window = pg.display.set_mode(
                self.windowed, 
                pg.RESIZABLE
            )

        else:

            size = self.window.get_size()
            self.window = pg.display.set_mode(
                (0, 0), 
                pg.FULLSCREEN
            )
            self.windowed = size

        self.fullscreen = not self.fullscreen

    #====================绘制对象====================

    @property
    def target(self) -> pg.Surface:

        if self.adaptive:
            return self.window

        return self.canvas

    #====================显示区域====================

    @property
    def area(self) -> pg.Rect:

        rect = self.window.get_rect()

        if self.adaptive:
            return rect

        return self.canvas.get_rect().fit(rect)

    #====================鼠标坐标转换====================

    def to_ui(self, pos: tuple[int, int]) -> tuple[int, int] | None:

        area = self.area

        if not area.collidepoint(pos):
            return None

        width, height = self.target.get_size()

        x, y = pos

        return(
            (x-area.x)*width//area.width, 
            (y-area.y)*height//area.height
        )

      #====================开始绘制====================

    def begin(self) -> pg.Surface:

        # 清空真实窗口
        self.window.fill(config.BACKGROUND)

        # 清空虚拟画布
        if not self.adaptive:
            self.canvas.fill((0, 0, 0, 0))

        return self.target


    #====================提交画面====================

    def present(self) -> None:

        area = self.area

        if not self.adaptive and area.w and area.h:

            image = self.canvas

            if area.size != image.get_size():

                image = pg.transform.smoothscale(
                    image,
                    area.size
                )

            self.window.blit(image, area)

        pg.display.flip()