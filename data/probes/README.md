# Targeted searches: what does Scigantic's search cover?

Scigantic's documentation says its search covers "titles, descriptions and a
sample of file names". To check which other parts of a dataset are searched,
`scripts/probe_scigantic.py` did the following on 10 December 2026:

1. Drew 25 OpenNeuro datasets at random (seed 0) from `data/growth/raw/openneuro.json`
   that Scigantic lists and that have fewer than 1,000 files.
2. For each, read four parts from OpenNeuro's public S3 bucket: the README, the
   file names, one BIDS sidecar (`.json`) and the header of `participants.tsv`.
3. Took words (9+ letters) that occur in that part and in none of the parts read
   before it, nor in the title, summary or author Scigantic shows for the dataset.
4. Searched `https://api.scigantic.com/api/archives?search=<word>&limit=100` and
   recorded whether the dataset was returned.

A search counts only if it returned fewer than 100 hits, so that all hits were
seen; the API caps results at 200 without saying that more exist. Up to 2
conclusive searches per part and dataset; every search is in `scigantic.csv`.

| Part | Dataset returned |
|---|---|
| README | 28 of 30 searches |
| file names | 3 of 14 |
| BIDS sidecar | 3 of 18 |
| participants.tsv header | 0 of 1 |

Reading: the README is searched. File names are searched only in part, as the
documentation says ("a sample"). BIDS sidecars are not searched: several words
found only in sidecars (e.g. "siemensseq", "psychobiology") returned no hits at
all; the 3 sidecar hits are common topic words ("photographs",
"investigational", "reinforcement") that may match by meaning. One participants
search is too few to say anything.

Limits: 25 datasets; "found" may also come from matching by meaning rather than
by the word; results can change as Scigantic re-indexes.
