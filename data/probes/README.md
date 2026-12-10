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

Reading. Whether a part is searched is a yes-or-no question, so the rates above
are not the evidence; a rate mixes indexing with how well the search finds
things. What counts is the kind of word:

- A hit proves that a part is searched only if the word could not have matched
  another way. Step 3 excludes the other parts we read. A match by meaning is
  still possible for an ordinary word, but not for an identifier.
- A miss shows that a part is not searched only if the word is common in that
  part across the archive and returns few or no datasets in total.

README: searched (28 of 30).

File names: searched at least in part, as the documentation says ("a sample").
"rlbaseline" occurs only in the file names of ds005230 and returns 2 datasets
in all of Scigantic, ds005230 among them; "cosmomvpa" (12 hits) is a second
identifier. The third hit, "finalized", is an ordinary word and proves little.

BIDS sidecars: not searched. "siemensseq" returned 0 datasets in three searches,
and "dcm2niix", searched by hand on the same day (not in `scigantic.csv`),
returned 21. dcm2niix writes both strings into the sidecars it creates, so they
should be in a large share of OpenNeuro's MRI datasets; we did not count that
share. The 3 sidecar hits are ordinary topic words ("photographs",
"investigational", "reinforcement", 38 to 66 hits each) that can match by
meaning: "reinforcement" returned a reinforcement-learning dataset.

participants.tsv: one search is too few to say anything.

Limits: 25 datasets. "Found only in this part" covers the parts read in step 2
and the title, summary and author; a word may also occur in a file we did not
read, such as `dataset_description.json`, CHANGES or another sidecar. Results
can change as Scigantic re-indexes.
