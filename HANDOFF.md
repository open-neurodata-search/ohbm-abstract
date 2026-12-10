# Handoff: OHBM 2027 abstract (state 2026-12-10)

Not committed. `main.tex` and `figures/fig1.png` are uncommitted changes in this
clone of `open-neurodata-search/ohbm-abstract`. Commit and push only when Paul asks.

## Deadline and rules
- Monday 2026-12-14, 11:59 p.m. EST, no exceptions. Oxford Abstracts form, $45.
- The rules in README.md match the official 2027 guidelines (checked 2026-12-10):
  - 650 words for Intro + Methods + Results + Conclusion + figure captions;
  - title at most 150 plain-text characters;
  - at most 2 figures, each at most 1000 px per side and 2 MB;
  - at most 5 references, AMA style.
- The form also asks for: primary and secondary category, up to 10 keywords,
  ethics answers, financial disclosure of the first author, and an opt-in for the
  Software Demo session ("the software itself may be the result").
- "Describe completed work"; abstracts without clear methods or results may be rejected.

## What Paul asked for
One abstract with two parts:
1. An overview of current semantic search engines for open neuro data: archives
   and sources covered, what is searched or indexed, natural language, API, open
   source. Source: `~/Desktop/Bids-Eye/search_engines_table.png`, now
   `figures/fig1.png`, shrunk to 1000×445.
2. The benchmark method (paper-reuse bench, see
   `open-neurodata-semantic-search-bench/evaluation/paper-reuse/PROTOCOL.md`,
   branch `holdout-protocol`, PR #6), applied to OpenNeuro engines.

## Draft state
- `make count`: 544/650 words, title 97/150 characters. `make pdf` builds.
- Six TODOs in main.tex:
  - survey date (in Methods and in the Fig. 1 caption);
  - blanking replacements for all 4,115 papers (15,912 is for the first 1,773 only);
  - hand-check recall percentages: the earlier rehearsal used AI stand-ins as
    markers, so Paul needs to mark 10 papers by hand;
  - engine runs and scores;
  - conclusion.
- Not checked:
  - the table's numbers and dates against the live engines;
  - whether Scigantic covers OpenNeuro (the draft counts 4 engines covering
    OpenNeuro, including Scigantic).
- BIDS-Eye (Paul's engine) is first in the table. The caption and Methods state
  that he maintains it.

## Open decision (Paul's)
No OpenNeuro engine has been scored on paper-reuse questions yet. The questions
stay sealed until the reveal, and BIDS-Eye was tuned on the existing dev sets.
Options:
- (a) run a small pilot on questions Paul is willing to burn, for example from
  the 563 seen papers;
- (b) present the benchmark as a method; Results = survey, pool counts and
  blanking check, without engine scores.

## Numbers available for Results
- Europe PMC search: 4,241 hits, 4,115 full texts (PMC OA bucket on S3).
- 1,836 papers contain an OpenNeuro dataset; 542 of them name it only by link or
  accession number (from the wider `ds0*` search).
- First 1,773 papers: 445 with no dataset; 1,175 distinct datasets; most reused
  ds000030 (113 papers).
