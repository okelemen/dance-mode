"""CubeCut scene for recognizable modeled objects, rendered on GitHub Actions."""

import argparse
import ast
import json
import math
import os
import importlib
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan as plan_module
from local_fall import local_landing


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--plan", required=True)
ap.add_argument("--cikti", default="cikti")
ap.add_argument("--ornek", type=int, default=6)
ap.add_argument("--yuzde", type=int, default=50)
ap.add_argument("--bas", type=int, default=1)
ap.add_argument("--son", type=int)
ap.add_argument("--adim", type=int, default=1)
ap.add_argument("--kareler")
ap.add_argument("--render", type=int, default=1)
a = ap.parse_args(argv)
P = json.loads(Path(a.plan).read_text(encoding="utf-8"))
assert P["meyve"] in {"yellow-dump-truck", "rubber-duck", "game-controller", "digital-camera", "toy-robot", "twin-bell-alarm-clock"}
model = importlib.import_module({"yellow-dump-truck": "truck_probe",
                                 "rubber-duck": "duck_probe",
                                 "game-controller": "controller_probe",
                                 "digital-camera": "camera_probe",
                                 "toy-robot": "robot_probe",
                                 "twin-bell-alarm-clock": "alarm_probe"}[P["meyve"]])
sc = bpy.context.scene
sc.render.resolution_percentage = a.yuzde
sc.cycles.samples = a.ornek
FPS = P["fps"]
sc.render.fps = FPS
sc.render.fps_base = 1
A, R, RZ = P["sekil"]["A"], P["sekil"]["R"], P["sekil"]["Rz"]
BOARD = model.board_top
CENTER = BOARD + model.T / 2 + 0.006
SHIFT = 1 / FPS


def frame(t):
    return round(t * FPS) + 1


def kf(obj, prop, t):
    obj.keyframe_insert(prop, frame=frame(t))


def curves(action):
    try:
        return list(action.fcurves)
    except Exception:
        return [fc for ly in action.layers for st in ly.strips
                for cb in st.channelbags for fc in cb.fcurves]


def constant(idblock):
    ad = idblock.animation_data
    if ad and ad.action:
        for fc in curves(ad.action):
            for point in fc.keyframe_points:
                point.interpolation = "CONSTANT"


# Keep the phone behind the same frontal camera. Only a cutting knife moves.
for obj in list(bpy.data.objects):
    if obj.name.startswith("Chef knife") or obj.name.startswith("Knife handle rivet"):
        bpy.data.objects.remove(obj, do_unlink=True)

# Materials are copied per phone, so the environment and knife cannot be clipped.
clip_materials = {}
clip_nodes = []
for child in model.root.children:
    if child.type != "MESH":
        continue
    for slot in child.material_slots:
        old = slot.material
        if old not in clip_materials:
            new = old.copy()
            new.name = old.name + "_cuttable_object"
            nt = new.node_tree
            out = nt.nodes.get("Material Output")
            prev = out.inputs["Surface"].links[0].from_socket
            nt.links.remove(out.inputs["Surface"].links[0])
            pos = nt.nodes.new("ShaderNodeTexCoord")
            pos.object = model.root
            xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(pos.outputs["Object"], xyz.inputs[0])
            threshold = nt.nodes.new("ShaderNodeValue")
            threshold.name = "object_cut_x"
            threshold.outputs[0].default_value = -A - 0.2
            less = nt.nodes.new("ShaderNodeMath")
            less.operation = "LESS_THAN"
            nt.links.new(xyz.outputs[0], less.inputs[0])
            nt.links.new(threshold.outputs[0], less.inputs[1])
            transparent = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(less.outputs[0], mix.inputs[0])
            nt.links.new(prev, mix.inputs[1])
            nt.links.new(transparent.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], out.inputs["Surface"])
            clip_materials[old] = new
            clip_nodes.append((nt, threshold))
        slot.material = clip_materials[old]


def clip_at(t, x):
    for nt, node in clip_nodes:
        socket = node.outputs[0]
        socket.default_value = x
        socket.keyframe_insert("default_value", frame=t * FPS + 1)


