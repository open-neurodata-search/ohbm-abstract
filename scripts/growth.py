#!/usr/bin/env python3
"""Growth of open neuroscience archives: datasets added and papers mentioning them, per year.

Makes Fig. 1 of the survey abstract (survey.tex). The method, sources and
counting rules are written out in data/growth/README.md; keep the two in step.

  python3 scripts/growth.py            # use cached downloads where present
  python3 scripts/growth.py --refresh  # download everything again

Writes
  data/growth/raw/*.json        what each API returned, with source and retrieval time
  data/growth/counts.csv        per archive and year: datasets added, papers, denominators
  data/growth/queries.csv       every Europe PMC query sent, its hit count and when
  data/growth/sensitivity.csv   papers per 10,000 under each denominator, 2020 and 2025
  figures/fig1-growth.png       two panels, 1000 x 450 px
"""
import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "growth"
RAW = OUT / "raw"
FIG = ROOT / "figures" / "fig1-growth.png"

FIRST_YEAR, LAST_YEAR = 2012, 2025  # last full year; Europe PMC indexes late
DATASETS_FIRST_YEAR = 2016          # panel a: OpenNeuro's first dataset dates
PER = 10_000

# One fixed colour per archive (validated categorical palette, light mode).
# "epmc" is the Europe PMC search term for papers that mention the archive.
ARCHIVES = {
    "OpenNeuro": {"color": "#257de0", "epmc": '("OpenNeuro" OR "OpenfMRI")'},
    # "DANDI" alone also hits a district in Ethiopia and a herbal medicine, so a bare
    # "DANDI" counts only next to a neurophysiology term.
    "DANDI": {"color": "#f47230", "epmc": '("DANDI Archive" OR "dandiarchive" OR "10.48324" OR '
              '("DANDI" AND ("NWB" OR "Neurodata Without Borders" OR "BRAIN Initiative" OR '
              '"electrophysiology" OR "neurophysiology" OR "spike sorting" OR "calcium imaging")))'},
    # "NEMAR" alone mostly hits McNemar's test, so a bare "NEMAR" counts only
    # next to a term from its own field.
    "NEMAR": {"color": "#00b894", "epmc": '("nemar.org" OR ("NEMAR" AND ("OpenNeuro" OR '
              '"neuroelectromagnetic" OR "Neuroscience Gateway" OR "EEGLAB")))'},
}

# Denominators: how many open-access papers a year there are to mention anything.
# The figure uses DENOMINATOR; the others check that the trend does not hang on it.
DENOMINATORS = {
    "brain": '"brain"',
    "neuro": '("brain" OR "neuron" OR "neurons" OR "neural" OR "cortex" OR "cortical")',
    "all": None,  # every open-access paper of the year
}
DENOMINATOR = "brain"

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
OPENNEURO = "https://openneuro.org/crn/graphql"
DANDI = "https://api.dandiarchive.org/api/dandisets/?page_size=200&empty=false&embargoed=false"
UA = {"User-Agent": "ohbm-abstract-growth-script"}
# Caches written before retrieval times were recorded (all on this day).
UNRECORDED = "2026-12-10 (time not recorded)"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_json(url, data=None):
    headers = dict(UA)
    if data is not None:
        data = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except Exception:  # network hiccups: retry with back-off
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


# ---------------------------------------------------------------- datasets ---
def fetch_openneuro():
    query = """query($after: String) {
      datasets(first: 100, after: $after) {
        edges { node { id created publishDate } }
        pageInfo { hasNextPage endCursor }
      }
    }"""
    out, after = [], None
    while True:
        d = get_json(OPENNEURO, {"query": query, "variables": {"after": after}})
        page = d["data"]["datasets"]
        out += [e["node"] for e in page["edges"] if e and e.get("node")]
        if not page["pageInfo"]["hasNextPage"]:
            return out
        after = page["pageInfo"]["endCursor"]


def fetch_dandi():
    out, url = [], DANDI
    while url:
        d = get_json(url)
        out += [{"identifier": r["identifier"], "created": r["created"],
                 "embargo_status": r.get("embargo_status")} for r in d["results"]]
        url = d.get("next")
    return out


SOURCES = {
    "openneuro": (fetch_openneuro, OPENNEURO,
                  "GraphQL datasets(first: 100, after: cursor) { id created publishDate }, all pages"),
    "dandi": (fetch_dandi, DANDI, "all pages"),
}


