"""cp25d - helper library CP vertical 2.5D cartoon shorts (Blender Python).

Style: flat 2D cut-out characters (flat shapes on planes) inside 3D sets
with real lighting, soft shadows and a moving camera.
Axes: X right, Y away from camera (depth), Z up. Camera sits at negative Y.
"""
import bpy, math
from mathutils import Vector

# ---------- scene / render ----------
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for d in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        pass

def setup_render(res_x=1080, res_y=1920, fps=30, frames=150, samples=16):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.08
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 2
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 0
    s.cycles.transparent_max_bounces = 0
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = res_x, res_y
    s.render.resolution_percentage = 100
    s.render.fps = fps
    s.frame_start, s.frame_end = 1, frames
    s.view_settings.view_transform = 'Standard'
    return s

def mat(name, rgb, rough=0.95):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    return m

# ---------- depth layers ----------
LAYERS = {}
def depth_layers(near_y=-2.2, middle_y=0.0, far_y=7.0):
    """Three depth layers: near / middle / far (empties used as parents)."""
    for name, y in (('near', near_y), ('middle', middle_y), ('far', far_y)):
        e = bpy.data.objects.new('layer_' + name, None)
        e.location = (0, y, 0)
        bpy.context.collection.objects.link(e)
        LAYERS[name] = e
    return LAYERS

def put(obj, layer):
    if layer in LAYERS:
        obj.location.y -= LAYERS[layer].location.y  # keep world position
        obj.parent = LAYERS[layer]
    return obj

# ---------- flat shapes (cut-out planes facing camera) ----------
def flat_poly(name, pts, material, loc=(0, 0, 0), parent=None):
    """Flat polygon from (x,z) points, on a plane at loc. Origin = loc (pivot)."""
    verts = [(x, 0.0, z) for x, z in pts]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], [tuple(range(len(verts)))])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    if material:
        mesh.materials.append(material)
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj

