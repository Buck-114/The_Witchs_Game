import os
import sys

import pygame

_font_cache = {}
_cjk_path = None
_initialized = False

_WIN_FONTS = (
    "msyh.ttc", "msyhbd.ttc", "msyh.ttf", "simhei.ttf", "simsun.ttc",
    "Deng.ttf", "Dengb.ttf", "msjhl.ttc", "msjh.ttc",
    "NotoSansCJKsc-Regular.otf",
)


# 作用：列出常见的系统字体目录。
# 输入：无。
# 输出：字体目录路径列表。
def _font_dirs():
    dirs = []
    windir = (os.environ.get("WINDIR")
              or os.environ.get("SystemRoot") or r"C:\Windows")
    dirs.append(os.path.join(windir, "Fonts"))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(os.path.join(local, "Microsoft", "Windows", "Fonts"))
    return dirs


# 作用：查找可显示中文的字体文件。
# 输入：无。
# 输出：字体路径；未找到时为 None。
def _find_cjk_font():
    if sys.platform == "win32":
        for folder in _font_dirs():
            for name in _WIN_FONTS:
                path = os.path.join(folder, name)
                if os.path.exists(path):
                    return path
        keys = ("msyh", "simhei", "simsun", "deng", "yahei", "msjh",
                "noto")
        for folder in _font_dirs():
            try:
                for name in sorted(os.listdir(folder)):
                    low = name.lower()
                    if low.endswith((".ttc", ".ttf", ".otf")) and any(
                            key in low for key in keys):
                        return os.path.join(folder, name)
            except OSError:
                continue

    for name in ("microsoftyahei", "msyh", "simhei", "simsun",
                 "notosanscjksc", "notosanscjk", "wenquanyimicrohei",
                 "wenquanyizenhei", "pingfangsc", "hiraginosansgb",
                 "arialunicodems"):
        try:
            path = pygame.font.match_font(name)
        except Exception:
            continue
        if path and os.path.exists(path):
            return path
    return None


# 作用：初始化中文字体路径；重复调用不会重新扫描。
# 输入：无。
# 输出：无。
def init_fonts():
    global _cjk_path, _initialized
    if _initialized:
        return
    try:
        _cjk_path = _find_cjk_font()
    except Exception:
        _cjk_path = None
    _initialized = True


# 作用：获取指定字号与粗细的字体，并按参数缓存。
# 输入：size，像素字号；bold，是否加粗。
# 输出：pygame.font.Font 实例。
def get_font(size, bold=False):
    if not _initialized:
        init_fonts()
    key = (size, bold)
    if key in _font_cache:
        return _font_cache[key]

    font = None
    if _cjk_path:
        try:
            font = pygame.font.Font(_cjk_path, size)
        except Exception:
            font = None
    if font is None:
        try:
            font = pygame.font.SysFont(None, size)
        except Exception:
            font = None
    if font is None:
        font = pygame.font.Font(None, size)
    try:
        font.set_bold(bold)
    except Exception:
        pass
    _font_cache[key] = font
    return font

from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=16)
def get_roman_font(size: int) -> pygame.font.Font:

    chars = "\u2160\u2161\u2162\u2163\u2164"

    font_dir = (
        Path(__file__).resolve().parent
        / "assets"
        / "fonts"
    )

    candidates = [
        font_dir / "NotoSerifCJKsc-Regular.otf",
        font_dir / "SourceHanSerifSC-Regular.otf",

        Path("C:/Windows/Fonts/simsun.ttc"),
        Path("C:/Windows/Fonts/seguisym.ttf"),
        Path("C:/Windows/Fonts/msyh.ttc"),
    ]

    # 查找系统字体
    for name in (
        "notoserifcjksc",
        "notoserifcjkjp",
        "sourcehanserifsc",
        "simsun",
        "songtisc",
        "notosanscjksc",
        "dejavuserif"
    ):

        try:
            path = pygame.font.match_font(name)

            if path:
                candidates.append(Path(path))

        except (TypeError, ValueError, OSError):

            continue

    fallback = None

    for path in candidates:

        if not path.is_file():
            continue

        try:

            font = pygame.font.Font(
                str(path),
                size
            )

            metrics = font.metrics(chars)

            # 检查五个字形是否实际存在
            if not all(
                metric is not None
                and metric[1] > metric[0]
                and metric[3] > metric[2]
                for metric in metrics
            ):
                continue

            widths = [
                metric[4]
                for metric in metrics
            ]

            # 优先使用等宽字形
            if len(set(widths)) == 1:

                return font

            if fallback is None:

                fallback = font

        except (pygame.error, OSError, ValueError):

            continue

    if fallback is not None:

        return fallback

    raise RuntimeError(
        "未找到支持 Unicode 罗马数字的字体，"
        "请安装 Noto Serif CJK 或思源宋体。"
    )