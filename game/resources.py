from functools import lru_cache
from pathlib import Path

import pygame as pg

from .fonts import get_font
from . import config


ASSETS = Path(__file__).resolve().parent / "assets"

IMAGES = ASSETS / "images"
FONTS = ASSETS / "fonts"
SOUNDS = ASSETS / "sounds"

@lru_cache(maxsize=32)
def image(name: str) -> pg.Surface:
    path = IMAGES / name

    return pg.image.load(str(path)).convert_alpha()

@lru_cache(maxsize=64)
def scaled_image(
    name: str,
    size: tuple[int, int],
    smooth: bool = True
) -> pg.Surface:

    src = image(name)

    if src.get_size() == size:
        return src

    if smooth:
        return pg.transform.smoothscale(src, size)

    return pg.transform.scale(src, size)

@lru_cache(maxsize=1)
def background(
    size: tuple[int, int]
) -> pg.Surface:

    src = image("intro_bg_high.png")

    crop = pg.Rect((0, 0), size).fit(
        src.get_rect()
    )

    crop.w = max(1, crop.w)
    crop.h = max(1, crop.h)

    crop.center = src.get_rect().center

    result = pg.transform.scale(
        src.subsurface(crop),
        size
    )

    overlay = pg.Surface(size, pg.SRCALPHA)

    overlay.fill(config.MENU_OVERLAY)

    result.blit(overlay, (0, 0))

    return result

@lru_cache(maxsize=64)
def label(
    text: str,
    size: int,
    color: tuple[int, int, int],
    bold: bool = False
) -> pg.Surface:

    font = get_font(size, bold)

    return font.render(
        text,
        True,
        color
    )