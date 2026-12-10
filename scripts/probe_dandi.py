"""Which parts of a dandiset does the DANDI semantic search (Neurosift) search?

Like probe_engines.py, for DANDI. For a random sample of dandisets we take words
that occur in only one part of the dandiset (title and description, the other
dandiset metadata, file names, the metadata of one file) and in no part of any
other sampled dandiset, and search for each word.

The engine ranks all dandisets by embedding similarity and returns the top 20,
whatever the word. So "found" means: in the top 20 of about 690. By chance that
happens in about 3% of searches.

    python scripts/probe_dandi.py     # writes data/probes/dandi.csv
"""

import csv
import json
import random
import re
import sys
import time
import urllib.request
from pathlib import Path

from probe_engines import DICT, get, pick, stamp, strings, words

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "probes" / "dandi.csv"
DANDI = ROOT / "data" / "growth" / "raw" / "dandi.json"
S3 = "https://dandiarchive.s3.amazonaws.com/dandisets"
SEARCH = "https://dandi-index.catalystneuro.com/api/dandi-semantic-search"
SAMPLE, SEED = 15, 0
PARTS = ["title and description", "other dandiset metadata", "file names", "metadata of one file"]


def parts(ds):
    """Read from the manifests DANDI writes to its public S3 bucket, not from its
    API: the API was down (503) on the day of the test."""
    meta = json.loads(get(f"{S3}/{ds}/draft/dandiset.jsonld"))
    out = {PARTS[0]: f"{meta.get('name', '')} {meta.get('description', '')}"}
    rest = {k: v for k, v in meta.items() if k not in ("name", "description", "citation", "assetsSummary")}
    rest["assetsSummary"] = {k: v for k, v in (meta.get("assetsSummary") or {}).items() if k != "dataStandard"}
    out[PARTS[1]] = " ".join(s for k, s in strings(rest) if s != k and not s.startswith("http"))
    req = urllib.request.Request(f"{S3}/{ds}/draft/assets.jsonld", method="HEAD")
    if int(urllib.request.urlopen(req, timeout=60).headers.get("Content-Length", 0)) > 5_000_000:
        raise ValueError("too many files")
    assets = json.loads(get(f"{S3}/{ds}/draft/assets.jsonld"))
    if assets:
        out[PARTS[2]] = " ".join(re.sub(r"sub-[^_/]+|ses-[^_/]+|[_\-./+]", " ", a["path"]) for a in assets)
        am = {k: v for k, v in assets[0].items() if k not in ("path", "contentUrl", "digest", "id", "identifier")}
        out[PARTS[3]] = " ".join(s for k, s in strings(am) if s != k and not s.startswith("http"))
    return out


def search(word):
    d = json.loads(get(SEARCH, {"query": word}))
    return d.get("dandisetIds", [])


def main():
    ids = [r["identifier"] for r in json.loads(DANDI.read_text())["records"]]
    random.Random(SEED).shuffle(ids)
    known = {w.strip().lower() for w in DICT.read_text(errors="replace").split("\n")}
    sample = {}
    for ds in ids:
        if len(sample) >= SAMPLE:
            break
        try:
            sample[ds] = parts(ds)
        except (OSError, ValueError, KeyError):
            continue
        print(ds, "read", file=sys.stderr)

    everything = {ds: set().union(*(words(t) for t in texts.values())) for ds, texts in sample.items()}
    rows = []
    for ds, texts in sample.items():
        elsewhere = set().union(*(w for d, w in everything.items() if d != ds))
        seen = set()
        for part in PARTS:
            if part not in texts:
                continue
            cand = sorted(words(texts[part]) - seen - elsewhere, key=lambda w: (-len(w), w))
            seen |= words(texts[part])
            for w, kind, n in pick(cand, known):
                try:
                    hits = search(w)
                except (OSError, ValueError):
                    continue
                rank = hits.index(ds) + 1 if ds in hits else ""
                rows.append([ds, part, w, kind, n, "found" if rank else "not found", rank, stamp()])
                time.sleep(0.5)
        print(ds, "done", file=sys.stderr)

    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dandiset", "part", "word", "kind", "papers_in_europe_pmc", "result", "rank", "searched_at"])
        w.writerows(rows)
    summary = {}
    for _, part, _, kind, _, res, _, _ in rows:
        summary.setdefault((part, kind), [0, 0])[res == "found"] += 1
    for key in sorted(summary, key=lambda k: (PARTS.index(k[0]), k[1])):
        miss, hit = summary[key]
        print(*key, f"found {hit} of {hit + miss}", sep=" | ")


if __name__ == "__main__":
    main()
