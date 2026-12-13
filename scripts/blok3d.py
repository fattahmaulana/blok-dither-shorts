"""Blocky-avatar 3D scenes for calm motivation shorts (Blender as a Python module, Cycles CPU).

One original, faceless blocky avatar (plus an optional friend) posed with simple forward kinematics,
placed in one of several small worlds, lit with one warm key light. Frames are rendered at 432x768
(2x of the 216x384 pixel canvas) and later dithered by render_video.py.

Usage (run inside your project folder, frames go to ./r3d/<job>/):
    SAMPLES=12 python3 blok3d.py -- <job>             render all frames of a job
    SAMPLES=12 python3 blok3d.py -- <job> 0 30        render only these frames (quick look)
    MASK=1     python3 blok3d.py -- <job>             avatar mask pass (m000.png ...) for overlays
Jobs come from ./jobs.json if present (see examples/jobs.json), else from EXAMPLE_JOBS below.
"""
import bpy, bmesh, math, json, sys, os
import numpy as np
from mathutils import Vector, Matrix, Euler

WORK = os.getcwd()
D2R = math.pi / 180
SQ = 2.2           # chessboard square size

def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)

# ------------------------------------------------------------------ materials
MATS = {}
def mat(name, col, metal=0.0, rough=0.5, coat=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    MATS[name] = m; return m
def emissive(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); MATS[name] = m; return m

def rbox(name, size, center, m, bevel=0.08, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = center; o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new('bv', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'NONE'
    o.data.materials.append(MATS[m] if isinstance(m, str) else m)
    for p in o.data.polygons: p.use_smooth = True
    return o
def cylinder(name, r, h, center, m, seg=24):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = center
    o.data.materials.append(MATS[m] if isinstance(m, str) else m)
    for p in o.data.polygons: p.use_smooth = True
    return o

# ------------------------------------------------------------------ avatar (rest pose: feet at z=0, facing -Y)
PARTS = {
    'hips':   ((2.0, 1.0, 0.4), (0, 0, 2.2), 'pants', None, (0, 0, 2.2)),
    'torso':  ((2.0, 1.0, 1.8), (0, 0, 3.2), 'shirt', 'hips', (0, 0, 2.3)),
    'head':   ((1.15, 1.15, 1.15), (0, 0, 4.75), 'skin', 'torso', (0, 0, 4.1)),
    'uarmL':  ((0.9, 0.9, 1.0), (1.47, 0, 3.6), 'shirt', 'torso', (1.47, 0, 3.95)),
    'farmL':  ((0.88, 0.88, 1.05), (1.47, 0, 2.55), 'skin', 'uarmL', (1.47, 0, 3.08)),
    'uarmR':  ((0.9, 0.9, 1.0), (-1.47, 0, 3.6), 'shirt', 'torso', (-1.47, 0, 3.95)),
    'farmR':  ((0.88, 0.88, 1.05), (-1.47, 0, 2.55), 'skin', 'uarmR', (-1.47, 0, 3.08)),
    'thighL': ((0.95, 0.95, 1.05), (0.5, 0, 1.55), 'pants', 'hips', (0.5, 0, 2.05)),
    'shinL':  ((0.93, 0.93, 1.05), (0.5, 0, 0.53), 'pants', 'thighL', (0.5, 0, 1.03)),
    'thighR': ((0.95, 0.95, 1.05), (-0.5, 0, 1.55), 'pants', 'hips', (-0.5, 0, 2.05)),
    'shinR':  ((0.93, 0.93, 1.05), (-0.5, 0, 0.53), 'pants', 'thighR', (-0.5, 0, 1.03)),
}
ORDER = ['hips', 'torso', 'head', 'uarmL', 'farmL', 'uarmR', 'farmR', 'thighL', 'shinL', 'thighR', 'shinR']
EXTRA_PARENT = {'shoeL': 'shinL', 'shoeR': 'shinR', 'collar': 'torso', 'bag': 'farmR'}
OUTFITS = {   # shirt, pants, skin
    'main':   ((0.78, 0.62, 0.40), (0.16, 0.18, 0.27), (0.86, 0.68, 0.52)),
    'friend': ((0.42, 0.55, 0.62), (0.22, 0.20, 0.18), (0.72, 0.55, 0.42)),
    'elder':  ((0.55, 0.50, 0.46), (0.25, 0.22, 0.20), (0.80, 0.63, 0.50)),
    'child':  ((0.85, 0.45, 0.35), (0.20, 0.28, 0.40), (0.88, 0.70, 0.55)),
}

def build_avatar(tag, outfit='main', bag=False, scale=1.0):
    shirt, pants, skin = OUTFITS[outfit]
    mat('shirt' + tag, shirt, 0, 0.6); mat('pants' + tag, pants, 0, 0.55); mat('skin' + tag, skin, 0, 0.45)
    if 'shoe' not in MATS: mat('shoe', (0.12, 0.10, 0.10), 0, 0.5)
    A = {}
    for n in ORDER:
        size, c, m, par, piv = PARTS[n]
        A[n] = rbox(f'AV{tag}_{n}', size, c, m + tag, bevel=0.1 if n != 'head' else 0.16)
    for s, x in (('L', 0.5), ('R', -0.5)):
        A['shoe' + s] = rbox(f'AV{tag}_shoe{s}', (0.97, 1.1, 0.25), (x, -0.06, 0.12), 'shoe', 0.08)
    A['collar'] = rbox(f'AV{tag}_collar', (1.25, 1.02, 0.12), (0, 0, 4.06), 'skin' + tag, 0.04)
    if bag:
        A['bag'] = rbox(f'AV{tag}_bag', (0.3, 1.1, 1.0), (-1.75, -0.05, 1.45), 'pants' + tag, 0.1)
    for e in EXTRA_PARENT:
        if e in A: A[e]['c0'] = A[e].location.copy()
    A['_scale'] = scale
    return A

def pose_avatar(A, rot, root_m):
    root_m = root_m @ Matrix.Scale(A.get('_scale', 1.0), 4)
    W_ = {}
    for n in ORDER:
        size, c, m, par, piv = PARTS[n]; p = Vector(piv)
        W_[n] = (W_[par] if par else root_m) @ Matrix.Translation(p) @ rot.get(n, Matrix.Identity(4)) @ Matrix.Translation(-p)
        A[n].matrix_world = W_[n] @ Matrix.Translation(Vector(c))
    for e, par in EXTRA_PARENT.items():
        if e in A: A[e].matrix_world = W_[par] @ Matrix.Translation(A[e]['c0'])
    return W_

def Rx(d): return Matrix.Rotation(d * D2R, 4, 'X')
def Ry(d): return Matrix.Rotation(d * D2R, 4, 'Y')
def Rz(d): return Matrix.Rotation(d * D2R, 4, 'Z')
def fwd(d): return Rx(-d)      # + = toward -Y (forward)
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def lerp_rot(a, b, k):
    out = {}
    for n in set(a) | set(b):
        qa = a.get(n, Matrix.Identity(4)).to_quaternion(); qb = b.get(n, Matrix.Identity(4)).to_quaternion()
        out[n] = qa.slerp(qb, k).to_matrix().to_4x4()
    return out

# ------------------------------------------------------------------ poses: return (rotations, z drop, forward step 0..1)
def p_walk(t, T=1.3, tired=True):
    ph = 2 * math.pi * t / T; r = {}
    for s, o in (('L', 0), ('R', math.pi)):
        f = ph + o
        r['thigh' + s] = fwd(24 * math.sin(f)); r['shin' + s] = fwd(-(8 + 28 * max(0, math.cos(f))))
        r['uarm' + s] = fwd(-16 * math.sin(f) + 4); r['farm' + s] = fwd(12)
    if tired: r['torso'] = fwd(8); r['head'] = fwd(22)
    else: r['torso'] = fwd(3); r['head'] = fwd(0)
    return r, 0.06 * abs(math.cos(ph)), 0.0
def p_walk_bag(t):
    r, d, s = p_walk(t); r['uarmR'] = fwd(8) @ Ry(-4); r['farmR'] = fwd(55); return r, d, s
def p_stand(t, T=2.0, look=22):
    b = math.sin(2 * math.pi * t / T)
    r = {'torso': fwd(6 + 1.2 * b), 'head': fwd(look + 1.5 * b)}
    for s, sg in (('L', 1), ('R', -1)):
        r['uarm' + s] = fwd(5) @ Ry(sg * -2); r['farm' + s] = fwd(6); r['thigh' + s] = Ry(sg * 1.5)
    return r, 0.0, 0.0
def p_look_up(t, T=2.4):
    b = math.sin(2 * math.pi * t / T)
    r = {'torso': fwd(-3 + b), 'head': fwd(-22 + 2 * b)}
    for s, sg in (('L', 1), ('R', -1)):
        r['uarm' + s] = Ry(sg * -4); r['farm' + s] = fwd(4)
    return r, 0.0, 0.0
def p_sit_floor(t, T=2.0, hug=1.0):
    b = math.sin(2 * math.pi * t / T); r = {}
    for s, sg in (('L', 1), ('R', -1)):
        r['thigh' + s] = fwd(118) @ Ry(sg * 4); r['shin' + s] = fwd(-128)
        r['uarm' + s] = fwd(-6 + 18 * hug + 3 * b) @ Ry(sg * -4); r['farm' + s] = fwd(10 + 22 * hug)
    r['torso'] = fwd(6 + 22 * hug + 2 * b); r['head'] = fwd(10 + 30 * hug + 3 * b)
    return r, -1.75, 0.0
def p_sit_edge(t, T=2.2):
    """sitting on a bench / bed edge (seat top at z=1.15), elbows on knees, head bowed."""
    b = math.sin(2 * math.pi * t / T); r = {}
    for s, sg in (('L', 1), ('R', -1)):
        r['thigh' + s] = fwd(90) @ Ry(sg * 3); r['shin' + s] = fwd(-90)
        r['uarm' + s] = fwd(14 + 2 * b) @ Ry(sg * -4); r['farm' + s] = fwd(62)
    r['torso'] = fwd(26 + 2 * b); r['head'] = fwd(30 + 3 * b)
    return r, -1.05, 0.0
def p_friend_sit(t, T=2.0):
    b = math.sin(2 * math.pi * t / T + 1.3); r = {}
    for s, sg in (('L', 1), ('R', -1)):
        r['thigh' + s] = fwd(110) @ Ry(sg * 6); r['shin' + s] = fwd(-115)
    r['uarmR'] = Ry(-78) @ fwd(10); r['farmR'] = Ry(-25); r['uarmL'] = fwd(30); r['farmL'] = fwd(50)
    r['torso'] = fwd(10 + b) @ Rz(-10); r['head'] = fwd(10) @ Rz(-18)
    return r, -1.75, 0.0
def p_rise(t):
    """0-1.6 s sitting (head lifts), 1.6-3.4 s stands up, 3.4-5.0 s one small step forward."""
    rs, ds, _ = p_sit_floor(t, hug=1.0 - 0.6 * ease(t / 1.6)); st, _, _ = p_stand(t, look=5)
    if t < 1.6: return rs, ds, 0.0
    if t < 3.4:
        k = ease((t - 1.6) / 1.8); return lerp_rot(rs, st, k), ds * (1 - k), 0.0
    k = (t - 3.4) / 1.6
    if k >= 1: return st, 0.0, 1.0
    w, _, _ = p_walk(k * 0.65); r = lerp_rot(st, w, math.sin(math.pi * k)); r['head'] = fwd(5)
    return r, 0.0, ease(k)
POSES = {'walk': p_walk, 'walk_bag': p_walk_bag, 'walk_up': lambda t: p_walk(t, 1.1, False),
         'stand': p_stand, 'stand_up': lambda t: p_stand(t, look=2), 'look_up': p_look_up,
         'sit_floor': p_sit_floor, 'sit_edge': p_sit_edge, 'rise': p_rise}

# ------------------------------------------------------------------ worlds
def sky(mode):
    """mode: night | dusk | dawn | void. Camera sees the gradient; nothing else lights the scene much."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Window'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], ramp.inputs[0])
    cr = ramp.color_ramp
    stops = {'night': [(0.2, (0.035, 0.025, 0.03)), (0.55, (0.04, 0.025, 0.06)), (0.95, (0.006, 0.006, 0.014))],
             'dusk':  [(0.25, (0.55, 0.22, 0.18)), (0.55, (0.18, 0.08, 0.20)), (0.95, (0.02, 0.02, 0.06))],
             'dawn':  [(0.3, (0.9, 0.5, 0.2)), (0.55, (0.35, 0.16, 0.22)), (0.95, (0.03, 0.03, 0.09))],
             'void':  [(0.2, (0.02, 0.016, 0.02)), (0.6, (0.03, 0.02, 0.04)), (0.95, (0.004, 0.004, 0.01))]}[mode]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = cr.elements.new(p); e.color = (*c, 1)
    if mode == 'night':   # a few stars
        vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 70; nt.links.new(tc.outputs['Window'], vo.inputs['Vector'])
        st = nt.nodes.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.03; nt.links.new(vo.outputs['Distance'], st.inputs[0])
        up = nt.nodes.new('ShaderNodeMath'); up.operation = 'GREATER_THAN'; up.inputs[1].default_value = 0.55; nt.links.new(sep.outputs['Y'], up.inputs[0])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; nt.links.new(st.outputs[0], mm.inputs[0]); nt.links.new(up.outputs[0], mm.inputs[1])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(mm.outputs[0], mx.inputs['Factor'])
        nt.links.new(ramp.outputs[0], mx.inputs['A']); mx.inputs['B'].default_value = (0.5, 0.5, 0.6, 1)
        nt.links.new(mx.outputs['Result'], bg.inputs[0])
    else:
        nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0

def fog_floor(name, base_a, base_b=None, checker=None, rough=0.4, near=18.0, far=60.0, lines=None):
    """big floor plane; optional checker (square size) and thin seam lines; fades to black with distance."""
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0)); g = bpy.context.active_object; g.name = name
    m = bpy.data.materials.new(name + 'm'); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = rough
    try: bs.inputs['Coat Weight'].default_value = 0.4
    except Exception: pass
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'MAP'
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(mp.outputs[0], sep.inputs[0])
    def M(op, a_, b_=None, v=None):
        n_ = nt.nodes.new('ShaderNodeMath'); n_.operation = op; nt.links.new(a_, n_.inputs[0])
        if b_ is not None: nt.links.new(b_, n_.inputs[1])
        elif v is not None: n_.inputs[1].default_value = v
        return n_.outputs[0]
    col = nt.nodes.new('ShaderNodeMix'); col.data_type = 'RGBA'
    col.inputs['A'].default_value = (*base_a, 1); col.inputs['B'].default_value = (*(base_b or base_a), 1)
    if checker:
        gx = M('ADD', M('DIVIDE', sep.outputs['X'], v=checker), v=0.5); gy = M('ADD', M('DIVIDE', sep.outputs['Y'], v=checker), v=0.5)
        nt.links.new(M('MODULO', M('ABSOLUTE', M('ADD', M('FLOOR', gx), M('FLOOR', gy))), v=2.0), col.inputs['Factor'])
        fx, fy = M('FRACT', gx), M('FRACT', gy)
    else:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.8; nt.links.new(mp.outputs[0], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], col.inputs['Factor'])
    out = col.outputs['Result']
    if lines:
        period, width, lcol, axis = lines
        if checker:
            e = M('MAXIMUM', M('LESS_THAN', M('MINIMUM', fx, M('SUBTRACT', M('MULTIPLY', fx, v=-1.0), v=-1.0)), v=width),
                  M('LESS_THAN', M('MINIMUM', fy, M('SUBTRACT', M('MULTIPLY', fy, v=-1.0), v=-1.0)), v=width))
        else:
            coord = sep.outputs['X' if axis == 'x' else 'Y']
            e = M('LESS_THAN', M('PINGPONG', coord, v=period / 2), v=width)
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(e, mx.inputs['Factor'])
        nt.links.new(out, mx.inputs['A']); mx.inputs['B'].default_value = (*lcol, 1); out = mx.outputs['Result']
    cam = nt.nodes.new('ShaderNodeCameraData')
    fd = nt.nodes.new('ShaderNodeMapRange'); fd.inputs['From Min'].default_value = near; fd.inputs['From Max'].default_value = far
    nt.links.new(cam.outputs['View Distance'], fd.inputs['Value'])
    fm = nt.nodes.new('ShaderNodeMix'); fm.data_type = 'RGBA'; nt.links.new(fd.outputs['Result'], fm.inputs['Factor'])
    nt.links.new(out, fm.inputs['A']); fm.inputs['B'].default_value = (0, 0, 0, 1)
    nt.links.new(fm.outputs['Result'], bs.inputs['Base Color'])
    g.data.materials.append(m)
    return g

def chess_piece(name, kind, loc, scale=1.0):
    prof = {'pawn': [(0, 0), (1.3, 0), (1.3, 0.3), (1.0, 0.45), (0.95, 0.6), (0.55, 0.9), (0.45, 2.0), (0.75, 2.15), (0.4, 2.3), (0.75, 2.8), (0.62, 3.35), (0.3, 3.6), (0, 3.65)],
            'king': [(0, 0), (1.5, 0), (1.5, 0.35), (1.15, 0.55), (1.1, 0.75), (0.6, 1.1), (0.45, 3.6), (0.9, 3.75), (0.55, 3.9), (0.95, 4.6), (0.75, 4.8), (0.3, 4.9), (0.0, 4.9)]}[kind]
    if 'piece' not in MATS: mat('piece', (0.06, 0.05, 0.05), 0, 0.25, coat=0.7)
    bm = bmesh.new(); seg = 40; rings = []
    for (r, z) in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg) * scale, r * math.sin(2 * math.pi * k / seg) * scale, z * scale)) for k in range(seg)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(seg): bm.faces.new([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.data.materials.append(MATS['piece'])
    for p in o.data.polygons: p.use_smooth = True
    if kind == 'king':
        rbox(name + 'c1', (0.25 * scale, 0.25 * scale, 1.0 * scale), (loc[0], loc[1], loc[2] + 5.3 * scale), 'piece', 0.03)
        rbox(name + 'c2', (0.7 * scale, 0.25 * scale, 0.25 * scale), (loc[0], loc[1], loc[2] + 5.45 * scale), 'piece', 0.03)

# --- worlds -------------------------------------------------------
def world_board(job):
    fog_floor('FLOOR', (0.30, 0.22, 0.13), (0.045, 0.035, 0.035), checker=SQ, lines=(0, 0.015, (0.5, 0.36, 0.15), None))
    if job.get('pieces', True):
        chess_piece('king', 'king', (-7.7, 9.9, 0), 0.9); chess_piece('pawn1', 'pawn', (5.5, 7.7, 0), 0.8); chess_piece('pawn2', 'pawn', (-9.9, -3.3, 0), 0.8)

def world_void(job):
    fog_floor('FLOOR', (0.035, 0.03, 0.03), (0.06, 0.05, 0.045), rough=0.55, near=14, far=40)

def world_room(job):
    """small bedroom at night: wooden floor, back wall with a window, bed, desk with a lamp and a laptop."""
    fog_floor('FLOOR', (0.22, 0.14, 0.08), (0.16, 0.10, 0.06), rough=0.5, lines=(1.2, 0.03, (0.08, 0.05, 0.03), 'x'), near=22, far=50)
    mat('wall', (0.10, 0.09, 0.12), 0, 0.8); mat('wood', (0.30, 0.19, 0.11), 0, 0.5); mat('sheet', (0.55, 0.58, 0.66), 0, 0.8)
    mat('frame', (0.05, 0.04, 0.05), 0, 0.5)
    emissive('nightwin', (0.10, 0.16, 0.38), 0.55); emissive('screen', (0.55, 0.75, 1.0), 3.0); emissive('lampshade', (1.0, 0.75, 0.4), 6.0)
    rbox('WALL', (40, 0.6, 16), (0, 7.5, 8), 'wall', 0.0)
    rbox('WALL2', (0.6, 30, 16), (-14, 0, 8), 'wall', 0.0)
    rbox('WIN', (5.0, 0.2, 4.0), (-4.5, 7.15, 7.5), 'nightwin', 0.0)
    for (sx, sz, x, z) in ((5.4, 0.3, -4.5, 9.5), (5.4, 0.3, -4.5, 5.5), (0.3, 4.3, -7.2, 7.5), (0.3, 4.3, -1.8, 7.5), (0.2, 4.0, -4.5, 7.5)):
        rbox('WF', (sx, 0.35, sz), (x, 7.0, z), 'frame', 0.02)
    rbox('MOON', (0.8, 0.1, 0.8), (-3.2, 7.05, 8.4), emissive('moon', (1.0, 0.95, 0.8), 4.0), 0.3)
    rbox('BEDBASE', (9.0, 4.6, 1.0), (-0.5, 4.3, 0.5), 'wood', 0.1)
    rbox('MATTRESS', (8.8, 4.4, 0.7), (-0.5, 4.3, 1.35), 'sheet', 0.25)
    rbox('PILLOW', (1.8, 3.0, 0.6), (-4.0, 4.6, 1.9), 'sheet', 0.3)
    rbox('DESK', (5.0, 2.6, 0.3), (7.0, 5.2, 3.0), 'wood', 0.05)
    for x in (4.8, 9.2):
        for y in (4.2, 6.2): rbox('LEG', (0.25, 0.25, 3.0), (x, y, 1.5), 'wood', 0.02)
    rbox('LAPTOP', (2.0, 0.1, 1.3), (6.5, 5.6, 3.8), 'screen', 0.02, rot=(-0.25, 0, 0))
    rbox('LAMPSHADE', (0.9, 0.9, 0.7), (8.6, 5.6, 4.4), 'lampshade', 0.1)
    l = bpy.data.lights.new('desklamp', 'POINT'); l.energy = 260; l.color = (1.0, 0.7, 0.4); l.shadow_soft_size = 0.5
    o = bpy.data.objects.new('desklamp', l); bpy.context.scene.collection.objects.link(o); o.location = (8.6, 5.0, 4.0)

def world_street(job):
    """quiet city street at night: wet asphalt with a dashed centre line, kerb, one street lamp, far buildings."""
    fog_floor('FLOOR', (0.05, 0.05, 0.06), (0.08, 0.08, 0.09), rough=0.18, lines=(6.0, 0.2, (0.6, 0.55, 0.35), 'y'), near=22, far=70)
    mat('kerb', (0.25, 0.24, 0.26), 0, 0.6); mat('pole', (0.08, 0.08, 0.09), 0.8, 0.4); mat('bldg', (0.035, 0.03, 0.05), 0, 0.8)
    emissive('lampglow', (1.0, 0.78, 0.45), 12.0)
    rbox('KERB', (2.0, 200, 0.4), (-6.5, 0, 0.2), 'kerb', 0.05)
    rbox('WALK', (8.0, 200, 0.35), (-11.5, 0, 0.17), 'kerb', 0.0)
    cylinder('POLE', 0.25, 12, (-6.0, 1.5, 6), 'pole'); rbox('ARM', (3.0, 0.3, 0.3), (-4.6, 1.5, 11.8), 'pole', 0.05)
    rbox('LAMPHEAD', (1.2, 0.8, 0.4), (-3.3, 1.5, 11.6), 'lampglow', 0.1)
    l = bpy.data.lights.new('street', 'SPOT'); l.energy = 4200; l.color = (1.0, 0.75, 0.45); l.spot_size = 1.3; l.spot_blend = 0.7; l.shadow_soft_size = 0.6
    o = bpy.data.objects.new('street', l); bpy.context.scene.collection.objects.link(o); o.location = (-3.3, 1.5, 11.3); o.rotation_euler = (0.25, 0, 0)
    rng = np.random.default_rng(5)
    emissive('winlit', (1.0, 0.8, 0.5), 2.5)
    for k in range(14):
        x = -40 + k * 6.5 + rng.uniform(-1, 1); h = rng.uniform(10, 34); y = rng.uniform(38, 52)
        rbox('B', (5.5, 6, h), (x, y, h / 2), 'bldg', 0.0)
        for j in range(int(h // 3)):
            if rng.random() < 0.35: rbox('W', (0.8, 0.1, 0.9), (x + rng.uniform(-2, 2), y - 3.05, 2 + j * 3), 'winlit', 0.0)

def world_hill(job):
    """grassy hill at dawn with one blocky tree."""
    mat('grass', (0.10, 0.16, 0.08), 0, 0.85); mat('bark', (0.20, 0.12, 0.07), 0, 0.8); mat('leaf', (0.16, 0.30, 0.12), 0, 0.7)
    fog_floor('FLOOR', (0.07, 0.11, 0.05), (0.11, 0.16, 0.07), rough=0.85, near=25, far=80)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24, location=(0, 4, -18)); h = bpy.context.active_object
    h.scale = (40, 26, 19.5); h.data.materials.append(MATS['grass'])
    for p in h.data.polygons: p.use_smooth = True
    tx, ty = 7.0, 6.0
    rbox('TRUNK', (0.9, 0.9, 6.0), (tx, ty, 3.0), 'bark', 0.08)
    for (dx, dy, dz, s) in ((0, 0, 7.2, 3.6), (-1.6, 0.4, 6.2, 2.4), (1.7, -0.3, 6.4, 2.6), (0.3, 1.3, 8.4, 2.4)):
        rbox('LEAF', (s, s, s), (tx + dx, ty + dy, dz), 'leaf', 0.2)
    emissive('sun', (1.0, 0.75, 0.45), 8.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=4.0, location=(-10, 80, 15)); sn = bpy.context.active_object; sn.data.materials.append(MATS['sun'])

WORLDS = {'board': world_board, 'void': world_void, 'room': world_room, 'street': world_street, 'hill': world_hill}

# ------------------------------------------------------------------ light, camera, render
def lights(mode, target):
    sc = bpy.context.scene
    def put(name, kind, loc, energy, col, **kw):
        l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = col
        for k, v in kw.items(): setattr(l, k, v)
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        try: o.visible_glossy = kind != 'AREA'
        except Exception: pass
        return o
    warm = mode != 'dawn'
    put('key', 'SPOT', (1.5, -2.0, 16), 5200 if warm else 2200, (1.0, 0.78, 0.45), spot_size=0.62, spot_blend=0.55, shadow_soft_size=1.2)
    put('rim', 'AREA', (-6, 8, 7), 900 if warm else 2400, (0.45, 0.5, 1.0) if warm else (1.0, 0.6, 0.3), size=4)
    put('fill', 'AREA', (8, -10, 5), 140, (0.6, 0.55, 0.8), size=8)

def camera(loc, look, lens):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
    co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co
    co.location = loc; co.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return co

def setup(samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.render.resolution_x = 432; sc.render.resolution_y = 768; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'

# ------------------------------------------------------------------ jobs
EXAMPLE_JOBS = {
    'walk':   {'pose': 'walk_bag', 'frames': 39, 'world': 'board', 'sky': 'night', 'cam': [17, -10, 5.5], 'look': [0, -0.5, 4.0], 'lens': 40, 'scroll': True, 'bag': True},
    'stand':  {'pose': 'stand', 'frames': 60, 'world': 'board', 'sky': 'night', 'cam': [11, -17, 17], 'look': [0, 0, 3.5], 'lens': 36},
    'sit':    {'pose': 'sit_floor', 'frames': 60, 'world': 'board', 'sky': 'night', 'cam': [16.5, -5.5, 5.5], 'look': [0, 0, 2.6], 'lens': 40},
    'friend': {'pose': 'sit_floor', 'frames': 60, 'world': 'board', 'sky': 'night', 'cam': [8.5, 15.5, 6.5], 'look': [1.5, 0, 2.6], 'lens': 40, 'friend': [3.1, 0.5, 12]},
    'rise':   {'pose': 'rise', 'frames': 150, 'world': 'board', 'sky': 'night', 'cam': [12, -16, 7], 'look': [0, -1.5, 3.2], 'lens': 40, 'glow_square': True},
    'dawn':   {'pose': 'stand_up', 'frames': 60, 'world': 'board', 'sky': 'dawn', 'cam': [5, 18, 7], 'look': [0, -12, 3], 'lens': 30},
    'room':   {'pose': 'sit_edge', 'frames': 60, 'world': 'room', 'sky': 'void', 'cam': [7, -14, 6.5], 'look': [0.5, 2.5, 3.4], 'lens': 32, 'at': [0, 2.3, 0.65], 'face': 0},
    'street': {'pose': 'walk_bag', 'frames': 39, 'world': 'street', 'sky': 'night', 'cam': [20, -14, 6], 'look': [-1, 0, 4.5], 'lens': 38, 'scroll': True, 'bag': True},
    'hill':   {'pose': 'look_up', 'frames': 60, 'world': 'hill', 'sky': 'dawn', 'cam': [4, -21, 4.5], 'look': [0, 6, 6.0], 'lens': 30, 'at': [0, 0, 1.25], 'face': 180},
}

def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    name = args[0]; only = [int(x) for x in args[1:]]
    jobs = dict(EXAMPLE_JOBS)
    jf = os.path.join(WORK, 'jobs.json')
    if os.path.exists(jf): jobs.update(json.load(open(jf)))
    J = jobs[name]
    reset()
    sky(J.get('sky', 'night'))
    WORLDS[J.get('world', 'board')](J)
    A = build_avatar('', J.get('outfit', 'main'), bag=J.get('bag', False))
    F = build_avatar('f', J.get('friend_outfit', 'friend')) if J.get('friend') else None
    gsq = None
    if J.get('glow_square'):
        mat('glow', (0.045, 0.035, 0.035), 0, 0.4, emit=(1.0, 0.72, 0.3), es=0.0)
        gsq = rbox('GLOWSQ', (SQ - 0.12, SQ - 0.12, 0.04), (0, -SQ, 0.01), 'glow', 0.01)
    at = Vector(J.get('at', [0, 0, 0])); face = J.get('face', 0)
    lights(J.get('sky', 'night'), (at.x, at.y, at.z + 2.5))
    cam = camera(J['cam'], J['look'], J.get('lens', 40))
    setup(int(os.environ.get('SAMPLES', 12)))
    sc = bpy.context.scene
    od = os.path.join(WORK, 'r3d', name); os.makedirs(od, exist_ok=True)
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view
    pts = {'sq': {}, 'corners': {}}
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            q = world_to_camera_view(sc, cam, Vector((di * SQ, dj * SQ, 0.02))); pts['sq'][f'{di},{dj}'] = [q.x, 1 - q.y]
            cs = []
            for ox, oy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                q = world_to_camera_view(sc, cam, Vector((di * SQ + ox * SQ * 0.47, dj * SQ + oy * SQ * 0.47, 0.02))); cs.append([q.x, 1 - q.y])
            pts['corners'][f'{di},{dj}'] = cs
    hq = world_to_camera_view(sc, cam, at + Vector((0, 0, 4.8))); pts['head'] = [hq.x, 1 - hq.y]
    json.dump(pts, open(os.path.join(od, 'points.json'), 'w'))
    pose_fn = POSES[J['pose']]; n = J.get('frames', 60)
    for fi in (only or range(n)):
        t = fi / 30.0
        rot, drop, step = pose_fn(t)
        root = Matrix.Translation((at.x, at.y - SQ * step * 0.5, at.z + drop)) @ Rz(face)
        if J.get('scroll'):
            for m in bpy.data.materials:
                if m.name == 'FLOORm':
                    m.node_tree.nodes['MAP'].inputs['Location'].default_value[1] = -(fi / n) * 2 * SQ
        pose_avatar(A, rot, root)
        if F is not None:
            fr, fd, _ = p_friend_sit(t); fx, fy, frz = J['friend']
            pose_avatar(F, fr, Matrix.Translation((fx, fy, fd)) @ Rz(frz))
        if gsq is not None:
            MATS['glow'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.6 * ease((t - 3.0) / 1.0)
        bpy.context.view_layer.update()
        if os.environ.get('MASK'):
            for o in sc.objects:
                if o.type == 'MESH' and not o.name.startswith('AV'): o.hide_render = True
            sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'SINGLE'
            sc.display.shading.single_color = (1, 1, 1); sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
            sc.render.filepath = os.path.join(od, f'm{fi:03d}.png'); bpy.ops.render.render(write_still=True); continue
        sc.render.filepath = os.path.join(od, f'{fi:03d}.png')
        bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    main()
