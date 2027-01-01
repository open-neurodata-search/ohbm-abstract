# Do papers that mention an archive use it?

Tests one claim of the dataset search paper: the use of open neuroscience archives has grown, not only their mentions.
Builds on the counts of `ohbm-abstract/data/growth` (Europe PMC, open-access papers, 10 December 2026), copied to `data/growth_*.csv`.

Result (31 December 2026): use of OpenNeuro per open-access paper grew about 2.4 times from 2020 to 2025 after corrections (first result, by name alone: 4.0), so the paper may say "growing use".
Numbers in `results/report.md`.
An author's check of 20 random papers agreed on use or no use in all 20.

Run: `python3 fetch.py` (downloads the papers), `python3 passages.py` (extracts), labels into `data/labels.csv`, `python3 score.py` (results), `python3 label_page.py` (page for the check by hand), `python3 agreement.py` (agreement).
The check of naming: `recount.py`, `naming.py`, `naming_texts.py`, `cohort_texts.py`, labels into `data/cohort_labels.csv`, `naming_result.py`.
The comparison with DataReuse: `datareuse_counts.py`, `compare_dandi.py`.

## Not included

The texts of the papers and the passages taken from them, because their licenses differ.
`data/papers.json` lists all 232 papers with their ids.

- `score.py`, `agreement.py` and `naming_result.py` run without the texts and give the published numbers.
- `fetch.py` downloads the texts of the same papers.
  `label_page.py` and `passages.py` need them.
  Running `passages.py` again writes a new `data/key.json`; its numbers match `data/labels.csv` only if the same 223 texts were retrieved.
- After `fetch.py`, `data/papers.json` also holds the passages.
  Don't commit that version.

## Rules (written on 31 December 2026, before any paper was read)

**Papers.** OpenNeuro (the query also finds its predecessor OpenfMRI): all of 2020, and 100 drawn at random from 2025 (seed 20261231).
DANDI: all of 2020 and 2025.

**What counts as a mention.** An open-access paper with the publication year 2020 or 2025 in Europe PMC whose record or full text matches the query in `data/growth_queries.csv`:

- OpenNeuro: `"OpenNeuro" OR "OpenfMRI"`.
  OpenfMRI is the predecessor, whose datasets moved to OpenNeuro.
- DANDI: `"DANDI Archive"`, `"dandiarchive"`, the DOI prefix `10.48324`, or `"DANDI"` together with a neurophysiology term, because the word alone has other meanings.
- The place of the mention doesn't matter (text, data statement, references).
  A paper that uses the data but names only an accession number, or only cites the dataset's paper, is not found.

**Sample.**

| | Papers on 10 Dec 2026 | Checked | How |
|---|---|---|---|
| OpenNeuro 2020 | 72 | all | |
| OpenNeuro 2025 | 390 | 100 | simple random sample without replacement: papers sorted by Europe PMC id, Python `random.Random(20261231).sample` |
| DANDI 2020 | 2 | all | |
| DANDI 2025 | 58 | all | |

100 papers give the share to within about 10 percentage points.
The papers found on the day of the check can differ from the counts of 10 December; `data/papers.json` holds the number found.

**Labels.** Every paper gets one label, from the passages of its full text that name the archive (title, text, data availability statement, references):

| Label | Meaning |
|---|---|
| `reuse` | the study analyzes data that it took from the archive |
| `deposit` | the authors put data of their own into the archive |
| `both` | both of these |
| `describe` | about the archive, or a tool, standard or resource that works with it, without analyzing its data |
| `mention` | names or cites it only in passing |
| `unclear` | the passages do not settle it |

A tool or method paper that analyzes data from the archive as its test is `reuse`.
Data that the paper took from another source is not use of the archive, even if the archive holds a copy.

*Use* = `reuse`, `deposit` or `both`.
`unclear` counts as not used in the main result and as used in a check.
Papers without a retrievable full text are listed and left out of the shares.

**Result.** Share of use in 2020 and 2025 with 95% Wilson intervals, and the growth in use: (papers x share of use / all papers compared with), 2025 over 2020, for the three comparison groups "all", "brain" and "neuro".
Interval by redrawing the 2025 sample 10,000 times (binomial), with the 2020 papers redrawn too.

