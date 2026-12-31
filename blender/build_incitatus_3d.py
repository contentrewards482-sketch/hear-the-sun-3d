"""
The Horse Who Would Be Consul — Episode 04, 3D remake.

Procedural Blender (3.x / 4.x) scene that rebuilds the 49.5-second Episode 04
film as a stylized 3D diorama and renders it from the timeline camera with the
Workbench engine (fast, headless-friendly).

  Build .blend only:   blender -b -P blender/build_incitatus_3d.py
  Render all frames:   blender -b -P blender/build_incitatus_3d.py -- --render --out /path/to/frames

Coordinates: each film set is a separate diorama placed far apart along X.
Characters face -Y (toward the camera). The horse faces +X.
"""

import bpy
import math
import os
import sys
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--render" in ARGV
OUT_DIR = os.path.join(ROOT, "frames")
if "--out" in ARGV:
    OUT_DIR = ARGV[ARGV.index("--out") + 1]

FRAME_LIST = None
if "--frames" in ARGV:
    FRAME_LIST = [int(x) for x in ARGV[ARGV.index("--frames") + 1].split(",") if x.strip()]
CHUNK = None
CHUNKS = 1
if "--chunk" in ARGV:
    CHUNK = int(ARGV[ARGV.index("--chunk") + 1])
    CHUNKS = int(ARGV[ARGV.index("--chunks") + 1]) if "--chunks" in ARGV else 1
IMG_FORMAT = "PNG"
if "--format" in ARGV and ARGV[ARGV.index("--format") + 1].upper() == "JPEG":
    IMG_FORMAT = "JPEG"

FPS = 30
DURATION = 49.5
FRAMES = int(round(DURATION * FPS))

SEN_OFF = (-200.0, 0.0, 0.0)
COURT_OFF = (-80.0, 0.0, 0.0)
STABLE_OFF = (40.0, 0.0, 0.0)
ARCHIVE_OFF = (160.0, 0.0, 0.0)
FINALE_OFF = (280.0, 0.0, 0.0)

CUE_STARTS = [0.15, 5.58, 7.55, 13.95, 19.95, 26.85, 30.35, 36.85, 45.25]
CUE_DURS = [5.27, 1.70, 5.89, 5.09, 6.04, 1.76, 4.34, 8.20, 3.25]

SHOTS = [
    ("senate", 0.0, 5.38),
    ("doors", 5.38, 7.4),
    ("meet", 7.4, 13.8),
    ("stable", 13.8, 19.75),
    ("barley", 19.75, 21.25),
    ("collar", 21.25, 23.35),
    ("spoiled", 23.35, 26.65),
    ("senators", 26.65, 30.15),
    ("session", 30.15, 36.65),
    ("archive", 36.65, 44.70),
    ("finale", 44.70, 49.5),
]


def fr(t):
    return 1 + int(round(t * FPS))


def s2lin(hex_string):
    h = hex_string.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    out = []
    for c in vals:
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


HEX = {
    "ink": "#09070a", "soot": "#141013",
    "marble": "#f3e8d2", "marble_shade": "#cdb995", "marble_dark": "#7c6a52",
    "gold": "#e9b955", "gold_bright": "#ffe3a0", "gold_dark": "#a77527",
    "purple": "#5a2264", "purple_deep": "#2d1136", "purple_bright": "#8b3fa0",
    "crimson": "#b21e28", "crimson_dark": "#6c0f16",
    "cream": "#fff3db", "white": "#fffaf2",
    "wood": "#5d3b21", "wood_dark": "#2c190c",
    "straw": "#d8b66c",
    "horse": "#a3592b", "horse_light": "#d38a4f", "horse_dark": "#5d2f16",
    "horse_point": "#24130b",
    "skin": "#e7ab7c", "skin_shade": "#bd7d51",
    "emerald": "#2f9c6a", "ruby": "#c1272d", "sapphire": "#2d5fa8",
    "sky_warm": "#e2bd86", "sky_cool": "#4f6a80",
    "slate": "#1c1018", "floor_dark": "#39251b", "floor_light": "#9a8261",
    "flame": "#ff8a2e", "ivory": "#efe0c2", "wax": "#a5192a",
    "mote": "#ffcb74", "ember": "#ff7a22",
}

# PBR families: generated tileable maps (blender/make_textures.py), procedural
# noise colour variation and physically based roughness/metallic ranges.
FAMILIES = {
    "marble": dict(normal="marble_normal.png", rough="marble_rough.png", n_strength=0.16, map_scale=3.5,
                   r_min=0.14, r_max=0.38, metallic=0.0, n_scale=3.2, n_detail=5.0, n_distort=1.2,
                   color_mode="vein", color_amt=0.13, sss=(0.10, (0.6, 0.55, 0.5), 0.03)),
    "gold": dict(normal="gold_normal.png", rough="gold_rough.png", n_strength=0.20, map_scale=4.0,
                 r_min=0.22, r_max=0.46, metallic=1.0, n_scale=9.0, n_detail=3.0, n_distort=0.4,
                 color_mode="mottle", color_amt=0.10),
    "wood": dict(normal="wood_normal.png", rough="wood_rough.png", n_strength=0.26, map_scale=3.0,
                 r_min=0.45, r_max=0.68, metallic=0.0, n_scale=6.0, n_detail=4.0, n_distort=2.4,
                 color_mode="mottle", color_amt=0.15),
    "fabric": dict(normal="fabric_normal.png", rough="fabric_rough.png", n_strength=0.20, map_scale=9.0,
                   r_min=0.70, r_max=0.92, metallic=0.0, n_scale=40.0, n_detail=2.5, n_distort=0.3,
                   color_mode="mottle", color_amt=0.07),
    "horse": dict(normal="horse_normal.png", rough="horse_rough.png", n_strength=0.14, map_scale=7.0,
                  r_min=0.30, r_max=0.55, metallic=0.0, n_scale=6.0, n_detail=4.0, n_distort=0.9,
                  color_mode="mottle", color_amt=0.10),
    "skin": dict(normal="skin_normal.png", rough="skin_rough.png", n_strength=0.10, map_scale=8.0,
                 r_min=0.45, r_max=0.60, metallic=0.0, n_scale=22.0, n_detail=3.0, n_distort=0.2,
                 color_mode="mottle", color_amt=0.05, sss=(0.26, (1.0, 0.34, 0.18), 0.022)),
    "ivory": dict(normal="marble_normal.png", rough="marble_rough.png", n_strength=0.14, map_scale=4.5,
                  r_min=0.22, r_max=0.42, metallic=0.0, n_scale=4.0, n_detail=4.0, n_distort=0.8,
                  color_mode="mottle", color_amt=0.05, sss=(0.32, (0.8, 0.55, 0.3), 0.025)),
    "wax": dict(normal="fabric_normal.png", rough="fabric_rough.png", n_strength=0.08, map_scale=4.0,
                r_min=0.30, r_max=0.44, metallic=0.0, n_scale=7.0, n_detail=2.0, n_distort=0.3,
                color_mode="mottle", color_amt=0.04, sss=(0.5, (1.0, 0.3, 0.15), 0.02)),
}

FAMILY_OF = {
    "marble": "marble", "marble_shade": "marble", "marble_dark": "marble",
    "floor_dark": "marble", "floor_light": "marble",
    "gold": "gold", "gold_bright": "gold", "gold_dark": "gold",
    "wood": "wood", "wood_dark": "wood",
    "purple": "fabric", "purple_deep": "fabric", "purple_bright": "fabric",
    "crimson": "fabric", "crimson_dark": "fabric",
    "cream": "fabric", "white": "fabric", "straw": "fabric",
    "horse": "horse", "horse_light": "horse", "horse_dark": "horse", "horse_point": "horse",
    "skin": "skin", "skin_shade": "skin",
    "ivory": "ivory", "wax": "wax",
}

# Self-lit materials (lamp glows, the courtyard sun disc, brazier flames).
EMISSIVE = {"gold_bright": 0.55, "flame": 6.0, "mote": 3.6, "ember": 8.5}

PLAIN_ROUGH = {
    "emerald": 0.07, "ruby": 0.07, "sapphire": 0.07,
    "ink": 0.5, "soot": 0.85, "slate": 0.8,
    "sky_warm": 0.95, "sky_cool": 0.95,
}

MATS = {}
IMAGES = {}
TEX_DIR = os.path.join(ROOT, "textures")


def _set_input(node, names, value):
    if isinstance(names, str):
        names = (names,)
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return


def tex_image(filename):
    if filename in IMAGES:
        return IMAGES[filename]
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        raise RuntimeError("Missing texture map %s — run blender/make_textures.py first" % path)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    IMAGES[filename] = img
    return img


