"""Recognizable rubber duck with real 3D beak, eyes, wings and tail."""

import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phone_probe as base

sc = base.sc
board_top = base.board_top
A, R, RZ = 1.20, .70, .78
T = 2 * RZ

for ob in list(base.root.children):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.data.objects.remove(base.root, do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name.startswith(("Chef knife", "Knife handle rivet")):
        bpy.data.objects.remove(ob, do_unlink=True)

yellow = base.mat("Rubber duck yellow", (.95, .68, .035), .55)
wing_yellow = base.mat("Rubber duck wing yellow", (.91, .56, .018), .58)
orange = base.mat("Orange rubber beak", (.96, .31, .018), .53)
black = base.mat("Black duck eyes", (.008, .012, .018), .18)
white = base.mat("Eye highlights", (.95, .94, .83), .2)
root = bpy.data.objects.new("Rubber duck - all connected parts", None)
bpy.context.collection.objects.link(root)
root.location = (0, -.05, board_top + RZ)


def ellipsoid(name, loc, radii, material, segments=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=20, location=(0, 0, 0))
    ob = bpy.context.object
    ob.name = name
    ob.parent = root
    ob.location = loc
    ob.scale = radii
    ob.data.materials.append(material)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for polygon in ob.data.polygons:
        polygon.use_smooth = True
    return ob


ellipsoid("Single rounded duck body", (.12, 0, -.22), (1.04, .61, .54), yellow)
ellipsoid("Duck neck", (-.44, 0, .02), (.32, .37, .40), yellow)
ellipsoid("Rounded duck head", (-.49, 0, .36), (.41, .40, .42), yellow)
ellipsoid("Broad upper orange beak", (-1.03, 0, .22), (.36, .24, .11), orange)
ellipsoid("Thin lower orange bill", (-.99, 0, .12), (.27, .19, .045), orange)
for side in (-1, 1):
    ellipsoid("Raised molded wing", (.20, side * .49, -.04), (.57, .13, .23), wing_yellow)
    ellipsoid("Glossy black duck eye", (-.66, side * .35, .51), (.055, .025, .064), black, 24)
    ellipsoid("Eye white glint", (-.678, side * .375, .53), (.014, .008, .019), white, 16)
tail = ellipsoid("Upturned rubber tail", (.91, 0, .05), (.29, .23, .40), yellow)
tail.rotation_euler.y = -.35

base.camera.data.lens = 37
base.point(base.camera, (0, 0, .72))


def fragment_colors(pts):
    x, y, z = pts.T
    colors = np.empty((len(pts), 3), dtype=np.float32)
    colors[:] = (.93, .61, .026)
    colors[(x < -.82) & (z > .11) & (z < .34)] = (.94, .29, .018)
    colors[(x < -.60) & (abs(y) > .30) & (z > .42)] = (.025, .028, .028)
    colors[(abs(y) > .43) & (x > -.42) & (x < .70)] = (.89, .54, .018)
    return colors


if __name__ == "__main__":
    os.makedirs(base.a.cikti, exist_ok=True)
    for frame in [int(v) for v in base.a.kareler.split(",") if v.strip()]:
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(base.a.cikti, f"kare_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"MARKA rubber duck {frame}", flush=True)
