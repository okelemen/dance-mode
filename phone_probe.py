"""Geometric iPhone 16 Pro object check for the CubeCut board scene.

This file renders only on GitHub Actions. No photographs or image textures.
"""

import argparse
import math
import os
import sys

import bpy
from mathutils import Vector


args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--cikti", default="cikti")
ap.add_argument("--ornek", type=int, default=6)
ap.add_argument("--kareler", default="1,2")
a, _unused = ap.parse_known_args(args)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = a.ornek
sc.cycles.use_denoising = True
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.render.resolution_percentage = 50
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "AgX"
sc.world.color = (0.025, 0.035, 0.040)


def mat(name, color, rough=0.45, metal=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1.0)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    return m


steel = mat("Natural titanium frame", (0.45, 0.44, 0.41), 0.32, 0.78)
glass_back = mat("Matte warm gray back glass", (0.52, 0.50, 0.46), 0.42, 0.12)
screen = mat("Dark OLED display", (0.013, 0.022, 0.040), 0.11, 0.10)
black = mat("Camera black glass", (0.009, 0.012, 0.018), 0.08, 0.22)
ring = mat("Camera machined titanium", (0.62, 0.60, 0.55), 0.22, 0.86)
iris = mat("Lens iris", (0.026, 0.045, 0.075), 0.12, 0.36)
flash = mat("Flash", (0.95, 0.84, 0.57), 0.18, 0.0)
logo = mat("Apple logo in back glass", (0.23, 0.22, 0.20), 0.22, 0.55)
wood = mat("Warm cutting board", (0.40, 0.22, 0.10), 0.63)
counter = mat("Dark charcoal stone", (0.035, 0.045, 0.045), 0.68)
wall = mat("Graphite wall", (0.038, 0.055, 0.060), 0.73)
knife_wood = mat("Knife walnut handle", (0.12, 0.055, 0.027), 0.36)


