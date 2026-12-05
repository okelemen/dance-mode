"""Recognizable yellow six-wheel dump truck, built from real 3D geometry."""

import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phone_probe as base

sc = base.sc
board_top = base.board_top
A, R, RZ = 1.42, .65, .69
T = 2 * RZ

for ob in list(base.root.children):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.data.objects.remove(base.root, do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name.startswith(("Chef knife", "Knife handle rivet")):
        bpy.data.objects.remove(ob, do_unlink=True)

yellow = base.mat("Dump truck safety yellow", (.92, .52, .035), .35, .14)
edge_yellow = base.mat("Dump bed orange yellow", (.85, .39, .018), .47, .10)
shadow = base.mat("Truck undercarriage steel", (.14, .16, .17), .56, .55)
rubber = base.mat("Deep rubber tires", (.025, .028, .030), .88)
hub = base.mat("Machined steel wheel hubs", (.50, .54, .54), .33, .78)
window = base.mat("Dark truck windows", (.025, .075, .100), .16, .08)
trim = base.mat("Black grille and trim", (.035, .040, .040), .62)
lamp = base.mat("Warm headlamps", (.98, .87, .54), .22)
red = base.mat("Tail lamps", (.55, .025, .012), .23)

root = bpy.data.objects.new("Yellow dump truck - all connected parts", None)
bpy.context.collection.objects.link(root)
root.location = (0, -.05, board_top + RZ)


def box(name, loc, scale, material, bevel=.025):
    return base.cube(name, loc, scale, material, bevel, root)


box("Full-length black truck chassis", (0, 0, -.37), (2.56, .77, .17), shadow, .03)
for yy in (-.34, .34):
    box("Visible steel frame rail", (0, yy, -.43), (2.45, .10, .19), shadow, .018)
box("Yellow cab shell", (-.83, 0, -.03), (1.00, .83, .86), yellow, .09)
box("Sloped front nose", (-1.27, 0, -.23), (.28, .80, .38), yellow, .055)
box("Cab black windshield", (-1.305, 0, .175), (.022, .58, .39), window, .012)
for yy in (-.424, .424):
    box("Cab side window", (-.86, yy, .175), (.53, .015, .34), window, .02)
    box("Cab side window divider", (-.78, yy + (-.011 if yy < 0 else .011), .17),
        (.018, .018, .37), yellow, .003)
    box("Cab door seam", (-.53, yy, -.14), (.025, .01, .42), trim, .002)
    box("Door handle", (-.62, yy + (-.018 if yy < 0 else .018), -.10),
        (.13, .022, .026), trim, .006)
    box("Side mirror on black arm", (-1.19, yy + (-.10 if yy < 0 else .10), .23),
        (.08, .20, .04), trim, .008)
    box("Side mirror", (-1.19, yy + (-.21 if yy < 0 else .21), .24),
        (.13, .035, .15), shadow, .015)
box("Front black grille", (-1.42, 0, -.24), (.022, .53, .25), trim, .008)
for yy in (-.30, .30):
    box("Front headlamp", (-1.43, yy, -.16), (.023, .13, .10), lamp, .01)

# The open box has a real floor, sidewalls and hinged tailgate, not a pasted photo.
box("Dump bed black support", (.47, 0, -.19), (1.79, 1.00, .20), shadow, .035)
box("Dump bed yellow floor", (.49, 0, -.045), (1.80, 1.16, .11), yellow, .035)
for yy in (-.565, .565):
    box("Dump bed tall sidewall", (.49, yy, .21), (1.80, .095, .47), edge_yellow, .025)
    for xx in (-.13, .31, .75, 1.20):
        box("Dump bed reinforcing rib", (xx, yy + (-.051 if yy < 0 else .051), .15),
            (.04, .024, .36), yellow, .004)
box("Dump bed front bulkhead", (-.40, 0, .21), (.10, 1.17, .47), edge_yellow, .015)
box("Dump bed hinged tailgate", (1.37, 0, .20), (.08, 1.17, .48), edge_yellow, .015)
box("Tailgate black latch", (1.414, 0, .04), (.012, .18, .05), trim, .004)
for yy in (-.48, .48):
    box("Tail lamp", (1.42, yy, -.23), (.025, .13, .11), red, .012)

for xx in (-1.01, .28, .96):
    for yy in (-.54, .54):
        tire = base.disk("Deep tread rubber wheel", (xx, yy, -.40), .275, .15, rubber, root, 40)
        tire.rotation_euler.x = math.pi / 2
        ring = base.disk("Wheel steel rim", (xx, yy + (-.081 if yy < 0 else .081), -.40),
                         .128, .018, hub, root, 40)
        ring.rotation_euler.x = math.pi / 2
        center = base.disk("Wheel dark hub", (xx, yy + (-.094 if yy < 0 else .094), -.40),
                           .048, .019, shadow, root, 32)
        center.rotation_euler.x = math.pi / 2

base.camera.data.lens = 35
base.point(base.camera, (0, 0, .73))


def fragment_colors(pts):
    """Yellow shell, black tires and dark steel interior stay identifiable."""
    x, y, z = pts.T
    c = np.empty((len(pts), 3), dtype=np.float32)
    c[:] = (.70, .36, .035)
    c[z < -.29] = (.19, .20, .20)
    c[(x > -.30) & (z > -.07)] = (.89, .45, .025)
    wheel = np.zeros(len(pts), dtype=bool)
    for wx in (-1.04, .28, .95):
        wheel |= ((x - wx) ** 2 + (z + .40) ** 2 < .27 ** 2) & (np.abs(y) > .34)
    c[wheel] = (.035, .038, .04)
    c[(x < -1.05) & (z > .05)] = (.03, .09, .12)
    return c


if __name__ == "__main__":
    os.makedirs(base.a.cikti, exist_ok=True)
    for frame in [int(v) for v in base.a.kareler.split(",") if v.strip()]:
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(base.a.cikti, f"kare_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"MARKA yellow dump truck {frame}", flush=True)
