"""KESIM SAYACI - zaman plani.

Tek dogruluk kaynagi: Blender sahnesi (sahne.py), yazi katmani (hud.py) ve ses (ses.py)
hepsi bu dosyanin urettigi plan JSON'unu okur. Kup sayilari burada geometriden hesaplanir.

Kullanim: python plan.py --meyve avokado --cikti plan-avokado.json
"""
import argparse
import json
import math

import numpy as np

FPS = 30
SURE = 60.0  # kullanici: 1 dakikalik video

# Meyve sekli: x ekseni boyunca yatan donel govde. r(xn) = Rmax * f(xn)/fmax
MEYVELER = {
    "avokado": {
        "A": 1.15,      # yarim boy (x)
        "R": 0.78,      # en genis yaricap
        "boyun": 0.55,  # dar uc / genis uc orani
        "cekirdek": {"x": 0.28, "r": 0.40},  # x: A'ya oranla merkez, r: R'ye oranla yaricap
    },
    "iphone": {
        "tip": "rounded_phone",
        "A": 1.11,
        "R": 1.11 * 71.5 / 149.6,
        "Rz": 1.11 * 8.25 / 149.6,
        "corner": 0.145,
    },
    "yellow-dump-truck": {"tip": "dump_truck", "A": 1.42, "R": 0.65, "Rz": 0.69},
    "rubber-duck": {"tip": "rubber_duck", "A": 1.20, "R": 0.70, "Rz": 0.78},
    "game-controller": {"tip": "game_controller", "A": 1.36, "R": 0.68, "Rz": 0.44},
    "digital-camera": {"tip": "digital_camera", "A": 1.20, "R": 0.96, "Rz": 0.72},
    "toy-robot": {"tip": "toy_robot", "A": 1.28, "R": 0.58, "Rz": 0.80},
    "twin-bell-alarm-clock": {"tip": "twin_bell_alarm", "A": 1.04, "R": 0.56, "Rz": 0.82},
}

# Turlar: (kesim sayisi, kesim suresi sn). Acilis 0.4 sn + sonuc 1.3 sn eklenir -> toplam 60 sn
TURLAR = [(10, 3.4), (50, 7.4), (100, 8.2), (240, 8.3), (500, 8.8), (1000, 13.7)]  # 6 tur, 60 sn  # REF-080: 6 tur 10 -> 1000
ACILIS = 0.7  # yeni meyve yukaridan duser + seker
SONUC = 1.0
CIZGI_PAY = 0.6  # tur suresinin ilk %60'i kabukta cizgiler (z, y); son %40 soldan saga supurme (x)
US = 0.7  # kesim hizlanma ussu (<1 = hizlanir)
VURUS_ARA = 0.1  # gorunur bicak vuruslari arasi en az sure (sn)


def profil(xn, boyun):
    xn = np.clip(xn, -1.0, 1.0)
    s = (xn + 1.0) / 2.0
    return np.sqrt(np.maximum(0.0, 1.0 - xn * xn)) * (boyun + (1.0 - boyun) * s)


def fmax(boyun):
    xs = np.linspace(-1, 1, 20001)
    return float(profil(xs, boyun).max())


