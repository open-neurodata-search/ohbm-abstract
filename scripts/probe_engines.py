"""Which parts of an OpenNeuro dataset do BIDS-Eye, NEMAR search and Scigantic search?

One sample of OpenNeuro datasets that NEMAR mirrors, so that all three engines
hold them. For each dataset we take words that occur in only one part of it
(dataset_description.json, README, file names, a BIDS sidecar, the header of
participants.tsv) and in no part of any other sampled dataset. Every word is
sent to every engine; we record whether the dataset comes back.

Each word has a kind. An "ordinary" word is in the system word list or in 10 or
more papers in Europe PMC. A "compound" is in neither but is made of dictionary
words ("moodinduction"). An "identifier" is the rest ("icaweights"). Only an
identifier that returns the dataset shows that the part is searched: ordinary
words and compounds can also match by meaning.

A second set of words tests absence: words that occur in the sidecars of several
sampled datasets and in no other part. If sidecars are searched, such a word
must return those datasets.

    python scripts/probe_engines.py words                 # data/probes/words.csv, words_common.csv
    python scripts/probe_engines.py search "NEMAR search" # adds that engine to engines.csv, engines_common.csv

BIDS-Eye allows a signed-out visitor 20 searches a day. Set BIDSEYE_COOKIE to the
cookie of a signed-in session to run it.
"""

import csv
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "probes"
WORDS, COMMON = DIR / "words.csv", DIR / "words_common.csv"
OUT, OUT_COMMON = DIR / "engines.csv", DIR / "engines_common.csv"
S3 = "https://s3.amazonaws.com/openneuro.org"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
UA = {"User-Agent": "dataset-search-survey-probe"}
SAMPLE, SEED, RARE, COMMON_MIN, COMMON_MAX = 15, 0, 10, 3, 8
PER_KIND = {"identifier": 3, "compound": 2, "ordinary": 1}
WORD = re.compile(r"[A-Za-z]{9,30}")
COLUMN = re.compile(r"[A-Za-z]{5,30}")          # participants.tsv columns are short
RECORDING = re.compile(r"_(eeg|meg|ieeg|nirs|bold|T1w|dwi)\.json$")
DICT = Path("/usr/share/dict/words")
PARTS = ["dataset_description.json", "README", "task labels", "file names", "BIDS sidecar",
         "participants.tsv header"]


def get(url, data=None, headers=None, timeout=90):
    headers = {**UA, **(headers or {})}
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---- step 1: the datasets and the words ---------------------------------------

def s3_keys(ds):
    xml = get(f"{S3}?list-type=2&max-keys=1000&prefix={ds}/")
    return re.findall(r"<Key>([^<]*)</Key>", xml)


