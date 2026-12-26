"""Zet een Geofabrik .poly om naar GeoJSON: gebied.py <in.poly> <uit.geojson>. Gaten tellen niet mee: een iets te grote kaart is niet erg."""
import json, sys
ringen, ring = [], None
for regel in open(sys.argv[1]).read().splitlines()[1:]:
    delen = regel.split()
    if not delen: continue
    if delen == ["END"]:
        if ring is None: break
        ringen.append(ring); ring = None
    elif len(delen) == 1: ring = []
    else: ring.append([float(delen[0]), float(delen[1])])
json.dump({"type": "Feature", "properties": {}, "geometry": {"type": "MultiPolygon", "coordinates": [[r] for r in ringen]}}, open(sys.argv[2], "w"))
