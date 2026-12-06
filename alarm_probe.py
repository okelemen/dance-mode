"""A cuttable twin-bell alarm clock with a legible face and metal bells."""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phone_probe as base

sc, board_top = base.sc, base.board_top
A, R, RZ = 1.04, .56, .82
T = 2 * RZ
for ob in list(base.root.children):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.data.objects.remove(base.root, do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name.startswith(("Chef knife", "Knife handle rivet")):
        bpy.data.objects.remove(ob, do_unlink=True)

red = base.mat("Alarm clock red enamel", (.73, .055, .045), .38, .15)
cream = base.mat("Alarm clock ivory face", (.86, .82, .69), .58)
black = base.mat("Alarm clock black hands", (.023, .027, .030), .39)
metal = base.mat("Alarm clock chrome bells", (.60, .63, .60), .25, .72)
gold = base.mat("Alarm clock gold index", (.65, .42, .12), .34, .55)
root = bpy.data.objects.new("Twin bell alarm clock - all connected parts", None)
bpy.context.collection.objects.link(root)
root.location = (0, -.05, board_top + RZ + .006)

def cylinder(name, loc, radius, depth, material, vertices=64):
    ob = base.disk(name, loc, radius, depth, material, root, vertices)
    ob.rotation_euler.x = math.pi / 2
    return ob

def box(name, loc, size, material, bevel=.02):
    return base.cube(name, loc, size, material, bevel, root)

cylinder("Solid circular alarm clock housing", (0, .04, -.09), .66, .44, red)
cylinder("Chrome outer bezel", (0, -.205, -.09), .615, .05, metal)
cylinder("Warm ivory clock dial", (0, -.239, -.09), .56, .02, cream)
for n in range(12):
    a = n * math.tau / 12
    x, z = .47 * math.sin(a), -.09 + .47 * math.cos(a)
    mark = box("Raised clock hour index", (x, -.258, z), (.035, .012, .073), gold, .005)
    mark.rotation_euler.y = a
box("Black minute hand", (.115, -.282, .055), (.035, .018, .35), black, .006).rotation_euler.y = .66
box("Black hour hand", (-.095, -.29, -.12), (.23, .018, .04), black, .006).rotation_euler.y = -.32
cylinder("Clock hand center pivot", (0, -.302, -.09), .055, .02, gold, 32)
for sign in (-1, 1):
    x = sign * .46
    box("Bell support post", (x, .05, .58), (.09, .10, .34), metal, .012)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=(0, 0, 0))
    bell = bpy.context.object
    bell.name, bell.parent, bell.location = "Real rounded alarm bell", root, (x, .04, .65)
    bell.scale = (.28, .23, .18)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bell.data.materials.append(metal)
    for poly in bell.data.polygons:
        poly.use_smooth = True
    cylinder("Bell top cap", (x, .04, .80), .07, .045, gold, 32)
    leg = box("Angled clock foot", (sign * .47, .07, -.71), (.16, .35, .22), metal, .025)
    leg.rotation_euler.y = sign * .22
box("Top carry handle", (0, .05, .77), (.48, .10, .075), metal, .028)
for x in (-.23, .23):
    box("Handle upright", (x, .05, .69), (.07, .10, .17), metal, .02)
box("Clock rear winding key", (.24, .31, -.20), (.13, .08, .18), metal, .02)

base.camera.data.lens = 37
base.point(base.camera, (0, 0, .70))

def fragment_colors(pts):
    x, y, z = pts.T
    c = np.empty((len(pts), 3), dtype=np.float32)
    c[:] = (.73, .055, .045)
    c[(y < -.19) & ((x / .57) ** 2 + ((z + .09) / .57) ** 2 < 1)] = (.86, .82, .69)
    c[(z > .49) & (np.abs(x) > .16)] = (.60, .63, .60)
    c[(z < -.62)] = (.60, .63, .60)
    c[(y < -.26) & (np.abs(x) < .20) & (np.abs(z + .09) < .18)] = (.65, .42, .12)
    return c

if __name__ == "__main__":
    os.makedirs(base.a.cikti, exist_ok=True)
    for frame in [int(v) for v in base.a.kareler.split(",") if v.strip()]:
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(base.a.cikti, f"kare_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"MARKA twin bell alarm {frame}", flush=True)
