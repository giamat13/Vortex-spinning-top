import bpy, math, os
from mathutils import Vector, Matrix
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'store', 'files', 'render')
TARGET = Vector((0, 0, 0.0146))

def mat(name, col, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    return m

M_BODY = mat('PLA_white', (0.8, 0.8, 0.8), 0.45)
M_LET = mat('PLA_blue', (0.004, 0.03, 0.25), 0.45)

def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

def stl(path, name, m):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=path, global_scale=0.001)
    ob = next(o for o in bpy.data.objects if o not in before)
    ob.name = name; ob.data.materials.clear(); ob.data.materials.append(m)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def area(name, loc, energy, size, turn):
    loc = Matrix.Rotation(math.radians(turn), 3, 'Z') @ Vector(loc)
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size
    o = bpy.data.objects.new(name, L); o.location = Vector(loc)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (TARGET - Vector(loc)).to_track_quat('-Z', 'Y')

def build(v, az=-45, el=12, dist=0.24):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x = 1600; sc.render.resolution_y = 1200; sc.render.resolution_percentage = 100
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    clear()
    w = bpy.data.worlds.new('world'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.22
    sc.world = w
    stl(f'{D}/{v}_body.stl', 'body', M_BODY)
    stl(f'{D}/{v}_letters.stl', 'letters', M_LET)
    bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0, 0, 0))
    g = bpy.context.active_object; g.name = 'ground'; g.is_shadow_catcher = True
    area('key', (0.05, -0.55, 0.55), 4, 0.35, az + 45)
    area('fill', (0.55, 0.05, 0.30), 1.2, 0.5, az + 45)
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    cd = bpy.data.cameras.new('cam'); cd.lens = 85; cd.sensor_width = 36
    c = bpy.data.objects.new('cam', cd); sc.collection.objects.link(c)
    c.location = TARGET + d * dist
    c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = (TARGET - c.location).to_track_quat('-Z', 'Y')
    sc.camera = c
    print('built', v, 'az', az, 'el', el)

def render(out):
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print('saved', out)

for v in ('NGHP', 'NGHSH'):
    for k, az in ((1, -45), (2, -135)):                      # nun+gimel, gimel+he; the 4th letter (+90) stays behind
        build(v, az=az); render(f'{D}/{v}_{k}.png')
