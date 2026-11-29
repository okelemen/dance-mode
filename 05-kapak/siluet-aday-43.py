"""HT43 kapak siluet adaylari (REF-095: TEK dev siyah figur, T kollar + bir diz yukari, kalin acik kontur; arkada sari panoda gri hayalet).
TALIMATLAR §8 harmanlama (36-42 gibi): bu videonun onayli 24 duvar maskesi (varlik-43s1/poz), duvar sirasiyla. Tek figur gosterilir.
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

KOK = os.path.dirname(os.path.abspath(__file__))
CIK = os.path.join(KOK, "kapak-taslak", "43")
TP = os.path.join(KOK, "..", "03-motor", "tetris-pvp")
TUR = {1: "R1", 2: "R2", 3: "MIRROR", 4: "FINAL"}
d = json.load(open(os.path.join(KOK, "..", "bolumler", "tetris-mode-43.json"), encoding="utf-8"))["duvarlar"]
S, HC, C = 300, 330, 6
sayfa = Image.new("RGB", (C * S, ((len(d) + C - 1) // C) * HC), "white")
dr = ImageDraw.Draw(sayfa)
f1 = ImageFont.truetype("arialbd.ttf", 22); f2 = ImageFont.truetype("arial.ttf", 14)
with open(os.path.join(CIK, "siluet-aday.txt"), "w", encoding="utf-8") as t:
    for k, w in enumerate(d):
        ad = w["p1"]
        im = Image.open(os.path.join(TP, "varlik-43s1", "poz", ad + ".png")).convert("RGBA"); im = im.crop(im.getbbox())
        im.thumbnail((S - 24, HC - 80))
        bg = Image.new("RGBA", im.size, (255, 226, 40, 255)); bg.alpha_composite(im)
        x, y = (k % C) * S, (k // C) * HC
        sayfa.paste(bg.convert("RGB"), (x + (S - im.width) // 2, y + 36))
        etk = TUR[w["tur"]] + (" BOSS" if w["boss"] else "") + (" OUT" if w["out"]["p1"] else "")
        dr.text((x + 8, y + 6), "%d  duvar %d · %s" % (k + 1, k + 1, etk), fill="black", font=f1)
        dr.text((x + 8, y + HC - 34), ad[:40], fill="black", font=f2)
        t.write("%d\t%s\t%s\n" % (k + 1, ad, etk))
sayfa.save(os.path.join(CIK, "siluet-aday.jpg"), quality=88)
print("ok", sayfa.size)