def mat(name, color=(0.5, 0.5, 0.5), rough=0.46, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1.0)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metallic
    return m, m.node_tree, bs


def hex_color(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,)


# Reuse the previously approved physical chef-knife mesh, without executing
# the avocado scene or importing its materials and hidden geometry.
source = ast.parse(Path(__file__).with_name("sahne.py").read_text(encoding="utf-8"))
knife_def = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "bicak_kur")
scope = {"bpy": bpy, "np": np, "math": math, "sc": sc,
         "malzeme": mat, "hex_renk": hex_color}
exec(compile(ast.Module(body=[knife_def], type_ignores=[]), "sahne.py:knife", "exec"), scope)
knife = scope["bicak_kur"]()
knife.rotation_mode = "XYZ"
knife.rotation_euler = (math.radians(90), 0, math.radians(-105))
OUTSIDE = (7.5, -1.0, 4.5)
knife.location = OUTSIDE
kf(knife, "location", 0)


def knife_pos(x, down):
    return (x + (1.05 + R * 0.5) * math.tan(math.radians(15)), 1.05,
            BOARD + 0.004 if down else CENTER + RZ + .50)


def object_pieces(round_data, round_index):
    """Object-shaped cells release at their cut plane and fall locally."""
    plan_module.validate_cut_sweeps(round_data, FPS)
    caps = [(12, 12, 12), (30, 16, 14), (46, 25, 22), (60, 32, 28),
            (70, 36, 32), (80, 40, 36)]
    capx, capy, capz = caps[round_index]
    gx = min(round_data["cx"] + 1, capx)
    gy = min(round_data["cy"] + 1, capy)
    gz = min(round_data["cz"] + 1, capz)
    xs = -A + (np.arange(gx) + .5) * (2 * A / gx)
    ys = -R + (np.arange(gy) + .5) * (2 * R / gy)
    zs = -RZ + (np.arange(gz) + .5) * (2 * RZ / gz)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    inside = plan_module.icinde(X, Y, Z, P["sekil"])
    pts = np.stack((X[inside], Y[inside], Z[inside]), axis=1)
    k = len(pts)
    rng = np.random.default_rng(16 + round_index)
    hx, hy, hz = A / gx, R / gy, RZ / gz
    colors = model.fragment_colors(pts)
    colors *= rng.uniform(.93, 1.06, (k, 1))

    xcuts = [(c[4], c[2]) for c in round_data["kesimler"] if c[1] == "x"]
    times = np.array([v[0] for v in xcuts])
    planes = np.array([v[1] for v in xcuts])
    right = -A + (np.argwhere(inside)[:, 0] + 1) * (2 * A / gx)
    cut_idx = np.searchsorted(planes, right - 1e-6)
    cell_plane = planes[np.minimum(cut_idx, len(planes) - 1)]
    if np.any(np.abs(cell_plane - right) > 2 * hx + 1e-5):
        raise AssertionError("Fragment release is not at its source cut cell")
    release = times[np.minimum(cut_idx, len(times) - 1)] + rng.uniform(0, .008, k)
    p0 = pts.copy()
    p0[:, 1] -= .05  # The complete object is at y=-.05; fragments start there too.
    p0[:, 2] += CENTER
    target, local_limit = local_landing(
        p0, release, cell_plane,
        BOARD, (hx, hy, hz), (1.68, 1.08), rng)
    rise = target[:, 2] - p0[:, 2]
    print(f"tur {round_index}: max lateral drift {local_limit.max():.3f}; "
          f"upward targets {(rise > hz).mean():.1%}; max rise {rise.max():.3f}", flush=True)
    duration = np.maximum(np.sqrt(2 * np.maximum(p0[:, 2] - target[:, 2], 0) / 30), .12)

    mesh = bpy.data.meshes.new(f"object_pieces_{round_index}")
    mesh.vertices.add(k)
    mesh.vertices.foreach_set("co", p0.ravel().astype(np.float32))
    mesh.update()
    for name, data in (("target", target),):
        attr = mesh.attributes.new(name, "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set("vector", data.ravel().astype(np.float32))
    for name, data in (("release", release + SHIFT), ("duration", duration)):
        attr = mesh.attributes.new(name, "FLOAT", "POINT")
        attr.data.foreach_set("value", data.astype(np.float32))
    tilt = rng.normal(0, .16 if round_index < 3 else .09, (k, 3))
    attr = mesh.attributes.new("tilt", "FLOAT_VECTOR", "POINT")
    attr.data.foreach_set("vector", tilt.ravel().astype(np.float32))
    attr = mesh.attributes.new("piece_color", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.c_[colors, np.ones(k)].ravel().astype(np.float32))
    obj = bpy.data.objects.new(f"object_pieces_{round_index}", mesh)
    sc.collection.objects.link(obj)
    piece_mat, nt, bs = mat(f"Object fragments {round_index}", (.4, .4, .4))
    attr_node = nt.nodes.new("ShaderNodeAttribute")
    attr_node.attribute_type = "INSTANCER"
    attr_node.attribute_name = "piece_color"
    nt.links.new(attr_node.outputs["Color"], bs.inputs["Base Color"])
    group = bpy.data.node_groups.new(f"object_fall_{round_index}", "GeometryNodeTree")
    group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = group.nodes, group.links
    start, end = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    def named(name, dtype="FLOAT"):
        node = N.new("GeometryNodeInputNamedAttribute")
        node.data_type = dtype
        node.inputs["Name"].default_value = name
        return node.outputs["Attribute"]
    def mathnode(op, v1, v2):
        node = N.new("ShaderNodeMath")
        node.operation = op
        L.new(v1, node.inputs[0])
        L.new(v2, node.inputs[1])
        return node.outputs[0]
    time = N.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    rel = named("release")
    delta = mathnode("SUBTRACT", time, rel)
    progress = mathnode("DIVIDE", delta, named("duration"))
    progress.node.use_clamp = True
    eased = mathnode("MULTIPLY", progress, progress)
    before = mathnode("LESS_THAN", time, rel)
    delete = N.new("GeometryNodeDeleteGeometry")
    delete.domain = "POINT"
    L.new(start.outputs["Geometry"], delete.inputs["Geometry"])
    L.new(before, delete.inputs["Selection"])
    pos = N.new("GeometryNodeInputPosition").outputs[0]
    subtract = N.new("ShaderNodeVectorMath")
    subtract.operation = "SUBTRACT"
    L.new(named("target", "FLOAT_VECTOR"), subtract.inputs[0])
    L.new(pos, subtract.inputs[1])
    scale = N.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    L.new(subtract.outputs[0], scale.inputs[0])
    L.new(eased, scale.inputs["Scale"])
    add = N.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    L.new(pos, add.inputs[0])
    L.new(scale.outputs[0], add.inputs[1])
    setpos = N.new("GeometryNodeSetPosition")
    L.new(delete.outputs["Geometry"], setpos.inputs["Geometry"])
    L.new(add.outputs[0], setpos.inputs["Position"])
    cube = N.new("GeometryNodeMeshCube")
    cube.inputs["Size"].default_value = (2 * hx * .94, 2 * hy * .94, 2 * hz * .94)
    setmat = N.new("GeometryNodeSetMaterial")
    setmat.inputs["Material"].default_value = piece_mat
    L.new(cube.outputs["Mesh"], setmat.inputs["Geometry"])
    inst = N.new("GeometryNodeInstanceOnPoints")
    L.new(setpos.outputs["Geometry"], inst.inputs["Points"])
    L.new(setmat.outputs["Geometry"], inst.inputs["Instance"])
    rotate = N.new("ShaderNodeVectorMath")
    rotate.operation = "SCALE"
    L.new(named("tilt", "FLOAT_VECTOR"), rotate.inputs[0])
    L.new(eased, rotate.inputs["Scale"])
    L.new(rotate.outputs[0], inst.inputs["Rotation"])
    L.new(inst.outputs["Instances"], end.inputs["Geometry"])
    mod = obj.modifiers.new("object falling fragments", "NODES")
    mod.node_group = group
    obj.hide_render = True
    obj.keyframe_insert("hide_render", frame=0)
    obj.hide_render = False
    obj.keyframe_insert("hide_render", frame=frame(times[0] - .05))
    obj.hide_render = True
    obj.keyframe_insert("hide_render", frame=frame(round_data["son"]))
    constant(obj)
    print(f"tur {round_index}: {k} object fragments ({gx}x{gy}x{gz})", flush=True)


for idx, r in enumerate(P["turlar"]):
    start, cut_start, cut_end, end = (r[q] for q in ("bas", "kes_bas", "kes_son", "son"))
    clip_at(start, -A - .2)
    for child in model.root.children:
        child.hide_render = False
        kf(child, "hide_render", start)
        child.hide_render = True
        kf(child, "hide_render", cut_end + .03)
        constant(child)
    for dt, dz in ((0, 1.25), (.30, 0), (.42, .12), (.53, 0), (.62, 0)):
        model.root.location = (0, -.05, CENTER + dz)
        kf(model.root, "location", start + dt)
    model.root.location = (0, -.05, CENTER)
    kf(model.root, "location", end - .04)
    knife.location = OUTSIDE
    kf(knife, "location", cut_start - .25)
    vl = r["vuruslar"]
    xstrokes = [(t, pos) for t, axis, pos, _ in vl if axis == "x"]
    for child in model.root.children:
        for cut_t, cut_x in xstrokes:
            # A connected detail disappears when the blade reaches its far edge.
            far_edge = child.location.x + child.dimensions.x / 2
            if cut_x >= far_edge:
                child.hide_render = True
                kf(child, "hide_render", cut_t)
                constant(child)
                break
    score_index = 0
    for stroke_index, (t, axis, position, amount) in enumerate(vl):
        if axis == "x":
            x = position
        else:
            x = [-.70, -.35, 0, .35, .70, .35, 0, -.35][score_index % 8]
            score_index += 1
        f = t * FPS + 1
        if axis == "x":
            prev_x = next((s[0] for s in reversed(vl[:stroke_index]) if s[1] == "x"), None)
            next_x = next((s[0] for s in vl[stroke_index + 1:] if s[1] == "x"), None)
            group = [cut for cut in r["kesimler"]
                     if cut[1] == "x" and t - 2 / FPS - 1e-5 <= cut[4] <= t + 1e-5]
            first_x = group[0][2] if group else x
            # Blade touches the first cut plane, sweeps while in contact,
            # then rises at the last. Every fragment is released at its own
            # crossed plane, at the same time as the clipping threshold.
            if prev_x is None or t - prev_x >= 4 / FPS - 1e-5:
                knife.location = knife_pos(first_x, False)
                knife.keyframe_insert("location", frame=f - 3)
            knife.location = knife_pos(first_x, True)
            knife.keyframe_insert("location", frame=f - 2)
            for cut in group:
                knife.location = knife_pos(cut[2], True)
                knife.keyframe_insert("location", frame=cut[4] * FPS + 1)
                clip_at(cut[4], cut[2])
            if next_x is None or next_x - t >= 4 / FPS - 1e-5:
                knife.location = knife_pos(x, False)
                knife.keyframe_insert("location", frame=f + 2)
        else:
            knife.location = knife_pos(x, False)
            knife.keyframe_insert("location", frame=f - 2)
            knife.location = knife_pos(x, True)
            knife.keyframe_insert("location", frame=f)
            knife.location = knife_pos(x, False)
            knife.keyframe_insert("location", frame=f + 2)
    knife.location = OUTSIDE
    kf(knife, "location", cut_end + .12)
    object_pieces(r, idx)

for nt, _ in clip_nodes:
    constant(nt)

if knife.animation_data and knife.animation_data.action:
    for fc in curves(knife.animation_data.action):
        for key in fc.keyframe_points:
            key.interpolation = "LINEAR"

if a.render:
    os.makedirs(a.cikti, exist_ok=True)
    frames = ([int(v) for v in a.kareler.split(",") if v.strip()] if a.kareler else
              list(range(a.bas, (a.son or P["kare"]) + 1, a.adim)))
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(a.cikti, f"kare_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"KARE {f}/{P['kare']}", flush=True)
else:
    sc.frame_set(901)
    print(f"OBJECT_SCENE_BUILT kind={P['meyve']} objects={len(sc.objects)} frame=901", flush=True)
