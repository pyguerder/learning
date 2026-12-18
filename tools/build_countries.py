#!/usr/bin/env python3
"""Build the "Pays du monde" (countries of the world) dataset (data/pays-du-monde.fr.json) from Wikidata.

- Countries: UN members + Vatican, Palestine, Kosovo, Taiwan, Denmark (Q35, which Wikidata
  does not link directly to the UN).
- Flag: Wikidata P41 (Wikimedia Commons thumbnail, with credits and license).
- Silhouette: SVG generated locally from the Wikidata P3896 outline (Commons Data:*.map).
- Capital: Wikidata P36 (resolved via CAPITAL_OVERRIDES when there are several).
- Region: hand-written REGIONS table (based on the UN M49 subregions).

Usage: python3 tools/build_countries.py [--skip-silhouettes]
"""

import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikimedia as wm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "data" / "pays-du-monde.fr.json"
SIL_DIR = ROOT / "data" / "images" / "pays" / "silhouettes"
SIL_URL = "data/images/pays/silhouettes"

EXTRA_QIDS = ["Q35", "Q237", "Q219060", "Q1246", "Q865"]  # Denmark, Vatican, Palestine, Kosovo, Taiwan

NAME_OVERRIDES = {
    "CN": "Chine",
    "PS": "Palestine",
    "FM": "Micronésie",
    "NL": "Pays-Bas",
}

# Countries with several capitals in Wikidata: use this one.
CAPITAL_OVERRIDES = {
    "ZA": "Pretoria",
    "BO": "Sucre",
    "SZ": "Mbabane",
    "LK": "Sri Jayawardenapura",
    "YE": "Sanaa",
    "PS": "Ramallah",
    "NO": "Oslo",  # P36 exists in Wikidata but has no French label usable by the query
    "MY": "Kuala Lumpur",
    "BJ": "Porto-Novo",
}

# Licenses checked by hand when Commons exposes no machine-readable license.
LICENSE_OVERRIDES = {
    "Flag of Estonia.svg": "Public domain",
}

REGIONS = {
    "Europe de l'Ouest": "FR BE NL LU DE AT CH LI MC IE GB",
    "Europe du Nord": "IS NO SE FI DK EE LV LT",
    "Europe du Sud": "PT ES AD IT SM VA MT GR CY SI HR BA RS ME XK AL MK",
    "Europe de l'Est": "PL CZ SK HU RO BG MD UA BY RU",
    "Moyen-Orient": "TR SY LB IL PS JO IQ SA YE OM AE QA BH KW IR",
    "Asie centrale et Caucase": "KZ UZ TM KG TJ GE AM AZ",
    "Asie du Sud": "AF PK IN NP BT BD LK MV",
    "Asie de l'Est": "CN JP KR KP MN TW",
    "Asie du Sud-Est": "MM TH LA KH VN MY SG BN ID PH TL",
    "Océanie": "AU NZ PG FJ SB VU NR KI MH FM PW TV WS TO",
    "Afrique du Nord": "MA DZ TN LY EG SD",
    "Afrique de l'Ouest": "MR SN GM GW GN SL LR CI ML BF GH TG BJ NE NG CV",
    "Afrique centrale": "CM TD CF GQ GA CG CD ST AO",
    "Afrique de l'Est": "ER DJ ET SO SS KE UG RW BI TZ MW MZ ZM ZW MG KM MU SC",
    "Afrique australe": "ZA NA BW LS SZ",
    "Amérique du Nord et centrale": "CA US MX GT BZ SV HN NI CR PA",
    "Caraïbes": "CU JM HT DO BS BB TT GD LC VC DM AG KN",
    "Amérique du Sud": "CO VE GY SR EC PE BO BR PY UY AR CL",
}
REGION_OF = {iso: region for region, isos in REGIONS.items() for iso in isos.split()}

