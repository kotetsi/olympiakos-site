"""Reel «Σαν σήμερα» για το Red Madness: 1080x1920, 30 fps, από σενάριο JSON (reels/make_spec.py).
Χρήση: python3 reels/render.py spec.json frame <t> <out.png>   (δοκιμαστικό καρέ)
       python3 reels/render.py spec.json video <out.mp4>         (βίντεο χωρίς ήχο· τυπώνει τη διάρκεια)
Στο σενάριο, ένας αγώνας ποδοσφαίρου μπορεί να έχει "goals": [[λεπτό, "h"|"a", "Επώνυμο"], ...] (h = γηπεδούχος)
και τότε το σκορ αλλάζει γκολ-γκολ με τον σκόρερ."""
import sys, subprocess, math
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
F = "/usr/share/fonts/opentype/inter/"
def font(name, size): return ImageFont.truetype(F + name, size)
BLACK, XB, SB, MED = "InterDisplay-Black.otf", "InterDisplay-ExtraBold.otf", "InterDisplay-SemiBold.otf", "InterDisplay-Medium.otf"
RED, DARK, WHITE = (200, 16, 46), (110, 8, 24), (255, 255, 255)

import json
SPEC = json.load(open(sys.argv[1], encoding="utf-8"))
DATE = SPEC["date_label"]
FEATURES = SPEC["features"]
for m in FEATURES:
    if m.get("goals"):
        h = a = 0; st = []
        if any(g[1] for g in m["goals"]):
            for i, (mi, side, name) in enumerate(sorted(m["goals"], key=lambda g: int(str(g[0]).split("+")[0]))):
                if side == "h": h += 1
                else: a += 1
                st.append([i * min(1.0, 4.2 / max(1, len(m["goals"]) - 1)), f"{h}-{a}", f"{mi}' {name}"])
            m["steps"] = st
MORE = SPEC.get("more", [])
RECORD = SPEC["record"]
SC = []; _t = 0.0
for dur in [3.0] + [3.0 + (m["steps"][-1][0] if m["steps"] else 0) + 2.6 for m in FEATURES] + ([2.0 + .5 * len(MORE) + 1.6] if MORE else []) + [3.0, 3.4]:
    SC.append((_t, _t + dur)); _t += dur
DUR = SC[-1][1]
SCENES = ["intro"] + ["f%d" % i for i in range(len(FEATURES))] + (["more"] if MORE else []) + ["record", "cta"]
import unicodedata
def caps(x): return "".join(c for c in unicodedata.normalize("NFD", x.upper()) if unicodedata.category(c) != "Mn")
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def bg(t):
    im = Image.new("RGB", (W, H), RED); d = ImageDraw.Draw(im)
    for y in range(H):  # κάθετη διαβάθμιση
        k = y / H; c = tuple(int(RED[i] * (1 - k * .45) + DARK[i] * k * .45) for i in range(3)); d.line([(0, y), (W, y)], c)
    # οι τρεις γραμμές του λογότυπου, αχνές, με ελαφριά κίνηση
    off = (t * 18) % 60
    stripes = [((22, 0), (42, 0), (20, 150), (0, 150)), ((58, 0), (72, 0), (50, 150), (36, 150)), ((86, 0), (92, 0), (70, 150), (64, 150))]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
    s = 14
    for p in stripes:
        o.polygon([(560 + x * s - off, -120 + y * s) for x, y in p], fill=(255, 255, 255, 22))
    im.paste(ov, (0, 0), ov)
    return im

def text(d, xy, s, f, fill=WHITE, anchor="mm", alpha=1.0):
    if alpha <= 0: return
    fill = tuple(int(fill[i] * alpha + RED[i] * (1 - alpha)) for i in range(3)) if alpha < 1 else fill
    d.text(xy, s, font=f, fill=fill, anchor=anchor)

def fit(s, name, size, maxw):
    f = font(name, size)
    while f.getlength(s) > maxw and size > 30: size -= 4; f = font(name, size)
    return f

