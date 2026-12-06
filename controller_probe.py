"""A recognizable full-size game controller, built from cuttable 3D parts."""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phone_probe as base

sc, board_top = base.sc, base.board_top
A, R, RZ = 1.36, .68, .44
T = 2 * RZ
for ob in list(base.root.children):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.data.objects.remove(base.root, do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name.startswith(("Chef knife", "Knife handle rivet")):
        bpy.data.objects.remove(ob, do_unlink=True)

shell = base.mat("Controller graphite shell", (.11, .14, .18), .48)
edge = base.mat("Controller blue-black trim", (.055, .075, .105), .53)
rubber = base.mat("Controller grip rubber", (.035, .042, .050), .79)
silver = base.mat("Controller silver controls", (.52, .56, .58), .29, .52)
blue = base.mat("Face button blue", (.026, .25, .75), .27)
red = base.mat("Face button red", (.75, .025, .045), .27)
green = base.mat("Face button green", (.04, .56, .13), .27)
yellow = base.mat("Face button yellow", (.94, .58, .035), .27)
root = bpy.data.objects.new("Game controller - all connected parts", None)
bpy.context.collection.objects.link(root)
root.location = (0, -.05, board_top + RZ)


def oval(name, loc, radii, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=(0, 0, 0))
    ob = bpy.context.object
    ob.name, ob.parent, ob.location = name, root, loc
    ob.scale = radii
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(material)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


oval("Swept central controller body", (0, .04, -.06), (1.08, .45, .24), shell)
for sign in (-1, 1):
    grip = oval("Ergonomic palm grip", (sign * .99, -.13, -.11), (.39, .50, .33), shell)
    grip.rotation_euler.y = sign * .11
    oval("Rubber grip panel", (sign * 1.08, -.36, -.06), (.21, .19, .22), rubber)
    base.cube("Shoulder bumper", (sign * .91, .47, .015), (.54, .18, .16), edge, .04, root)
    base.cube("Rear trigger", (sign * .95, .57, -.10), (.28, .11, .22), rubber, .04, root)

base.cube("Top bridge", (0, .30, .03), (1.72, .32, .30), shell, .09, root)
for sx in (-.43, .43):
    base.disk("Analog stick recessed ring", (sx, -.10, .18), .205, .05, edge, root)
    base.disk("Analog stick shaft", (sx, -.10, .25), .095, .13, silver, root)
    base.disk("Textured thumb pad", (sx, -.10, .345), .145, .055, rubber, root)
    base.disk("Thumb pad highlight ring", (sx, -.10, .38), .12, .008, silver, root)

base.cube("D-pad horizontal arm", (-.90, .16, .235), (.41, .13, .07), rubber, .018, root)
base.cube("D-pad vertical arm", (-.90, .16, .237), (.13, .40, .07), rubber, .018, root)
for label, x, y, color in (("A", .95, .02, green), ("B", 1.12, .19, red),
                           ("X", .78, .19, blue), ("Y", .95, .36, yellow)):
    base.disk(f"{label} face button", (x, y, .265), .072, .060, color, root, 32)
for sx in (-.16, .16):
    base.disk("Small menu button", (sx, .30, .205), .045, .035, silver, root, 24)
base.disk("Central home button", (0, .08, .27), .095, .055, silver, root, 40)

base.camera.data.lens = 37
base.point(base.camera, (0, 0, .52))


def fragment_colors(pts):
    x, y, z = pts.T
    color = np.empty((len(pts), 3), dtype=np.float32)
    color[:] = (.11, .14, .18)
    color[(np.abs(x) > .87) & (y < -.25)] = (.035, .042, .050)
    color[(z > .19) & (np.abs(x) < .56)] = (.33, .36, .37)
    color[(z > .20) & (x > .76) & (y > .0)] = (.12, .28, .43)
    color[(z > .20) & (x < -.70) & (y > .0)] = (.035, .042, .050)
    return color


if __name__ == "__main__":
    os.makedirs(base.a.cikti, exist_ok=True)
    for frame in [int(v) for v in base.a.kareler.split(",") if v.strip()]:
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(base.a.cikti, f"kare_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"MARKA game controller {frame}", flush=True)