QUERY = """
SELECT DISTINCT ?c ?label ?iso ?flag ?shape ?cap ?capLabel WHERE {
  { ?c p:P463 ?m . ?m ps:P463 wd:Q1065 . FILTER NOT EXISTS { ?m pq:P582 [] } }
  UNION { VALUES ?c { %s } }
  ?c wdt:P297 ?iso .
  ?c rdfs:label ?label FILTER(lang(?label) = "fr")
  OPTIONAL { ?c wdt:P41 ?flag }
  OPTIONAL { ?c wdt:P3896 ?shape }
  OPTIONAL { ?c p:P36 ?cs . ?cs ps:P36 ?cap . FILTER NOT EXISTS { ?cs pq:P582 [] }
             FILTER NOT EXISTS { ?cs wikibase:rank wikibase:DeprecatedRank }
             ?cap rdfs:label ?capLabel FILTER(lang(?capLabel) = "fr") }
}
""" % " ".join("wd:" + q for q in EXTRA_QIDS)

# Wikidata values stored in each item and compared by tools/check_datasets.py
SNAPSHOT_KEYS = ["label", "P36", "P41", "P3896"]

# Types with `unlock` are only offered once the `after` types reach `mastery` % mastery.
QUESTION_TYPES = [
    {"id": "flag>name", "given": "flag", "find": "name", "mode": "single", "prompt": "À quel pays appartient ce drapeau ?"},
    {"id": "silhouette>name", "given": "silhouette", "find": "name", "mode": "single", "prompt": "Quel est ce pays ?"},
    {"id": "name>flag", "given": "name", "find": "flag", "mode": "single", "prompt": "Quel est le drapeau de ce pays ?"},
    {"id": "name>silhouette", "given": "name", "find": "silhouette", "mode": "single", "prompt": "Quelle est la forme de ce pays ?"},
    {"id": "name>capital", "given": "name", "find": "capital", "mode": "single", "prompt": "Quelle est la capitale de ce pays ?"},
    {"id": "capital>name", "given": "capital", "find": "name", "mode": "single", "prompt": "De quel pays est-ce la capitale ?"},
    {"id": "silhouette>capital", "given": "silhouette", "find": "capital", "mode": "single", "prompt": "Quelle est la capitale de ce pays ?",
     "unlock": {"after": ["name>capital", "silhouette>name"], "mastery": 35}},
    {"id": "capital>flag", "given": "capital", "find": "flag", "mode": "single", "prompt": "Quel est le drapeau du pays de cette capitale ?",
     "unlock": {"after": ["name>capital", "flag>name"], "mastery": 35}},
    {"id": "name>region", "given": "name", "find": "region", "mode": "single", "prompt": "Dans quelle région du monde se trouve ce pays ?"},
    {"id": "flag<>name", "given": "flag", "find": "name", "mode": "match", "prompt": "Associez chaque drapeau à son pays"},
    {"id": "name<>capital", "given": "name", "find": "capital", "mode": "match", "prompt": "Associez chaque pays à sa capitale",
     "unlock": {"after": ["name>capital", "capital>name"], "mastery": 35}},
    {"id": "capital<>silhouette", "given": "capital", "find": "silhouette", "mode": "match", "prompt": "Associez chaque capitale à la forme de son pays",
     "unlock": {"after": ["silhouette>capital", "name>silhouette", "silhouette>name"], "mastery": 35}},
]


# ---------------------------------------------------------------- silhouettes

def rings_of(geojson):
    """List of polygons; each polygon is a list of rings [(lon, lat), ...]."""
    polys = []
    geoms = []
    data = geojson.get("data", geojson)
    if data["type"] == "FeatureCollection":
        geoms = [f["geometry"] for f in data["features"]]
    elif data["type"] == "Feature":
        geoms = [data["geometry"]]
    else:
        geoms = [data]
    for g in geoms:
        if g["type"] == "Polygon":
            polys.append(g["coordinates"])
        elif g["type"] == "MultiPolygon":
            polys.extend(g["coordinates"])
        elif g["type"] == "GeometryCollection":
            for sub in g["geometries"]:
                polys.extend(rings_of(sub))
    return polys


def ring_area(ring):
    a = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        a += x1 * y2 - x2 * y1
    return abs(a) / 2


