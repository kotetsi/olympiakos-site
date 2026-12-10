"""Φτιάχνει το σενάριο (JSON) για το reel «Σαν σήμερα» μιας ημερομηνίας, από το αρχείο του site.
Χρήση: python3 reels/make_spec.py 2026-12-10 > /tmp/spec.json
Το σενάριο μπορεί μετά να εμπλουτιστεί (π.χ. σκόρερ ποδοσφαίρου στο πεδίο "goals") πριν το render.py."""
import csv, json, os, sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "data", "history")
MONTHS = ["Ιανουαρίου", "Φεβρουαρίου", "Μαρτίου", "Απριλίου", "Μαΐου", "Ιουνίου", "Ιουλίου", "Αυγούστου", "Σεπτεμβρίου", "Οκτωβρίου", "Νοεμβρίου", "Δεκεμβρίου"]
OLY = "Ολυμπιακός"
BIG = ("Παναθηναϊκός", "ΑΕΚ", "ΠΑΟΚ", "Άρης")

def el_names():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    try:
        import importlib.util
        src = open(os.path.join(ROOT, "scripts", "build_archive.py"), encoding="utf-8").read()
        i = src.index("EL_GR = {"); j = src.index("}", i)
        return eval(src[i + 8:j + 1])
    except Exception:
        return {}

def pname(n, names):
    x = names.get(n) or names.get(n.replace(" ,", ","))
    if x: return x["el"].split()[-1]
    return n.split(",")[0].title()

