"""A cuttable toy robot with a head, face, chest, joints, hands and feet."""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phone_probe as base

sc, board_top = base.sc, base.board_top
A, R, RZ = 1.28, .58, .80
T = 2 * RZ
for ob in list(base.root.children):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.data.objects.remove(base.root, do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name.startswith(("Chef knife", "Knife handle rivet")):
        bpy.data.objects.remove(ob, do_unlink=True)

teal = base.mat("Toy robot teal enamel", (.025, .39, .48), .35, .28)
ivory = base.mat("Toy robot warm ivory face", (.72, .76, .71), .52, .12)
dark = base.mat("Robot dark joint and screen", (.025, .045, .057), .45, .18)
steel = base.mat("Robot brushed steel joints", (.49, .53, .53), .29, .62)
cyan = base.mat("Robot glowing cyan eyes", (.13, .84, .91), .25, .08)
orange = base.mat("Robot orange chest lamp", (.93, .34, .045), .28)
root = bpy.data.objects.new("Toy robot - all connected parts", None)
bpy.context.collection.objects.link(root)
root.location = (0, -.05, board_top + RZ + .006)

def box(name, loc, size, material, bevel=.03):
    return base.cube(name, loc, size, material, bevel, root)

def front_disc(name, loc, radius, depth, material):
    ob = base.disk(name, loc, radius, depth, material, root, 36)
    ob.rotation_euler.x = math.pi / 2
    return ob

box("Robot main torso", (0, .03, -.13), (1.02, .76, .65), teal, .10)
box("Robot lower waist", (0, .04, -.48), (.71, .60, .15), dark, .035)
box("Robot neck", (0, .02, .24), (.24, .26, .21), steel, .035)
box("Robot square head", (0, -.02, .46), (.88, .66, .47), ivory, .09)
box("Robot dark face panel", (0, -.36, .47), (.72, .035, .31), dark, .035)
for x in (-.21, .21):
    front_disc("Bright robot eye", (x, -.39, .50), .085, .018, cyan)
box("Robot mouth grille", (0, -.393, .365), (.26, .018, .03), steel, .008)
for x in (-.35, .35):
    front_disc("Robot ear bolt", (x, -.02, .47), .075, .055, steel)
box("Antenna shaft", (0, -.01, .75), (.055, .055, .13), steel, .012)
ball = base.disk("Antenna tip", (0, -.01, .80), .07, .06, orange, root, 24)

box("Robot chest inset", (0, -.39, -.08), (.68, .035, .39), dark, .028)
for x, color in ((-.21, cyan), (0, orange), (.21, cyan)):
    front_disc("Robot chest indicator", (x, -.421, -.04), .065, .02, color)
box("Robot chest lower slots", (0, -.422, -.20), (.47, .014, .035), steel, .006)
for sign in (-1, 1):
    x = sign * .78
    front_disc("Round shoulder hinge", (sign * .56, -.02, .04), .15, .14, steel)
    box("Articulated robot forearm", (x, -.02, -.11), (.30, .43, .49), teal, .07)
    front_disc("Round elbow joint", (x, -.26, -.18), .10, .08, steel)
    box("Robot mitten hand", (x, -.04, -.41), (.28, .41, .18), ivory, .06)
    lx = sign * .28
    box("Robot leg", (lx, .03, -.62), (.27, .41, .29), teal, .05)
    box("Robot planted foot", (lx, -.14, -.75), (.39, .62, .10), dark, .035)

base.camera.data.lens = 36
base.point(base.camera, (0, 0, .70))

def fragment_colors(pts):
    x, y, z = pts.T
    c = np.empty((len(pts), 3), dtype=np.float32)
    c[:] = (.025, .39, .48)
    c[(z > .23) & (np.abs(x) < .48)] = (.72, .76, .71)
    c[(z > .32) & (y < -.31)] = (.025, .045, .057)
    c[(z > .44) & (y < -.35) & (np.abs(x) < .31)] = (.13, .84, .91)
    c[(z > .73) & (np.abs(x) < .10)] = (.93, .34, .045)
    c[(np.abs(x) > .68) & (z < -.32)] = (.72, .76, .71)
    c[(z < -.66)] = (.025, .045, .057)
    c[(np.abs(x) < .35) & (z < -.48) & (z > -.72)] = (.49, .53, .53)
    return c

if __name__ == "__main__":
    os.makedirs(base.a.cikti, exist_ok=True)
    for frame in [int(v) for v in base.a.kareler.split(",") if v.strip()]:
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(base.a.cikti, f"kare_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"MARKA toy robot {frame}", flush=True)
