"""Which parts of an OpenNeuro dataset does Scigantic's search actually cover?

For a random sample of OpenNeuro datasets, take words that occur in only one
part of the dataset (README, file names, a BIDS sidecar, participants.tsv) and
in none of the fields Scigantic shows for it (title, summary, author). Search
Scigantic's public API for each word and record whether the dataset comes back.

A probe counts only if it is conclusive: the search returned fewer than LIMIT
hits, so all of them were seen. (The API caps results at 200 without saying
that more exist, so a larger result list cannot show that a dataset is missing.)
Very common words are skipped for the same reason.

    python scripts/probe_scigantic.py            # writes data/probes/scigantic.csv
"""

import csv
import json
import random
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "probes" / "scigantic.csv"
OPENNEURO = ROOT / "data" / "growth" / "raw" / "openneuro.json"
API = "https://api.scigantic.com/api/archives"
S3 = "https://s3.amazonaws.com/openneuro.org"
UA = {"User-Agent": "dataset-search-survey-probe"}
SAMPLE, SEED, PER_PART, MAX_TRIES, LIMIT = 25, 0, 2, 8, 100
WORD = re.compile(r"[A-Za-z][A-Za-z\-]{7,}[A-Za-z]")


def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def s3_keys(ds):
    xml = get(f"{S3}?list-type=2&max-keys=1000&prefix={ds}/")
    return re.findall(r"<Key>([^<]*)</Key>", xml)


def search(q):
    d = json.loads(get(f"{API}?search={urllib.parse.quote(q)}&limit={LIMIT}"))
    return [x.get("sourceId") for x in d["data"]], d.get("hasMore", False), d.get("total")


def record(ds):
    ids_recs = json.loads(get(f"{API}?search={ds}&limit=20"))["data"]
    for r in ids_recs:
        if r.get("sourceId") == f"openneuro:{ds}":
            return r
    return None


def words(text):
    return {w.lower() for w in WORD.findall(text)}


def parts(ds, keys):
    """Text of each part of the dataset that could be indexed."""
    out = {}
    for name in ("README", "README.md", "README.txt"):
        if f"{ds}/{name}" in keys:
            out["README"] = get(f"{S3}/{ds}/{name}")
            break
    rel = [k[len(ds) + 1:] for k in keys]
    out["file names"] = " ".join(
        re.sub(r"[_\-./]", " ", re.sub(r"sub-\w+|ses-\w+|run-\d+", " ", k)) for k in rel)
    side = [k for k in keys if k.endswith(".json") and k.count("/") <= 3
            and not k.endswith("dataset_description.json") and "/.datalad/" not in k]
    if side:
        try:
            out["BIDS sidecar"] = " ".join(
                str(v) for v in json.loads(get(f"{S3}/{side[0]}")).values() if isinstance(v, str))
        except (ValueError, OSError):
            pass
    if f"{ds}/participants.tsv" in keys:
        out["participants.tsv header"] = get(f"{S3}/{ds}/participants.tsv").split("\n")[0]
    return out


def main():
    ids = [r["id"] for r in json.loads(OPENNEURO.read_text())["records"]]
    random.Random(SEED).shuffle(ids)
    rows, done = [], 0
    for ds in ids:
        if done >= SAMPLE:
            break
        try:
            rec = record(ds)
            if rec is None:
                continue
            keys = s3_keys(ds)
            if len(keys) >= 1000:          # listing truncated: skip very large datasets
                continue
            shown = words(" ".join(str(rec.get(f, "")) for f in ("title", "displayTitle", "summary", "author")))
            texts = parts(ds, keys)
        except OSError:
            continue
        done += 1
        seen = set(shown)
        for part, text in texts.items():
            cand = sorted(words(text) - seen, key=lambda w: (-len(w), w))
            seen |= words(text)
            tried = tries = 0
            for w in cand:
                if tried >= PER_PART or tries >= MAX_TRIES:
                    break
                tries += 1
                try:
                    hits, more, total = search(w)
                except OSError:
                    continue
                found = f"openneuro:{ds}" in hits
                if total is None or total >= LIMIT:
                    continue                 # inconclusive: too many hits to see them all
                tried += 1
                rows.append([ds, part, w, total, "found" if found else "not found",
                             datetime.now(timezone.utc).isoformat(timespec="seconds")])
                time.sleep(0.5)
        print(ds, "done")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "part", "word", "total_hits", "result", "searched_at"])
        w.writerows(rows)
    summary = {}
    for _, part, _, _, res, _ in rows:
        summary.setdefault(part, [0, 0])[res == "found"] += 1
    for part, (miss, hit) in summary.items():
        print(f"{part}: found {hit} of {hit + miss}")


if __name__ == "__main__":
    main()
