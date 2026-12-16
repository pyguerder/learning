"""Shared helpers for querying Wikidata and Wikimedia Commons (stdlib only)."""

import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "learning-game-builder/0.1 (educational quiz project; python-urllib)"
SPARQL_URL = "https://query.wikidata.org/sparql"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

# Accepted licenses (free images). Matched against the lowercased LicenseShortName.
FREE_LICENSE_PATTERNS = [
    r"^public domain$",
    r"^pd\b",
    r"^cc0",
    r"^cc by(-sa)? [0-9.]+",
    r"^cc-by(-sa)?-[0-9.]+",
    r"^cc by(-sa)?$",
    r"^ogl",  # Open Government Licence (free reuse)
]


def http_get(url, params=None, accept=None, retries=3):
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if attempt == retries - 1 or e.code not in (429, 500, 502, 503, 504):
                raise
            wait = int(e.headers.get("Retry-After") or 0) or (65 if e.code == 429 else 5 * (attempt + 1))
            print(f"  HTTP {e.code}, retrying in {wait} s…")
            time.sleep(wait)
        except urllib.error.URLError:
            if attempt == retries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def http_get_json(url, params=None):
    return json.loads(http_get(url, params))


def sparql(query):
    data = http_get(SPARQL_URL, {"query": query, "format": "json"}, accept="application/sparql-results+json")
    rows = json.loads(data)["results"]["bindings"]
    return [{k: v["value"] for k, v in row.items()} for row in rows]


def qid_from_uri(uri):
    return uri.rsplit("/", 1)[-1]


def commons_file_from_uri(uri):
    """'http://commons.wikimedia.org/wiki/Special:FilePath/Flag%20of%20France.svg' -> 'Flag of France.svg'"""
    return urllib.parse.unquote(uri.rsplit("/", 1)[-1]).replace("_", " ")


def geoshape_from_uri(uri):
    """'http://commons.wikimedia.org/data/main/Data:South+Africa.map' -> 'Data:South Africa.map'"""
    return urllib.parse.unquote_plus(uri.rsplit("/", 1)[-1]).replace("_", " ")


def strip_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def is_free_license(short_name):
    s = (short_name or "").strip().lower()
    return any(re.search(p, s) for p in FREE_LICENSE_PATTERNS)


def commons_image_info(filenames, width=330):
    """Return {filename: {url, source, credit, license, file}} for Commons files."""
    out = {}
    names = list(dict.fromkeys(filenames))
    for i in range(0, len(names), 50):
        batch = names[i:i + 50]
        d = http_get_json(COMMONS_API, {
            "action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|extmetadata", "iiurlwidth": width,
            "titles": "|".join("File:" + n for n in batch),
        })
        normalized = {n["to"]: n["from"] for n in d["query"].get("normalized", [])}
        for page in d["query"]["pages"].values():
            if "imageinfo" not in page:
                continue
            title = page["title"]
            original = normalized.get(title, title)[len("File:"):]
            ii = page["imageinfo"][0]
            meta = ii.get("extmetadata", {})
            artist = strip_html(meta.get("Artist", {}).get("value", ""))
            if re.search(r"file history|unknown|see below|voir ci-dessous", artist, re.I):
                artist = "Contributeurs Wikimedia Commons"
            if len(artist) > 120:
                artist = artist[:117] + "…"
            lic = strip_html(meta.get("LicenseShortName", {}).get("value", ""))
            thumb = ii.get("thumburl") or ii["url"]
            thumb = thumb.split("?", 1)[0]
            out[original] = {
                "url": thumb,
                "source": ii["descriptionurl"],
                "credit": f"{artist or 'Auteur inconnu'} — {lic}, via Wikimedia Commons",
                "license": lic,
                "file": original,
            }
        time.sleep(0.5)
    return out


def commons_file_from_upload_url(url):
    """File name of a Commons file URL (upload. or thumb.wikimedia.org, original or thumbnail), else None.
    '.../commons/thumb/e/e8/A_b.jpg/330px-A_b.jpg' and '.../commons/e/e8/A_b.jpg' -> 'A b.jpg'"""
    m = re.match(r"^https?://(?:upload|thumb)\.wikimedia\.org/wikipedia/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/?#]+)", url)
    return urllib.parse.unquote(m.group(1)).replace("_", " ") if m else None


def commons_missing_files(filenames):
    """Subset of the given Commons file names that do not exist (one API call per 50 files)."""
    missing = set()
    names = list(dict.fromkeys(filenames))
    for i in range(0, len(names), 50):
        batch = names[i:i + 50]
        d = http_get_json(COMMONS_API, {
            "action": "query", "format": "json", "titles": "|".join("File:" + n for n in batch),
        })
        normalized = {n["to"]: n["from"] for n in d["query"].get("normalized", [])}
        for page in d["query"]["pages"].values():
            # a file hosted on Commons has a page with "missing" only if it does not exist at all
            if "missing" in page and page.get("imagerepository") != "shared":
                title = page["title"]
                missing.add(normalized.get(title, title)[len("File:"):])
        time.sleep(0.5)
    return missing


def commons_geoshape(name):
    """Download a Data:*.map file from Commons (GeoJSON + metadata)."""
    title = name if name.startswith("Data:") else "Data:" + name
    return json.loads(http_get("https://commons.wikimedia.org/w/index.php",
                               {"title": title, "action": "raw"}))


def wikidata_entities(qids, props="labels|claims", languages="fr"):
    out = {}
    qids = list(dict.fromkeys(qids))
    size = 20
    for i in range(0, len(qids), size):
        batch = qids[i:i + size]
        d = http_get_json(WIKIDATA_API, {
            "action": "wbgetentities", "format": "json", "ids": "|".join(batch),
            "props": props, "languages": languages,
        })
        if "error" in d:
            raise RuntimeError(f"wbgetentities: {d['error']}")
        out.update(d.get("entities", {}))
        time.sleep(0.5)
    # Merged item: the API returns the target entity under the requested ID.
    missing = [q for q in qids if q not in out]
    if missing:
        raise RuntimeError(f"Wikidata entities not returned: {missing}")
    return out


def truthy_values(entity, prop):
    """Truthy values of a property (preferred rank if any, otherwise normal)."""
    claims = entity.get("claims", {}).get(prop, [])
    preferred = [c for c in claims if c.get("rank") == "preferred"]
    chosen = preferred or [c for c in claims if c.get("rank") == "normal"]
    values = []
    for c in chosen:
        dv = c.get("mainsnak", {}).get("datavalue")
        if not dv:
            continue
        v = dv["value"]
        if isinstance(v, dict) and "id" in v:
            v = v["id"]
        elif isinstance(v, str):
            v = v.replace("_", " ")
        values.append(v)
    return sorted(set(values), key=str)


def wikidata_snapshot(entity, keys, language="fr"):
    """Comparable snapshot of an item's Wikidata values: {"label": ..., "P36": [...], ...}."""
    snap = {}
    for k in keys:
        if k == "label":
            snap[k] = entity.get("labels", {}).get(language, {}).get("value")
        else:
            snap[k] = truthy_values(entity, k)
    return snap
