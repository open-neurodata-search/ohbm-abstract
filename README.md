# Semantic search engines for open neuroscience data: survey material

Code, data and sources behind the OHBM 2027 abstract "A survey of public
semantic search engines for open neuroscience data".

## Fig. 2: the engines

`figures/table1.tex` is the table; `figures/fig2-engines.png` is the image submitted
(1000 px wide). `figures/table1-sources.md` lists the public source of every
entry: documentation, interfaces, code and API calls, all read on
10 December 2026. "?" in the table means no public source settles the entry.
Engine developers are welcome to correct their row by opening an issue.

Build the image (needs LaTeX and poppler):

    cd figures && latexmk -pdf table1.tex
    pdftoppm -png -singlefile -scale-to-x 1000 -scale-to-y -1 table1.pdf fig2-engines

### Targeted searches

`scripts/probe_scigantic.py` tests which parts of a dataset Scigantic's search
covers; method and results in `data/probes/README.md`.

## Fig. 1: growth of the archives

**AI-assisted estimate.** The counts, search terms and code were drafted with
an AI assistant and checked by the authors; the checks are listed in
`data/growth/README.md`, together with the exact queries, counting rules and
known limits.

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

## License

Code (`scripts/`, `tests/`, `figures/table1.tex`): MIT, see `LICENSE`.
Data, figures and text (`data/`, `figures/*.png`, `figures/table1-sources.md`,
the READMEs): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The raw API responses in `data/growth/raw/` hold metadata from OpenNeuro, DANDI
and Europe PMC; their own terms apply to it.