**Checks.** The same without preprints; `unclear` counted as use; reuse alone and deposit alone.

**Decision.** The paper may say "growing use" if the lower end of the interval for the growth in use is above 1 in all three comparison groups.
Otherwise it says "visibility".

**Limits.** One language model reads the passages (labels in `data/labels.csv`, with a note where the case was not plain).
An author checks a random sample by hand.
Only open-access papers that name the archive are found.

## Added later

- **Label `planned`**, added while reading and before any calculation: the authors announce a deposit, but the passages name no dataset.
  8 papers.
  Counted like `unclear`: not use in the main result, use in the check.
- **Read:** 223 of 232 papers.
  For 9 (8 OpenNeuro, 1 DANDI, all from 2025) no full text could be retrieved.
  If none of the 8 used OpenNeuro, the share of use in 2025 would be 79% instead of 86%.
- The papers were read shuffled and without the year, but passages can give the year away.
- The model read selected passages of about 1,000 characters per paper, not whole papers, and looked up more where they did not settle the label.
- The archive name search also hits "open neuroscience" in the passages.
  One author named Dandi was a false hit of the DANDI query (`mention`).
- The interval covers the sampling of papers.
  It treats the numbers of papers found (72 and 390) as exact.
- DANDI had 2 papers in 2020, too few for a growth factor.
  DataReuse finds papers through citations, not through the archive's name, so its public DANDI records are a separate check (`datareuse_counts.py`, `results/datareuse_dandi.json`): papers from other laboratories that reuse DANDI data rose from 5 in 2020 and 48 in 2021 to 119 in 2025, papers that name DANDI as their source from 2 and 4 to 23.
  22,087 of 31,422 citing pairs were classified when read.
  They count reuse of the data, not of the archive, so they are not merged with ours.
  For OpenNeuro only 464 of 33,643 pairs were classified, too few to use.
- **Naming may have become more common** (`compare_dandi.py`, `results/compare_dandi.json`): among the DANDI reuse papers of DataReuse, 13 of 142 (9%) named DANDI as their source in 2020 to 2022 and 73 of 441 (17%) in 2023 to 2025.
  A similar rise for OpenNeuro would lower the growth in reuse from 5.9 to about 3.3 times; whether it applies is not known.
  6 of our 7 DANDI reuse papers are on their list, but only 5 of their 170 from 2025 were found by our search.
- **Check by hand (1 January 2027):** one author labeled 20 random papers (`results/hand_check.csv`), without the model's label on the page.
  Use or no use: 20 of 20 agree (95% interval 84 to 100%), 16 of them OpenNeuro papers and 4 DANDI.
  Exact label: 19 of 20 (76 to 99%); paper 66 is `describe` by hand and `mention` by the model.
  The author saw passages from the same downloaded texts as the model, with a link to each paper.
  The model's labels were not changed afterwards.

## Has naming OpenNeuro become more common? (rules written on 1 January 2027, before the counts)

The main check finds papers by the archive's name.
If papers name it more often than before, use seems to grow faster than it did.
`naming.py` finds papers in two ways that don't need the name, and then looks at how many of them name the archive (`"OpenNeuro" OR "OpenfMRI"`, as in the main check).
Open-access papers in Europe PMC, publication years 2018 to 2025; the comparison is 2020 with 2025.

1. **Accession number:** papers that contain the number of a public OpenNeuro dataset (ds and six digits).
2. **Data article:** papers that cite an article whose main purpose is to describe a dataset on OpenNeuro.
   Data articles are the linked articles in Scientific Data, Data in Brief, GigaScience and F1000Research, because papers that cite these often use the data.
   Main comparison: only articles published up to 2019, so that both years cite the same datasets.

Correction = share naming the archive in 2025 / share in 2020.
Growth in use / correction = growth that better naming can't explain, if the shares hold for all papers that use the data.
95% intervals from 10,000 redraws of both shares.
Limits fixed beforehand: route 1 only sees papers that give a number, which are the careful ones, so it understates missing names.
Route 2 also counts papers that cite the article without using the data.

**Result (1 January 2027)**

