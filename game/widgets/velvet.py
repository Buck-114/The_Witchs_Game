from pathlib import Path
import pygame as pg
#====================丝绒幕布====================
class Velvet:
    close = 3.6
    hold = 1.5
    opening = 1.8
    duration = close+hold+opening
    folder = Path(__file__).resolve().parents[1]/"assets/animations/velvet"
    def __init__(self, old, new):
        self.old, self.new = old,new
        self.key = None
        self.frame = None
    #帧索引
    def name(self, t):
        if t<self.close:
            return f"close{min(107,int(t*108/self.close)):03d}"
        t -= self.close+self.hold
        if t<0:
            return "closed"
        return f"open{min(53,int(t*54/self.opening)):03d}"
    #绘制转场
    def draw(self, screen, t):
        screen.blit(self.old if t<self.close else self.new,(0,0))
        if t<=0 or t>=self.duration:
            return
        key = self.name(t)
        if key!=self.key:
            frame = pg.image.load(str(self.folder/(key+".webp"))).convert_alpha()
            if frame.get_size()!=screen.get_size():
                frame = pg.transform.smoothscale(frame,screen.get_size())
            self.frame = frame
            self.key = key
        screen.blit(self.frame,(0,0))