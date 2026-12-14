import bpy
from pathlib import Path
#====================工程配置====================
root = Path(bpy.data.filepath).parent
scene = bpy.context.scene
#渲染配置
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = False
scene.render.use_persistent_data = False
scene.render.film_transparent = True
scene.render.use_border = False
scene.render.use_crop_to_border = False
#====================材质配置====================
palette = [
    (0.00,"210A30"),
    (0.24,"310D3D"),
    (0.46,"50154F"),
    (0.72,"782466"),
    (0.91,"A54583"),
    (1.00,"DE8FAF")
]
NOISE_SCALE = 158
NOISE_DETAIL = 3
NOISE_STRENGTH = .85
LIGHT_BASE = .65
#====================材质重建====================
mat = bpy.data.materials.get("Blackberry silk")
if mat is None:
    raise RuntimeError("未找到幕布材质")
tree = mat.node_tree
nodes = tree.nodes
nodes.clear()
link = tree.links.new
#节点创建
def node(kind,x,y):
    n = nodes.new("ShaderNode"+kind)
    n.location = x,y
    return n
#颜色转换
def color(value):
    return [(v/255)**2.2 for v in bytes.fromhex(value)]+[1]
#====================褶皱颜色====================
attr = node("Attribute",-800,200)
attr.attribute_type = "GEOMETRY"
attr.attribute_name = "Velvet"
#颜色渐变
ramp = node("ValToRGB",-500,200)
ramp.color_ramp.interpolation = "B_SPLINE"
elements = ramp.color_ramp.elements
elements[0].position = 0
elements[0].color = color(palette[0][1])
elements[1].position = 1
elements[1].color = color(palette[-1][1])
for pos,c in palette[1:-1]:
    e = elements.new(pos)
    e.color = color(c)
link(attr.outputs["Fac"],ramp.inputs["Fac"])
#====================丝绒纹理====================
coord = node("TexCoord",-1050,-200)
noise = node("TexNoise",-800,-200)
noise.noise_dimensions = "3D"
noise.inputs["Scale"].default_value = NOISE_SCALE
noise.inputs["Detail"].default_value = NOISE_DETAIL
noise.inputs["Roughness"].default_value = .6
link(coord.outputs["Generated"],noise.inputs["Vector"])
#纹理强度
strength = node("Math",-500,-200)
strength.operation = "MULTIPLY_ADD"
strength.inputs[1].default_value = NOISE_STRENGTH
strength.inputs[2].default_value = LIGHT_BASE
link(noise.outputs["Fac"],strength.inputs[0])
#====================材质输出====================
emission = node("Emission",-100,200)
emission.inputs["Strength"].default_value = 1.0
output = node("OutputMaterial",180,200)
link(ramp.outputs["Color"],emission.inputs["Color"])
link(strength.outputs["Value"],emission.inputs["Strength"])
link(emission.outputs["Emission"],output.inputs["Surface"])
#====================材质检查====================
for name in ("Left","Right"):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError(f"未找到幕布对象 {name}")
    if obj.data.attributes.get("Velvet") is None:
        raise RuntimeError(f"{name} 缺少 Velvet 属性")
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj.hide_render = False
    print(f"{name} 材质绑定完成")
#====================保存工程====================
scene.frame_set(109)
bpy.ops.wm.save_as_mainfile(
    filepath=str(root/"Soft.blend")
)
#====================单帧测试====================
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = str(root/"material_test.png")
bpy.ops.render.render(write_still=True)