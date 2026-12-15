import bpy as b
from math import sin, cos, pi
from pathlib import Path
#====================舞台配置====================
root = Path(__file__).resolve().parents[1]
folder = root/"game/assets/animations/velvet"
folder.mkdir(parents=True,exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
#渲染配置
s.render.engine = "CYCLES"
s.cycles.samples = 1
s.cycles.filter_width = .65
s.cycles.use_denoising = False
s.cycles.max_bounces = 0
s.render.film_transparent = True
s.render.use_persistent_data = True
s.render.resolution_x = 1440
s.render.resolution_y = 900
s.render.resolution_percentage = 100
s.render.fps = 30
s.frame_end = 207
#输出配置
s.render.image_settings.file_format = "WEBP"
s.render.image_settings.color_mode = "RGBA"
s.render.image_settings.quality = 94
s.view_settings.view_transform = "Standard"
#正交摄像机
b.ops.object.camera_add(
    location=(0,-15,0),
    rotation=(pi/2,0,0)
)
s.camera = b.context.object
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 16
#====================丝绒材质====================
m = b.data.materials.new("Blackberry silk")
if b.app.version < (5,0,0):
    m.use_nodes = True
nodes = m.node_tree.nodes
nodes.clear()
#节点创建
def node(t,x,y):
    n = nodes.new("ShaderNode"+t)
    n.location = x,y
    return n
link = m.node_tree.links.new
#褶皱属性
attr = node("Attribute",-650,200)
attr.attribute_name = "Velvet"
#材质色带
r = node("ValToRGB",-400,200)
r.color_ramp.interpolation = "B_SPLINE"
palette = [
    (0,"100319"),
    (.24,"280836"),
    (.46,"50135a"),
    (.72,"842580"),
    (.91,"bb4ca9"),
    (1,"e28bce")
]
for i,(t,c) in enumerate(palette):
    e = r.color_ramp.elements[i] if i<2 else r.color_ramp.elements.new(t)
    e.position = t
    e.color = [(v/255)**2.2 for v in bytes.fromhex(c)]+[1]
link(attr.outputs[2],r.inputs[0])
#材质输出
em = node("Emission",0,200)
link(r.outputs[0],em.inputs[0])
out = node("OutputMaterial",220,200)
link(em.outputs[0],out.inputs[0])
#====================帷幕网格====================
N,H = 240,24
#平滑插值
def smooth(x):
    x = max(0,min(1,x))
    return x*x*(3-2*x)
#幕布建模
def panel(side):
    verts = []
    colors = []
    for j in range(H+1):
        z = j/H
        for i in range(N+1):
            u = i/N
            #不规则褶皱
            a = u*61+side*.92
            a += 1.12*sin(17*u+side)
            a += .47*sin(32*u+z)
            a += .6*z*sin(15*u+side)
            a += .27*sin(5*z+9*u)
            #褶皱深度
            depth = .23*cos(a)
            depth += .048*cos(2*a+.6)
            depth += .08*sin(23*u+2*z)
            verts.append((
                side*(8.6-8.78*u),
                depth+side*.32,
                5.35-10.7*z
            ))
            #丝绒明暗
            k = .45-.305*cos(a+.55)
            k += .086*sin(2*a)
            k += .042*sin(3*a+.8)
            k += .105*sin(21*u+z+side)
            k *= .64+.36*sin(.24+2.55*z)
            k *= .72+.28*u
            k *= .35+.65*smooth((1-u)*30)
            colors.append(k)
    #网格连接
    faces = [
        (i,i+1,i+N+2,i+N+1)
        for j in range(H)
        for i in range(j*(N+1),j*(N+1)+N)
    ]
    mesh = b.data.meshes.new("Folds")
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(m)
    mesh.attributes.new(
        "Velvet","FLOAT","POINT"
    ).data.foreach_set("value",colors)
    #场景对象
    ob = b.data.objects.new(
        "Left" if side<0 else "Right",
        mesh
    )
    s.collection.objects.link(ob)
    ob.shape_key_add(name="Rest")
    #====================幕布运动====================
    for j in range(H+1):
        z = j/H
        #分层牵引
        key = ob.shape_key_add(
            name="Rail %02d"%j,
            from_mix=False
        )
        key.slider_max = 1.2
        key.slider_min = -.1
        for i in range(N+1):
            key.data[j*(N+1)+i].co.x += side*8.95*(.33+.67*i/N)
        #弹性跟随
        x,v = 1,0
        for f in range(1,208):
            if 109<f<154:
                continue
            opening = f>=154
            t = (f-154)/53 if opening else (f-1)/107
            lag = (.21 if opening else .23)*z**1.45
            lag += .008*(side+1)
            target = smooth((t-lag)/(.88-lag))
            if not opening:
                target = 1-target
            v = .53*v+.19*(target-x)
            x += v
            key.value = x if t<1 else int(opening)
            key.keyframe_insert("value",frame=f)
#====================工程生成====================
for side in [-1,1]:
    panel(side)
s.frame_set(109)
b.ops.wm.save_as_mainfile(
    filepath=str(root/"Curtain.blend")
)
#====================导出透明帧====================
for f in range(1,208):
    if 109<f<154:
        continue
    s.frame_set(f)
    if f==109:
        name = "closed"
    elif f<109:
        name = f"close{f-1:03d}"
    else:
        name = f"open{f-154:03d}"
    s.render.filepath = str(folder/(name+".webp"))
    b.ops.render.render(write_still=True)