def icinde(x, y, z, m):
    """Meyvenin merkezine gore (x,y,z) noktasi govdenin icinde mi."""
    if m.get("tip") == "toy_robot":
        torso = (np.abs(x) <= .51) & (np.abs(y) <= .39) & (-.46 <= z) & (z <= .20)
        head = (np.abs(x) <= .44) & (np.abs(y) <= .35) & (.22 <= z) & (z <= .70)
        face = (np.abs(x) <= .37) & (-.42 <= y) & (y <= -.33) & (.31 <= z) & (z <= .63)
        neck = (np.abs(x) <= .12) & (np.abs(y) <= .13) & (.18 <= z) & (z <= .37)
        arms = (.61 <= np.abs(x)) & (np.abs(x) <= .94) & (np.abs(y) <= .25) & (-.51 <= z) & (z <= .15)
        legs = (.15 <= np.abs(x)) & (np.abs(x) <= .44) & (np.abs(y) <= .24) & (-.80 <= z) & (z <= -.45)
        antenna = (np.abs(x) <= .08) & (np.abs(y) <= .08) & (.69 <= z) & (z <= .80)
        return torso | head | face | neck | arms | legs | antenna
    if m.get("tip") == "twin_bell_alarm":
        case = (x * x + (z + .09) ** 2 <= .67 ** 2) & (np.abs(y) <= .28)
        bells = np.zeros_like(x, dtype=bool)
        for sx in (-.46, .46):
            bells |= ((x - sx) / .29) ** 2 + ((y - .04) / .24) ** 2 + ((z - .65) / .20) ** 2 <= 1
        feet = (.36 <= np.abs(x)) & (np.abs(x) <= .57) & (np.abs(y) <= .25) & (-.82 <= z) & (z <= -.59)
        handle = (np.abs(x) <= .27) & (np.abs(y) <= .10) & (.65 <= z) & (z <= .82)
        return case | bells | feet | handle
    if m.get("tip") == "game_controller":
        center = (np.abs(x) <= .88) & (np.abs(y) <= .43) & (np.abs(z) <= .24)
        grips = np.zeros_like(x, dtype=bool)
        for sign in (-1, 1):
            grips |= (((x - sign * .97) / .39) ** 2 +
                      ((y + .15) / .52) ** 2 + ((z + .06) / .36) ** 2 <= 1)
        shoulder = (np.abs(x) <= 1.04) & (.22 <= y) & (y <= .55) & (np.abs(z) <= .19)
        sticks = np.zeros_like(x, dtype=bool)
        for sx in (-.42, .42):
            sticks |= ((x - sx) ** 2 + (y + .10) ** 2 <= .20 ** 2) & (.17 <= z) & (z <= .43)
        return center | grips | shoulder | sticks
    if m.get("tip") == "digital_camera":
        body = (np.abs(x) <= 1.12) & (np.abs(y) <= .43) & (np.abs(z) <= .47)
        grip = (.69 <= x) & (x <= 1.20) & (-.56 <= y) & (y <= .35) & (np.abs(z) <= .57)
        lens = ((x + .24) ** 2 + (z + .02) ** 2 <= .45 ** 2) & (-.94 <= y) & (y <= -.40)
        finder = (-.22 <= x) & (x <= .22) & (np.abs(y) <= .24) & (.43 <= z) & (z <= .72)
        return body | grip | lens | finder
    if m.get("tip") == "dump_truck":
        cab = (-1.30 <= x) & (x <= -0.34) & (np.abs(y) <= .43) & (-.33 <= z) & (z <= .47)
        hood = (-1.42 <= x) & (x <= -1.05) & (np.abs(y) <= .43) & (-.33 <= z) & (z <= .05)
        bed = (-.26 <= x) & (x <= 1.36) & (np.abs(y) <= .61) & (-.02 <= z) & (z <= .45)
        frame = (-1.28 <= x) & (x <= 1.30) & (np.abs(y) <= .47) & (-.46 <= z) & (z <= -.30)
        tires = np.zeros_like(x, dtype=bool)
        for wx in (-1.04, .28, .95):
            tires |= (((x - wx) ** 2 + (z + .40) ** 2 <= .28 ** 2) &
                      (np.abs(y) >= .36) & (np.abs(y) <= .65))
        return cab | hood | bed | frame | tires
    if m.get("tip") == "rubber_duck":
        body = ((x - .12) / 1.04) ** 2 + (y / .61) ** 2 + ((z + .22) / .54) ** 2 <= 1
        head = ((x + .47) / .41) ** 2 + (y / .40) ** 2 + ((z - .33) / .43) ** 2 <= 1
        beak = (-1.20 <= x) & (x <= -.82) & (np.abs(y) <= .25) & (.12 <= z) & (z <= .34)
        tail = ((.72 <= x) & (x <= 1.14) &
                (np.abs(y) <= .32 * (1.15 - x) / .43) &
                (-.18 <= z) & (z <= .48))
        wings = ((x - .20) / .62) ** 2 + ((np.abs(y) - .47) / .22) ** 2 + ((z + .02) / .24) ** 2 <= 1
        return body | head | beak | tail | wings
    if m.get("tip") == "rounded_phone":
        r = m["corner"]
        dx = np.maximum(np.abs(x) - (m["A"] - r), 0)
        dy = np.maximum(np.abs(y) - (m["R"] - r), 0)
        return ((dx * dx + dy * dy <= r * r) &
                (np.abs(x) <= m["A"]) &
                (np.abs(y) <= m["R"]) &
                (np.abs(z) <= m["Rz"]))
    fm = fmax(m["boyun"])
    xn = x / m["A"]
    rr = m["R"] * profil(xn, m["boyun"]) / fm
    return (np.abs(xn) <= 1.0) & (y * y + z * z <= rr * rr)


def eksen_bol(n):
    cx = math.ceil(n / 3)
    cy = math.ceil((n - cx) / 2)
    cz = n - cx - cy
    return cx, cy, cz


