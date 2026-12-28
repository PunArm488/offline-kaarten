#!/usr/bin/env bash
# Maakt de bestanden voor één provincie: ./maak.sh utrecht
# Nodig: python met pyvalhalla en osmium, het programma pmtiles, curl.
set -euo pipefail
P=${1:?provincie, zoals Geofabrik die schrijft, bijvoorbeeld noord-brabant}
W=werk/$P; OUT=uit
mkdir -p "$W/tiles" "$OUT"
G=https://download.geofabrik.de/europe/netherlands
[ -s "$W/osm.pbf" ] || curl -fsSL --retry 8 --retry-all-errors --retry-delay 20 -o "$W/osm.pbf" "$G/$P-latest.osm.pbf"
# Voor België staan osm.pbf en gebied.geojson al klaar (zie belgie.py).
[ -s "$W/gebied.geojson" ] || [ -s "$W/gebied.poly" ] || curl -fsSL --retry 8 --retry-all-errors --retry-delay 20 -o "$W/gebied.poly" "$G/$P.poly"
[ -s "$W/gebied.geojson" ] || python3 -I gebied.py "$W/gebied.poly" "$W/gebied.geojson"

# De kaart: een uitsnede uit de dagelijkse wereldkaart van Protomaps, tot en met zoom 15 (met losse gebouwen).
for i in 1 2 3 4 5 6; do
  dag=$(date -u -d "$i day ago" +%Y%m%d)
  if curl -fsI "https://build.protomaps.com/$dag.pmtiles" > /dev/null; then
    pmtiles extract "https://build.protomaps.com/$dag.pmtiles" "$OUT/$P.pmtiles" --region="$W/gebied.geojson" --maxzoom=15 > /dev/null
    break
  fi
done
[ -s "$OUT/$P.pmtiles" ] || { echo "Geen recente kaart gevonden" >&2; exit 1; }

# De routes voor Valhalla.
V=$PWD/$W
valhalla_build_config --mjolnir-tile-dir "$V/tiles" --mjolnir-tile-extract "$V/routes.tar" --mjolnir-admin "$V/admins.sqlite" --mjolnir-timezone "" > "$V/config.json"
valhalla_build_admins -c "$V/config.json" "$W/osm.pbf" > "$V/bouw.log" 2>&1
valhalla_build_tiles -c "$V/config.json" "$W/osm.pbf" >> "$V/bouw.log" 2>&1
valhalla_build_extract -c "$V/config.json" -O >> "$V/bouw.log" 2>&1
gzip -9 -n -c "$V/routes.tar" > "$OUT/$P.routes.tar.gz"

python3 herkenning.py "$W/osm.pbf" "$OUT/$P.punten.json"
python3 -I lijst.py een "$P" "$W" "$OUT"
ls -l "$OUT"
