"""A recognizable mirrorless camera with lens, grip, finder and controls."""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phone_probe as base

sc, board_top = base.sc, base.board_top
A, R, RZ = 1.20, .96, .72
T = 2 * RZ
for ob in list(base.root.children):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.data.objects.remove(base.root, do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name.startswith(("Chef knife", "Knife handle rivet")):
        bpy.data.objects.remove(ob, do_unlink=True)

body = base.mat("Charcoal magnesium camera shell", (.13, .15, .16), .46, .27)
black = base.mat("Black camera rubber and lens barrel", (.027, .034, .037), .65)
silver = base.mat("Brushed silver controls", (.47, .51, .52), .32, .70)
glass = base.mat("Deep blue lens glass", (.013, .040, .064), .11, .16)
red = base.mat("Red record indicator", (.68, .028, .020), .22)
root = bpy.data.objects.new("Digital camera - all connected parts", None)
bpy.context.collection.objects.link(root)
root.location = (0, -.05, board_top + RZ)


def box(name, loc, size, material, bevel=.025):
    return base.cube(name, loc, size, material, bevel, root)


def lens_disk(name, y, radius, depth, material):
    ob = base.disk(name, (-.25, y, -.035), radius, depth, material, root, 64)
    ob.rotation_euler.x = math.pi / 2
    return ob


box("Full camera magnesium body", (0, .06, -.035), (2.16, .84, .92), body, .09)
box("Camera lower resting plate", (0, .12, -.57), (1.80, .67, .22), black, .025)
box("Deep textured right hand grip", (.86, -.22, -.08), (.58, .64, 1.03), black, .10)
box("Grip front inset", (.86, -.56, -.14), (.45, .025, .68), body, .012)
box("Viewfinder prism bump", (-.02, .02, .49), (.49, .55, .40), body, .045)
box("Viewfinder front eyebrow", (-.02, -.30, .48), (.55, .10, .22), black, .025)
box("Top silver edge", (-.12, .05, .455), (1.67, .76, .075), silver, .018)
box("Top hot shoe rails", (-.02, .02, .698), (.30, .28, .025), black, .006)

lens_disk("Real circular lens mount", -.43, .49, .12, silver)
lens_disk("Large black lens barrel", -.58, .43, .30, black)
lens_disk("Silver focus ring", -.76, .445, .075, silver)
lens_disk("Ribbed front lens ring", -.82, .42, .11, black)
lens_disk("Dark optical front element", -.89, .32, .018, glass)
lens_disk("Inner optical pupil", -.905, .19, .012, black)
lens_disk("Glass reflection", -.915, .055, .006, silver)

for xx in (-.70, -.49, .52):
    box("Top mode or control dial", (xx, .14, .56), (.17, .18, .12), black, .025)
base.disk("Large shutter release", (.84, -.18, .535), .080, .09, silver, root, 32)
base.disk("Record button", (.60, -.31, .52), .050, .045, red, root, 24)
box("Front focus assist lamp", (-.82, -.375, .18), (.08, .027, .08), silver, .015)
box("Front grip vertical ridge", (1.13, -.48, -.16), (.035, .07, .48), body, .012)
box("Side strap lug", (-1.10, -.08, .30), (.09, .19, .16), silver, .02)

base.camera.data.lens = 38
base.point(base.camera, (0, 0, .72))


def fragment_colors(pts):
    x, y, z = pts.T
    color = np.empty((len(pts), 3), dtype=np.float32)
    color[:] = (.13, .15, .16)
    color[(x > .69) & (y < -.25)] = (.028, .034, .037)
    color[(y < -.44) & ((x + .25) ** 2 + (z + .035) ** 2 < .46 ** 2)] = (.035, .045, .055)
    color[(y < -.72) & ((x + .25) ** 2 + (z + .035) ** 2 < .31 ** 2)] = (.014, .040, .064)
    color[(z > .40) & (x < .65)] = (.40, .44, .44)
    return color


if __name__ == "__main__":
    os.makedirs(base.a.cikti, exist_ok=True)
    for frame in [int(v) for v in base.a.kareler.split(",") if v.strip()]:
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(base.a.cikti, f"kare_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"MARKA digital camera {frame}", flush=True)