def rounded_prism(name, length, width, height, radius, material, parent=None,
                  location=(0, 0, 0), segments=8):
    """A rounded phone outline extruded to real thickness, with a small edge bevel."""
    x = length / 2 - radius
    y = width / 2 - radius
    corners = [(x, -y, -90), (x, y, 0), (-x, y, 90), (-x, -y, 180)]
    outline = []
    for cx, cy, start in corners:
        for j in range(segments + 1):
            angle = math.radians(start + 90 * j / segments)
            outline.append((cx + radius * math.cos(angle),
                            cy + radius * math.sin(angle)))
    n = len(outline)
    verts = [(px, py, z) for z in (-height / 2, height / 2)
             for px, py in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    ob.location = location
    ob.data.materials.append(material)
    bevel = ob.modifiers.new("Fine edge radius", "BEVEL")
    bevel.width = min(0.007, height * 0.2)
    bevel.segments = 3
    ob.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return ob


def cube(name, loc, scale, material, bevel=0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    ob = bpy.context.object
    ob.name = name
    ob.parent = parent
    ob.location = loc
    ob.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(material)
    if bevel:
        md = ob.modifiers.new("Soft real edges", "BEVEL")
        md.width = bevel
        md.segments = 3
        ob.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return ob


def disk(name, loc, radius, depth, material, parent=None, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
                                        depth=depth, location=(0, 0, 0))
    ob = bpy.context.object
    ob.name = name
    ob.parent = parent
    ob.location = loc
    ob.data.materials.append(material)
    return ob


cube("Dark stone counter", (0, 0, -0.04), (9, 5.8, 0.10), counter, 0.015)
cube("Warm maple cutting board", (0, 0, 0.05), (3.70, 2.48, 0.18), wood, 0.06)
board_top = 0.14
cube("Wall", (0, 1.76, 2.5), (9, 0.15, 5.0), wall)

# Apple iPhone 16 Pro: 149.6 x 71.5 x 8.25 mm, scaled uniformly to 2.22 units.
L = 2.22
W = L * 71.5 / 149.6
T = L * 8.25 / 149.6
root = bpy.data.objects.new("Apple iPhone 16 Pro - all connected parts", None)
bpy.context.collection.objects.link(root)
root.location = (0, -0.05, board_top + T / 2 + 0.006)

rounded_prism("Natural titanium unibody", L, W, T, 0.145, steel, root)
rounded_prism("Matte back glass", L - 0.028, W - 0.028, 0.008,
              0.133, glass_back, root, (0, 0, T / 2 + 0.003))
rounded_prism("Black front bezel", L - 0.022, W - 0.022, 0.008,
              0.135, black, root, (0, 0, -T / 2 - 0.003))
rounded_prism("OLED screen", L - 0.068, W - 0.068, 0.003,
              0.112, screen, root, (0, 0, -T / 2 - 0.008))
rounded_prism("Dynamic Island", 0.28, 0.075, 0.003, 0.036, black,
              root, (-L / 2 + 0.19, 0, -T / 2 - 0.011))

# A physical camera plateau and three separate circular glass lenses.
cx, cy = -L / 2 + 0.32, W / 2 - 0.31
rounded_prism("Raised square rear camera island", 0.46, 0.46, 0.045,
              0.075, steel, root, (cx, cy, T / 2 + 0.031))
for i, (dx, dy) in enumerate(((-0.12, 0.115), (0.115, 0.115), (-0.12, -0.115)), 1):
    x, y = cx + dx, cy + dy
    disk(f"Camera {i} outer titanium ring", (x, y, T / 2 + 0.063),
         0.094, 0.016, ring, root)
    disk(f"Camera {i} black glass", (x, y, T / 2 + 0.073),
         0.072, 0.006, black, root)
    disk(f"Camera {i} inner optic", (x, y, T / 2 + 0.078),
         0.040, 0.005, iris, root)
    disk(f"Camera {i} reflection", (x - 0.015, y + 0.015, T / 2 + 0.081),
         0.011, 0.002, ring, root)
disk("LED flash", (cx + 0.105, cy - 0.09, T / 2 + 0.056),
     0.036, 0.009, flash, root)
disk("LiDAR sensor", (cx + 0.11, cy - 0.18, T / 2 + 0.057),
     0.020, 0.005, black, root)

# A raised, bitten-apple silhouette made from mesh, not a photo decal.
outline = [(-0.50, 0.48), (-0.68, 0.31), (-0.75, 0.08), (-0.70, -0.31),
           (-0.53, -0.63), (-0.27, -0.75), (0.0, -0.67), (0.29, -0.76),
           (0.54, -0.61), (0.72, -0.23), (0.65, -0.04), (0.40, 0.08),
           (0.69, 0.22), (0.57, 0.48), (0.26, 0.66), (0.0, 0.55),
           (-0.29, 0.68)]
smooth_outline = []
for i in range(len(outline)):
    p0 = outline[(i - 1) % len(outline)]
    p1 = outline[i]
    p2 = outline[(i + 1) % len(outline)]
    p3 = outline[(i + 2) % len(outline)]
    for j in range(8):
        t = j / 8
        def catmull(k):
            return 0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                          + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t
                          + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t * t * t)
        smooth_outline.append((catmull(0), catmull(1)))
verts = [(px * 0.20, py * 0.20, 0) for px, py in smooth_outline]
mesh = bpy.data.meshes.new("Bitten Apple logo mesh")
mesh.from_pydata(verts, [], [tuple(range(len(verts)))])
mesh.update()
ob = bpy.data.objects.new("Apple back logo", mesh)
bpy.context.collection.objects.link(ob)
ob.parent = root
ob.location = (0.13, -0.02, T / 2 + 0.009)
ob.data.materials.append(logo)
leaf = rounded_prism("Apple logo leaf", 0.11, 0.042, 0.002,
                     0.019, logo, root, (0.16, 0.13, T / 2 + 0.010))
leaf.rotation_euler.z = math.radians(30)

# Metal buttons and the Camera Control ridge are real geometry.
cube("Action button", (-0.68, -W / 2 - 0.006, 0.002),
     (0.12, 0.014, 0.024), steel, 0.006, root)
cube("Volume up", (-0.43, -W / 2 - 0.006, 0.002),
     (0.13, 0.014, 0.024), steel, 0.006, root)
cube("Volume down", (-0.24, -W / 2 - 0.006, 0.002),
     (0.13, 0.014, 0.024), steel, 0.006, root)
cube("Side button", (0.40, W / 2 + 0.006, 0.002),
     (0.22, 0.014, 0.024), steel, 0.006, root)
cube("Camera Control", (0.77, W / 2 + 0.006, 0.002),
     (0.17, 0.014, 0.024), black, 0.005, root)

# Chef knife rests behind the phone, so its handle never crosses the object.
blade = cube("Chef knife steel blade", (-0.24, 0.84, 0.17),
             (1.78, 0.35, 0.04), ring, 0.025)
handle = cube("Chef knife walnut handle", (0.99, 0.84, 0.20),
              (0.68, 0.15, 0.11), knife_wood, 0.055)
for rivet_x in (0.80, 1.04, 1.26):
    disk("Knife handle rivet", (rivet_x, 0.84, 0.26), 0.018, 0.004, ring)


def point(ob, p):
    ob.rotation_euler = (Vector(p) - ob.location).to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.camera_add(location=(0, -5.7, 5.2))
camera = bpy.context.object
camera.name = "Fixed front camera"
point(camera, (0, 0.0, 0.58))
camera.data.lens = 35
sc.camera = camera

for name, position, power, size in (
    ("Warm large key", (-3.0, -3.2, 5.5), 680, 3.0),
    ("Cool steel fill", (2.7, 0.2, 4.7), 280, 2.4),
):
    bpy.ops.object.light_add(type="AREA", location=position)
    light = bpy.context.object
    light.name = name
    light.data.energy = power
    light.data.shape = "DISK"
    light.data.size = size
    point(light, (0, 0, 0.15))

if __name__ == "__main__":
    os.makedirs(a.cikti, exist_ok=True)
    frames = [int(x) for x in a.kareler.split(",") if x.strip()]
    for idx, frame in enumerate(frames):
        if idx % 2 == 0:
            root.rotation_euler = (0, 0, math.radians(9))
            root.location.z = board_top + T / 2 + 0.006
        else:
            root.rotation_euler = (math.pi, 0, math.radians(9))
            root.location.z = board_top + T / 2 + 0.085
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(a.cikti, f"kare_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"MARKA iPhone 16 Pro probe frame {frame}", flush=True)