def mat(key):
    if key in MATS:
        return MATS[key]
    hex_string = HEX.get(key, key if isinstance(key, str) and key.startswith("#") else "#ff00ff")
    rgb = s2lin(hex_string)
    fam_name = FAMILY_OF.get(key, "plain")
    m = bpy.data.materials.new(name="M_" + key)
    m.diffuse_color = (*rgb, 1.0)
    m.roughness = 0.7
    m.metallic = 0.0
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        out = nodes.get("Material Output") or nodes.new("ShaderNodeOutputMaterial")
        links.new(bsdf.outputs[0], out.inputs[0])
    _set_input(bsdf, "Base Color", (*rgb, 1.0))
    _set_input(bsdf, "Metallic", 0.0)
    _set_input(bsdf, "Roughness", 0.7)

    if fam_name == "plain":
        rough = PLAIN_ROUGH.get(key, 0.7)
        _set_input(bsdf, "Roughness", rough)
        m.roughness = rough
    else:
        cfg = FAMILIES[fam_name]
        m.roughness = (cfg["r_min"] + cfg["r_max"]) * 0.5
        m.metallic = cfg["metallic"]
        coord = nodes.new("ShaderNodeTexCoord")

        # procedural noise -> colour variation on the base colour
        noise = nodes.new("ShaderNodeTexNoise")
        links.new(coord.outputs["Object"], noise.inputs["Vector"])
        _set_input(noise, "Scale", cfg["n_scale"])
        _set_input(noise, "Detail", cfg["n_detail"])
        _set_input(noise, "Roughness", 0.55)
        _set_input(noise, "Distortion", cfg["n_distort"])
        n_out = noise.outputs.get("Fac") or noise.outputs.get("Factor") or noise.outputs[0]

        ramp = nodes.new("ShaderNodeValToRGB")
        links.new(n_out, ramp.inputs["Fac"])
        el = ramp.color_ramp.elements
        amt = cfg["color_amt"]
        if cfg["color_mode"] == "vein":
            dark = tuple(c * (1.0 - amt * 1.7) for c in rgb)
            mid = tuple(c * (1.0 - amt * 0.15) for c in rgb)
            el[0].position = 0.34
            el[0].color = (*dark, 1.0)
            el[1].position = 0.52
            el[1].color = (*mid, 1.0)
            light_el = el.new(0.72)
            light_el.color = (*rgb, 1.0)
        else:
            dark = tuple(c * (1.0 - amt * 1.5) for c in rgb)
            light = tuple(min(1.0, c + (1.0 - c) * amt * 1.4) for c in rgb)
            el[0].position = 0.36
            el[0].color = (*dark, 1.0)
            el[1].position = 0.64
            el[1].color = (*light, 1.0)
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        # generated tileable normal map (UV space)
        uv_map = nodes.new("ShaderNodeMapping")
        uv_map.inputs["Scale"].default_value = (cfg["map_scale"],) * 3
        links.new(coord.outputs["UV"], uv_map.inputs["Vector"])
        ntex = nodes.new("ShaderNodeTexImage")
        ntex.image = tex_image(cfg["normal"])
        ntex.interpolation = "Linear"
        links.new(uv_map.outputs["Vector"], ntex.inputs["Vector"])
        nmap = nodes.new("ShaderNodeNormalMap")
        _set_input(nmap, "Strength", cfg["n_strength"])
        links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        # generated roughness map remapped to the family's roughness range
        rtex = nodes.new("ShaderNodeTexImage")
        rtex.image = tex_image(cfg["rough"])
        links.new(uv_map.outputs["Vector"], rtex.inputs["Vector"])
        mr = nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        links.new(rtex.outputs["Color"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = cfg["r_min"]
        mr.inputs["To Max"].default_value = cfg["r_max"]
        links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        _set_input(bsdf, "Metallic", cfg["metallic"])
        # Principled subsurface scattering: weight, per-channel radius and world-space scale
        sss = cfg.get("sss")
        if sss:
            weight, radius, scale = sss
            _set_input(bsdf, ("Subsurface Weight", "Subsurface"), weight)
            if "Subsurface Radius" in bsdf.inputs:
                bsdf.inputs["Subsurface Radius"].default_value = radius
            _set_input(bsdf, "Subsurface Scale", scale)

    em = EMISSIVE.get(key, 0.0)
    if em > 0:
        _set_input(bsdf, ("Emission Color", "Emission"), (*rgb, 1.0))
        _set_input(bsdf, "Emission Strength", em)
    MATS[key] = m
    return m


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = FRAMES
    scene.render.fps_base = 1.0
    return scene


def _finish(o, name, material, parent=None, smooth=False, bevel=0.0):
    o.name = name
    if material is not None:
        o.data.materials.append(mat(material) if isinstance(material, str) else material)
    if parent is not None:
        o.parent = parent
    if smooth:
        for poly in o.data.polygons:
            poly.use_smooth = True
    if bevel > 0.0:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(40)
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, scale=(1, 1, 1)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.25
    bpy.context.scene.collection.objects.link(e)
    e.location = Vector(loc)
    e.rotation_euler = rot
    e.scale = scale
    if parent is not None:
        e.parent = parent
    return e


def box(name, loc, size, material, rot=(0, 0, 0), parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = Vector(size)
    return _finish(o, name, material, parent, False, bevel)


def cyl(name, loc, r, depth, material, rot=(0, 0, 0), parent=None, verts=20, smooth=True, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    return _finish(o, name, material, parent, smooth)


def cone(name, loc, r1, r2, depth, material, rot=(0, 0, 0), parent=None, verts=12):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    return _finish(o, name, material, parent, True)


def sph(name, loc, scale, material, rot=(0, 0, 0), parent=None, segments=16, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = Vector(scale)
    return _finish(o, name, material, parent, True)


def torus(name, loc, major, minor, material, rot=(0, 0, 0), parent=None, mseg=28, nseg=8):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor, major_segments=mseg, minor_segments=nseg,
        location=loc, rotation=rot,
    )
    o = bpy.context.active_object
    return _finish(o, name, material, parent, True)


def kf(o, frame, loc=None, rot=None, scale=None, hide=None):
    if loc is not None:
        o.location = Vector(loc)
        o.keyframe_insert("location", frame=frame)
    if rot is not None:
        o.rotation_euler = rot
        o.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        o.scale = Vector(scale)
        o.keyframe_insert("scale", frame=frame)
    if hide is not None:
        o.hide_render = hide
        o.keyframe_insert("hide_render", frame=frame)


def set_interp(o, mode, paths=None):
    ad = o.animation_data
    if not ad or not ad.action:
        return
    for fc in ad.action.fcurves:
        if paths is None or fc.data_path in paths:
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def fig_material(color):
    return mat(color) if color in HEX else mat(color)


def _finish_mesh(ob, name, material, parent=None, uvs=None, subdiv=1, smooth=True, solidify=0.0):
    me = ob.data
    if uvs is not None and len(uvs) == len(me.vertices):
        layer = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                layer.data[li].uv = uvs[vi]
    _finish(ob, name, material, parent, smooth)
    if subdiv > 0:
        mod = ob.modifiers.new("subsurf", "SUBSURF")
        mod.levels = subdiv
        mod.render_levels = subdiv
    if solidify > 0.0:
        smod = ob.modifiers.new("solid", "SOLIDIFY")
        smod.thickness = solidify
        smod.offset = 0.0
    return ob


def loft_obj(name, verts, faces, uvs, material, parent=None, subdiv=1, smooth=True, solidify=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return _finish_mesh(ob, name, material, parent=parent, uvs=uvs, subdiv=subdiv, smooth=smooth, solidify=solidify)


def tube(name, points, radii, material, parent=None, seg=12, subdiv=1, fold=0.0, fold_n=0,
         u_rep=1.0, v_rep=1.0, cap=True):
    """Loft a smooth organic form through a polyline of elliptical cross-sections.

    radii entries are either a scalar or (rx, ry): rx is the half-width across the
    first frame axis (X for vertical runs, Y for runs along X), ry the half-depth.
    """
    pts = [Vector(p) for p in points]
    n = len(pts)
    if isinstance(radii, (int, float)):
        radii = [radii] * n
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-8:
            t = Vector((0, 0, 1))
        t = t.normalized()
        a_ref = Vector((0, 1, 0)) if abs(t.x) > 0.7 else Vector((1, 0, 0))
        a = a_ref - t * a_ref.dot(t)
        if a.length < 1e-6:
            a = Vector((1, 0, 0)) - t * t.x
        a.normalize()
        b = t.cross(a).normalized()
        r = radii[i]
        rx, ry = (r, r) if isinstance(r, (int, float)) else (r[0], r[1])
        ring = []
        for k in range(seg + 1):
            ang = math.tau * k / seg
            wob = 1.0 + (fold * math.sin(fold_n * ang + 0.7 * i) if fold_n else 0.0)
            ring.append(p + a * (rx * wob * math.cos(ang)) + b * (ry * wob * math.sin(ang)))
        rings.append(ring)
    verts = []
    uvs = []
    for j, ring in enumerate(rings):
        for k, v in enumerate(ring):
            verts.append(v)
            uvs.append((k / seg * u_rep, j / max(1, n - 1) * v_rep))
    faces = []
    for j in range(n - 1):
        for k in range(seg):
            i0 = j * (seg + 1) + k
            faces.append((i0, i0 + 1, i0 + seg + 2, i0 + seg + 1))
    if cap:
        c0 = len(verts)
        verts.append(pts[0])
        uvs.append((0.5, 0.0))
        c1 = len(verts)
        verts.append(pts[-1])
        uvs.append((0.5, 1.0))
        base = (n - 1) * (seg + 1)
        for k in range(seg):
            faces.append((c0, k + 1, k))
            faces.append((c1, base + k, base + k + 1))
    return loft_obj(name, verts, faces, uvs, material, parent=parent, subdiv=subdiv)


def sheet(name, rows, material, parent=None, thickness=0.0, subdiv=0, u_rep=1.0, v_rep=1.0):
    """Loft a quad surface through rows of points (used for draped cloth and sashes)."""
    nr = len(rows)
    nc = len(rows[0])
    verts = []
    uvs = []
    for r, row in enumerate(rows):
        for c, p in enumerate(row):
            verts.append(Vector(p))
            uvs.append((c / max(1, nc - 1) * u_rep, r / max(1, nr - 1) * v_rep))
    faces = []
    for r in range(nr - 1):
        for c in range(nc - 1):
            a = r * nc + c
            faces.append((a, a + 1, a + nc + 1, a + nc))
    return loft_obj(name, verts, faces, uvs, material, parent=parent, subdiv=subdiv, solidify=thickness)


def station_at(pts, rads, u):
    """Interpolate a point, radii and direction along a station list."""
    f = max(0.0, min(1.0, u)) * (len(pts) - 1)
    i = min(int(f), len(pts) - 2)
    k = f - i
    p0 = Vector(pts[i])
    p1 = Vector(pts[i + 1])
    p = p0.lerp(p1, k)
    r0 = rads[i]
    r1 = rads[i + 1]
    r0 = (r0, r0) if isinstance(r0, (int, float)) else r0
    r1 = (r1, r1) if isinstance(r1, (int, float)) else r1
    rx = r0[0] * (1 - k) + r1[0] * k
    ry = r0[1] * (1 - k) + r1[1] * k
    t = (p1 - p0).normalized()
    return p, rx, ry, t


def build_human_head(name, parent, offset, size=1.0, skin="skin", shade="skin_shade",
                     hair="marble_shade", hairstyle="curly", shocked=False, smug=False):
    """Sculpted head: lofted skull/jaw, nose, ears, eyes with lids, brows, mouth and hair."""
    root = empty(name + "_headroot", offset, (0, 0, 0), parent=parent, scale=(size, size, size))
    # skull -> jaw -> chin, front is -Y
    skull_pts = [(0, -0.055, 0.005), (0, -0.025, 0.05), (0, -0.005, 0.13), (0, 0.0, 0.23),
                 (0, 0.005, 0.33), (0, 0.01, 0.43), (0, 0.015, 0.52), (0, 0.015, 0.575)]
    skull_rad = [(0.075, 0.085), (0.155, 0.15), (0.20, 0.20), (0.225, 0.22),
                 (0.235, 0.235), (0.22, 0.225), (0.16, 0.17), (0.06, 0.065)]
    tube(name + "_skull", skull_pts, skull_rad, skin, parent=root, seg=16, subdiv=1)
    # nose
    tube(name + "_nose", [(0, -0.225, 0.34), (0, -0.25, 0.26), (0, -0.272, 0.19), (0, -0.24, 0.16)],
         [(0.024, 0.024), (0.034, 0.036), (0.05, 0.048), (0.042, 0.036)], skin, parent=root, seg=10, subdiv=1)
    for side in (-1, 1):
        sph(name + "_nostril%d" % side, (side * 0.033, -0.262, 0.162), (0.018, 0.016, 0.014), shade, parent=root)
        # ear
        sph(name + "_ear%d" % side, (side * 0.238, 0.01, 0.3), (0.026, 0.048, 0.068), skin, parent=root)
        # eyes: sclera, iris, upper and lower lids, brow
        sph(name + "_eyewhite%d" % side, (side * 0.09, -0.2, 0.328), (0.05, 0.03, 0.037), "cream", parent=root)
        sph(name + "_iris%d" % side, (side * 0.09, -0.216, 0.326), (0.029, 0.018, 0.03), "ink", parent=root)
        sph(name + "_lid%d" % side, (side * 0.09, -0.195, 0.348), (0.056, 0.032, 0.022), shade, parent=root)
        sph(name + "_lidlow%d" % side, (side * 0.09, -0.192, 0.307), (0.048, 0.028, 0.012), shade, parent=root)
        brow_z = 0.412 if shocked else 0.392
        brow_rot = (0, side * 0.14, 0) if shocked else (0, side * -0.22, 0)
        if smug:
            brow_rot = (0, side * 0.3, 0)
        sph(name + "_brow%d" % side, (side * 0.092, -0.213, brow_z), (0.072, 0.026, 0.02), hair,
            rot=brow_rot, parent=root)
    # mouth
    if shocked:
        sph(name + "_mouth", (0, -0.19, 0.09), (0.06, 0.03, 0.058), "ink", parent=root)
        sph(name + "_lipup", (0, -0.202, 0.148), (0.062, 0.022, 0.014), shade, parent=root)
        sph(name + "_liplow", (0, -0.2, 0.038), (0.05, 0.024, 0.017), "crimson_dark", parent=root)
    elif smug:
        sph(name + "_lipup", (0.008, -0.2, 0.098), (0.074, 0.02, 0.012), "crimson_dark", rot=(0, 0, 0.16), parent=root)
        sph(name + "_liplow", (0.012, -0.197, 0.078), (0.064, 0.022, 0.014), "crimson_dark", rot=(0, 0, 0.16), parent=root)
    else:
        sph(name + "_lipup", (0, -0.201, 0.097), (0.072, 0.02, 0.011), "crimson_dark", parent=root)
        sph(name + "_liplow", (0, -0.198, 0.078), (0.064, 0.022, 0.014), "crimson_dark", parent=root)
    # hair
    if hairstyle == "curly":
        sph(name + "_haircap", (0, 0.035, 0.505), (0.228, 0.222, 0.1), hair, parent=root)
        for adeg in (-105, -70, -35, 0, 35, 70, 105, 140, 180, -140):
            a = math.radians(adeg)
            cx = 0.2 * math.sin(a)
            cy = 0.03 + 0.18 * math.cos(a)
            sph(name + "_haircurl%d" % (adeg + 200), (cx, cy, 0.43), (0.078, 0.078, 0.08), hair, parent=root)
        for i, cx in enumerate((-0.14, -0.05, 0.05, 0.14)):
            sph(name + "_hairfront%d" % i, (cx, -0.13, 0.52), (0.07, 0.062, 0.06), hair, parent=root)
        for adeg in (-60, -20, 20, 60):
            a = math.radians(adeg)
            sph(name + "_hairtop%d" % (adeg + 100), (0.14 * math.sin(a), 0.035 + 0.12 * math.cos(a), 0.505),
                (0.072, 0.072, 0.07), hair, parent=root)
    else:
        sph(name + "_haircap", (0, 0.03, 0.5), (0.222, 0.216, 0.1), hair, parent=root)
        sph(name + "_hairback", (0, 0.09, 0.41), (0.21, 0.155, 0.11), hair, parent=root)
    return root


def make_senator(name, base, yaw=0.0, robe="cream", stripe="purple", hair="marble_shade", shocked=False, scale=1.0, parent=None):
    root = empty(name, base, (0, 0, yaw), parent=parent, scale=(scale, scale, scale))
    # draped toga with vertical folds
    body_pts = [(0, 0, -0.02), (0, 0, 0.35), (0, 0, 0.8), (0, 0, 1.1), (0, 0, 1.35), (0, 0, 1.54), (0, 0, 1.64)]
    body_rad = [(0.5, 0.34), (0.47, 0.31), (0.41, 0.28), (0.36, 0.26), (0.41, 0.27), (0.46, 0.28), (0.3, 0.2)]
    tube(name + "_toga", body_pts, body_rad, robe, parent=root, seg=20, subdiv=1, fold=0.035, fold_n=9)
    # diagonal senatorial sash hugging the chest (front is -Y)
    rows = []
    for k in range(9):
        u = k / 8.0
        z = 1.55 - 0.56 * u
        x = -0.30 + 0.52 * u
        y = -(0.285 + 0.02 * math.sin(u * math.pi)) - 0.012
        rows.append([Vector((x - 0.068, y + 0.008, z)), Vector((x - 0.02, y, z)),
                     Vector((x + 0.02, y, z)), Vector((x + 0.068, y + 0.008, z))])
    sheet(name + "_sash", rows, stripe, parent=root, thickness=0.022, subdiv=1)
    # neck
    tube(name + "_neck", [(0, 0.01, 1.56), (0, 0.005, 1.72)], [0.1, 0.09], "skin_shade", parent=root, seg=12, subdiv=1)
    build_human_head(name, root, (0, 0.0, 1.65), size=1.0, skin="skin", shade="skin_shade", hair=hair,
                     hairstyle="curly", shocked=shocked)
    # arms folded into the toga, hands meeting across the front
    for side in (-1, 1):
        tube(name + "_arm%d" % side,
             [(side * 0.42, 0.0, 1.5), (side * 0.51, -0.05, 1.28), (side * 0.34, -0.22, 1.08), (side * 0.12, -0.31, 1.02)],
             [(0.145, 0.15), (0.125, 0.13), (0.11, 0.115), (0.085, 0.09)], robe, parent=root, seg=12, subdiv=1)
        sph(name + "_hand%d" % side, (side * 0.06, -0.335, 1.0), (0.075, 0.06, 0.085), "skin", parent=root)
        sph(name + "_foot%d" % side, (side * 0.16, -0.3, 0.04), (0.085, 0.15, 0.045), "skin_shade", parent=root)
    return root


def make_caligula(base, yaw=0.0, scale=1.0, parent=None):
    root = empty("caligula", base, (0, 0, yaw), parent=parent, scale=(scale, scale, scale))
    body_pts = [(0, 0, -0.02), (0, 0, 0.35), (0, 0, 0.8), (0, 0, 1.1), (0, 0, 1.36), (0, 0, 1.56), (0, 0, 1.64)]
    body_rad = [(0.56, 0.37), (0.52, 0.34), (0.44, 0.3), (0.37, 0.27), (0.44, 0.29), (0.53, 0.31), (0.32, 0.21)]
    tube("caligula_toga", body_pts, body_rad, "purple", parent=root, seg=20, subdiv=1, fold=0.035, fold_n=9)
    # gold imperial sash
    rows = []
    for k in range(9):
        u = k / 8.0
        z = 1.58 - 0.6 * u
        x = -0.28 + 0.56 * u
        y = -(0.295 + 0.02 * math.sin(u * math.pi)) - 0.012
        rows.append([Vector((x - 0.072, y + 0.008, z)), Vector((x - 0.022, y, z)),
                     Vector((x + 0.022, y, z)), Vector((x + 0.072, y + 0.008, z))])
    sheet("caligula_sash", rows, "gold", parent=root, thickness=0.022, subdiv=1)
    sph("caligula_brooch", (-0.31, -0.275, 1.52), (0.085, 0.055, 0.085), "ruby", parent=root)
    # pointing arm toward +X with a real hand and finger
    tube("caligula_arm",
         [(0.42, -0.02, 1.52), (0.66, -0.08, 1.42), (0.9, -0.13, 1.3), (1.06, -0.15, 1.22)],
         [(0.14, 0.145), (0.12, 0.125), (0.1, 0.105), (0.08, 0.082)], "purple", parent=root, seg=12, subdiv=1)
    sph("caligula_hand", (1.13, -0.155, 1.2), (0.085, 0.07, 0.095), "skin", parent=root)
    sph("caligula_finger", (1.22, -0.16, 1.225), (0.095, 0.032, 0.034), "skin", rot=(0, 0.5, 0), parent=root)
    # other arm bent at his side
    tube("caligula_arm_l",
         [(-0.42, -0.02, 1.5), (-0.52, -0.04, 1.26), (-0.44, -0.16, 1.08), (-0.36, -0.24, 1.0)],
         [(0.14, 0.145), (0.12, 0.125), (0.105, 0.11), (0.08, 0.082)], "purple", parent=root, seg=12, subdiv=1)
    sph("caligula_hand_l", (-0.34, -0.27, 0.98), (0.075, 0.06, 0.08), "skin", parent=root)
    tube("caligula_neck", [(0, 0.005, 1.58), (0, 0.005, 1.76)], [0.105, 0.094], "skin_shade", parent=root, seg=12, subdiv=1)
    head = build_human_head("caligula", root, (0, 0.0, 1.69), size=1.02, skin="skin", shade="skin_shade",
                            hair="horse_point", hairstyle="curly", shocked=False, smug=True)
    # golden laurel wreath on the sculpted head
    torus("caligula_wreath", (0, 0.015, 0.505), 0.238, 0.045, "gold", rot=(math.radians(12), 0, 0), parent=head, mseg=32)
    for i in range(9):
        a = -1.25 + i * 0.31
        cone("caligula_leaf%d" % i, (math.sin(a) * 0.238, 0.015 + math.cos(a) * 0.21, 0.53), 0.02, 0.05, 0.15,
             "gold", rot=(a, 0.5, 0), parent=head, verts=8)
    return root


def make_horse(name, base, yaw=0.0, scale=1.0, blanket=True, collar=True, wreath=False, statue=False, parent=None):
    coat = "marble_shade" if statue else "horse"
    dark = "marble_dark" if statue else "horse_dark"
    point = "marble_dark" if statue else "horse_point"
    hair_mat = "marble_dark" if statue else "horse_dark"
    gold = "marble_dark" if statue else "gold"
    purple = "marble_shade" if statue else "purple"
    hoof_mat = "slate" if statue else "horse_point"
    root = empty(name, base, (0, 0, yaw), parent=parent, scale=(scale, scale, scale))

    # ---- continuous barrel: tail root -> croup -> flank -> barrel -> girth -> chest -> breast
    body_stations = [
        (-1.26, 1.60, 0.14, 0.13),
        (-1.16, 1.60, 0.32, 0.40),
        (-0.86, 1.57, 0.43, 0.49),
        (-0.42, 1.52, 0.45, 0.49),
        (0.06, 1.50, 0.46, 0.50),
        (0.52, 1.52, 0.45, 0.51),
        (0.90, 1.56, 0.40, 0.47),
        (1.14, 1.60, 0.29, 0.34),
        (1.26, 1.62, 0.14, 0.15),
    ]
    body_pts = [(x, 0.0, z) for x, z, w, h in body_stations]
    body_rad = [(w, h) for x, z, w, h in body_stations]
    tube(name + "_body", body_pts, body_rad, coat, parent=root, seg=20, subdiv=1)

    def body_at(x):
        for i in range(len(body_stations) - 1):
            x0, z0, w0, h0 = body_stations[i]
            x1, z1, w1, h1 = body_stations[i + 1]
            if x0 <= x <= x1:
                k = (x - x0) / (x1 - x0)
                return (z0 * (1 - k) + z1 * k, w0 * (1 - k) + w1 * k, h0 * (1 - k) + h1 * k)
        x0, z0, w0, h0 = body_stations[0] if x < body_stations[0][0] else body_stations[-1]
        return (z0, w0, h0)

    # ---- posed legs with knees, hocks, fetlocks and hooves
    legs = [
        ("fn", 0.24, [(0.75, 0.24, 1.1), (0.73, 0.24, 0.86), (0.71, 0.24, 0.62), (0.71, 0.24, 0.32),
                      (0.71, 0.24, 0.16), (0.72, 0.24, 0.055)],
         [0.165, 0.115, 0.078, 0.06, 0.078, 0.072]),
        ("ff", -0.24, [(0.75, -0.24, 1.1), (0.73, -0.24, 0.86), (0.71, -0.24, 0.62), (0.71, -0.24, 0.32),
                       (0.71, -0.24, 0.16), (0.72, -0.24, 0.055)],
         [0.165, 0.115, 0.078, 0.06, 0.078, 0.072]),
        ("rn", 0.24, [(-0.72, 0.24, 1.12), (-0.8, 0.24, 0.88), (-0.9, 0.24, 0.62), (-0.84, 0.24, 0.32),
                      (-0.83, 0.24, 0.16), (-0.82, 0.24, 0.055)],
         [0.185, 0.148, 0.085, 0.064, 0.08, 0.072]),
        ("rf", -0.24, [(-0.72, -0.24, 1.12), (-0.8, -0.24, 0.88), (-0.9, -0.24, 0.62), (-0.84, -0.24, 0.32),
                       (-0.83, -0.24, 0.16), (-0.82, -0.24, 0.055)],
         [0.185, 0.148, 0.085, 0.064, 0.08, 0.072]),
    ]
    for tag, hy, pts, rads in legs:
        tube(name + "_leg_" + tag, pts[:4], rads[:4], coat, parent=root, seg=12, subdiv=1)
        tube(name + "_cannon_" + tag, pts[3:], rads[3:], dark, parent=root, seg=12, subdiv=1)
        base_x = pts[-1][0] - 0.012
        tube(name + "_hoof_" + tag,
             [(base_x, hy, 0.085), (base_x + 0.015, hy, 0.045), (base_x + 0.02, hy, 0.012)],
             [(0.08, 0.085), (0.105, 0.115), (0.12, 0.13)], hoof_mat, parent=root, seg=14, subdiv=1)

    # ---- tail: curved dock plus flowing hair
    tube(name + "_taildock", [(-1.22, 0, 1.74), (-1.38, 0, 1.54), (-1.46, 0, 1.3), (-1.5, 0, 1.12)],
         [(0.1, 0.11), (0.075, 0.085), (0.058, 0.07), (0.04, 0.05)], coat, parent=root, seg=12, subdiv=1)
    for i, yo in enumerate((-0.09, -0.06, -0.03, 0.0, 0.03, 0.06, 0.09)):
        zend = 0.4 + 0.03 * ((i * 2) % 3)
        tube(name + "_tailhair%d" % i,
             [(-1.5, yo * 0.45, 1.14), (-1.57, yo * 1.2, 0.9), (-1.62, yo * 1.8, 0.66), (-1.6, yo * 2.05, zend)],
             [(0.05, 0.03), (0.075, 0.036), (0.062, 0.03), (0.02, 0.013)], hair_mat, parent=root, seg=8, subdiv=1)

    # ---- saddle blanket draped over the body contours with gold trim and emblem
    if blanket:
        rows = []
        trim_l = []
        trim_r = []
        cols = 15
        for xi in range(17):
            x = -0.76 + (1.58 * xi / 16.0)
            zc, w, h = body_at(x)
            row = []
            for c in range(cols):
                phi = math.radians(-42.0 + 264.0 * c / (cols - 1))
                row.append(Vector((x, w * 1.04 * math.cos(phi), zc + h * 1.04 * math.sin(phi))))
            rows.append(row)
            trim_r.append(row[0] * 1.012)
            trim_l.append(row[-1] * 1.012)
        sheet(name + "_blanket", rows, purple, parent=root, thickness=0.035)
        tube(name + "_trim_l", trim_l, 0.026, gold, parent=root, seg=8, subdiv=1)
        tube(name + "_trim_r", trim_r, 0.026, gold, parent=root, seg=8, subdiv=1)
        zc, w, h = body_at(-0.02)
        el_y = -w * 1.04 - 0.012
        el_z = zc - 0.02
        sph(name + "_emblem", (-0.02, el_y, el_z), (0.25, 0.035, 0.25), gold, parent=root, segments=20, rings=10)
        sph(name + "_emblem_in", (-0.02, el_y - 0.018, el_z), (0.15, 0.03, 0.15), purple, parent=root, segments=18, rings=10)
        sph(name + "_emblem_gem", (-0.02, el_y - 0.04, el_z), (0.055, 0.03, 0.055), "marble_dark" if statue else "ruby", parent=root, segments=12, rings=8)

    # ---- neck and head pivots (unchanged rig anchors)
    neck = empty(name + "_neck", (0.82, 0, 1.8), (0, 0, 0), parent=root)
    neck_pts = [(-0.22, 0, -0.42), (-0.1, 0, -0.16), (0.02, 0, 0.1), (0.14, 0, 0.38), (0.26, 0, 0.62), (0.42, 0, 0.92)]
    neck_rad = [(0.3, 0.4), (0.28, 0.37), (0.25, 0.32), (0.21, 0.27), (0.17, 0.22), (0.13, 0.16)]
    tube(name + "_neckmesh", neck_pts, neck_rad, coat, parent=neck, seg=16, subdiv=1)
    # flowing mane sweeping off the crest and down the side of the neck
    for i in range(12):
        u = 0.1 + 0.068 * i
        p, rx, ry, t = station_at(neck_pts, neck_rad, u)
        crest = Vector((-t.z, 0, t.x))
        if crest.length < 1e-6:
            crest = Vector((-1, 0, 0))
        crest.normalize()
        base = p + crest * (ry * 0.92)
        s0 = base - crest * 0.03
        s1 = base + Vector((0.0, -rx * 0.2, -0.01))
        s2 = base + Vector((0.015, -rx * 0.6, -0.09))
        s3 = base + Vector((0.04, -rx * 1.02, -0.23))
        s4 = base + Vector((0.07, -rx * 1.12, -0.42 - 0.03 * (i % 3)))
        tube(name + "_mane%d" % i, [s0, s1, s2, s3, s4],
             [(0.045, 0.024), (0.055, 0.03), (0.068, 0.032), (0.075, 0.03), (0.02, 0.01)], hair_mat, parent=neck, seg=8, subdiv=1)
    # collar around the neck base
    if collar:
        torus(name + "_collar", (0.1, 0, 0.2), 0.325, 0.05, gold, rot=(0, 0.42, 0), parent=neck, mseg=32)
        for gm, pos in (("emerald", (0.26, -0.27, 0.11)), ("ruby", (0.1, -0.33, 0.19)), ("sapphire", (-0.06, -0.27, 0.28))):
            sph(name + "_gem_" + gm, pos, (0.062, 0.062, 0.062), "marble_dark" if statue else gm, parent=neck)
        sph(name + "_medal", (0.1, -0.35, 0.08), (0.11, 0.042, 0.11), gold, parent=neck)

    # ---- head: long tapered face with jaw, nostrils, eyes, ears and forelock
    head = empty(name + "_head", (0.58, 0, 0.98), (0, 0, 0), parent=neck)
    head_pts = [(-0.16, 0, 0.02), (-0.02, 0, 0.045), (0.14, 0, 0.04), (0.34, 0, 0.0), (0.54, 0, -0.03),
                (0.72, 0, -0.05), (0.86, 0, -0.06), (0.93, 0, -0.065)]
    head_rad = [(0.1, 0.12), (0.2, 0.23), (0.225, 0.25), (0.19, 0.21), (0.15, 0.17),
                (0.11, 0.125), (0.088, 0.1), (0.05, 0.06)]
    tube(name + "_headmesh", head_pts, head_rad, coat, parent=head, seg=16, subdiv=1)
    tube(name + "_muzzle", [(0.82, 0, -0.058), (0.94, 0, -0.066), (0.975, 0, -0.068)],
         [(0.092, 0.105), (0.062, 0.074), (0.032, 0.042)], dark, parent=head, seg=12, subdiv=1)
    # blaze conforming to the top of the nose
    def head_at(x):
        for i in range(len(head_pts) - 1):
            x0 = head_pts[i][0]
            x1 = head_pts[i + 1][0]
            if x0 <= x <= x1:
                k = (x - x0) / (x1 - x0)
                zc = head_pts[i][2] * (1 - k) + head_pts[i + 1][2] * k
                rx = head_rad[i][0] * (1 - k) + head_rad[i + 1][0] * k
                ry = head_rad[i][1] * (1 - k) + head_rad[i + 1][1] * k
                return zc, rx, ry
        idx = 0 if x < head_pts[0][0] else -1
        return head_pts[idx][2], head_rad[idx][0], head_rad[idx][1]

    blaze_rows = []
    for x in (0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.9):
        zc, rx, ry = head_at(x)
        w = min(0.055, rx * 0.42)
        ztop = zc + ry * math.sqrt(max(0.0, 1.0 - (w / rx) ** 2)) + 0.006
        blaze_rows.append([Vector((x, -w, zc + ry * 0.98)), Vector((x, 0.0, ztop)),
                           Vector((x, w, zc + ry * 0.98))])
    sheet(name + "_blaze", blaze_rows, "cream", parent=head, thickness=0.012)
    for side in (-1, 1):
        # ear
        tube(name + "_ear%d" % side, [(0.0, side * 0.1, 0.24), (0.015, side * 0.115, 0.36), (0.035, side * 0.128, 0.47)],
             [(0.055, 0.034), (0.045, 0.028), (0.01, 0.009)], dark, parent=head, seg=10, subdiv=1)
        # eye: cream sclera, dark iris, upper lid
        sph(name + "_eyewhite%d" % side, (0.3, side * 0.175, 0.115), (0.062, 0.034, 0.052), "cream", parent=head)
        sph(name + "_eye%d" % side, (0.305, side * 0.198, 0.114), (0.036, 0.02, 0.038), "ink", parent=head)
        sph(name + "_eyelid%d" % side, (0.3, side * 0.172, 0.152), (0.068, 0.036, 0.024), coat, parent=head)
        sph(name + "_nostril%d" % side, (0.885, side * 0.048, -0.034), (0.024, 0.02, 0.022), "ink", parent=head)
        # forelock strands falling over the forehead
        tube(name + "_forelock%d" % side,
             [(0.02, side * 0.03, 0.3), (0.12, side * 0.055, 0.27), (0.24, side * 0.075, 0.18), (0.33, side * 0.08, 0.05)],
             [(0.045, 0.035), (0.055, 0.04), (0.045, 0.03), (0.012, 0.01)], hair_mat, parent=head, seg=8, subdiv=1)
    # jaw (opens for the neigh)
    jaw = empty(name + "_jaw", (0.36, 0, -0.09), (0, 0, 0), parent=head)
    jaw_pts = [(-0.3, 0, -0.06), (-0.12, 0, -0.075), (0.1, 0, -0.085), (0.3, 0, -0.08),
               (0.46, 0, -0.065), (0.57, 0, -0.05)]
    jaw_rad = [(0.115, 0.08), (0.155, 0.098), (0.14, 0.088), (0.108, 0.07), (0.075, 0.05), (0.04, 0.034)]
    tube(name + "_jawmesh", jaw_pts, jaw_rad, coat, parent=jaw, seg=12, subdiv=1)
    # dark mouth interior fixed to the head
    sph(name + "_mouthdark", (0.5, 0, -0.14), (0.21, 0.115, 0.055), "crimson_dark", parent=head)
    # golden laurel wreath
    if wreath:
        torus(name + "_wreath", (0.14, 0, 0.3), 0.215, 0.04, "gold", rot=(math.radians(16), math.radians(-8), 0),
              parent=head, mseg=32)
        for i in range(10):
            a = math.pi * 1.02 + i * 0.25
            lx = 0.14 + math.cos(a) * 0.215
            lz = 0.3 + math.sin(a) * 0.19
            cone(name + "_wreathleaf%d" % i, (lx, -0.035, lz), 0.065, 0.012, 0.15, "gold",
                 rot=(0, a + math.pi, 0), parent=head, verts=8)
        sph(name + "_wreathgem", (0.04, -0.205, 0.335), (0.04, 0.036, 0.04), "ruby", parent=head)
    return {"root": root, "neck": neck, "head": head, "jaw": jaw, "scale": scale}


def make_column(base, x, y, h=7.0, r=0.42, material="marble"):
    b = Vector(base)
    cyl("col_shaft", b + Vector((x, y, h / 2)), r, h, material, verts=20)
    box("col_cap", b + Vector((x, y, h + 0.16)), (r * 2.9, r * 2.9, 0.34), "gold", bevel=0.05)
    box("col_base", b + Vector((x, y, 0.16)), (r * 2.7, r * 2.7, 0.32), material, bevel=0.05)


def make_brazier(base, x, y, scale=1.0):
    b = Vector(base)
    cyl("brazier_stand", b + Vector((x, y, 0.65 * scale)), 0.12 * scale, 1.3 * scale, "gold_dark", verts=10)
    cyl("brazier_bowl", b + Vector((x, y, 1.32 * scale)), 0.36 * scale, 0.2 * scale, "gold", r2=0.5 * scale, verts=16)
    sph("brazier_flame", b + Vector((x, y, 1.62 * scale)), (0.26 * scale, 0.26 * scale, 0.42 * scale), "flame", segments=12, rings=8)
    sph("brazier_glow", b + Vector((x, y, 1.66 * scale)), (0.15 * scale, 0.15 * scale, 0.26 * scale), "gold_bright", segments=12, rings=8)


def make_servant(name, base, yaw=0.0, tunic="straw", fan=False, scale=1.0):
    root = empty(name, base, (0, 0, yaw), scale=(scale, scale, scale))
    # folded tunic ending above the knees
    tube(name + "_tunic", [(0, 0, 0.62), (0, 0, 0.9), (0, 0, 1.2), (0, 0, 1.45), (0, 0, 1.58), (0, 0, 1.64)],
         [(0.38, 0.27), (0.35, 0.25), (0.33, 0.24), (0.36, 0.25), (0.37, 0.24), (0.24, 0.17)],
         tunic, parent=root, seg=18, subdiv=1, fold=0.04, fold_n=8)
    # woven belt sash
    tube(name + "_sash", [(0, 0, 1.0), (0, 0, 1.08)], [(0.345, 0.25), (0.35, 0.255)],
         "crimson_dark", parent=root, seg=18, subdiv=1)
    # bare legs and feet below the hem
    for side in (-1, 1):
        tube(name + "_leg%d" % side, [(side * 0.16, 0.0, 0.66), (side * 0.17, 0.0, 0.36), (side * 0.17, 0.0, 0.09)],
             [(0.11, 0.115), (0.085, 0.09), (0.06, 0.065)], "skin_shade", parent=root, seg=10, subdiv=1)
        sph(name + "_foot%d" % side, (side * 0.17, -0.07, 0.045), (0.075, 0.14, 0.045), "skin_shade", parent=root)
    # neck + sculpted head
    tube(name + "_neck", [(0, 0.005, 1.58), (0, 0.005, 1.72)], [0.095, 0.088], "skin_shade", parent=root, seg=12, subdiv=1)
    build_human_head(name, root, (0, 0.0, 1.64), size=0.9, skin="skin", shade="skin_shade",
                     hair="horse_point", hairstyle="cropped", shocked=False)
    # arms with sleeves
    for side in (-1, 1):
        tube(name + "_arm%d" % side, [(side * 0.34, 0.0, 1.5), (side * 0.42, -0.12, 1.28), (side * 0.4, -0.32, 1.12)],
             [(0.105, 0.11), (0.085, 0.09), (0.065, 0.07)], tunic, parent=root, seg=10, subdiv=1)
        sph(name + "_hand%d" % side, (side * 0.4, -0.36, 1.08), (0.06, 0.05, 0.07), "skin", parent=root)
    if fan:
        # peacock feather fan in the right hand: gold handle and long curved vane feathers
        tube(name + "_fanhandle", [(0.42, -0.36, 1.1), (0.7, -0.42, 1.6), (0.82, -0.46, 2.0)],
             [0.03, 0.028, 0.024], "gold", parent=root, seg=8, subdiv=1)
        for i in range(7):
            a = -0.72 + i * 0.24
            base_p = (0.82, -0.46, 2.0)
            mid = (0.82 + math.sin(a) * 0.28, -0.475, 2.0 + 0.26 + math.cos(a) * 0.03)
            tip = (0.82 + math.sin(a) * 0.5, -0.5, 2.0 + 0.48 + math.cos(a) * 0.1)
            tube(name + "_feather%d" % i, [base_p, mid, tip],
                 [(0.018, 0.018), (0.075, 0.028), (0.03, 0.012)],
                 "emerald" if i % 2 else "sapphire", parent=root, seg=8, subdiv=1)
            sph(name + "_feathereye%d" % i, (mid[0], mid[1] - 0.03, mid[2] + 0.05), (0.04, 0.022, 0.068), "gold", parent=root)
    return root


# ---------------------------------------------------------------- sets
def build_senate():
    b = Vector(SEN_OFF)
    # floor + carpet
    box("sen_floor", b + Vector((0, 1, -0.12)), (28, 24, 0.24), "floor_dark")
    box("sen_carpet", b + Vector((0, 2, -0.02)), (2.3, 15, 0.04), "purple")
    box("sen_carpet_trim", b + Vector((0, 2, -0.005)), (2.5, 15, 0.025), "gold")
    # walls
    box("sen_backwall", b + Vector((0, 10.5, 4.6)), (30, 0.5, 10), "purple_deep")
    box("sen_leftwall", b + Vector((-13.5, 2, 4.4)), (0.5, 20, 9), "slate")
    box("sen_rightwall", b + Vector((13.5, 2, 4.4)), (0.5, 20, 9), "slate")
    # wall panels
    for px in (-9, -4.5, 4.5, 9):
        box("sen_panel", b + Vector((px, 10.2, 3.6)), (3.2, 0.12, 4.6), "purple", bevel=0.04)
        box("sen_panelgold", b + Vector((px, 10.12, 3.6)), (3.35, 0.06, 0.12), "gold")
    # columns
    for x in (-10, -6.4, -2.8, 2.8, 6.4, 10):
        make_column(b, x, 7.6, 7.6, 0.45, "marble_dark")
    for x in (-10, 10):
        make_column(b, x, 2.5, 7.0, 0.5, "marble_dark")
    # entablature + purple swags
    box("sen_entablature", b + Vector((0, 7.6, 8.25)), (26, 1.3, 0.8), "marble_dark")
    box("sen_frieze", b + Vector((0, 7.0, 7.95)), (26, 0.2, 0.3), "gold")
    for sx in (-8, -2, 4, 8):
        box("sen_swag", b + Vector((sx, 9.9, 7.1)), (3.4, 0.3, 1.2), "purple", rot=(0, 0, 0.05), bevel=0.12)
        box("sen_swagtrim", b + Vector((sx, 9.7, 6.5)), (3.5, 0.16, 0.16), "gold")
    # gilded eagle above the apse
    sph("sen_eagle_body", b + Vector((0, 9.9, 8.8)), (0.36, 0.2, 0.5), "gold")
    for side in (-1, 1):
        box("sen_eagle_wing%d" % side, b + Vector((side * 0.62, 9.9, 8.95)), (1.0, 0.12, 0.34), "gold", rot=(0, side * -0.55, 0))
    # benches + seated senators (two rows)
    for row, y in enumerate((3.4, 4.75)):
        box("sen_bench%d" % row, b + Vector((0, y, 0.52)), (20, 0.9, 0.24), "wood")
        box("sen_benchback%d" % row, b + Vector((0, y + 0.38, 0.95)), (20, 0.16, 1.06), "wood_dark")
        for i in range(8):
            x = -8.4 + i * 2.4 + (row % 2) * 0.5
            make_senator("sen_seated_%d_%d" % (row, i), b + Vector((x, y, 0.28)), 0.0, robe="cream" if (i + row) % 2 == 0 else "marble", hair="marble_shade" if i % 3 else "wood", shocked=False, scale=0.72)
    # braziers
    make_brazier(b, -6.2, 2.2, 1.0)
    make_brazier(b, 6.2, 2.2, 1.0)
    # lectern with unfurled parchment scroll (shot 0A)
    box("lec_base", b + Vector((-3.2, 0.0, 0.55)), (0.9, 0.6, 1.1), "wood", bevel=0.06)
    box("lec_scroll", b + Vector((-3.2, -0.02, 1.72)), (1.35, 0.08, 1.55), "cream", rot=(math.radians(-22), 0, 0), bevel=0.03)
    for sy in (-0.36, 0.36):
        cyl("lec_roll_%d" % (sy > 0), b + Vector((-3.2 - (0 if sy < 0 else 0.0), sy, 1.45 + sy * 0.4)), 0.075, 1.4, "cream", rot=(0, math.radians(90), 0), verts=12)
    sph("lec_seal", b + Vector((-2.7, -0.38, 1.55)), (0.13, 0.05, 0.13), "wax")
    # hero senator at lectern + foreground reaction senators
    make_senator("sen_hero", b + Vector((-4.5, -0.4, 0)), math.radians(-24), robe="cream", hair="marble", shocked=False, scale=1.02)
    make_senator("sen_front_left", b + Vector((-2.1, -1.5, 0)), 0.12, robe="marble", hair="marble_shade", shocked=True, scale=0.96)
    make_senator("sen_front_right", b + Vector((-0.1, -1.4, 0)), -0.14, robe="cream", hair="wood", shocked=True, scale=0.94)
    make_senator("sen_react_l", b + Vector((-2.35, 0.6, 0)), 0.22, robe="cream", hair="marble", shocked=True, scale=0.95)
    make_senator("sen_react_r", b + Vector((-0.15, 0.7, 0)), -0.25, robe="marble", hair="marble_shade", shocked=True, scale=0.95)
    make_senator("sen_react_r2", b + Vector((1.9, 0.8, 0)), -0.1, robe="cream", hair="wood", shocked=False, scale=0.92)
    # central dais (shot 5)
    box("dais1", b + Vector((0, -2.2, 0.13)), (4.4, 3.0, 0.26), "marble")
    box("dais2", b + Vector((0, -2.2, 0.34)), (3.6, 2.3, 0.16), "marble_shade")
    box("dais_rug", b + Vector((0, -2.2, 0.43)), (1.5, 2.5, 0.04), "purple")
    box("dais_trim", b + Vector((0, -3.7, 0.3)), (3.8, 0.14, 0.5), "marble_shade")
    box("dais_plaque", b + Vector((0, -3.79, 0.32)), (1.5, 0.06, 0.42), "ink", bevel=0.03)
    box("dais_plaque_gold", b + Vector((0, -3.83, 0.32)), (1.34, 0.04, 0.28), "gold")
    # foreground backs for the session framing
    make_senator("sen_fg_l", b + Vector((-3.0, -3.6, 0)), math.pi + 0.16, robe="cream", hair="marble", shocked=False, scale=1.02)
    make_senator("sen_fg_r", b + Vector((3.0, -3.7, 0)), math.pi - 0.16, robe="marble", hair="marble_shade", shocked=False, scale=1.02)
    # grand bronze doorway with a golden reveal (shot 0B)
    door_x = 5.2
    box("door_frame_l", b + Vector((door_x - 1.95, 10.0, 3.6)), (0.5, 0.7, 7.2), "marble_dark", bevel=0.05)
    box("door_frame_r", b + Vector((door_x + 1.95, 10.0, 3.6)), (0.5, 0.7, 7.2), "marble_dark", bevel=0.05)
    box("door_lintel", b + Vector((door_x, 10.0, 7.4)), (4.6, 0.75, 0.6), "gold", bevel=0.05)
    box("door_glow", b + Vector((door_x, 10.24, 3.6)), (3.4, 0.14, 6.6), "gold_bright")
    sphere = sph("door_light", b + Vector((door_x, 10.36, 4.2)), (2.0, 0.12, 2.8), "cream", segments=20, rings=12)
    hinge_l = empty("door_hinge_l", b + Vector((door_x - 1.7, 9.7, 3.6)), (0, 0, 0))
    hinge_r = empty("door_hinge_r", b + Vector((door_x + 1.7, 9.7, 3.6)), (0, 0, 0))
    box("door_panel_l", (0.85, 0, 0), (1.7, 0.22, 6.8), "gold_dark", parent=hinge_l, bevel=0.06)
    box("door_panel_r", (-0.85, 0, 0), (1.7, 0.22, 6.8), "gold_dark", parent=hinge_r, bevel=0.06)
    for h, n in ((hinge_l, "l"), (hinge_r, "r")):
        for i in range(4):
            sph("door_stud_%s%d" % (n, i), (0.85 if n == "l" else -0.85, -0.15, -2.1 + i * 1.4), (0.1, 0.06, 0.1), "gold_bright", parent=h)
    # Incitatus revealed in the doorway
    door_horse = make_horse("door_horse", b + Vector((door_x, 8.9, 0.0)), math.pi, 1.1, blanket=True, collar=True, wreath=False)
    return {"base": b, "hinge_l": hinge_l, "hinge_r": hinge_r, "door_horse": door_horse}


def build_courtyard():
    b = Vector(COURT_OFF)
    box("cy_floor", b + Vector((0, 2, -0.12)), (26, 24, 0.24), "floor_light")
    # sky backdrop bands + sun
    box("cy_sky_top", b + Vector((0, 12.5, 11.5)), (34, 0.3, 7.5), "sky_cool")
    box("cy_sky_low", b + Vector((0, 12.4, 6.2)), (34, 0.3, 5.2), "sky_warm")
    sph("cy_sun", b + Vector((6.5, 11.4, 9.6)), (1.7, 0.4, 1.7), "gold_bright", segments=24, rings=14)
    sph("cy_sun_halo", b + Vector((6.5, 11.6, 9.6)), (2.7, 0.2, 2.7), "gold", segments=24, rings=14)
    # hills
    sph("cy_hill1", b + Vector((-8, 11.9, 3.2)), (6.5, 1.0, 2.2), "slate", segments=18, rings=10)
    sph("cy_hill2", b + Vector((9, 11.9, 2.8)), (6.0, 1.0, 2.0), "slate", segments=18, rings=10)
    # facade
    box("cy_facade", b + Vector((0, 8.4, 4.0)), (20, 0.9, 8.0), "marble", bevel=0.06)
    box("cy_frieze", b + Vector((0, 7.85, 8.0)), (20.4, 0.4, 0.5), "gold")
    box("cy_pediment", b + Vector((0, 8.1, 9.1)), (10.5, 0.6, 1.3), "marble_shade", rot=(0, 0, 0), bevel=0.1)
    sph("cy_medallion", b + Vector((0, 7.7, 8.4)), (0.55, 0.2, 0.55), "gold", segments=20, rings=12)
    for x in (-8.2, -4.4, 4.4, 8.2):
        make_column(b, x, 7.6, 7.6, 0.44, "marble")
    # dark arch openings + purple curtains
    for x in (-6.0, 0.0, 6.0):
        box("cy_arch%d" % int(x), b + Vector((x, 8.0, 3.0)), (2.8, 0.3, 5.2), "purple_deep")
        box("cy_arch_arch%d" % int(x), b + Vector((x, 8.0, 5.8)), (3.4, 0.36, 0.4), "gold")
        box("cy_arch_col%d" % int(x), b + Vector((x - 1.55, 8.0, 3.0)), (0.26, 0.36, 5.6), "gold")
        box("cy_arch_col2%d" % int(x), b + Vector((x + 1.55, 8.0, 3.0)), (0.26, 0.36, 5.6), "gold")
    for x in (-3.0, 3.0):
        box("cy_banner%d" % int(x), b + Vector((x, 7.5, 6.2)), (0.95, 0.1, 2.3), "purple", bevel=0.04)
        box("cy_bannerbar%d" % int(x), b + Vector((x, 7.45, 5.0)), (1.05, 0.12, 0.16), "gold")
        sph("cy_banneremblem%d" % int(x), b + Vector((x, 7.42, 6.4)), (0.26, 0.05, 0.26), "gold", segments=16, rings=8)
    # hay bale + trough
    box("cy_hay", b + Vector((5.2, 3.6, 0.55)), (1.7, 1.15, 1.1), "straw", bevel=0.12)
    for sx in (-0.45, 0.45):
        box("cy_haystrap%d" % (sx > 0), b + Vector((5.2 + sx, 3.6, 0.55)), (0.13, 1.2, 1.16), "wood")
    box("cy_trough", b + Vector((-5.4, 3.4, 0.45)), (1.9, 1.0, 0.9), "marble", bevel=0.08)
    cyl("cy_trough_water", b + Vector((-5.4, 3.4, 0.93)), 0.78, 0.06, "sapphire", rot=(0, 0, 0), verts=24)
    # protagonists
    make_caligula(b + Vector((-1.25, 1.0, 0)), math.radians(-6), 1.12)
    horse = make_horse("incitatus", b + Vector((0.95, 0.9, 0)), 0.0, 1.28, blanket=True, collar=True, wreath=False)
    return {"base": b, "horse": horse}


def build_stable():
    b = Vector(STABLE_OFF)
    box("st_floor", b + Vector((0, 2, -0.12)), (26, 24, 0.24), "floor_light")
    box("st_mosaic", b + Vector((0, -1.0, 0.01)), (4.4, 5.0, 0.04), "marble_shade")
    box("st_mosaic2", b + Vector((0, -1.0, 0.025)), (3.0, 3.6, 0.04), "purple")
    # walls
    box("st_back", b + Vector((0, 9.0, 4.4)), (24, 0.5, 9), "marble")
    box("st_back_low", b + Vector((0, 8.7, 1.2)), (24, 0.2, 2.4), "marble_shade")
    box("st_left", b + Vector((-11.8, 2, 4.2)), (0.5, 20, 8.6), "marble_shade")
    box("st_right", b + Vector((11.8, 2, 4.2)), (0.5, 20, 8.6), "marble_shade")
    for px in (-7.2, -3.0, 3.0, 7.2):
        box("st_panel%d" % int(px), b + Vector((px, 8.68, 4.8)), (2.7, 0.14, 3.6), "purple", bevel=0.04)
        box("st_panelframe%d" % int(px), b + Vector((px, 8.6, 4.8)), (2.95, 0.08, 3.85), "gold")
    # bright central arch
    box("st_door", b + Vector((0, 8.65, 3.5)), (3.6, 0.2, 6.2), "gold_bright")
    box("st_door_cap", b + Vector((0, 8.6, 6.6)), (4.3, 0.3, 0.5), "gold")
    box("st_door_l", b + Vector((-2.0, 8.6, 3.5)), (0.42, 0.36, 6.8), "marble_shade")
    box("st_door_r", b + Vector((2.0, 8.6, 3.5)), (0.42, 0.36, 6.8), "marble_shade")
    # columns
    for x in (-9.4, -5.4, 5.4, 9.4):
        make_column(b, x, 6.6, 7.8, 0.46, "marble")
    # gold-barred stalls
    for sx in (-8.4, 8.4):
        box("st_stall%d" % int(sx), b + Vector((sx, 6.0, 2.2)), (2.3, 0.35, 4.4), "wood_dark")
        for k in range(4):
            box("st_bar%d_%d" % (int(sx), k), b + Vector((sx - 0.8 + k * 0.53, 5.75, 2.2)), (0.12, 0.16, 4.4), "gold")
    # purple curtains
    for sx in (-3.9, 3.9):
        box("st_curtain%d" % int(sx), b + Vector((sx, 8.3, 4.9)), (1.1, 0.2, 3.8), "purple", bevel=0.06)
        box("st_curtaintrim%d" % int(sx), b + Vector((sx, 8.2, 2.95)), (1.2, 0.22, 0.14), "gold")
    # hanging lamps
    for lx in (-5.2, 5.2):
        cyl("st_chain%d" % int(lx), b + Vector((lx, 2.6, 7.4)), 0.035, 2.4, "wood_dark", verts=8)
        sph("st_lamp%d" % int(lx), b + Vector((lx, 2.6, 6.0)), (0.42, 0.42, 0.3), "gold", segments=16, rings=8)
        sph("st_lampglow%d" % int(lx), b + Vector((lx, 2.6, 5.8)), (0.24, 0.24, 0.3), "gold_bright", segments=12, rings=8)
    # ivory manger with golden barley heap and pitcher on a marble pedestal (right side)
    box("manger_ped", b + Vector((4.2, 1.4, 0.62)), (1.4, 1.1, 1.25), "marble_shade", bevel=0.07)
    box("manger_trough", b + Vector((4.2, 1.4, 1.43)), (1.95, 1.25, 0.42), "ivory", bevel=0.12)
    box("manger_rim", b + Vector((4.2, 1.4, 1.64)), (2.05, 1.35, 0.08), "marble")
    sph("manger_grain", b + Vector((4.2, 1.4, 1.77)), (0.82, 0.52, 0.3), "gold", segments=20, rings=10)
    for i in range(10):
        sph("grain_bit%d" % i, b + Vector((4.2 - 0.55 + (i * 53 % 11) * 0.11, 1.4 - 0.35 + (i * 37 % 7) * 0.1, 1.95 + (i % 3) * 0.04)), (0.07, 0.05, 0.05), "gold_bright", segments=8, rings=6)
    # tilted golden pitcher above the manger
    cyl("pitcher_body", b + Vector((4.75, 1.25, 2.75)), 0.28, 0.6, "gold", rot=(0, math.radians(115), 0), verts=16)
    cone("pitcher_spout", b + Vector((4.35, 1.25, 2.72)), 0.12, 0.26, 0.42, "gold", rot=(0, math.radians(115 + 180), 0), verts=12)
    cyl("pitcher_handle", b + Vector((4.95, 1.25, 2.86)), 0.05, 0.42, "gold_dark", rot=(0, math.radians(30), 0), verts=8)
    # grain particles for the barley close-up (animated later)
    grains = []
    for i in range(10):
        g = sph("fall_grain%d" % i, b + Vector((4.45, 1.3, 2.55)), (0.085, 0.07, 0.09), "gold_bright", segments=8, rings=6)
        grains.append(g)
    # Incitatus + servants
    horse = make_horse("stable_horse", b + Vector((0.0, 0.7, 0)), 0.0, 1.18, blanket=True, collar=True, wreath=False)
    statue = make_horse("statue_horse", b + Vector((0.0, 0.7, 0)), 0.0, 1.18, blanket=True, collar=True, wreath=False, statue=True)
    # re-dress the statue so the purple blanket also reads as carved stone
    for obj in bpy.data.objects:
        if obj.name.startswith("statue_horse"):
            for slot in obj.material_slots:
                if slot.material and slot.material.name == "M_blanket":
                    pass
    make_servant("servant_fan", b + Vector((-2.7, 1.2, 0)), math.radians(18), tunic="straw", fan=True, scale=1.08)
    make_servant("servant_brush", b + Vector((-1.4, 2.4, 0)), math.radians(-12), tunic="marble_shade", fan=False, scale=0.92)
    return {"base": b, "horse": horse, "statue": statue, "grains": grains}


def build_archive():
    b = Vector(ARCHIVE_OFF)
    box("ar_floor", b + Vector((0, 2, -0.12)), (22, 22, 0.24), "floor_dark")
    box("ar_back", b + Vector((0, 8.0, 4.6)), (22, 0.5, 9.4), "purple_deep")
    box("ar_left", b + Vector((-8.6, 2, 4.4)), (0.5, 16, 9), "slate")
    box("ar_right", b + Vector((8.6, 2, 4.4)), (0.5, 16, 9), "slate")
    for sx in (-3.2, 3.2):
        box("ar_panel%d" % int(sx), b + Vector((sx, 7.68, 4.4)), (3.4, 0.16, 5.0), "purple", bevel=0.05)
        box("ar_panelframe%d" % int(sx), b + Vector((sx, 7.6, 4.4)), (3.7, 0.08, 5.3), "gold")
    make_column(b, -6.8, 6.2, 7.6, 0.45, "marble_dark")
    make_column(b, 6.8, 6.2, 7.6, 0.45, "marble_dark")
    for lx in (-4.8, 4.8):
        cyl("ar_chain%d" % int(lx), b + Vector((lx, 2.0, 7.2)), 0.035, 2.2, "wood_dark", verts=8)
        sph("ar_lamp%d" % int(lx), b + Vector((lx, 2.0, 6.0)), (0.4, 0.4, 0.28), "gold", segments=16, rings=8)
        sph("ar_glow%d" % int(lx), b + Vector((lx, 2.0, 5.8)), (0.22, 0.22, 0.28), "gold_bright", segments=12, rings=8)
    # marble lectern
    box("ar_desk", b + Vector((0, 2.2, 1.15)), (3.8, 1.7, 0.24), "marble", rot=(math.radians(-16), 0, 0), bevel=0.06)
    box("ar_basel", b + Vector((-1.45, 2.25, 0.5)), (0.32, 0.5, 1.0), "marble_shade")
    box("ar_baser", b + Vector((1.45, 2.25, 0.5)), (0.32, 0.5, 1.0), "marble_shade")
    # big parchment sheet on the desk
    box("ar_parchment", b + Vector((0, 2.3, 1.42)), (2.95, 2.0, 0.08), "cream", rot=(math.radians(-16), 0, 0), bevel=0.03)
    for ry in (-1.15, 1.15):
        cyl("ar_roll%d" % (ry > 0), b + Vector((ry, 2.3 + ry * -0.28, 1.42 + ry * 0.28)), 0.11, 3.2, "cream", rot=(0, math.radians(90), 0), verts=12)
    # wax seal + quill + candle
    sph("ar_seal", b + Vector((1.1, 1.15, 1.98)), (0.2, 0.08, 0.2), "wax")
    cyl("ar_seal_ring", b + Vector((1.1, 1.13, 1.98)), 0.16, 0.05, "gold_dark", rot=(math.radians(74), 0, 0), verts=18)
    cyl("ar_quill", b + Vector((-1.35, 1.1, 2.2)), 0.03, 1.15, "cream", rot=(math.radians(24), math.radians(35), 0), verts=8)
    sph("ar_ink", b + Vector((-1.5, 1.08, 1.82)), (0.17, 0.17, 0.16), "ink", segments=14, rings=8)
    # small horse medallion on the back wall
    sph("ar_medal", b + Vector((0, 7.5, 5.9)), (0.8, 0.18, 0.8), "gold", segments=22, rings=12)
    sph("ar_medal_in", b + Vector((0, 7.36, 5.9)), (0.55, 0.1, 0.55), "purple_deep", segments=20, rings=10)
    return {"base": b}


def build_finale():
    b = Vector(FINALE_OFF)
    box("fi_floor", b + Vector((1.5, 2, -0.12)), (22, 22, 0.24), "floor_dark")
    box("fi_back", b + Vector((1.5, 7.5, 4.8)), (22, 0.5, 10), "purple_deep")
    # god rays behind the halo
    halo_center = Vector((2.0, 4.6, 3.8))
    for i in range(14):
        a = (i / 14.0) * math.tau
        rb = box("fi_ray%d" % i, b + halo_center + Vector((math.cos(a) * 2.0, 0.35, math.sin(a) * 2.0)), (3.4, 0.12, 0.22), "gold_dark", rot=(0, -a, 0))
    glow = sph("fi_glow", b + halo_center + Vector((0, 0.5, 0)), (3.2, 0.2, 3.2), "gold_dark", segments=28, rings=14)
    halo = empty("fi_halo", b + halo_center, (0, 0, 0))
    torus("fi_halo_ring", (0, 0, 0), 1.52, 0.06, "gold", rot=(math.radians(90), 0, 0), parent=halo, mseg=40, nseg=8)
    torus("fi_halo_ring2", (0, 0, 0), 1.72, 0.025, "gold_bright", rot=(math.radians(90), 0, 0), parent=halo, mseg=40, nseg=6)
    for i in range(18):
        a = (i / 18.0) * math.tau
        cone("fi_haloleaf%d" % i, (math.cos(a) * 1.52, 0, math.sin(a) * 1.52), 0.09, 0.02, 0.3, "gold", rot=(math.radians(90), 0, -a + math.pi / 2), parent=halo, verts=8)
    # drapes + columns framing the portrait
    make_column(b, -0.9, 5.6, 8.4, 0.55, "marble_dark")
    make_column(b, 4.7, 5.6, 8.4, 0.55, "marble_dark")
    for sx in (-0.3, 4.0):
        box("fi_drape%d" % int(sx * 10), b + Vector((sx, 6.2, 4.8)), (0.9, 0.2, 5.6), "purple", bevel=0.07)
        box("fi_drapetrim%d" % int(sx * 10), b + Vector((sx, 6.1, 2.05)), (1.0, 0.22, 0.15), "gold")
    # the ceremonial portrait of Incitatus
    horse = make_horse("finale_horse", b + Vector((0.0, 1.3, 0.0)), 0.0, 1.42, blanket=True, collar=True, wreath=True)
    # floating gold dust around the portrait
    for i in range(26):
        px = 0.2 + (i * 37 % 53) * 0.08
        pz = 1.4 + (i * 71 % 41) * 0.085
        sph("fi_mote%d" % i, b + Vector((px, -0.6 - (i % 5) * 0.25, pz)), (0.035, 0.035, 0.035), "gold_bright", segments=8, rings=6)
    return {"base": b, "horse": horse, "halo": halo}


# ---------------------------------------------------------------- lights & world
def add_light(scene, name, kind, base, pos, energy, color, target=None, size=1.0,
              spot_size=60.0, spot_blend=0.5, radius=0.3, shadow=False, angle=0.02):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = s2lin(color)
    ld.use_shadow = shadow
    if hasattr(ld, "use_shadow_jitter"):
        ld.use_shadow_jitter = bool(shadow)
    if hasattr(ld, "shadow_jitter_overblur") and shadow:
        ld.shadow_jitter_overblur = 24.0
    if kind == "SUN":
        ld.angle = angle
    elif kind == "AREA":
        ld.size = size
    elif kind == "POINT":
        ld.shadow_soft_size = radius
    elif kind == "SPOT":
        ld.spot_size = math.radians(spot_size)
        ld.spot_blend = spot_blend
        ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = Vector(base) + Vector(pos)
    if target is not None:
        tgt = Vector(base) + Vector(target)
        ob.rotation_euler = (tgt - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


HDRI_PATH = os.path.join(ROOT, "assets", "hdri_sky_1k.hdr")

# Per-scene sky: (time, HDRI strength, tint, volumetric haze density) for ambient light and
# atmospheric scattering. Scenes with strong practical glow get thinner haze so backdrops stay dark.
WORLD_LOOKS = [
    (0.0, 0.05, "#9f96b6", 0.0075),    # Senate: cool, moody, faint haze for doorway/brazier beams
    (7.4, 0.24, "#ffddb0", 0.005),     # Courtyard: warm daylight, light sun haze
    (13.8, 0.10, "#ffe7c6", 0.0085),   # Stable: sunlit arch shaft
    (26.65, 0.055, "#a49bb8", 0.0075), # Senators react: Senate mood
    (36.65, 0.045, "#dcc8a8", 0.004),  # Archive: dim candlelit warmth, minimal haze
    (44.7, 0.075, "#e6bb80", 0.005),   # Finale: dramatic gold, haze kept thin over the dark backdrop
]


def build_world(scene):
    world = bpy.data.worlds.new("IncitatusWorld")
    world.use_nodes = True
    scene.world = world
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    bg = nodes.get("Background")
    out = nodes.get("World Output")
    if bg is None or out is None:
        return
    # Camera rays see the dark backdrop; shading rays receive a CC0 Poly Haven HDRI
    # sky (kiara_1_dawn) whose strength and tint are keyed per scene.
    bg.inputs["Color"].default_value = (*s2lin("#120d1e"), 1.0)
    bg.inputs["Strength"].default_value = 0.8
    amb = nodes.new("ShaderNodeBackground")
    sky = None
    if os.path.exists(HDRI_PATH):
        try:
            img = bpy.data.images.load(HDRI_PATH, check_existing=True)
            tex = nodes.new("ShaderNodeTexEnvironment")
            tex.image = img
            tint = nodes.new("ShaderNodeMixRGB")
            tint.blend_type = "MULTIPLY"
            tint.inputs["Fac"].default_value = 1.0
            links.new(tex.outputs["Color"], tint.inputs["Color1"])
            links.new(tint.outputs["Color"], amb.inputs["Color"])
            sky = (amb, tint)
        except Exception as exc:
            print("HDRI load failed, falling back to flat ambient:", exc)
            sky = None
    if sky is None:
        amb.inputs["Color"].default_value = (*s2lin("#343744"), 1.0)
        amb.inputs["Strength"].default_value = 1.6
    lp = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(amb.outputs["Background"], mix.inputs[1])
    links.new(bg.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    # Light atmospheric haze: a low-density world volume that scatters spot, sun and area lights
    # into soft beams and depth without fogging out the sets.
    vol = None
    if "Volume" in out.inputs:
        vol = nodes.new("ShaderNodeVolumeScatter")
        _set_input(vol, "Color", (1.0, 0.94, 0.86, 1.0))
        _set_input(vol, "Density", 0.006)
        _set_input(vol, "Anisotropy", 0.6)
        links.new(vol.outputs["Volume"], out.inputs["Volume"])
    if sky is not None:
        amb_node, tint_node = sky
        for t, strength, hex_tint, haze in WORLD_LOOKS:
            f = max(1, 1 + int(round(t * FPS)))
            amb_node.inputs["Strength"].default_value = strength
            amb_node.inputs["Strength"].keyframe_insert("default_value", frame=f)
            tint_node.inputs["Color2"].default_value = (*s2lin(hex_tint), 1.0)
            tint_node.inputs["Color2"].keyframe_insert("default_value", frame=f)
            if vol is not None:
                vol.inputs["Density"].default_value = haze
                vol.inputs["Density"].keyframe_insert("default_value", frame=f)
        nt = world.node_tree
        if nt.animation_data and nt.animation_data.action:
            for fc in nt.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def build_lights(scene):
    S, C, T, A, F = SEN_OFF, COURT_OFF, STABLE_OFF, ARCHIVE_OFF, FINALE_OFF

    # Senate hall: large soft area key on the lectern, cool fill, warm braziers, gold light through the doors
    add_light(scene, "L_sen_key", "AREA", S, (-3.4, -5.6, 6.4), 700.0, "#ffd9a8",
              target=(-3.2, 0.4, 1.5), size=3.2, shadow=True)
    add_light(scene, "L_sen_fill", "AREA", S, (0.0, -9.6, 6.2), 280.0, "#b9c8ff",
              target=(0.0, 1.2, 1.8), size=6.0, shadow=False)
    add_light(scene, "L_sen_brazier_l", "POINT", S, (-6.2, 2.2, 2.3), 150.0, "#ff7a26", radius=0.35)
    add_light(scene, "L_sen_brazier_r", "POINT", S, (6.2, 2.2, 2.3), 150.0, "#ff7a26", radius=0.35)
    add_light(scene, "L_sen_door", "SPOT", S, (5.2, 11.6, 4.3), 1100.0, "#ffbf66",
              target=(5.2, -3.0, 1.6), spot_size=75.0, spot_blend=0.85, shadow=True, radius=1.4)
    add_light(scene, "L_sen_door_horse", "POINT", S, (5.2, 7.0, 3.1), 130.0, "#ffd9a8", radius=0.5)

    # Courtyard: soft daylight sun plus a large sky fill
    add_light(scene, "L_court_sun", "SUN", C, (-6.0, -8.0, 12.0), 2.8, "#ffe0b0",
              target=(0.6, 1.6, 1.6), angle=0.09, shadow=True)
    add_light(scene, "L_court_fill", "AREA", C, (0.5, -8.5, 6.5), 250.0, "#a9bcff",
              target=(0.6, 1.8, 1.8), size=12.0, shadow=False)

    # Stable: large soft area light pouring through the arch, warm hanging lamps, cool fill
    add_light(scene, "L_stable_arch", "AREA", T, (0.0, 8.2, 4.6), 850.0, "#ffd9a0",
              target=(-0.6, -5.0, 1.4), size=4.2, shadow=True)
    add_light(scene, "L_stable_lamp_l", "POINT", T, (-5.2, 2.6, 5.6), 85.0, "#ffa24a", radius=0.3)
    add_light(scene, "L_stable_lamp_r", "POINT", T, (5.2, 2.6, 5.6), 85.0, "#ffa24a", radius=0.3)
    add_light(scene, "L_stable_fill", "AREA", T, (0.0, -8.0, 5.2), 230.0, "#aebcff",
              target=(0.4, 1.4, 1.7), size=10.0, shadow=False)

    # Archive: soft area pool on the parchment, low warm lamps
    add_light(scene, "L_arch_desk", "AREA", A, (0.0, -3.0, 5.4), 420.0, "#ffcf99",
              target=(0.0, 2.1, 1.4), size=1.8, shadow=True)
    add_light(scene, "L_arch_lamp_l", "POINT", A, (-4.8, 2.0, 5.7), 80.0, "#ff9642", radius=0.3)
    add_light(scene, "L_arch_lamp_r", "POINT", A, (4.8, 2.0, 5.7), 80.0, "#ff9642", radius=0.3)

    # Finale: large soft warm key on Incitatus, gold glow behind the halo, purple rim
    add_light(scene, "L_fin_key", "AREA", F, (1.9, -6.4, 4.9), 620.0, "#ffdcb0",
              target=(1.9, 1.3, 3.5), size=2.2, shadow=True)
    add_light(scene, "L_fin_halo", "POINT", F, (2.0, 4.2, 3.8), 85.0, "#ffb54f", radius=0.7)
    add_light(scene, "L_fin_rim", "SPOT", F, (-1.2, 5.6, 6.4), 360.0, "#8f7bff",
              target=(1.5, 1.3, 3.2), spot_size=62.0, spot_blend=0.8, radius=1.0)


def add_planar_probe(scene, name, loc, size=6.0, influence=10.0, rot=(0.0, 0.0, 0.0)):
    """EEVEE reflection-plane probe: mirrors the scene across the probe plane for glossy surfaces."""
    probe = None
    for probe_type in ("PLANAR", "PLANE"):
        try:
            probe = bpy.data.lightprobes.new(name, probe_type)
            break
        except Exception:
            probe = None
    if probe is None:
        print("Planar reflection probe unavailable")
        return None
    ob = bpy.data.objects.new(name, probe)
    scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    ob.scale = (size, size, 1.0)
    for attr, val in (("influence_distance", influence), ("falloff", 0.25),
                      ("clip_start", 0.05), ("clip_end", 60.0)):
        if hasattr(probe, attr):
            try:
                setattr(probe, attr, val)
            except Exception:
                pass
    return ob


def build_reflection_probes(scene):
    S, C, T, A, F = SEN_OFF, COURT_OFF, STABLE_OFF, ARCHIVE_OFF, FINALE_OFF
    # Polished floors: Senate floor and dais, stable mosaic, courtyard paving, finale floor and backdrop
    add_planar_probe(scene, "RP_senate_floor", Vector(S) + Vector((0.0, 2.0, 0.0)), size=7.0, influence=11.0)
    add_planar_probe(scene, "RP_stable_mosaic", Vector(T) + Vector((0.0, -1.0, 0.045)), size=2.6, influence=3.2)
    add_planar_probe(scene, "RP_courtyard", Vector(C) + Vector((0.5, 2.5, 0.0)), size=10.0, influence=15.0)
    add_planar_probe(scene, "RP_finale_floor", Vector(F) + Vector((1.5, 2.0, 0.0)), size=7.0, influence=10.0)
    add_planar_probe(scene, "RP_finale_backdrop", Vector(F) + Vector((1.5, 7.2, 4.2)), size=6.0, influence=3.5,
                     rot=(math.pi / 2.0, 0.0, 0.0))


def add_particle_system(scene, name, emitter, instance, count, lifetime, lifetime_random=0.4,
                        normal=0.0, align=(0.0, 0.0, 0.0), factor_random=0.0, brownian=0.0,
                        size=1.0, size_random=0.5, seed=1):
    """Real Blender emitter particle system rendering instanced glowing mesh particles."""
    try:
        pset = bpy.data.particles.new(name + "_pset")
    except Exception as exc:
        print("Particle system unavailable:", exc)
        return None
    lifetime = max(4, int(lifetime))
    for attr, val in (("type", "EMITTER"),
                      ("count", int(count)),
                      ("frame_start", 1 - int(lifetime * 1.4)),
                      ("frame_end", FRAMES + 1),
                      ("lifetime", lifetime),
                      ("lifetime_random", lifetime_random),
                      ("emit_from", "VOLUME"),
                      ("use_emit_random", False),
                      ("normal_factor", normal),
                      ("factor_random", factor_random),
                      ("object_align_factor", align),
                      ("physics_type", "NEWTON"),
                      ("mass", 1.0),
                      ("brownian_factor", brownian),
                      ("drag_factor", 0.0),
                      ("render_type", "OBJECT"),
                      ("instance_object", instance),
                      ("particle_size", size),
                      ("size_random", size_random),
                      ("use_rotations", False),
                      ("show_unborn", False),
                      ("use_dead", False),
                      ("use_emit_random", False)):
        if hasattr(pset, attr):
            try:
                setattr(pset, attr, val)
            except Exception:
                pass
    try:
        pset.effector_weights.gravity = 0.0
    except Exception:
        pass
    try:
        mod = emitter.modifiers.new(name + "_particles", "PARTICLE_SYSTEM")
        psys = emitter.particle_systems[-1]
        psys.settings = pset
        if hasattr(psys, "seed"):
            psys.seed = seed
    except Exception as exc:
        print("Particle system attach failed:", exc)
        return None
    return psys


def build_particles(scene):
    S, C, T, A, F = SEN_OFF, COURT_OFF, STABLE_OFF, ARCHIVE_OFF, FINALE_OFF
    source = Vector((0.0, 0.0, -80.0))
    mote = sph("mote_instance", source, (0.028, 0.028, 0.028), "mote", segments=8, rings=5)
    ember = sph("ember_instance", source, (0.024, 0.024, 0.034), "ember", segments=8, rings=5)

    def emit_volume(name, loc, vol, inst, count, lifetime, **kw):
        em = box(name, loc, vol, None)
        try:
            em.show_instancer_for_render = False
        except Exception:
            pass
        add_particle_system(scene, name, em, inst, count, lifetime, **kw)
        return em

    # Drifting gold dust: around the stable manger, above the archive desk, around the finale halo
    emit_volume("PX_stable_dust", Vector(T) + Vector((4.1, 1.2, 2.3)), (2.0, 1.3, 1.3), mote, 950, 62,
                normal=0.02, align=(0.006, 0.004, 0.014), factor_random=0.025, brownian=0.06,
                size=1.0, size_random=0.55, seed=11)
    emit_volume("PX_archive_dust", Vector(A) + Vector((0.0, 2.1, 2.2)), (3.0, 1.9, 0.9), mote, 760, 66,
                normal=0.012, align=(0.005, 0.003, 0.012), factor_random=0.02, brownian=0.05,
                size=1.0, size_random=0.55, seed=23)
    emit_volume("PX_finale_dust", Vector(F) + Vector((2.0, 3.7, 3.7)), (4.6, 1.9, 3.0), mote, 860, 68,
                normal=0.012, align=(0.004, 0.0, 0.014), factor_random=0.02, brownian=0.05,
                size=1.1, size_random=0.55, seed=37)
    # Rising embers from the two Senate braziers
    for i, bx in enumerate((-6.2, 6.2)):
        emit_volume("PX_brazier_embers%d" % i, Vector(S) + Vector((bx, 2.2, 1.62)), (0.5, 0.5, 0.1), ember, 520, 42,
                    normal=0.0, align=(0.0, 0.0, 0.3), factor_random=0.2, brownian=0.035,
                    size=1.0, size_random=0.5, seed=51 + i)


# ---------------------------------------------------------------- camera
def build():
    scene = clear_scene()
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    eevee = scene.eevee
    eevee.taa_render_samples = 8
    # EEVEE ambient occlusion (GTAO): tuned for metre-scale sets so contact areas
    # (senators on benches, hooves on the stable floor, columns at the floor) gain depth.
    # Later roadmap passes still turn reflections, bloom, volumetrics and motion blur on.
    for attr, val in (("use_gtao", True), ("gtao_distance", 0.9), ("gtao_factor", 1.0),
                      ("gtao_quality", 0.25), ("use_gtao_bent_normals", True), ("use_gtao_bounce", False),
                      ("use_soft_shadows", True),
                      ("use_ssr", True), ("use_ssr_halfres", True), ("ssr_quality", 0.5),
                      ("ssr_max_roughness", 0.55), ("ssr_thickness", 0.25), ("ssr_border_fade", 0.1),
                      ("ssr_firefly_fac", 8.0), ("use_ssr_refraction", False),
                      ("use_bloom", True), ("bloom_threshold", 0.85), ("bloom_knee", 0.6),
                      ("bloom_radius", 5.5), ("bloom_intensity", 0.12), ("bloom_color", (1.0, 0.86, 0.68)),
                      ("bloom_clamp", 0.0),
                      ("use_motion_blur", True), ("motion_blur_shutter", 0.5),
                      ("motion_blur_steps", 2), ("motion_blur_max", 48),
                      ("use_volumetric_lights", True), ("volumetric_start", 0.1), ("volumetric_end", 45.0),
                      ("volumetric_tile_size", "16"), ("volumetric_samples", 32),
                      ("volumetric_sample_distribution", 0.85),
                      ("use_volumetric_shadows", True), ("volumetric_shadow_samples", 16)):
        if hasattr(eevee, attr):
            setattr(eevee, attr, val)
    try:
        scene.view_settings.view_transform = "AgX"
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            scene.view_settings.look = "None"
    except Exception:
        pass
    try:
        scene.view_settings.exposure = 0.35
        scene.view_settings.gamma = 1.0
    except Exception:
        pass

    cam_data = bpy.data.cameras.new("FilmCamera")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 70.0
    cam = bpy.data.objects.new("FilmCamera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    build_world(scene)
    sets = {
        "senate": build_senate(),
        "courtyard": build_courtyard(),
        "stable": build_stable(),
        "archive": build_archive(),
        "finale": build_finale(),
    }
    build_lights(scene)
    build_reflection_probes(scene)
    build_particles(scene)
    return scene, cam, sets


def cam_key(frame, offset, loc, target, lens):
    cam = bpy.context.scene.camera
    pos = Vector(offset) + Vector(loc)
    tgt = Vector(offset) + Vector(target)
    direction = tgt - pos
    cam.location = pos
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)
    cam.data.keyframe_insert("lens", frame=frame)


def cam_shot(t0, t1, offset, loc0, tgt0, lens0, loc1=None, tgt1=None, lens1=None):
    if loc1 is None:
        loc1, tgt1, lens1 = loc0, tgt0, lens0
    f0 = fr(t0)
    f1 = max(f0 + 1, fr(t1) - 1)
    cam_key(f0, offset, loc0, tgt0, lens0)
    cam_key(f1, offset, loc1, tgt1, lens1)


def animate(scene, sets):
    sen = sets["senate"]
    court = sets["courtyard"]
    stable = sets["stable"]
    arch = sets["archive"]
    fin = sets["finale"]
    S = SEN_OFF
    C = COURT_OFF
    T = STABLE_OFF
    A = ARCHIVE_OFF
    F = FINALE_OFF

    # ---------------- cameras per shot
    # shot 0A: lectern and decree
    cam_shot(0.0, 5.38, S, (-3.5, -6.6, 2.8), (-3.55, 0.4, 1.9), 46, (-3.45, -5.5, 2.7), (-3.5, 0.4, 1.9), 48)
    # shot 0B: bronze doors reveal Incitatus
    cam_shot(5.38, 7.4, S, (5.2, -0.7, 3.1), (5.2, 9.4, 3.6), 38, (5.2, 0.4, 3.1), (5.2, 9.4, 3.6), 41)
    # shot 1: courtyard presentation
    cam_shot(7.4, 13.8, C, (0.6, -11.2, 3.1), (0.6, 1.2, 2.25), 38, (0.6, -9.4, 2.95), (0.6, 1.2, 2.25), 40)
    # shot 2: lateral pan across the stable
    cam_shot(13.8, 19.75, T, (-2.4, -8.8, 2.9), (-2.6, 1.0, 1.9), 40, (2.4, -8.8, 2.9), (2.2, 1.0, 1.9), 40)
    # shot 3A: barley close-up
    cam_shot(19.75, 21.25, T, (4.9, -3.4, 2.7), (4.25, 1.35, 1.95), 56, (4.55, -2.75, 2.65), (4.2, 1.35, 1.95), 58)
    # shot 3B: jeweled collar close-up
    cam_shot(21.25, 23.35, T, (1.8, -2.9, 2.85), (1.45, 0.65, 2.72), 60, (1.5, -2.35, 2.8), (1.45, 0.65, 2.72), 62)
    # shot 3C: purple blankets / statue-to-life
    cam_shot(23.35, 26.65, T, (1.1, -7.6, 2.6), (0.3, 0.9, 1.75), 40, (0.8, -6.6, 2.55), (0.3, 0.9, 1.75), 42)
    # shot 4: senators react
    cam_shot(26.65, 30.15, S, (0.0, -6.2, 2.65), (-1.25, 0.65, 2.0), 40, (-1.25, -5.2, 2.6), (-1.25, 0.65, 2.0), 44)
    # shot 5: imagined Senate session
    cam_shot(30.15, 36.65, S, (0.0, -12.6, 3.2), (0.0, -1.8, 2.0), 32, (0.0, -10.8, 3.05), (0.0, -1.8, 2.0), 35)
    # camera shake around the neigh moment (34.26 s)
    for k, (dt, dx, dz) in enumerate([(0.0, 0.0, 0.0), (0.05, 0.13, 0.07), (0.11, -0.12, -0.05), (0.18, 0.08, 0.04), (0.3, -0.02, 0.0)]):
        t = 34.26 + dt
        cam_key(fr(t), S, (dx, -11.1, 3.1 + dz), (0.0, -1.8, 2.0), 34)
    # shot 6A: archive parchment
    cam_shot(36.65, 44.70, A, (0.1, -6.4, 2.75), (0.0, 2.0, 1.9), 46, (0.05, -4.9, 2.6), (0.0, 2.0, 1.9), 52)
    # shot 6B: finale close-up
    cam_shot(44.70, 49.5, F, (1.8, -7.2, 3.45), (1.9, 1.3, 3.55), 46, (1.85, -6.0, 3.45), (1.9, 1.3, 3.6), 49)

    # ---------------- doors (shot 0B)
    hl, hr = sen["hinge_l"], sen["hinge_r"]
    kf(hl, fr(0), rot=(0, 0, 0))
    kf(hl, fr(5.55), rot=(0, 0, 0))
    kf(hl, fr(6.15), rot=(0, 0, math.radians(104)))
    kf(hl, fr(DURATION), rot=(0, 0, math.radians(104)))
    kf(hr, fr(0), rot=(0, 0, 0))
    kf(hr, fr(5.55), rot=(0, 0, 0))
    kf(hr, fr(6.15), rot=(0, 0, math.radians(-104)))
    kf(hr, fr(DURATION), rot=(0, 0, math.radians(-104)))

    # ---------------- gentle idle motion on hero horses
    for h, t0, t1, amp in [
        (court["horse"], 7.4, 13.8, 0.04),
        (sen["door_horse"], 5.38, 7.4, 0.03),
    ]:
        neck = h["neck"]
        base_rot = (0.0, neck.rotation_euler[1], 0.0)
        n = 8
        for k in range(n + 1):
            t = t0 + (t1 - t0) * k / n
            neck.rotation_euler = (base_rot[0], base_rot[1] + math.sin(k / n * math.tau * 2) * amp, base_rot[2])
            neck.keyframe_insert("rotation_euler", frame=fr(t))

    # ---------------- shot 3C: grey statue horse becomes the living Incitatus
    statue, live = stable["statue"], stable["horse"]
    s_live = live["scale"]
    s_stat = statue["scale"]
    t_switch = 24.55
    for part in (statue["root"], live["root"]):
        pass
    # keep the living horse out of the way while the statue stands
    def root_scale_keys(h, keys):
        root = h["root"]
        for t, f in keys:
            kf(root, fr(t), scale=(h["scale"] * f, h["scale"] * f, h["scale"] * f))
        set_interp(root, "CONSTANT", paths=("scale",))

    root_scale_keys(statue, [(0.0, 0.0), (23.35, 1.0), (t_switch, 0.0), (DURATION, 0.0)])
    root_scale_keys(live, [(0.0, 1.0), (23.35, 0.0), (t_switch, 1.0), (DURATION, 1.0)])
    # living horse rises from a proud to an alert pose at the switch
    neck = live["neck"]
    for t, ang in [(0.0, 0.0), (23.3, 0.0), (t_switch, -0.13), (t_switch + 0.5, -0.04), (DURATION, 0.0)]:
        kf(neck, fr(t), rot=(0, ang, 0))
    set_interp(neck, "BEZIER", paths=("rotation_euler",))

    # ---------------- grains falling into the manger during shot 3A
    for i, g in enumerate(stable["grains"]):
        bx, by = -4.35 + 1.7 * (i / 9.0) + 0.0, 1.35
        start_t = 19.85 + (i * 0.11) % 0.85
        kf(g, fr(start_t), loc=(T[0] + bx * 0 + 4.45 - i * 0.02, T[1] + 1.3, 2.72), scale=(0.09, 0.08, 0.1))
        kf(g, fr(start_t + 0.26), loc=(T[0] + 4.45 - i * 0.04, T[1] + 1.33, 2.05 + (i % 3) * 0.03), scale=(0.085, 0.07, 0.09))
        kf(g, fr(start_t + 0.42), loc=(T[0] + 4.4 - i * 0.05, T[1] + 1.35, 1.74), scale=(0.0, 0.0, 0.0))
        kf(g, fr(22.0), loc=(T[0] + 4.4, T[1] + 1.35, 1.7), scale=(0.0, 0.0, 0.0))
        kf(g, fr(0.0), loc=(T[0] + 4.4, T[1] + 1.35, 1.7), scale=(0.0, 0.0, 0.0))
        set_interp(g, "LINEAR")

    # ---------------- neigh animation in the session scene
    session_horse = make_horse("session_horse", Vector(S) + Vector((0, -2.2, 0.48)), math.pi, 1.05, blanket=True, collar=True, wreath=True)
    neck = session_horse["neck"]
    jaw = session_horse["jaw"]
    for t, ang in [(0.0, 0.0), (30.0, 0.0), (34.15, -0.02), (34.3, -0.34), (34.55, -0.22), (34.95, -0.08), (35.5, 0.0), (DURATION, 0.0)]:
        kf(neck, fr(t), rot=(0, ang, 0))
    for t, ang in [(0.0, 0.0), (34.15, 0.0), (34.3, 0.52), (34.6, 0.38), (35.2, 0.0), (DURATION, 0.0)]:
        kf(jaw, fr(t), rot=(0, ang, 0))
    # papers burst on the neigh
    papers = []
    for i in range(14):
        px = -2.6 + (i * 31) % 52 / 10.0
        py = -1.4 + (i % 4) * 0.45
        pz = 1.05 + (i % 3) * 0.22
        p = box("session_paper%d" % i, Vector(S) + Vector((px, py, pz)), (0.38, 0.28, 0.025), "cream", rot=(0.2 * (i % 3), 0.3 * (i % 2), 0.1 * i), bevel=0.01)
        papers.append((p, Vector(S) + Vector((px, py, pz)), i))
        kf(p, fr(0), loc=Vector((0, 0, -30)), rot=(0.2, 0.3, 0.1))
        kf(p, fr(34.24), loc=Vector((0, 0, -30)), rot=(0.2, 0.3, 0.1))
        kf(p, fr(34.26), loc=Vector(S) + Vector((px, py, pz)), rot=(0.2, 0.3, 0.1))
        for step, dt in enumerate((0.25, 0.55, 0.95, 1.4)):
            ang = math.atan2(px, 2.0) + (i % 3 - 1) * 0.5
            h = 2.4 + (i % 4) * 0.75
            dx = math.cos(ang) * (1.4 + step * 0.9) + (i % 5 - 2) * 0.25
            dz = h * (dt / 0.95) - 2.4 * (dt / 0.95) ** 2
            kf(p, fr(34.26 + dt), loc=Vector(S) + Vector((px + dx, py - 0.4 * step, pz + dz)), rot=(dt * 3.5 * (i % 3 + 1), dt * 2.4, dt * 1.8 * i))
        kf(p, fr(36.65), loc=Vector((0, 0, -30)))
        set_interp(p, "LINEAR")

    # ---------------- finale halo rotation
    halo = fin["halo"]
    kf(halo, fr(0.0), rot=(0, 0, 0))
    kf(halo, fr(44.7), rot=(0, 0, 0))
    kf(halo, fr(49.5), rot=(0, 0.42, 0))
    set_interp(halo, "LINEAR", paths=("rotation_euler",))
    # finale horse subtle head movement
    fneck = fin["horse"]["neck"]
    for t, ang in [(0.0, 0.0), (44.7, -0.04), (46.4, -0.12), (48.2, -0.03), (49.5, -0.07)]:
        kf(fneck, fr(t), rot=(0, ang, 0))

    # ---------------- render / save
    return


def render_or_save(scene):
    import time
    blend_path = os.path.join(ROOT, "incitatus_3d.blend")
    try:
        bpy.ops.file.pack_all()
    except Exception as exc:
        print("Could not pack textures:", exc)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("Saved Blender file:", blend_path)
    except Exception as exc:
        print("Could not save .blend:", exc)

    if not (DO_RENDER or FRAME_LIST):
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    scene.render.use_file_extension = True
    scene.render.image_settings.file_format = IMG_FORMAT
    scene.render.image_settings.color_mode = "RGB"
    if IMG_FORMAT == "JPEG":
        scene.render.image_settings.quality = 85

    if FRAME_LIST:
        for f in FRAME_LIST:
            scene.frame_set(f)
            scene.render.filepath = os.path.join(OUT_DIR, "test_%04d" % f)
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            print("Rendered frame %d in %.1fs" % (f, time.time() - t0))
        return

    if CHUNK is not None and CHUNKS > 1:
        per = (FRAMES + CHUNKS - 1) // CHUNKS
        start = CHUNK * per + 1
        end = min(FRAMES, (CHUNK + 1) * per)
        if start > FRAMES:
            print("Chunk %d has no frames" % CHUNK)
            return
        scene.frame_start = start
        scene.frame_end = end
    scene.render.filepath = os.path.join(OUT_DIR, "frame_")
    print("Rendering frames %d-%d to %s" % (scene.frame_start, scene.frame_end, OUT_DIR))
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print("Rendered %d frames in %.1fs" % (scene.frame_end - scene.frame_start + 1, time.time() - t0))


def main():
    scene, cam, sets = build()
    animate(scene, sets)
    scene.frame_set(1)
    render_or_save(scene)


if __name__ == "__main__":
    main()