def load_source(name, refresh):
    """An API dump with its provenance: {source, request, retrieved, records}."""
    path = RAW / f"{name}.json"
    fetch, url, request = SOURCES[name]
    if path.exists() and not refresh:
        d = json.loads(path.read_text())
        if isinstance(d, list):  # cache from before provenance was kept
            d = {"source": url, "request": request, "retrieved": UNRECORDED, "records": d}
            path.write_text(json.dumps(d, indent=1))
        return d
    d = {"source": url, "request": request, "retrieved": now(), "records": fetch()}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1))
    return d


def count_years(on, da):
    """Datasets added per archive and year, from the API records."""
    years = {
        "OpenNeuro": [(r.get("publishDate") or r["created"])[:4] for r in on],
        "DANDI": [r["created"][:4] for r in da if r.get("embargo_status") in (None, "OPEN")],
    }
    counts = {k: Counter(int(y) for y in v) for k, v in years.items()}
    return counts, {k: len(v) for k, v in years.items()}


# ------------------------------------------------------------------ papers ---
def epmc_query(term, year=None):
    """The Europe PMC query for a term; term None means every open-access paper."""
    q = "OPEN_ACCESS:y" if term is None else f"{term} AND OPEN_ACCESS:y"
    return f"{q} AND PUB_YEAR:{year}" if year is not None else q


def epmc_count(query):
    url = EPMC + "?" + urllib.parse.urlencode({"query": query, "format": "json", "pageSize": 1})
    return get_json(url)["hitCount"]


def all_queries():
    """(kind, name, year, query) for every count the figure and checks need."""
    out = []
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        for name, a in ARCHIVES.items():
            out.append(("archive", name, year, epmc_query(a["epmc"], year)))
        for name, term in DENOMINATORS.items():
            out.append(("denominator", name, year, epmc_query(term, year)))
    return out


def migrate_epmc_cache(old):
    """Counts saved as {year: {name: n}} before queries were kept: map each back
    to the exact query that produced it ("_all" was the "brain" denominator)."""
    counts = {}
    for year, row in old.items():
        for name, n in row.items():
            if name == "_all":
                q = epmc_query(DENOMINATORS["brain"], year)
            elif name in ARCHIVES:
                q = epmc_query(ARCHIVES[name]["epmc"], year)
            else:
                continue  # archives no longer in the figure
            counts[q] = {"hitCount": n, "retrieved": UNRECORDED}
    return {"endpoint": EPMC, "counts": counts}


def fetch_papers(refresh):
    """Hit count per exact query string. Each count is saved as it arrives, so an
    interrupted run continues where it stopped. Some queries take a minute."""
    path = RAW / "europepmc.json"
    cache = {"endpoint": EPMC, "counts": {}}
    if path.exists() and not refresh:
        cache = json.loads(path.read_text())
        if "counts" not in cache:
            cache = migrate_epmc_cache(cache)
    path.parent.mkdir(parents=True, exist_ok=True)
    for kind, name, year, q in all_queries():
        if q in cache["counts"]:
            continue
        cache["counts"][q] = {"hitCount": epmc_count(q), "retrieved": now()}
        path.write_text(json.dumps(cache, indent=1))
        print(kind, name, year, cache["counts"][q]["hitCount"], flush=True)
    path.write_text(json.dumps(cache, indent=1))
    return cache["counts"]


def papers(counts, name, year):
    return counts[epmc_query(ARCHIVES[name]["epmc"], year)]["hitCount"]


def denominator(counts, year, which=DENOMINATOR):
    return counts[epmc_query(DENOMINATORS[which], year)]["hitCount"]


def per_10k(counts, name, year, which=DENOMINATOR):
    d = denominator(counts, year, which)
    return PER * papers(counts, name, year) / d if d else 0.0