def eksen_bol_phone(n, m):
    """Cut distances follow the real width/length/thickness of the phone."""
    proportions = np.array([m["A"], m["R"], m["Rz"]], dtype=float)
    ideal = proportions / proportions.sum() * n
    cuts = np.maximum(np.floor(ideal).astype(int), 1)
    while cuts.sum() < n:
        cuts[np.argmax(ideal - cuts)] += 1
    while cuts.sum() > n:
        eligible = np.where(cuts > 1, cuts - ideal, -np.inf)
        cuts[np.argmax(eligible)] -= 1
    return tuple(int(v) for v in cuts)


def kup_say(m, cx, cy, cz):
    """Kesimlerle olusan hucrelerden merkezi meyvenin icinde kalanlar = kup sayisi."""
    A, R = m["A"], m["R"]
    xs = -A + (np.arange(cx + 1) + 0.5) * (2 * A / (cx + 1))
    ys = -R + (np.arange(cy + 1) + 0.5) * (2 * R / (cy + 1))
    Rz = m.get("Rz", R)
    zs = -Rz + (np.arange(cz + 1) + 0.5) * (2 * Rz / (cz + 1))
    say = 0
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    for x in xs:  # bellek dostu: x dilim dilim
        say += int(icinde(np.full_like(Y, x), Y, Z, m).sum())
    return say


def dilim_say(m, cx, cy, cz):
    """x dilimi basina (soldan saga) kup sayisi; toplam = kup_say."""
    A, R = m["A"], m["R"]
    xs = -A + (np.arange(cx + 1) + 0.5) * (2 * A / (cx + 1))
    ys = -R + (np.arange(cy + 1) + 0.5) * (2 * R / (cy + 1))
    Rz = m.get("Rz", R)
    zs = -Rz + (np.arange(cz + 1) + 0.5) * (2 * Rz / (cz + 1))
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    return np.array([int(icinde(np.full_like(Y, x), Y, Z, m).sum()) for x in xs])


def validate_cut_sweeps(round_data, fps=FPS):
    """Reject a plan that reveals cubes away from its visible blade path."""
    cuts = [c for c in round_data["kesimler"] if c[1] == "x"]
    strokes = [s for s in round_data["vuruslar"] if s[1] == "x"]
    covered = 0
    for t, _, final_x, _ in strokes:
        group = [c for c in cuts if t - 2 / fps - 1e-5 <= c[4] <= t + 1e-5]
        if not group or abs(group[-1][2] - final_x) > 1e-4:
            raise AssertionError("Visible blade endpoint differs from cut plane")
        if len(group) > 1:
            first, last = group[0], group[-1]
            if last[4] - first[4] < 1 / fps - 1e-4:
                raise AssertionError("Multiple cut planes released at one fixed blade position")
            for cut in group:
                fraction = (cut[4] - first[4]) / (last[4] - first[4])
                blade_x = first[2] + (last[2] - first[2]) * fraction
                if abs(blade_x - cut[2]) > 1e-3:
                    raise AssertionError("Fragment is released away from the visible blade")
        covered += len(group)
    if covered != len(cuts):
        raise AssertionError("An x cut has no matching visible blade sweep")