def header(d, t0):
    # μικρή ετικέτα πάνω σε όλες τις σκηνές μετά την πρώτη
    text(d, (W // 2, 150), "ΣΑΝ ΣΗΜΕΡΑ · " + caps(DATE), font(SB, 40), alpha=ease(t0 / .4))

def mark(d, cx, cy, s, a=255):
    stripes = [((22, 0), (42, 0), (20, 150), (0, 150)), ((58, 0), (72, 0), (50, 150), (36, 150)), ((86, 0), (92, 0), (70, 150), (64, 150))]
    for p in stripes: d.polygon([(cx - 46 * s + x * s, cy - 75 * s + y * s) for x, y in p], fill=(255, 255, 255))

def scene_intro(im, d, t):
    a = ease(t / .5)
    mark(d, W // 2, 560 - int((1 - a) * 80), 2.2)
    text(d, (W // 2, 860), "ΣΑΝ", font(BLACK, 172), alpha=ease((t - .15) / .4))
    text(d, (W // 2, 1050), "ΣΗΜΕΡΑ", font(BLACK, 172), alpha=ease((t - .3) / .4))
    text(d, (W // 2, 1230), DATE, font(SB, 74), alpha=ease((t - .6) / .4))
    text(d, (W // 2, 1440), "Θυμάσαι τι έγινε;", font(MED, 58), alpha=ease((t - 1.2) / .4))

def score_box(d, cy, s, f, a):
    w = f.getlength(s) + 120
    d.rounded_rectangle([W / 2 - w / 2, cy - 140, W / 2 + w / 2, cy + 140], 40, fill=(255, 255, 255))
    d.text((W / 2, cy), s, font=f, fill=RED, anchor="mm")

def scene_feature(im, d, t, m):
    header(d, t)
    text(d, (W // 2, 330), m["year"], font(BLACK, 190), alpha=ease(t / .4))
    text(d, (W // 2, 465), m["comp"], font(SB, 42), alpha=ease((t - .2) / .4))
    text(d, (W // 2, 620), m["home"], fit(m["home"], XB, 92, 980), alpha=ease((t - .4) / .4))
    text(d, (W // 2, 715), "–", font(XB, 76), alpha=ease((t - .5) / .4))
    text(d, (W // 2, 810), m["away"], fit(m["away"], XB, 92, 980), alpha=ease((t - .6) / .4))
    lt = t - 1.0
    if lt >= 0:
        cur = [x for x in m["steps"] if x[0] <= lt]
        sc, lab = cur[-1][1], cur[-1][2]
        score_box(d, 1090, sc, font(BLACK, 200), 1)
        text(d, (W // 2, 1285), lab, font(XB, 58))
        # λίστα με όσα έχουν γίνει ως τώρα (σκόρερ / δεκάλεπτα)
        if len(cur) > 1:
            hist = "  ·  ".join((f"{x[1]} ({x[2]})" if m.get("show_score") else x[2]) for x in cur[:-1])
            text(d, (W // 2, 1370), hist, fit(hist, MED, 40, 980), fill=(255, 215, 220))
    last = m["steps"][-1][0] + 1.0
    facts = (m.get("facts") or []) + ["", ""]
    if t > last + .3 and facts[0]:
        text(d, (W // 2, 1530), facts[0], fit(facts[0], XB, 66, 980), alpha=ease((t - last - .3) / .4))
        if facts[1]: text(d, (W // 2, 1620), facts[1], fit(facts[1], XB if "!" in facts[1] else SB, 66 if "!" in facts[1] else 52, 980), alpha=ease((t - last - .5) / .4))

def scene_more(im, d, t):
    header(d, t)
    text(d, (W // 2, 330), "Κι ακόμα", font(BLACK, 110), alpha=ease(t / .4))
    text(d, (W // 2, 440), "σαν σήμερα:", font(BLACK, 110), alpha=ease((t - .1) / .4))
    for i, (y, m, s, sub) in enumerate(MORE[:4]):
        a = ease((t - .5 - i * .5) / .45)
        if a <= 0: continue
        cy = 680 + i * 270; dx = int((1 - a) * 120)
        d.rounded_rectangle([90 + dx, cy - 110, W - 90 + dx, cy + 110], 30, fill=(255, 255, 255))
        sf = font(BLACK, 78); sw = sf.getlength(s)
        d.text((140 + dx, cy - 52), y, font=font(SB, 40), fill=RED, anchor="lm")
        d.text((140 + dx, cy + 4), m, font=fit(m, XB, 50, W - 280 - sw - 40), fill=(40, 10, 16), anchor="lm")
        d.text((140 + dx, cy + 58), sub, font=fit(sub, MED, 36, W - 280 - sw - 40), fill=(120, 90, 95), anchor="lm")
        d.text((W - 140 + dx, cy), s, font=sf, fill=RED, anchor="rm")

def scene_record(im, d, t):
    header(d, t)
    text(d, (W // 2, 720), RECORD[0], font(BLACK, 150), alpha=ease(t / .4))
    text(d, (W // 2, 870), RECORD[1], font(SB, 70), alpha=ease((t - .15) / .4))
    a = ease((t - .6) / .4)
    if a > 0:
        f = font(BLACK, 96); w = f.getlength(RECORD[2]) + 120
        d.rounded_rectangle([W / 2 - w / 2, 1000, W / 2 + w / 2, 1180], 50, fill=(255, 255, 255))
        d.text((W / 2, 1090), RECORD[2], font=f, fill=RED, anchor="mm")
    text(d, (W // 2, 1290), RECORD[3] if len(RECORD) > 3 else "", font(MED, 46), alpha=ease((t - 1.0) / .4))

def scene_cta(im, d, t):
    mark(d, W // 2, 560, 1.6)
    text(d, (W // 2, 860), "Ποιο θυμάσαι", font(BLACK, 120), alpha=ease(t / .4))
    text(d, (W // 2, 990), "εσύ;", font(BLACK, 120), alpha=ease((t - .15) / .4))
    text(d, (W // 2, 1150), "Γράψ' το στα σχόλια", font(SB, 64), alpha=ease((t - .5) / .4))
    a = ease((t - .9) / .4)
    if a > 0:
        f = font(XB, 60); w = f.getlength("redmadness.gr") + 100
        d.rounded_rectangle([W / 2 - w / 2, 1330, W / 2 + w / 2, 1450], 60, fill=(255, 255, 255))
        d.text((W / 2, 1390), "redmadness.gr", font=f, fill=RED, anchor="mm")
    text(d, (W // 2, 1540), "Όλοι οι αγώνες της ημέρας", font(MED, 48), alpha=a)

def frame(t):
    im = bg(t); d = ImageDraw.Draw(im)
    for i, (a, b) in enumerate(SC):
        if a <= t < b or (i == len(SC) - 1 and t >= a):
            lt = t - a
            nm = SCENES[i]
            if nm == "intro": scene_intro(im, d, lt)
            elif nm.startswith("f"): scene_feature(im, d, lt, FEATURES[int(nm[1:])])
            elif nm == "more": scene_more(im, d, lt)
            elif nm == "record": scene_record(im, d, lt)
            else: scene_cta(im, d, lt)
            # γρήγορο σβήσιμο στο τέλος κάθε σκηνής (εκτός της τελευταίας)
            if i < len(SC) - 1 and b - t < .2:
                im = Image.blend(im, bg(t), (0.2 - (b - t)) / 0.2)
            break
    d2 = ImageDraw.Draw(im)
    d2.text((W - 60, H - 70), "ανεπίσημη σελίδα φιλάθλων", font=font(MED, 30), fill=(255, 205, 210), anchor="rm")
    return im

if __name__ == "__main__":
    if sys.argv[2] == "frame":
        frame(float(sys.argv[3])).save(sys.argv[4])
    else:
        out = sys.argv[3]; tmp = out.replace(".mp4", ".part.mp4")
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        for n in range(int(DUR * FPS)):
            p.stdin.write(frame(n / FPS).tobytes())
        p.stdin.close()
        if p.wait() == 0:
            import os; os.replace(tmp, out); print(f"{DUR:.1f}")