# ------------------------------------------------------------------ figure ---
def plot(ds, counts, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

    years = list(range(FIRST_YEAR, LAST_YEAR + 1))
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": "#9c9c9c",
                         "xtick.color": "#555555", "ytick.color": "#555555"})
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4.5), dpi=100)

    def line(ax, name, ys):
        c = ARCHIVES[name]["color"]
        # Start each line at its first non-zero year, so an archive that did not
        # exist yet does not show as zero; zeros cannot sit on a log axis either.
        first = next((i for i, y in enumerate(ys) if y > 0), len(ys) - 1)
        pts = [(x, y) for x, y in zip(years[first:], ys[first:]) if y > 0]
        ax.plot([x for x, _ in pts], [y for _, y in pts], color=c, lw=2, marker="o", ms=4,
                markeredgecolor="white", markeredgewidth=1)
        # Direct label at the line end, in text ink.
        ax.annotate(name, (years[-1], ys[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", color="#222222", fontsize=10)

    for name, c in ds.items():
        line(a, name, [c.get(y, 0) for y in years])
    a.set_title("a  Datasets added per year", loc="left", fontsize=12)
    # Archives with papers but no dataset line: a swatch in their colour, text in ink.
    for i, name in enumerate(n for n in ARCHIVES if n not in ds):
        y = 0.90 - 0.15 * i
        a.plot([0.04, 0.09], [y - 0.025, y - 0.025], transform=a.transAxes,
               color=ARCHIVES[name]["color"], lw=2)
        a.text(0.11, y, f"{name}: no separate data", transform=a.transAxes,
               va="top", fontsize=9.5, color="#555555")

    for name in ARCHIVES:
        line(b, name, [per_10k(counts, name, y) for y in years])
    b.set_title(f"b  Papers mentioning the archive, per {PER:,}\n"
                '    open-access papers containing "brain"', loc="left", fontsize=12)
    b.set_ylabel("log scale", color="#555555", fontsize=10)

    for ax, first, step in ((a, DATASETS_FIRST_YEAR, 3), (b, FIRST_YEAR, 3)):
        span = LAST_YEAR - first
        ax.set_xlim(first - 0.5, LAST_YEAR + 0.2 * span + 0.5)  # room for the end labels
        ax.set_xticks(range(LAST_YEAR - step * (span // step), LAST_YEAR + 1, step))
        ax.grid(axis="y", color="#e6e6e6", lw=0.8)
        ax.set_axisbelow(True)
    a.set_ylim(bottom=0)
    # Panel b on a log scale: equal slopes are equal growth rates.
    b.set_yscale("log")
    b.set_ylim(0.05, 40)
    b.yaxis.set_major_locator(FixedLocator([0.1, 0.3, 1, 3, 10, 30]))
    b.yaxis.set_minor_locator(NullLocator())
    b.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=100)


# ------------------------------------------------------------------ tables ---
def write_tables(ds, counts):
    years = range(FIRST_YEAR, LAST_YEAR + 1)
    with (OUT / "counts.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["archive", "year", "datasets_added", "papers"]
                   + [f"open_access_papers_{k}" for k in DENOMINATORS])
        for name in ARCHIVES:
            for y in years:
                w.writerow([name, y, ds[name].get(y, 0) if name in ds else "",
                            papers(counts, name, y)]
                           + [denominator(counts, y, k) for k in DENOMINATORS])
    with (OUT / "queries.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "name", "year", "query", "hit_count", "retrieved"])
        for kind, name, year, q in all_queries():
            w.writerow([kind, name, year, q, counts[q]["hitCount"], counts[q]["retrieved"]])
    with (OUT / "sensitivity.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["archive", "denominator", "per_10k_2020", "per_10k_2025", "ratio_2025_to_2020"])
        for name in ARCHIVES:
            for k in DENOMINATORS:
                a, b = per_10k(counts, name, 2020, k), per_10k(counts, name, 2025, k)
                w.writerow([name, k, f"{a:.3f}", f"{b:.3f}", f"{b / a:.2f}" if a else ""])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="download everything again")
    args = ap.parse_args()

    on = load_source("openneuro", args.refresh)
    da = load_source("dandi", args.refresh)
    ds, totals = count_years(on["records"], da["records"])
    counts = fetch_papers(args.refresh)

    OUT.mkdir(parents=True, exist_ok=True)
    write_tables(ds, counts)
    plot(ds, counts, FIG)
    print("datasets in total (all years, including the current one):", totals)
    print("retrieved: OpenNeuro", on["retrieved"], "| DANDI", da["retrieved"])
    print("wrote data/growth/{counts,queries,sensitivity}.csv and figures/fig1-growth.png")


if __name__ == "__main__":
    main()
