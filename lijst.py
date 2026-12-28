"""Maakt de lijst die de app leest.
lijst.py een <provincie> <werkmap> <uitmap>   beschrijft de bestanden van één provincie
lijst.py samen <map> <basisadres>             voegt die samen tot kaarten.json"""
import datetime, glob, hashlib, json, os, sys

NAAM = {"noord-brabant": "Noord-Brabant", "noord-holland": "Noord-Holland", "zuid-holland": "Zuid-Holland",
        "belgisch-limburg": "Belgisch Limburg", "luxemburg": "Provincie Luxemburg", "oost-vlaanderen": "Oost-Vlaanderen", "vlaams-brabant": "Vlaams-Brabant", "waals-brabant": "Waals-Brabant", "west-vlaanderen": "West-Vlaanderen"}

def bestand(pad):
    som = hashlib.sha256()
    with open(pad, "rb") as f:
        while blok := f.read(1 << 20): som.update(blok)
    return {"bytes": os.path.getsize(pad), "sha256": som.hexdigest()}

if sys.argv[1] == "een":
    p, werk, uit = sys.argv[2:5]
    ringen = json.load(open(f"{werk}/gebied.geojson"))["geometry"]["coordinates"]
    xs = [q[0] for r in ringen for q in r[0]]; ys = [q[1] for r in ringen for q in r[0]]
    delen = {deel: {"bestand": f"{p}.{deel}", **bestand(f"{uit}/{p}.{deel}")} for deel in ("pmtiles", "routes.tar.gz", "punten.json")}
    delen["routes.tar.gz"]["uitgepakt"] = os.path.getsize(f"{werk}/routes.tar")
    grens = json.load(open(f"{werk}/rand.json")) if os.path.exists(f"{werk}/rand.json") else {}
    json.dump({"id": p, "naam": NAAM.get(p, p.capitalize()), "bbox": [min(xs), min(ys), max(xs), max(ys)], "datum": datetime.date.today().isoformat(), **grens, "delen": delen}, open(f"{uit}/{p}.lijst.json", "w"))
else:
    alle = [json.load(open(f)) for f in sorted(glob.glob(f"{sys.argv[2]}/*.lijst.json"))]
    json.dump({"versie": 1, "basis": sys.argv[3], "gebieden": alle}, open(f"{sys.argv[2]}/kaarten.json", "w"), ensure_ascii=False, indent=1)
    print(len(alle), "gebieden,", round(sum(d["bytes"] for a in alle for d in a["delen"].values()) / 1e6), "MB")