def build(day):
    d = date.fromisoformat(day); md = day[5:]
    EL_GR = el_names()
    pn = json.load(open(os.path.join(ROOT, "data", "player_names_el.json"), encoding="utf-8")).get("names", {})
    games = []
    for r in csv.DictReader(open(os.path.join(H, "olympiakos_superleague_matches.csv"), encoding="utf-8-sig")):
        if r["date"][5:] != md or r["date"][:4] >= day[:4]: continue
        home = r["venue"] == "Εντός"
        gf, ga = int(r["gf"]), int(r["ga"])
        g = dict(sport="f", year=r["date"][:4], date=r["date"], opp=r["opponent"], home=home, gf=gf, ga=ga, res=r["result"],
                 comp="SUPER LEAGUE", ht=r.get("ht") or "", scorers=r.get("scorers") or "")
        s = 0
        if g["ht"] and r["result"] == "Ν":
            hf, ha = map(int, g["ht"].split("-"))
            if hf < ha: s += 6
            elif hf == ha: s += 1
        if r["opponent"] in BIG: s += 4 if r["result"] == "Ν" else 1
        s += min(gf - ga, 5) if r["result"] == "Ν" else -3
        s += gf + ga >= 5 and 2 or 0
        g["score"] = s; games.append(g)
    bx = {}
    for r in csv.DictReader(open(os.path.join(H, "olympiakos_euroleague_player_boxscores.csv"), encoding="utf-8-sig")):
        if r["date"][5:] == md: bx.setdefault(r["date"], []).append(r)
    for r in csv.DictReader(open(os.path.join(H, "olympiakos_euroleague_games.csv"), encoding="utf-8-sig")):
        if r["date"][5:] != md or r["date"][:4] >= day[:4]: continue
        home = r["venue"] == "Εντός"
        pf, pa = int(r["pf"]), int(r["pa"])
        qo = [int(x) for x in r["quarters_oly"].split("-") if x.isdigit()] if r.get("quarters_oly") else []
        qa = [int(x) for x in r["quarters_opp"].split("-") if x.isdigit()] if r.get("quarters_opp") else []
        top = sorted(bx.get(r["date"], []), key=lambda x: -int(x["pts"] or 0))[:2]
        g = dict(sport="b", year=r["date"][:4], date=r["date"], opp=EL_GR.get(r["opponent_code"], r["opponent"]), home=home, gf=pf, ga=pa,
                 res=r["result"], comp="EUROLEAGUE", qo=qo, qa=qa, top=[(pname(x["player"], pn), int(x["pts"])) for x in top if x["pts"]],
                 coach=(pn.get(r["coach_oly"], {}).get("el") or "").split()[-1] if pn.get(r["coach_oly"]) else "",
                 phase=r.get("phase", ""), ot=int(r.get("overtimes") or 0))
        s = 0
        if len(qo) >= 2 and r["result"] == "Ν":
            low = min(sum(qo[:i]) - sum(qa[:i]) for i in range(1, min(len(qo), len(qa))))
            if low <= -8: s += 6
        if r["result"] == "Ν" and pf - pa <= 3: s += 4
        if r["result"] == "Ν": s += min((pf - pa) // 6, 4)
        else: s -= 3
        if g["ot"]: s += 3
        if "Final" in g["phase"] or "Play" in g["phase"]: s += 5
        if r["opponent_code"] in ("PAN",): s += 4
        g["score"] = s; games.append(g)
    if not games: return None
    games.sort(key=lambda g: -g["score"])
    # δύο κεντρικοί αγώνες: αν γίνεται, ένας ποδοσφαίρου κι ένας μπάσκετ
    feats = [games[0]]
    other = [g for g in games[1:] if g["sport"] != games[0]["sport"]] or games[1:]
    if other and other[0]["score"] > 0: feats.append(other[0])
    feats.sort(key=lambda g: g["year"])
    rest = sorted([g for g in games if g not in feats], key=lambda g: g["year"])[:4]

    def teams(g):
        return (OLY, g["opp"]) if g["home"] else (g["opp"], OLY)
    def sc(g, f, a):
        return f"{f}-{a}" if g["home"] else f"{a}-{f}"
    def feature(g):
        h, a = teams(g)
        f = dict(year=g["year"], comp=g["comp"] + (" · ΕΝΤΟΣ ΕΔΡΑΣ" if g["home"] else " · ΕΚΤΟΣ ΕΔΡΑΣ"), home=h, away=a, date=g["date"], sport=g["sport"])
        if g["sport"] == "b" and len(g["qo"]) >= 4:
            steps, co, ca = [], 0, 0
            labels = ["1ο δεκάλεπτο", "ημίχρονο", "3ο δεκάλεπτο", "τελικό"]
            for i in range(4):
                co += g["qo"][i]; ca += g["qa"][i]
                steps.append([i * 1.2, sc(g, co, ca), labels[i]])
            if g["ot"]: steps[-1] = [3.6, sc(g, g["gf"], g["ga"]), "τελικό, μετά από παράταση"]
            f["steps"] = steps; f["show_score"] = True
            tops = " · ".join(f"{n} {p}π" for n, p in g["top"])
            dd = abs(g["gf"] - g["ga"])
            f["facts"] = [tops or (f"Νίκη με {dd} {'πόντο' if dd == 1 else 'πόντους'}" if g["res"] == "Ν" else f"Ήττα με {dd}"), f"Προπονητής: {g['coach']}" if g["coach"] else ""]
        else:
            steps = []
            if g.get("ht"):
                hf, ha = map(int, g["ht"].split("-")); steps.append([0.0, sc(g, hf, ha), "ημίχρονο"])
            steps.append([1.6 if steps else 0.0, sc(g, g["gf"], g["ga"]), "τελικό"])
            f["steps"] = steps
            if g.get("ht"):
                hf, ha = map(int, g["ht"].split("-"))
                if hf < ha and g["res"] == "Ν": f["facts"] = [f"{g['ht']} στο ημίχρονο,", f"{g['gf']}-{g['ga']} στο τέλος!"]
                else: f["facts"] = [f"Ημίχρονο {sc(g, hf, ha)}", ""]
            else:
                dd = g["gf"] - g["ga"]
                f["facts"] = [f"Νίκη με {dd} {'γκολ' } διαφορά" if g["res"] == "Ν" else "", ""]
            if g.get("scorers"): f["facts"][1] = g["scorers"]
        return f
    def sub(g):
        if g["sport"] == "b":
            t = g["top"][0] if g["top"] else None
            return f"EuroLeague · {t[0]} {t[1]} πόντους" if t else "EuroLeague"
        return "Super League · " + ("εντός" if g["home"] else "εκτός") + " έδρας"
    w = sum(g["res"] == "Ν" for g in games); dr = sum(g["res"] == "Ι" for g in games); l = sum(g["res"] == "Η" for g in games)
    rec = f"{w} {'νίκη' if w == 1 else 'νίκες'}" + (f" · {dr} {'ισοπαλία' if dr == 1 else 'ισοπαλίες'}" if dr else "") + (f" · {l} {'ήττα' if l == 1 else 'ήττες'}" if l else "")
    sports = {g["sport"] for g in games}
    return dict(day=day, date_label=f"{d.day} {MONTHS[d.month - 1]}",
                features=[feature(g) for g in feats],
                more=[[g["year"], " – ".join(teams(g)).replace("Ολυμπιακός", "Ολυμπιακός"), sc(g, g["gf"], g["ga"]), sub(g)] for g in rest],
                record=[f"{len(games)} {'αγώνας' if len(games) == 1 else 'αγώνες'}", "σαν σήμερα", rec,
                        ("ποδόσφαιρο & μπάσκετ" if len(sports) == 2 else "Super League" if "f" in sports else "EuroLeague") + ", από το " + min(g["year"] for g in games)])

if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()
    s = build(day)
    print(json.dumps(s, ensure_ascii=False, indent=1) if s else "null")