def plan_kur(meyve):
    m = MEYVELER[meyve]
    turlar = []
    t = 0.0
    for n, tc in TURLAR:
        cx, cy, cz = (eksen_bol_phone(n, m) if m.get("tip") in ("rounded_phone", "dump_truck", "rubber_duck", "game_controller", "digital_camera", "toy_robot", "twin_bell_alarm")
                      else eksen_bol(n))
        bas = t
        kes_bas = bas + ACILIS
        kes_son = kes_bas + tc
        son = kes_son + SONUC
        kesimler = []
        # REF-080 sirasi: once z (yatay) + y (kameraya dik halkalar) cizgileri, sonra x supurmesi soldan saga
        sira = [("z", j, cz) for j in range(1, cz + 1)] + [("y", j, cy) for j in range(1, cy + 1)]
        sira += [("x", j, cx) for j in range(1, cx + 1)]
        n_c = cz + cy
        for i, (eks, j, c) in enumerate(sira, 1):
            if i <= n_c:
                tt = kes_bas + tc * CIZGI_PAY * (i / n_c) ** US
            else:
                tt = kes_bas + tc * CIZGI_PAY + tc * (1 - CIZGI_PAY) * ((i - n_c) / cx) ** 0.85
            yar = m["A"] if eks == "x" else (m.get("Rz", m["R"]) if eks == "z" else m["R"])
            if eks == "x":
                konum = -yar + j * 2 * yar / (c + 1)  # soldan (dar uc) saga
            else:
                konum = yar - j * 2 * yar / (c + 1)
            kesimler.append([round(tt, 4), eks, round(konum, 5), j])
        # gorunur vuruslar: ayni eksende VURUS_ARA'dan sik kesimler tek vurusta toplanir; vurus ani = grubun
        # son kesimi (bicak o anda tahtada, dilim o anda ayrilir, ses o anda)
        vuruslar = []
        grup = []
        kova_onceki = None
        for idx, (tt, eks, konum, j) in enumerate(kesimler):
            kova = int((tt - kes_bas) / VURUS_ARA)
            if grup and (eks != kesimler[grup[0]][1] or kova != kova_onceki):
                vuruslar.append(grup)
                grup = []
            grup.append(idx)
            kova_onceki = kova
        if grup:
            vuruslar.append(grup)
        vurus_liste = []
        onceki_v = kes_bas - 1.0
        for g in vuruslar:
            son_k = kesimler[g[-1]]
            vt = son_k[0]
            if len(g) > 1:  # yogun bolge: vurus kovanin sonunda (grubun tum kesimleri yapilmis)
                vt = kes_bas + (int((son_k[0] - kes_bas) / VURUS_ARA) + 1) * VURUS_ARA
            vt = max(vt, onceki_v + 3.0 / FPS, son_k[0])
            vt = math.ceil(vt * FPS - 1e-6) / FPS  # vurus tam bir karede: bicak o karede tahtada
            if vt > kes_son + 1e-6 and vurus_liste and vurus_liste[-1][1] == son_k[1]:
                # tur sonuna sigmayan vurus: kesimleri bir onceki (son) vurusa katilir, o vurus tur sonuna kayar
                onceki = vurus_liste[-1]
                onceki[0] = round(math.ceil(kes_son * FPS - 1e-6) / FPS, 6)
                onceki[2] = son_k[2]
                onceki[3] += len(g)
                for k_ in kesimler:
                    if len(k_) == 5 and abs(k_[4] - onceki_v) < 1e-6:
                        k_[4] = onceki[0]
                for idx in g:
                    kesimler[idx].append(onceki[0])
                onceki_v = onceki[0]
                continue
            vt = min(vt, math.ceil(kes_son * FPS - 1e-6) / FPS)
            onceki_v = vt
            vurus_liste.append([round(vt, 6), son_k[1], son_k[2], len(g)])
            for idx in g:
                kesimler[idx].append(round(vt, 6))  # 5. alan: bu kesimin goruldugu vurus ani
        # A fast x stroke is a short physical sweep, not dozens of fragments
        # released from earlier planes while the blade is parked at the last.
        # Spread each grouped cut over the two frames in which the blade stays
        # on the object. The scene moves the knife across the same positions.
        for stroke_t, axis, _, _ in vurus_liste:
            if axis != "x":
                continue
            group = [cut for cut in kesimler
                     if cut[1] == "x" and abs(cut[4] - stroke_t) < 1e-5]
            if len(group) > 1:
                sweep_start = stroke_t - 2 / FPS
                for j, cut in enumerate(group):
                    cut[4] = round(sweep_start + (stroke_t - sweep_start) * j / (len(group) - 1), 6)
        validate_cut_sweeps({"kesimler": kesimler, "vuruslar": vurus_liste})
        dilim = dilim_say(m, cx, cy, cz)
        turlar.append({
            "bas": round(bas, 4), "kes_bas": round(kes_bas, 4), "kes_son": round(kes_son, 4),
            "son": round(son, 4), "n": n, "cx": cx, "cy": cy, "cz": cz,
            "kup": int(dilim.sum()), "dilim": dilim.tolist(), "kesimler": kesimler, "vuruslar": vurus_liste,
        })
        t = son
    assert abs(t - SURE) < 1e-6, t
    return {"meyve": meyve, "fps": FPS, "sure": SURE, "kare": int(SURE * FPS), "sekil": m,
        "fmax": (1.0 if m.get("tip") in ("rounded_phone", "dump_truck", "rubber_duck", "game_controller", "digital_camera", "toy_robot", "twin_bell_alarm") else fmax(m["boyun"])), "turlar": turlar}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--meyve", default="avokado")
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    p = plan_kur(a.meyve)
    with open(a.cikti, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False)
    for tr in p["turlar"]:
        print(f"tur {tr['bas']:5.1f}-{tr['son']:5.1f}s  kesim {tr['n']:4d}  ({tr['cx']},{tr['cy']},{tr['cz']})  kup {tr['kup']:,}")
