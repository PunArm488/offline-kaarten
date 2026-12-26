"""Haalt herkenningspunten uit OpenStreetMap: herkenning.py <osm.pbf> <uit.json>
Alleen dingen die je buiten van een afstand herkent, zoals molens, kerken, watertorens en stations. Gegevens: © OpenStreetMap, ODbL."""
import json, math, sys
import osmium

def getal(s):
    try: return float((s or "").split()[0].replace("m", "").replace(",", "."))
    except (ValueError, IndexError): return 0

def soort(t):
    mm, hi, am, b = t.get("man_made"), t.get("historic"), t.get("amenity"), t.get("building")
    if any(k in t for k in ("demolished", "abandoned", "disused", "razed")) or t.get("location") == "underground": return None
    if mm == "windmill" or b == "windmill" or hi == "windmill": return "molen"
    if mm == "lighthouse": return "vuurtoren"
    if mm == "water_tower" or b == "water_tower": return "watertoren"
    if mm == "communications_tower": return "zendmast"
    if mm in ("tower", "mast"):
        tt = t.get("tower:type")
        if tt == "communication": return "zendmast" if mm == "communications_tower" or getal(t.get("height")) >= 60 else None
        return "toren" if mm == "tower" and (tt in ("observation", "bell_tower", "watchtower", "defensive") or "name" in t) and tt not in ("lighting", "cooling", "radar", "monitoring") else None
    if mm == "chimney": return "schoorsteen" if getal(t.get("height")) >= 30 or "name" in t else None
    if t.get("generator:source") == "wind": return "windturbine"
    if t.get("railway") in ("station", "halt"): return None if t.get("station") == "miniature" or t.get("usage") == "tourism" else "metro" if t.get("station") in ("subway", "light_rail") or t.get("subway") == "yes" else "station"
    if hi == "city_gate": return "stadspoort"
    if hi in ("castle", "fort") or b == "castle": return "kasteel"
    if am == "place_of_worship" or b in ("church", "cathedral", "chapel", "mosque"):
        r = t.get("religion")
        if r == "muslim" or b == "mosque": return "moskee"
        return "kerk" if b in ("church", "cathedral", "chapel") or (r == "christian" and b not in ("house", "residential", "apartments", "school")) else None
    if am == "hospital": return "ziekenhuis"
    if am == "townhall": return "stadhuis"
    if am == "ferry_terminal": return "veer"
    if t.get("leisure") == "stadium": return "stadion"
    if mm == "bridge" and "name" in t: return "brug"
    if mm == "pumping_station" and "name" in t: return "gemaal"
    if b and b != "no" and getal(t.get("height")) >= 70 and "name" in t: return "hoogbouw"
    return None

SLEUTELS = ("man_made", "historic", "amenity", "building", "generator:source", "railway", "leisure")
punten = []
for o in osmium.FileProcessor(sys.argv[1]).with_areas(osmium.filter.KeyFilter(*SLEUTELS)).with_filter(osmium.filter.KeyFilter(*SLEUTELS)):
    if o.is_node(): t = dict(o.tags); xs, ys = [o.location.lon], [o.location.lat]
    elif o.is_area():
        t = dict(o.tags); xs, ys = [], []
        for ring in o.outer_rings():
            for n in ring: xs.append(n.lon); ys.append(n.lat)
    else: continue
    s = soort(t)
    if not s or not xs: continue
    punten.append({"s": s, "n": t.get("name") or t.get("bridge:name") or "", "x": round((min(xs) + max(xs)) / 2, 5), "y": round((min(ys) + max(ys)) / 2, 5), "h": round(getal(t.get("height"))), "b": o.is_area()})

# Hetzelfde gebouw staat vaak twee keer in OpenStreetMap, als punt en als omtrek. Dan blijft het gebouw, met de naam.
RUIM = {"kerk": 70, "ziekenhuis": 300, "station": 250, "metro": 200, "kasteel": 120, "stadion": 200, "brug": 40, "windturbine": 30, "veer": 80}
def meter(a, b): return math.hypot((a["x"] - b["x"]) * 111320 * math.cos(math.radians(a["y"])), (a["y"] - b["y"]) * 110540)
punten.sort(key=lambda p: (not p["b"], not p["n"], p["n"], p["x"], p["y"]))
rooster, uit = {}, []
for p in punten:
    vak = (int(p["x"] * 200), int(p["y"] * 200)); dubbel = None
    for i in range(-1, 2):
        for j in range(-1, 2):
            for q in rooster.get((vak[0] + i, vak[1] + j), []):
                zelfde = q["s"] == p["s"] or (p["s"] == "toren" and q["s"] in ("kerk", "molen", "kasteel", "stadhuis"))
                if zelfde and meter(p, q) < RUIM.get(q["s"], 50) and (not p["n"] or not q["n"] or p["n"] == q["n"] or q["s"] in ("kerk", "ziekenhuis")): dubbel = q
    if dubbel:
        if p["n"] and not dubbel["n"] and p["s"] == dubbel["s"]: dubbel["n"] = p["n"]
        dubbel["h"] = max(dubbel["h"], p["h"]); continue
    rooster.setdefault(vak, []).append(p); uit.append(p)
uit.sort(key=lambda p: (p["s"], p["y"], p["x"]))
json.dump([[p["s"], p["n"], p["x"], p["y"], p["h"]] for p in uit], open(sys.argv[2], "w"), ensure_ascii=False, separators=(",", ":"))
tel = {}
for p in uit: a = tel.setdefault(p["s"], [0, 0]); a[0] += 1; a[1] += bool(p["n"])
print(len(uit), tel)