def bbox(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def rdp(points, eps):
    if len(points) < 3:
        return points
    stack = [(0, len(points) - 1)]
    keep = {0, len(points) - 1}
    while stack:
        s, e = stack.pop()
        (x1, y1), (x2, y2) = points[s], points[e]
        dx, dy = x2 - x1, y2 - y1
        norm = math.hypot(dx, dy) or 1e-12
        best, idx = 0.0, None
        for i in range(s + 1, e):
            x0, y0 = points[i]
            d = abs(dy * x0 - dx * y0 + x2 * y1 - y2 * x1) / norm if (dx or dy) else math.hypot(x0 - x1, y0 - y1)
            if d > best:
                best, idx = d, i
        if idx is not None and best > eps:
            keep.add(idx)
            stack.append((s, idx))
            stack.append((idx, e))
    return [points[i] for i in sorted(keep)]


def silhouette_svg(geojson):
    polys = [[[(float(x), float(y)) for x, y, *_ in ring] for ring in p] for p in rings_of(geojson)]
    polys = [p for p in polys if p and len(p[0]) >= 3]
    # Antimeridian (Russia, Fiji, Kiribati...): shift negative longitudes.
    lons = [x for p in polys for x, _ in p[0]]
    if min(lons) < -150 and max(lons) > 150:
        polys = [[[(x + 360 if x < 0 else x, y) for x, y in r] for r in p] for p in polys]
    # Keep the main polygon and whatever is close to it (e.g. drops overseas territories).
    infos = []
    for p in polys:
        bx = bbox(p[0])
        infos.append((p, ring_area(p[0]), ((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)))
    main, main_area, main_c = max(infos, key=lambda t: t[1])
    mb = bbox(main[0])
    diag = max(math.hypot(mb[2] - mb[0], mb[3] - mb[1]), 1.0)
    kept = []
    for p, area, c in infos:
        dist = math.hypot(c[0] - main_c[0], c[1] - main_c[1])
        if area < main_area * 0.0005 and p is not main:
            continue
        if dist <= diag or (area >= 0.05 * main_area and dist <= 2.5 * diag):
            kept.append(p)
    # Equirectangular projection corrected for the mean latitude.
    allpts = [pt for p in kept for pt in p[0]]
    x0, y0, x1, y1 = bbox(allpts)
    k = math.cos(math.radians((y0 + y1) / 2))
    w, h = (x1 - x0) * k, (y1 - y0)
    scale = 1000 / max(w, h, 1e-9)
    eps = 2.0  # in SVG units (1000-unit frame)
    paths = []
    for p in kept:
        for ring in p:
            pts = [((x - x0) * k * scale, (y1 - y) * scale) for x, y in ring]
            pts = rdp(pts, eps)
            if len(pts) < 4:
                continue
            paths.append("M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + "Z")
    W, H = math.ceil(w * scale), math.ceil(h * scale)
    pad = 20
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad} {-pad} {W + 2 * pad} {H + 2 * pad}">'
            f'<path fill="#2f4858" fill-rule="evenodd" d="{"".join(paths)}"/></svg>\n')


# ---------------------------------------------------------------- main

def main():
    skip_sil = "--skip-silhouettes" in sys.argv
    print("Querying Wikidata…")
    rows = wm.sparql(QUERY)
    countries = {}
    for r in rows:
        qid = wm.qid_from_uri(r["c"])
        c = countries.setdefault(qid, {"qid": qid, "iso": r["iso"], "label": r["label"],
                                       "flags": set(), "shapes": set(), "caps": {}})
        if r.get("flag"):
            c["flags"].add(wm.commons_file_from_uri(r["flag"]))
        if r.get("shape"):
            c["shapes"].add(wm.geoshape_from_uri(r["shape"]))
        if r.get("cap"):
            c["caps"][wm.qid_from_uri(r["cap"])] = r["capLabel"]
    print(f"{len(countries)} countries")

    problems = []
    for c in countries.values():
        if c["iso"] not in REGION_OF:
            problems.append(f"{c['label']} ({c['iso']}): no region")
        if len(c["flags"]) != 1:
            problems.append(f"{c['label']}: {len(c['flags'])} flags {sorted(c['flags'])}")
        if len(c["shapes"]) != 1:
            problems.append(f"{c['label']}: {len(c['shapes'])} outlines {sorted(c['shapes'])}")
        caps = c["caps"]
        if c["iso"] in CAPITAL_OVERRIDES:
            want = CAPITAL_OVERRIDES[c["iso"]]
            if want not in caps.values() and caps:
                problems.append(f"{c['label']}: forced capital {want} not in {sorted(caps.values())}")
        elif len(caps) != 1:
            problems.append(f"{c['label']}: capitals {sorted(caps.values())}")
    missing_iso = set(REGION_OF) - {c["iso"] for c in countries.values()}
    if missing_iso:
        problems.append(f"ISO codes from the regions table missing in Wikidata: {sorted(missing_iso)}")

    print("Fetching flag metadata (Commons)…")
    flag_files = [sorted(c["flags"])[0] for c in countries.values() if c["flags"]]
    flag_info = wm.commons_image_info(flag_files)
    for f, lic in LICENSE_OVERRIDES.items():
        if f in flag_info and not flag_info[f]["license"]:
            info = flag_info[f]
            info["license"] = lic
            info["credit"] = info["credit"].replace(" — , ", f" — {lic}, ")
    for f in flag_files:
        if f not in flag_info:
            problems.append(f"Flag not found on Commons: {f}")
        elif not wm.is_free_license(flag_info[f]["license"]):
            problems.append(f"Non-free license for {f}: {flag_info[f]['license']}")

    print("Taking Wikidata snapshot (for the weekly check)…")
    entities = wm.wikidata_entities(list(countries))

    items = []
    SIL_DIR.mkdir(parents=True, exist_ok=True)
    for c in sorted(countries.values(), key=lambda c: c["iso"]):
        iso = c["iso"]
        name = NAME_OVERRIDES.get(iso, c["label"])
        name = name[0].upper() + name[1:]
        capital = CAPITAL_OVERRIDES.get(iso) or (next(iter(c["caps"].values())) if c["caps"] else None)
        flag_file = sorted(c["flags"])[0] if c["flags"] else None
        shape = sorted(c["shapes"])[0] if c["shapes"] else None
        item = {"id": c["qid"], "name": name}
        if flag_file and flag_file in flag_info:
            item["flag"] = flag_info[flag_file]
        if shape:
            svg_path = SIL_DIR / f"{iso.lower()}.svg"
            if not skip_sil or not svg_path.exists():
                print(f"  silhouette {iso} ({shape})")
                try:
                    svg_path.write_text(silhouette_svg(wm.commons_geoshape(shape)), encoding="utf-8")
                except Exception as e:  # noqa: BLE001
                    problems.append(f"{name}: silhouette failed for {shape}: {e}")
                time.sleep(0.3)
            if svg_path.exists():
                item["silhouette"] = {
                    "url": f"{SIL_URL}/{iso.lower()}.svg",
                    "source": "https://commons.wikimedia.org/wiki/" + shape.replace(" ", "_"),
                    "credit": f"Contour d'après {shape} (Wikimedia Commons, Natural Earth) — CC0",
                    "license": "CC0",
                    "file": shape,
                }
        if capital:
            item["capital"] = capital
        item["region"] = REGION_OF.get(iso)
        item["wikidata"] = wm.wikidata_snapshot(entities[c["qid"]], SNAPSHOT_KEYS)
        items.append(item)

    items.sort(key=lambda i: i["name"].lower().translate(str.maketrans("éèêëàâäîïôöûüùçÉÈÊÎ", "eeeeaaaiioouuucEEEI")))
    dataset = {
        "id": "pays-du-monde",
        "title": "Pays du monde",
        "description": "Drapeaux, silhouettes, capitales et régions des pays du monde.",
        "language": "fr",
        "itemLabel": "pays",
        "balanceGroups": True,  # each region has the same chance of being picked
        "attributes": {
            "name": {"label": "Nom", "type": "text", "role": "title"},
            "flag": {"label": "Drapeau", "type": "image", "border": True},
            "silhouette": {"label": "Silhouette", "type": "image"},
            "capital": {"label": "Capitale", "type": "text"},
            "region": {"label": "Région du monde", "type": "text", "role": "group"},
        },
        "questionTypes": QUESTION_TYPES,
        "items": items,
    }
    OUT_JSON.write_text(json.dumps(dataset, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_JSON.relative_to(ROOT)} ({len(items)} countries)")
    if problems:
        print("\nTo check:")
        for p in problems:
            print("  -", p)


if __name__ == "__main__":
    main()
