# Growth of open neuroscience archives: method

Data behind Fig. 1 of the survey abstract (`survey.tex`), made by
`scripts/growth.py`. This file says exactly what was counted, from where and
how. If the script changes, change this file in the same commit.

All data were retrieved on 10 December 2026. The exact retrieval time of each
download and count is in `raw/*.json` and `queries.csv`; caches written before
times were recorded say "2026-12-10 (time not recorded)".

## Files

| File | What it holds |
|---|---|
| `raw/openneuro.json` | every OpenNeuro dataset: id, created, publishDate; with source URL, request and retrieval time |
| `raw/dandi.json` | every DANDI dandiset returned by the query below: identifier, created, embargo status; same provenance |
| `raw/europepmc.json` | every Europe PMC query string sent, its hit count and retrieval time |
| `counts.csv` | per archive and year: datasets added, papers, and the three denominators |
| `queries.csv` | the same Europe PMC counts as a table: kind, name, year, exact query, hit count, retrieved |
| `sensitivity.csv` | papers per 10,000 in 2020 and 2025 under each denominator, and their ratio |

## Panel a: datasets added per year

**OpenNeuro.** Source: the OpenNeuro GraphQL API, `https://openneuro.org/crn/graphql`,
query `datasets(first: 100, after: <cursor>) { id created publishDate }`, all pages.
This returns the datasets the API lists publicly. A dataset is counted in the
year of its `publishDate` (the date it was made public); if that is missing,
in the year of `created`. On 10 December 2026: 1,977 datasets, one without a
`publishDate`.

**DANDI.** Source: the DANDI REST API,
`https://api.dandiarchive.org/api/dandisets/?page_size=200&empty=false&embargoed=false`,
all pages: dandisets that contain data and are not under embargo, drafts
included. A dandiset is counted in the year of `created`. On 10 December 2026:
693 dandisets. (With the API's default flags the count is 979, which includes
empty dandisets.)

**NEMAR** has no line: most of its datasets are copies of OpenNeuro's EEG, MEG
and iEEG datasets, which the OpenNeuro line already counts. Its own deposits
(identifiers `nm…`) are not counted.

Years shown: 2016 (OpenNeuro's first dates) to 2025, the last full year.

## Panel b: papers mentioning the archive

**Source.** Europe PMC REST search, `https://www.ebi.ac.uk/europepmc/webservices/rest/search`,
`format=json`, `pageSize=1`; only the reported `hitCount` is used. Every query
is restricted to open-access papers (`OPEN_ACCESS:y`) of one publication year
(`PUB_YEAR:<year>`). For open-access papers Europe PMC searches the full text,
so a paper counts if the term appears anywhere Europe PMC indexes it.

**Archive terms** (each combined with `AND OPEN_ACCESS:y AND PUB_YEAR:<year>`):

| Archive | Term | Why |
|---|---|---|
| OpenNeuro | `("OpenNeuro" OR "OpenfMRI")` | OpenfMRI is OpenNeuro's predecessor |
| DANDI | `("DANDI Archive" OR "dandiarchive" OR "10.48324" OR ("DANDI" AND ("NWB" OR "Neurodata Without Borders" OR "BRAIN Initiative" OR "electrophysiology" OR "neurophysiology" OR "spike sorting" OR "calcium imaging")))` | "DANDI" alone also matches a district in Ethiopia, the Dandi march and a herbal medicine; 10.48324 is DANDI's DOI prefix |
| NEMAR | `("nemar.org" OR ("NEMAR" AND ("OpenNeuro" OR "neuroelectromagnetic" OR "Neuroscience Gateway" OR "EEGLAB")))` | "NEMAR" alone matches 758 open-access papers; of the first 40, all but a handful are about McNemar's test |

**Denominators.** Papers per 10,000 open-access papers of the same year that match:

| Name | Term | Use |
|---|---|---|
| brain | `"brain"` | the figure |
| neuro | `("brain" OR "neuron" OR "neurons" OR "neural" OR "cortex" OR "cortical")` | check |
| all | none: every open-access paper of the year | check |

The figure uses "brain". `sensitivity.csv` gives the 2020 and 2025 values
under all three; if the growth from 2020 to 2025 is similar under each, the
trend does not depend on the choice.

Years shown: 2012 to 2025. Panel b is on a log scale.

## What a count means, and its limits

- **A mention, not a reuse or a citation.** A paper counts if the term appears
  anywhere in it: a reuse of data, a deposit of the authors' own data, a
  description of the archive, an acknowledgement or a reference.
- **Open access only.** Papers whose full text Europe PMC does not hold are
  not searched in full and are left out by `OPEN_ACCESS:y`.
- **Indexing lag.** Europe PMC adds papers months after publication, so 2025
  may still grow; 2026 is not shown.
- **Name searches miss papers** that refer to the data only by an accession
  number or a dataset DOI (for OpenNeuro, the bench found 542 such papers in
  its pool). Recall and precision of each term have not been estimated yet;
  see below.
- **"brain" is a proxy** for the brain-research literature: it also matches
  passing uses (e.g. "brain natriuretic peptide") and misses papers that never
  use the word. The two other denominators check how much this matters.

## Checks

- `tests/test_growth.py` (offline, synthetic data): the dating and filtering
  rules, query building, the cache, the per-10,000 division, figure size.
- `tests/test_queries_live.py` (calls Europe PMC; `GROWTH_LIVE=1`): each
  archive term finds papers known to be about the archive or to use data
  deposited there, and does not find papers with look-alike terms (the Dandi
  district, the Dandi march, McNemar's test) or a paper unrelated to all.
- Not done yet: precision (a labelled random sample of hits per archive) and
  recall (papers known to use an archive, found independently of the search,
  e.g. the related publications listed by DANDI dandisets).