def strings(x, key=""):
    """(JSON key, string) for every key and every string value of a JSON object."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield k, k
            yield from strings(v, k)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v, key)
    elif isinstance(x, str):
        yield key, x


def words(text):
    return {w.lower() for w in WORD.findall(text)}


def parts(ds, keys):
    """Text of each part of the dataset; for the sidecar also word -> JSON key."""
    out, field = {}, {}
    if f"{ds}/dataset_description.json" in keys:
        try:
            dd = json.loads(get(f"{S3}/{ds}/dataset_description.json"))
            out[PARTS[0]] = " ".join(s for k, s in strings(dd) if s != k)   # values only
        except ValueError:
            pass
    for name in ("README", "README.md", "README.txt"):
        if f"{ds}/{name}" in keys:
            out["README"] = get(f"{S3}/{ds}/{name}")
            break
    rel = [k[len(ds) + 1:] for k in keys]
    # task labels are part of the file names, but engines may hold them as metadata
    out["task labels"] = " ".join(sorted({t for k in rel for t in re.findall(r"task-([A-Za-z0-9]+)", k)}))
    out["file names"] = " ".join(
        re.sub(r"[_\-./]", " ", re.sub(r"(sub|ses|run|task)-[A-Za-z0-9]+", " ", k)) for k in rel)
    side = [k for k in keys if k.endswith(".json") and k.count("/") <= 3
            and not k.endswith("dataset_description.json") and "/.datalad/" not in k]
    side = [k for k in side if not k.endswith("participants.json")]
    # the sidecar of a recording first, then one other (often an events description)
    chosen = [k for k in side if RECORDING.search(k)][:1]
    chosen += [k for k in side if not RECORDING.search(k)][:1]
    for k in chosen:
        try:
            pairs = list(strings(json.loads(get(f"{S3}/{k}"))))
        except (ValueError, OSError):
            continue
        out["BIDS sidecar"] = out.get("BIDS sidecar", "") + " " + " ".join(s for _, s in pairs)
        for key, s in pairs:
            for w in words(s):
                field.setdefault(w, key)
    if f"{ds}/participants.tsv" in keys:
        out["participants.tsv header"] = get(f"{S3}/{ds}/participants.tsv").split("\n")[0]
    return out, field


def in_dictionary(word, known):
    stems = {word}
    for suf in ("s", "es", "ed", "ing", "ly"):
        if word.endswith(suf):
            stems |= {word[:-len(suf)], word[:-len(suf)] + "e"}
    return bool(stems & known)


def papers(word):
    q = urllib.parse.quote(f'"{word}"')
    d = json.loads(get(f"{EPMC}?query={q}&format=json&resultType=idlist&pageSize=1"))
    time.sleep(0.2)
    return d.get("hitCount", 0)


def compound(word, known, pieces=4):
    """True if the word is two to four dictionary words written together."""
    if pieces == 0:
        return False
    return any(in_dictionary(word[:i], known) and (in_dictionary(word[i:], known) or compound(word[i:], known, pieces - 1))
               for i in range(3, len(word) - 2))


def pick(cand, known):
    """Up to PER_KIND words of each kind from the candidates, longest first.
    Words in the word list are ordinary; the others are looked up in Europe PMC.
    An identifier made of dictionary words ("moodinduction") is a compound."""
    got, lookups = {"identifier": 0, "compound": 0, "ordinary": 0}, 0
    for w in cand:
        if all(got[k] >= PER_KIND[k] for k in got) or lookups >= 15:
            break
        if in_dictionary(w, known):
            kind, n = "ordinary", ""
        else:
            kind = "compound" if compound(w, known) else "identifier"
            if got[kind] >= PER_KIND[kind]:
                continue
            n, lookups = papers(w), lookups + 1
            if n >= RARE:
                kind = "ordinary"
        if got[kind] >= PER_KIND[kind]:
            continue
        got[kind] += 1
        yield w, kind, n


def choose_words():
    ids, offset = [], 0
    while True:
        rows = json.loads(get(f"https://api.nemar.org/datasets?limit=100&offset={offset}"))["datasets"]
        ids += [r["source_id"] for r in rows if r.get("source") == "openneuro" and r.get("source_id")]
        offset += 100
        if len(rows) < 100:
            break
    ids = sorted(set(ids))
    random.Random(SEED).shuffle(ids)
    known = {w.strip().lower() for w in DICT.read_text(errors="replace").split("\n")}

    sample = {}
    for ds in ids:
        if len(sample) >= SAMPLE:
            break
        try:
            keys = s3_keys(ds)
            if not keys or len(keys) >= 1000:      # not public on S3, or listing truncated
                continue
            sample[ds] = parts(ds, keys)
        except OSError:
            continue
        print(ds, "read", file=sys.stderr)

    everything = {ds: set().union(*(words(t) for t in texts.values())) for ds, (texts, _) in sample.items()}
    rows = []
    for ds, (texts, field) in sample.items():
        elsewhere = set().union(*(w for d, w in everything.items() if d != ds))
        seen = set()
        for part in PARTS:
            if part not in texts:
                continue
            if part.startswith("participants"):
                # short column names: keep those that occur nowhere else, in any sampled dataset
                rest = " ".join(t.lower() for d, (ts, _) in sample.items() for p, t in ts.items()
                                if (d, p) != (ds, part))
                mine = {c.lower() for c in COLUMN.findall(texts[part])}
                cand = sorted((c for c in mine if c not in rest), key=lambda w: (-len(w), w))
            else:
                cand = sorted(words(texts[part]) - seen - elsewhere, key=lambda w: (-len(w), w))
            seen |= words(texts[part])
            for w, kind, n in pick(cand, known):
                rows.append([ds, part, w, kind, n, field.get(w, "") if part == "BIDS sidecar" else ""])
    DIR.mkdir(parents=True, exist_ok=True)
    with WORDS.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "part", "word", "kind", "papers_in_europe_pmc", "sidecar_field"])
        w.writerows(rows)

    # Words common in the sampled sidecars and absent from every other part.
    side = {ds: words(texts.get("BIDS sidecar", "")) for ds, (texts, _) in sample.items()}
    other = set().union(*(words(t) for texts, _ in sample.values() for p, t in texts.items() if p != "BIDS sidecar"))
    count = {}
    for ws in side.values():
        for w in ws - other:
            count[w] = count.get(w, 0) + 1
    common = sorted((w for w, n in count.items() if n >= COMMON_MIN), key=lambda w: (-count[w], w))[:COMMON_MAX]
    with COMMON.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["word", "sampled_datasets_with_word_in_sidecar", "sampled_datasets", "datasets"])
        for c in common:
            w.writerow([c, count[c], len(side), " ".join(sorted(d for d, ws in side.items() if c in ws))])
    print(len(rows), "words;", len(common), "common sidecar words")


# ---- step 2: the engines. Each returns (ids returned, total hits, all seen?, note) ----

def bidseye(word, question=None):
    cookie = os.environ.get("BIDSEYE_COOKIE")
    head = {"Cookie": cookie} if cookie else {}
    q = question or f'datasets that mention "{word}"'
    d = json.loads(get("https://bidseye.xyz/api/query", {"question": q}, head))["answer"]
    ids, total = [x["accession_id"] for x in d.get("datasets", [])], d.get("total") or 0
    page = 1
    while len(ids) < min(total, 100) and d.get("query_id"):      # further pages cost no new search
        page += 1
        more = json.loads(get(f"https://bidseye.xyz/api/query/{d['query_id']}?page={page}&page_size=20", headers=head))
        new = [x["accession_id"] for x in more.get("datasets", [])]
        if not new:
            break
        ids += new
    labels = "; ".join(f.get("label", "") for f in d.get("filters", []))
    return ids, total, len(ids) >= total, labels


def nemar(word, question=None):
    u = f"https://api.nemar.org/datasets/search?q={urllib.parse.quote(word)}&limit=100&correct=0"
    d = json.loads(get(u))
    ids = [x["id"].replace("on", "ds", 1) for x in d["results"]]
    return ids, d.get("count"), len(ids) >= (d.get("count") or 0), d.get("method", "")


def scigantic(word, question=None):
    u = f"https://api.scigantic.com/api/archives?search={urllib.parse.quote(word)}&limit=100"
    d = json.loads(get(u))
    ids = [x.get("sourceId", "").replace("openneuro:", "") for x in d["data"]]
    total = d.get("total")
    return ids, total, total is not None and total < 100, ""


ENGINES = {"BIDS-Eye": (bidseye, 6.5), "NEMAR search": (nemar, 0.5), "Scigantic": (scigantic, 0.5)}


def ask(engine, word, question=None):
    fn, pause = ENGINES[engine]
    err = ""
    for attempt in range(2):
        try:
            out = fn(word, question)
            time.sleep(pause)
            return out
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}"
            if e.code == 429 and engine == "BIDS-Eye":
                sys.exit("BIDS-Eye refused the search (429): the daily limit is used up. Nothing more was written.")
            time.sleep(20)
        except (OSError, ValueError, KeyError) as e:
            err = str(e)
            time.sleep(20)
    return None, None, False, f"error: {err}"


def result(ds, hits, complete):
    if hits is None:
        return "error"
    if ds in hits:
        return "found"
    return "not found" if complete else "inconclusive"


def append(path, header, rows, engine):
    old = []
    if path.exists():
        with path.open(newline="") as f:
            old = [r for r in list(csv.reader(f))[1:] if r[0] != engine]
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(old + rows)


def search(engine):
    rows = []
    with WORDS.open(newline="") as f:
        for r in csv.DictReader(f):
            ds, part, w = r["dataset"], r["part"], r["word"]
            hits, total, complete, note = ask(engine, w)
            rows.append([engine, ds, part, w, r["kind"], "mention", total, result(ds, hits, complete), note, stamp()])
            if engine == "BIDS-Eye" and part in ("BIDS sidecar", "participants.tsv header"):
                # BIDS-Eye stores these as fields, not as text: ask for the field as well.
                key = r["sidecar_field"]
                q = (f'datasets whose participants.tsv has a column named "{w}"' if part.startswith("part")
                     else f'datasets with a sidecar field named "{w}"' if key.lower() == w or not key
                     else f'datasets with a sidecar field "{key}" that contains "{w}"')
                hits, total, complete, note = ask(engine, w, q)
                rows.append([engine, ds, part, w, r["kind"], "field", total, result(ds, hits, complete), note, stamp()])
    append(OUT, ["engine", "dataset", "part", "word", "kind", "question", "total_hits", "result", "note",
                 "searched_at"], rows, engine)

    crow = []
    with COMMON.open(newline="") as f:
        for r in csv.DictReader(f):
            holders = set(r["datasets"].split())
            hits, total, complete, note = ask(engine, r["word"])
            got = "error" if hits is None else len(holders & set(hits))
            crow.append([engine, r["word"], len(holders), got, total, "yes" if complete else "no", note, stamp()])
    append(OUT_COMMON, ["engine", "word", "sampled_datasets_with_word_in_sidecar", "of_these_returned",
                        "total_hits", "all_hits_seen", "note", "searched_at"], crow, engine)

    summary = {}
    for _, _, part, _, kind, q, _, res, _, _ in rows:
        summary.setdefault((q, part, kind), {}).setdefault(res, 0)
        summary[(q, part, kind)][res] += 1
    for key in sorted(summary, key=lambda k: (k[0], PARTS.index(k[1]), k[2])):
        print(engine, *key, summary[key], sep=" | ")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "words":
        choose_words()
    elif len(sys.argv) == 3 and sys.argv[1] == "search" and sys.argv[2] in ENGINES:
        search(sys.argv[2])
    else:
        sys.exit(__doc__)
