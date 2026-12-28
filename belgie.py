"""Knipt het OpenStreetMap-bestand van België in provincies: belgie.py <belgie.osm.pbf> <map met Nederlandse .poly-bestanden>
Geofabrik heeft voor België maar één bestand. De grenzen komen daarom uit OpenStreetMap zelf.
Maakt per provincie werk/<id>/{osm.pbf,gebied.geojson,rand.json}, en uit/randen-nederland.json.
Nodig: osmium-tool, python met osmium en shapely."""
import glob, json, math, os, subprocess, sys
import osmium
from shapely import ops
from shapely.geometry import MultiPolygon, mapping, shape

PROVINCIES = {"BE-VAN": "antwerpen", "BE-VLI": "belgisch-limburg", "BE-BRU": "brussel", "BE-WHT": "henegouwen", "BE-WLG": "luik", "BE-WLX": "luxemburg", "BE-WNA": "namen", "BE-VOV": "oost-vlaanderen", "BE-VBR": "vlaams-brabant", "BE-WBR": "waals-brabant", "BE-VWV": "west-vlaanderen"}
# Kilometers extra rondom, zodat iemand vlak bij de grens ook een kaart en een route heeft. Brussel is klein, dus daar meer.
MARGE = {"brussel": 5}
BREED = math.cos(math.radians(50.6))

def ruimer(g, km):
    """Rekt eerst uit, zodat een kilometer naar het oosten even lang is als een kilometer naar het noorden."""
    in_km = ops.transform(lambda x, y: (x * 111.32 * BREED, y * 110.54), g)
    return ops.transform(lambda x, y: (x / 111.32 / BREED, y / 110.54), in_km.buffer(km).simplify(0.2))

def rand(g):
    """De grens in het klein, voor de app: ringen van punten. Een gat, zoals Brussel in Vlaams-Brabant, is ook een ring."""
    g = g.simplify(0.003)
    delen = g.geoms if hasattr(g, "geoms") else [g]
    ringen = [r for d in delen if d.geom_type == "Polygon" and d.area > 0.0005 for r in [d.exterior, *(i for i in d.interiors if abs(shape({"type": "Polygon", "coordinates": [list(i.coords)]}).area) > 0.0005)]]
    return [[[round(x, 4), round(y, 4)] for x, y in r.coords] for r in ringen]

def bewaar(pad, wat):
    with open(pad, "w") as f: json.dump(wat, f, separators=(",", ":"))

bron, polys = sys.argv[1:3]
os.makedirs("uit", exist_ok=True); os.makedirs("werk", exist_ok=True)
subprocess.run(["osmium", "tags-filter", bron, "r/ISO3166-2", "-o", "werk/grenzen.osm.pbf", "--overwrite"], check=True)
fabriek, grens = osmium.geom.GeoJSONFactory(), {}
for o in osmium.FileProcessor("werk/grenzen.osm.pbf").with_areas():
    if o.is_area() and o.tags.get("ISO3166-2") in PROVINCIES and o.tags.get("boundary") == "administrative":
        g = shape(json.loads(fabriek.create_multipolygon(o))).buffer(0); p = PROVINCIES[o.tags["ISO3166-2"]]
        if p not in grens or g.area > grens[p].area: grens[p] = g
mist = set(PROVINCIES.values()) - set(grens)
if mist: sys.exit(f"Geen grens gevonden voor: {', '.join(sorted(mist))}")

knip = []
for p, g in sorted(grens.items()):
    os.makedirs(f"werk/{p}", exist_ok=True); km = MARGE.get(p, 3); ruim = ruimer(g, km)
    if ruim.geom_type == "Polygon": ruim = MultiPolygon([ruim])
    ruim = MultiPolygon([type(d)(d.exterior) for d in ruim.geoms])
    bewaar(f"werk/{p}/gebied.geojson", {"type": "Feature", "properties": {}, "geometry": mapping(ruim)})
    bewaar(f"werk/{p}/rand.json", {"land": "BE", "marge": km, "rand": rand(g)})
    knip.append({"output": f"{p}/osm.pbf", "polygon": {"file_name": os.path.abspath(f"werk/{p}/gebied.geojson"), "file_type": "geojson"}})
    print(p, "opp", round(g.area * 111.32 * BREED * 110.54), "km2,", sum(map(len, rand(g))), "punten")
bewaar("werk/knip.json", {"directory": os.path.abspath("werk"), "extracts": knip})
subprocess.run(["osmium", "extract", "-c", "werk/knip.json", "-s", "smart", "--overwrite", bron], check=True)

# De Nederlandse grenzen in het klein. Wat in België ligt gaat eraf, zodat een plek bij de grens bij het goede land hoort.
belgie, nl = ops.unary_union(list(grens.values())), {}
for f in sorted(glob.glob(f"{polys}/*.poly")):
    subprocess.run([sys.executable, "-I", "gebied.py", f, "werk/nl.geojson"], check=True)
    nl[os.path.basename(f)[:-5]] = rand(shape(json.load(open("werk/nl.geojson"))["geometry"]).buffer(0).difference(belgie))
if len(nl) != 12: sys.exit("Niet alle Nederlandse grenzen zijn er")
bewaar("uit/randen-nederland.json", nl)
