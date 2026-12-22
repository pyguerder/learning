#!/usr/bin/env python3
"""Weekly dataset check.

For each dataset listed in data/datasets.json, checks:
  1. the structure (attributes, question types, unique IDs, image credits and licenses);
  2. that every image is reachable (remote URL responds, or local file exists);
  3. that the Wikidata values stored in `item.wikidata` have not changed
     (item deleted or merged, label, capital, flag, outline…), except the photo (P18).

Usage: python3 tools/check_datasets.py [--no-urls] [--no-wikidata] [dataset_id ...]
Exits with code 1 if any problem is found. If GITHUB_STEP_SUMMARY is set, a Markdown report is written to it.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikimedia as wm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Not compared: another photo on Wikidata does not make ours wrong (its URL is checked separately).
IGNORED_WIKIDATA_KEYS = {"P18"}


def check_structure(ds, problems):
    attrs = ds.get("attributes", {})
    for key in ("id", "title", "language", "attributes", "items"):
        if key not in ds:
            problems.append(f"Missing required field: {key}")
    for qt in ds.get("questionTypes", []):
        for k in ("given", "find"):
            if qt.get(k) not in attrs:
                problems.append(f"Question type {qt.get('id')}: unknown attribute {qt.get(k)!r}")
        for a in (qt.get("where") or {}):
            if a not in attrs:
                problems.append(f"Question type {qt.get('id')}: filter on unknown attribute {a!r}")
        if "choices" in qt and not (isinstance(qt["choices"], int) and qt["choices"] >= 2):
            problems.append(f"Question type {qt.get('id')}: invalid choices {qt['choices']!r}")
        if qt.get("mode", "single") not in ("single", "match"):
            problems.append(f"Question type {qt.get('id')}: unknown mode {qt.get('mode')!r}")
    qt_ids = {qt.get("id") for qt in ds.get("questionTypes", [])}
    for qt in ds.get("questionTypes", []):
        for dep in (qt.get("unlock") or {}).get("after", []):
            if dep not in qt_ids:
                problems.append(f"Question type {qt.get('id')}: unlocks after unknown type {dep!r}")
    seen = set()
    for it in ds.get("items", []):
        iid = it.get("id")
        if not iid or iid in seen:
            problems.append(f"Missing or duplicate ID: {iid!r}")
        seen.add(iid)
        for a, d in attrs.items():
            v = it.get(a)
            if v is None or d.get("type") != "image":
                continue
            if not isinstance(v, dict) or not v.get("url"):
                problems.append(f"{iid} / {a}: image without URL")
                continue
            if not v.get("credit"):
                problems.append(f"{iid} / {a}: missing credits")
            if not wm.is_free_license(v.get("license")):
                problems.append(f"{iid} / {a}: non-free or missing license ({v.get('license')!r})")


RATE_LIMITED = (429, 503)  # "too many requests": says nothing about the URL itself


def _request_status(url, method, headers):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": wm.USER_AGENT, **headers})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, None
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Retry-After")


def url_status(url, retries=3):
    """HTTP status of a URL (HEAD, then a 1-byte GET for servers that reject HEAD); waits and
    retries when the server is rate limiting."""
    for attempt in range(retries):
        try:
            status, retry_after = _request_status(url, "HEAD", {})
            if status in (403, 405) or status in RATE_LIMITED:
                status, retry_after = _request_status(url, "GET", {"Range": "bytes=0-0"})
        except Exception as e:  # noqa: BLE001
            return str(e)
        if status not in RATE_LIMITED or attempt == retries - 1:
            return status
        wait = int(retry_after) if (retry_after or "").isdigit() else 10 * (attempt + 1)
        time.sleep(min(wait, 120))
    return status


def check_urls(ds, problems, notes):
    attrs = ds["attributes"]
    commons, remote = [], []
    for it in ds["items"]:
        for a, d in attrs.items():
            v = it.get(a)
            if d.get("type") != "image" or not isinstance(v, dict) or not v.get("url"):
                continue
            url = v["url"]
            name = wm.commons_file_from_upload_url(url)
            if name:
                commons.append((it["id"], a, url, name))
            elif re.match(r"^https?://", url):
                remote.append((it["id"], a, url))
            elif not (ROOT / url).is_file():
                problems.append(f"{it['id']} / {a}: local file missing ({url})")
    # Commons files: existence checked through the API, 50 files per call, instead of one request
    # per image to upload.wikimedia.org (which rate-limits shared CI addresses with HTTP 429)
    missing = wm.commons_missing_files([name for *_, name in commons]) if commons else set()
    for iid, a, url, name in commons:
        if name in missing:
            problems.append(f"{iid} / {a}: Commons file deleted or renamed ({name}) {url}")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda t: (t, url_status(t[2])), remote))
    limited = 0
    for (iid, a, url), status in results:
        if status in RATE_LIMITED:
            limited += 1
            print(f"  warning: {iid} / {a}: not checked, server rate limiting ({status}) {url}")
        elif not isinstance(status, int) or status >= 400:
            problems.append(f"{iid} / {a}: dead URL ({status}) {url}")
    notes.append(f"{len(commons)} Commons files and {len(remote)} other URLs checked")
    if limited:
        notes.append(f"{limited} not checked (rate limited)")


def check_wikidata(ds, problems):
    items = [it for it in ds["items"] if isinstance(it.get("wikidata"), dict) and re.match(r"^Q\d+$", it["id"])]
    if not items:
        return 0
    title_attr = next((a for a, d in ds["attributes"].items() if d.get("role") == "title"), "name")
    entities = wm.wikidata_entities([it["id"] for it in items])
    for it in items:
        ent = entities.get(it["id"])
        label = it.get(title_attr) or it["id"]
        if not ent or "missing" in ent:
            problems.append(f"{label} ({it['id']}): Wikidata item deleted")
            continue
        if ent.get("id") != it["id"]:
            problems.append(f"{label} ({it['id']}): Wikidata item merged into {ent.get('id')}")
        current = wm.wikidata_snapshot(ent, list(it["wikidata"]), ds.get("language", "fr"))
        for k, old in it["wikidata"].items():
            if k not in IGNORED_WIKIDATA_KEYS and current[k] != old:
                problems.append(f"{label} ({it['id']}): {k} changed in Wikidata: {old} → {current[k]}")
    return len(items)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    do_urls = "--no-urls" not in sys.argv
    do_wd = "--no-wikidata" not in sys.argv
    catalog = json.loads((DATA / "datasets.json").read_text(encoding="utf-8"))
    report = ["# Dataset check", ""]
    total = 0
    for entry in catalog:
        if args and entry["id"] not in args:
            continue
        problems = []
        path = DATA / entry["file"]
        try:
            ds = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            problems.append(f"Unreadable file: {e}")
            ds = None
        notes = []
        if ds:
            if ds.get("id") != entry["id"]:
                problems.append(f"File id ({ds.get('id')}) differs from catalog ({entry['id']})")
            check_structure(ds, problems)
            if do_urls:
                check_urls(ds, problems, notes)
            if do_wd:
                notes.append(f"{check_wikidata(ds, problems)} Wikidata items compared")
        title = f"{entry['title']} ({entry['file']})"
        print(f"== {title}: {', '.join(notes)}")
        report.append(f"## {title}")
        report.append(f"_{', '.join(notes)}_")
        if problems:
            for p in problems:
                print("  -", p)
                report.append(f"- {p}")
        else:
            print("  no problems")
            report.append("No problems.")
        report.append("")
        total += len(problems)
    print(f"\n{total} problem(s).")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("\n".join(report) + "\n")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