def ellipse_pts(rx, rz, n=28, a0=0.0, a1=2 * math.pi):
    return [(rx * math.cos(a0 + (a1 - a0) * i / n),
             rz * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

def flat_disc(name, rx, rz, material, loc=(0, 0, 0), parent=None):
    return flat_poly(name, ellipse_pts(rx, rz), material, loc, parent)

def flat_rect(name, w, h, material, loc=(0, 0, 0), parent=None, r=0.0):
    x, z = w / 2, h / 2
    if r <= 0:
        pts = [(-x, -z), (x, -z), (x, z), (-x, z)]
    else:
        pts = []
        for cx, cz, a0 in ((x - r, z - r, 0), (-x + r, z - r, 90),
                           (-x + r, -z + r, 180), (x - r, -z + r, 270)):
            for i in range(5):
                a = math.radians(a0 + 90 * i / 4)
                pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return flat_poly(name, pts, material, loc, parent)

# ---------- flat character with separate movable parts ----------
def flat_character(name='char', loc=(0, 0, 0), scale=1.0, palette=None):
    """Cut-out character: head/body/arm_l/arm_r/leg_l/leg_r as separate objects
    with pivots at neck/shoulder/hip, so each part can be keyframed.
    Returns dict of parts; parts['root'] moves the whole character."""
    p = dict(skin=(0.98, 0.76, 0.58), hair=(0.16, 0.10, 0.08),
             shirt=(0.05, 0.55, 0.60), pants=(0.13, 0.20, 0.42),
             shoe=(0.90, 0.35, 0.15), cap=(0.95, 0.55, 0.10),
             dark=(0.08, 0.08, 0.10), white=(1, 1, 1))
    if palette:
        p.update(palette)
    M = {k: mat(name + '_' + k, v) for k, v in p.items()}
    root = bpy.data.objects.new(name + '_root', None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.collection.objects.link(root)
    parts = {'root': root}
    y = 0.0
    # legs (pivot at hip z=0.86, geometry hangs down)
    for side, sx in (('l', -0.14), ('r', 0.14)):
        leg = flat_rect(name + '_leg_' + side, 0.20, 0.80, M['pants'],
                        (sx, y, 0.86), root, r=0.07)
        leg.data.transform(__import__('mathutils').Matrix.Translation((0, 0, -0.40)))
        flat_rect(name + '_shoe_' + side, 0.30, 0.13, M['shoe'],
                  (0.03, -0.012, -0.80), leg, r=0.05)
        parts['leg_' + side] = leg
    # body (trapezoid shirt)
    body = flat_poly(name + '_body',
                     [(-0.34, 0.78), (0.34, 0.78), (0.40, 1.42), (-0.40, 1.42)],
                     M['shirt'], (0, y, 0), root)
    parts['body'] = body
    flat_rect(name + '_stripe', 0.72, 0.10, M['cap'], (0, -0.012, 0.92), root, r=0.04)
    # arms (pivot at shoulder z=1.36, geometry hangs down, slight outward tilt)
    for side, sx, tilt in (('l', -0.40, 0.16), ('r', 0.40, -0.16)):
        arm = flat_rect(name + '_arm_' + side, 0.17, 0.66, M['shirt'],
                        (sx, y, 1.36), root, r=0.08)
        arm.data.transform(__import__('mathutils').Matrix.Translation((0, 0, -0.30)))
        arm.rotation_euler = (0, tilt, 0)
        flat_disc(name + '_hand_' + side, 0.10, 0.10, M['skin'],
                  (0, -0.012, -0.64), arm)
        parts['arm_' + side] = arm
    # head group (pivot at neck z=1.46)
    head = bpy.data.objects.new(name + '_head', None)
    head.location = (0, y, 1.46)
    bpy.context.collection.objects.link(head)
    head.parent = root
    flat_disc(name + '_face', 0.34, 0.36, M['skin'], (0, 0, 0.34), head)
    for sx in (-0.34, 0.34):  # ears
        flat_disc(name + '_ear', 0.08, 0.10, M['skin'], (sx, 0.01, 0.32), head)
    # hair cap + worker cap brim
    flat_poly(name + '_hair', ellipse_pts(0.35, 0.37, 20, 0.15 * math.pi, 0.85 * math.pi),
              M['hair'], (0, -0.012, 0.36), head)
    flat_disc(name + '_cap', 0.36, 0.16, M['cap'], (0, -0.02, 0.60), head)
    flat_rect(name + '_brim', 0.62, 0.07, M['cap'], (0, -0.03, 0.52), head, r=0.03)
    for sx in (-0.13, 0.13):  # eyes + brows + cheeks
        flat_disc(name + '_eye', 0.035, 0.05, M['dark'], (sx, -0.02, 0.36), head)
        flat_disc(name + '_glint', 0.012, 0.012, M['white'], (sx + 0.012, -0.03, 0.385), head)
        flat_disc(name + '_cheek', 0.06, 0.035, mat(name + '_cheekm', (0.98, 0.62, 0.52)),
                  (sx * 1.75, -0.015, 0.24), head)
    # smile: thin arc of small discs
    for i in range(7):
        a = math.pi * (1.15 + 0.7 * i / 6)
        flat_disc(name + '_mouth', 0.018, 0.018, M['dark'],
                  (0.11 * math.cos(a), -0.02, 0.30 + 0.09 * math.sin(a)), head)
    parts['head'] = head
    return parts

def key_rot(obj, frame, y_deg):
    obj.rotation_euler = (obj.rotation_euler.x, math.radians(y_deg), obj.rotation_euler.z)
    obj.keyframe_insert('rotation_euler', frame=frame)

def key_loc(obj, frame, loc):
    obj.location = loc
    obj.keyframe_insert('location', frame=frame)

# ---------- 3D set: ground, props, sky ----------
def box(name, size, loc, material, rot=(0, 0, 0), layer=None):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    bpy.ops.object.transform_apply(scale=True)
    if material:
        o.data.materials.append(material)
    return put(o, layer) if layer else o

def cyl(name, radius, depth, loc, material, rot=(0, 0, 0), layer=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth,
                                        location=loc, rotation=rot, vertices=20)
    o = bpy.context.object
    o.name = name
    if material:
        o.data.materials.append(material)
    return put(o, layer) if layer else o

def ball(name, radius, loc, material, scale=(1, 1, 1), layer=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc,
                                         segments=24, ring_count=16)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    if material:
        o.data.materials.append(material)
    return put(o, layer) if layer else o

def sky(top=(0.10, 0.38, 0.90), horizon=(0.62, 0.82, 1.0), strength=0.9):
    w = bpy.data.worlds['World']
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = strength
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*horizon, 1)
    ramp.color_ramp.elements[1].color = (*top, 1)
    coord = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -0.05
    mr.inputs['From Max'].default_value = 0.55
    nt.links.new(coord.outputs['Normal'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

def sun_light(energy=3.2, angle_deg=4.0, rot=(math.radians(52), 0, math.radians(-38))):
    d = bpy.data.lights.new('sun', 'SUN')
    d.energy = energy
    d.angle = math.radians(angle_deg)  # soft shadow edge
    o = bpy.data.objects.new('sun', d)
    o.rotation_euler = rot
    bpy.context.collection.objects.link(o)
    return o

def field_set():
    """3D field: ground, path, fence rows, trees, hills, clouds, sun disc.
    Uses near/middle/far layers from depth_layers()."""
    grass = mat('grass', (0.35, 0.72, 0.30))
    grass2 = mat('grass_dark', (0.24, 0.58, 0.24))
    dirt = mat('dirt', (0.72, 0.55, 0.36))
    wood = mat('wood', (0.45, 0.30, 0.18))
    wood2 = mat('wood_light', (0.62, 0.44, 0.27))
    leaf = mat('leaf', (0.20, 0.62, 0.28))
    leaf2 = mat('leaf2', (0.30, 0.72, 0.32))
    hill = mat('hill', (0.45, 0.78, 0.42))
    cloud_m = mat('cloud', (1, 1, 1))
    # ground + dirt patch under character
    box('ground', (40, 34, 0.1), (0, 8, -0.05), grass)
    cyl('dirt_patch', 1.15, 0.04, (0, 0, 0.02), dirt)
    for i, (x, y, r) in enumerate([(-2.4, 1.2, 0.8), (2.6, 0.4, 0.65),
                                   (-1.8, -1.4, 0.55), (2.0, 2.4, 0.9)]):
        cyl('grass_patch%d' % i, r, 0.03, (x, y, 0.015), grass2)
    # middle fence row behind character
    for i, x in enumerate([-2.7, -1.8, -0.9, 0.9, 1.8, 2.7]):
        box('fence_mid%d' % i, (0.13, 0.13, 1.05), (x, 1.9, 0.52), wood, layer='middle')
    box('fence_rail1', (6.2, 0.07, 0.11), (0, 1.9, 0.82), wood2, layer='middle')
    box('fence_rail2', (6.2, 0.07, 0.11), (0, 1.9, 0.42), wood2, layer='middle')
    # near fence post, close to lens (DOF blur subject)
    box('fence_post_near', (0.20, 0.20, 1.9), (-0.82, -3.6, 0.95), wood)
    box('fence_rail_near', (1.5, 0.09, 0.14), (-1.50, -3.6, 1.35), wood2)
    # far hills, trees, clouds
    ball('hill_l', 4.5, (-4.6, 11, -1.6), hill, scale=(1.3, 0.7, 0.75), layer='far')
    ball('hill_r', 5.2, (4.8, 12, -1.9), hill, scale=(1.25, 0.7, 0.8), layer='far')
    for i, (x, y, s) in enumerate([(-2.9, 4.6, 1.0), (3.1, 5.2, 1.2), (-4.2, 7.5, 1.35)]):
        cyl('trunk%d' % i, 0.14 * s, 1.5 * s, (x, y, 0.75 * s), wood, layer='far')
        ball('canopy%d' % i, 0.95 * s, (x, y, 1.95 * s), leaf if i % 2 else leaf2,
             scale=(1, 0.8, 0.95), layer='far')
        ball('canopy_b%d' % i, 0.6 * s, (x + 0.55 * s, y, 1.55 * s), leaf2, layer='far')
    for i, (x, z, s) in enumerate([(-2.6, 5.6, 1.0), (2.4, 6.4, 1.25), (0.2, 7.6, 0.8)]):
        for j, dx in enumerate((-0.55, 0, 0.55)):
            ball('cloud%d_%d' % (i, j), 0.42 * s, (x + dx * s, 13, z - abs(dx) * 0.18),
                 cloud_m, scale=(1.25, 0.45, 0.72), layer='far')
    flat_disc('sun_disc', 0.85, 0.85, mat('sunm', (1.0, 0.85, 0.35)),
              (3.4, 6.5, 7.4), LAYERS.get('far'))  # +far layer y=7 -> 13.5
    # flowers / grass tufts (middle)
    import random
    random.seed(7)
    fm = [mat('flower_r', (0.95, 0.35, 0.40)), mat('flower_y', (1.0, 0.82, 0.25)),
          mat('flower_w', (1, 1, 1))]
    for i in range(46):
        x, y = random.uniform(-3.4, 3.4), random.uniform(-1.8, 3.2)
        if abs(x) < 0.75 and abs(y) < 0.75:
            continue
        ball('flower%d' % i, 0.045, (x, y, 0.10), fm[i % 3], layer='middle')
        cyl('stem%d' % i, 0.012, 0.10, (x, y, 0.05), leaf, layer='middle')

# ---------- camera on a path + soft DOF ----------
def camera_slide(name='cam', start=(-0.65, -6.6, 1.55), end=(0.65, -6.6, 1.55),
                 target=(0, 0, 1.05), frames=150, lens=34, fstop=2.4,
                 focus_dist=6.6):
    """Camera sliding sideways along a path, tracking target, soft DOF blur."""
    curve = bpy.data.curves.new(name + '_path', 'CURVE')
    curve.dimensions = '3D'
    sp = curve.splines.new('POLY')
    sp.points.add(1)
    sp.points[0].co = (*start, 1)
    sp.points[1].co = (*end, 1)
    path = bpy.data.objects.new(name + '_path', curve)
    bpy.context.collection.objects.link(path)
    tgt = bpy.data.objects.new(name + '_target', None)
    tgt.location = target
    bpy.context.collection.objects.link(tgt)
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.dof.use_dof = True
    cd.dof.focus_distance = focus_dist
    cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(cam)
    follow = cam.constraints.new('FOLLOW_PATH')
    follow.target = path
    follow.use_fixed_location = True
    track = cam.constraints.new('TRACK_TO')
    track.target = tgt
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'
    for frame, off in ((1, 0.0), (frames, 1.0)):
        follow.offset_factor = off
        follow.keyframe_insert('offset_factor', frame=frame)
    bpy.context.scene.camera = cam
    return cam