- **The name search was incomplete.** Europe PMC doesn't find "OpenNeuro" inside a link or DOI.
  `recount.py` adds the links and the DOI prefix for OpenNeuro and DANDI and counts all years again (1 January 2027, `data/recount.csv`).
  OpenNeuro: 117 papers instead of 72 in 2020 and 576 instead of 390 in 2025, which is 3.2 times more relative to all open-access papers (before: 3.5).
  DANDI: 2 in 2020 as before, 62 instead of 58 in 2025.
  NEMAR: 6 instead of 4 in 2023 (one study, as preprint and article), otherwise as before.
- **The searches checked for all three archives** (`check_others.py`, on the first version of the recount): more spellings and links found 18 more OpenNeuro papers (of 2,087), 3 DANDI papers (of 195) and 1 NEMAR study (of 18 papers); the queries now include them.
  In the texts, all 18 NEMAR papers name the archive.
  Of the 184 DANDI papers with a retrievable text, 4 only cite an author named Dandi and are now excluded.
  The word "NEMAR" alone finds 639 other papers, nearly all about the McNemar test.
  Two of them list a dataset called NEMAR without saying more and are not counted.
  Of the OpenNeuro papers that only the links and the DOI prefix add for 2020 and 2025, all 62 with a retrievable text name the archive.
- Route 1 therefore can't measure missing names, because a number nearly always comes with the archive's link.
  Its figures in `results/naming.json` count names outside links only.
- **Route 2, read in full text:** 91 papers cite one of 8 data articles published up to 2019; the model labeled whether they used the data (`data/cohort_labels.csv`, no check by hand).
  Of those that did, 12 of 19 named the archive in 2020 (63%) and 42 of 46 in 2025 (91%).
  Correction 1.45 (1.07 to 2.22).
- **Within one dataset** (ds000030, the most cited): 8 of 10 in 2020 and 36 of 39 in 2025.
  Much of the correction comes from older datasets that are also hosted elsewhere, so 1.45 is probably an upper estimate.
- **Growth in use** per open-access paper, with the added papers: 3.4 times (3.1 to 3.7).
  After the naming correction: 2.4 times (1.5 to 3.2); against brain papers 2.2 times (1.4 to 2.9), against neuroscience papers 2.0 times (1.3 to 2.7).
  The added papers were counted as use without being read for it; if they use the archive as often as the others, it is 3.7 times before and 2.5 times after the correction.
- Changed after the rules: linked articles were taken from OpenNeuro and not from DataReuse, whose server stopped answering; 7 linked articles were excluded before the counts (4 describe the BIDS standard, 3 data first hosted elsewhere); the article of ds000030 was added; use was read from the texts instead of assumed.

## How others measure this (searched 31 December 2026)

| Study | Papers found by | Checked how | What counts |
|---|---|---|---|
| OpenNeuro paper, Markiewicz et al. 2021 (10.7554/eLife.71774) | Google Scholar, term "OpenNeuro" | every hit examined by hand, 165 reuses | reuse only; primary publications and data descriptors excluded; "OpenfMRI" not searched, so an underestimate |
| GEO, Piwowar and Vision 2013 (10.7717/peerj.175) | accession numbers in PubMed Central full text | authors who share a surname with the depositors removed; separately 138 random citations read by hand, 6% were reuse (95% interval 3 to 11%) | third-party reuse; "extremely conservative" by their own account |
| Yang and Colavizza 2025 (arXiv 2502.01407) | links to repositories in 5.7 million PubMed papers | 1,000 random papers labeled by hand, then a classifier (F1 0.90) | release, reuse, reference, nothing |
| DataReuse, Dichter, Adkisson-Floro, Ly, Mineault, Rose and Halchenko, paper in preparation (datareuse.org, neuro.datareuse.org; code github.com/catalystneuro/find_reuse; read 1 January 2027) | papers that cite the article behind a dataset, and full-text search for dataset identifiers | language model, then review by hand; figures marked preliminary | reuse of data that the archive holds, also when the paper took them from another source. 17% of the DANDI reuse papers name the dataset |

What we take from them: a search by name is a common first step, but it has to be followed by reading the passages; deposit and reuse are kept apart; a random sample is enough for a share.
What we do differently: we also count deposits, because the claim is about use of the archives, and we compare with the number of all papers, because that number grew too.
What it can't show: papers that reuse data without naming the archive.
DataReuse suggests that these are common for DANDI.
If naming the archive became more common, use would seem to grow faster than it did.
