import bpy
import numpy as np
from pathlib import Path
#====================工程配置====================
root = Path(bpy.data.filepath).parent
folder = root/"game/assets/animations/velvet"
folder.mkdir(parents=True,exist_ok=True)
scene = bpy.context.scene
#====================渲染配置====================
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = False
scene.render.use_persistent_data = False
scene.render.film_transparent = True
scene.render.use_border = False
scene.render.use_crop_to_border = False
scene.render.resolution_x = 1440
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
#输出配置
scene.render.image_settings.file_format = "WEBP"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.quality = 94
#====================帧名称====================
def frame_name(f):
    if f==109:
        return "closed"
    if f<109:
        return f"close{f-1:03d}"
    return f"open{f-154:03d}"
#====================黑帧检测====================
def valid_frame(path):
    img = bpy.data.images.load(str(path),check_existing=False)
    try:
        pixels = np.empty(len(img.pixels),dtype=np.float32)
        img.pixels.foreach_get(pixels)
        pixels = pixels.reshape(-1,4)
        visible = pixels[:,3]>.95
        if not visible.any():
            return True
        rgb = pixels[visible,:3]
        brightness = rgb.max(axis=1)
        black_ratio = np.mean(brightness<.001)
        return black_ratio<.05
    finally:
        bpy.data.images.remove(img)
#====================序列帧导出====================
frames = list(range(1,109))+[109]+list(range(154,208))
for index,f in enumerate(frames,1):
    scene.frame_set(f)
    name = frame_name(f)
    path = folder/(name+".webp")
    scene.render.filepath = str(path)
    #异常重试
    for attempt in range(3):
        bpy.ops.render.render(write_still=True)
        if valid_frame(path):
            print(f"[{index}/163] {name} 完成")
            break
        print(f"[警告] {name} 检测到黑帧，重新渲染")
    else:
        raise RuntimeError(f"{name} 连续三次渲染异常")
print("全部幕布序列帧导出完成")