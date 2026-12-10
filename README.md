# OHBM 2027 abstract

Drafts of our two OHBM 2027 poster abstracts about the [open neurodata semantic search benchmark](https://github.com/open-neurodata-search/open-neurodata-semantic-search-bench).

- **Meeting:** Toronto, June 26–30, 2027
- **Deadline:** Monday, December 14, 2026, 11:59 p.m. EST (no exceptions)
- **Guidelines:** [OHBM 2027 Abstract Submission Guidelines](https://www.humanbrainmapping.org/files/2027-Toronto/OHBM_2027_Abstract_Submission_Guidelines_FINAL_docx_(2).pdf)
- **Submission form:** [Oxford Abstracts](https://app.oxfordabstracts.com/stages/83059/submitter) ($45 fee)

## Limits

| Field | Limit |
|---|---|
| Title | 150 characters, plain text (no all caps, special characters, sub/superscript, bold, italics) |
| Introduction + Methods + Results + Conclusion + figure captions | 650 words combined |
| Figures | optional, at most 2, each with a caption; JPEG/PNG/GIF/WEBP, ≤ 2 MB, ≤ 1000 px per side |
| References | at most 5, AMA style, numbered in citation order, superscript numbers in the text |
| Authors | up to 40, up to 4 affiliations each, one presenting author |
| Keywords | up to 10 |

References, acknowledgements and author information do not count toward the 650 words.
The form also asks for a primary and a secondary category, ethics answers, and the first author's financial disclosure.
Describe completed work only.

## Build

- `main.tex`: the paper-reuse benchmark
- `survey.tex`: the survey of semantic search engines for open neuroimaging data

[![Review PDF](https://github.com/open-neurodata-search/ohbm-abstract/actions/workflows/review-pdf.yml/badge.svg?branch=main)](https://github.com/open-neurodata-search/ohbm-abstract/actions/workflows/review-pdf.yml?query=branch%3Amain)

GitHub builds both PDFs and checks the limits for `main` and for each pull request that changes an abstract, its figures or the `Makefile`: the PDFs are attached to the workflow run, and a comment on the pull request links to them and shows the counts.

```sh
make pdf     # build main.pdf and survey.pdf
make count   # check the 650-word and 150-character limits of both
```

The submission itself is plain text pasted into the form; each `.tex` file is a working draft that makes the limits easy to check.
Figure files go in `figures/`.

## Formatting

The `.tex` and Markdown files are written one sentence per line, so that a change to a sentence shows up as a change to one line in diffs and reviews.
The [pre-commit](https://pre-commit.com) hooks in `.pre-commit-config.yaml` take care of most of it (`snapper` for LaTeX, `sentence-lines` for Markdown), and also of trailing whitespace and common misspellings.
Install pre-commit (for example, `uv tool install pre-commit` or `pip install pre-commit`), then run `pre-commit install` once in your clone; to check all files, run `pre-commit run --all-files`.
One hook needs Python 3.11 or newer; with an older system Python, `uv tool install --python 3.12 pre-commit` works.
GitHub runs the same hooks on every push to `main` and every pull request (`.github/workflows/pre-commit.yml`).
Notes for AI agents are in `AGENTS.md` (`CLAUDE.md` links to it).

## Survey material

Code, data and sources behind `survey.tex`.
This material was in a repository of its own, dataset-search-survey, until 10 December 2026; its history is merged into this one.

### Fig. 2: the engines

`figures/table1.tex` is the table; `figures/fig2-engines.png` is the image submitted (1000 px wide).
`figures/table1-sources.md` lists the public source of every entry: documentation, interfaces, code and API calls, all read on 10 December 2026.
"?" in the table means no public source settles the entry.
Engine developers are welcome to correct their row by opening an issue.

Build the image (needs LaTeX and poppler):

    cd figures && latexmk -pdf table1.tex
    pdftoppm -png -singlefile -scale-to-x 1000 -scale-to-y -1 table1.pdf fig2-engines

#### Targeted searches

`scripts/probe_scigantic.py` tests which parts of a dataset Scigantic's search covers; method and results in `data/probes/README.md`.

### Fig. 1: growth of the archives

**AI-assisted estimate.** The counts, search terms and code were drafted with an AI assistant and checked by the authors; the checks are listed in `data/growth/README.md`, together with the exact queries, counting rules and known limits.

    python scripts/growth.py             # rebuilds tables and figure from the caches in data/growth/raw
    python scripts/growth.py --refresh   # downloads everything again
    pytest tests/test_growth.py   # offline tests
    GROWTH_LIVE=1 pytest tests/test_queries_live.py   # checks the search terms against Europe PMC

Needs Python 3 with `matplotlib` and `pytest`.

| Path | What it holds |
|---|---|
| `scripts/growth.py` | downloads, counts and plots |
| `data/growth/raw/` | what each API returned, with source and retrieval time |
| `data/growth/*.csv` | counts per archive and year, every query sent, sensitivity check |
| `data/growth/README.md` | the full method |
| `figures/fig1-growth.png` | the figure |

### License of the survey material

Code (`scripts/`, `tests/`, `figures/table1.tex`): MIT, see `LICENSE`.
Data, figures and text (`data/`, `figures/*.png`, `figures/table1-sources.md`, the READMEs): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The raw API responses in `data/growth/raw/` hold metadata from OpenNeuro, DANDI and Europe PMC; their own terms apply to it.
