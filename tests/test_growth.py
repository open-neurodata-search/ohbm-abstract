"""Offline tests for scripts/growth.py, on small synthetic inputs.

  python3 -m pytest tests/
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import growth  # noqa: E402


# ------------------------------------------------------- count_years ---
def test_count_years_uses_publish_date_then_created():
    on = [{"id": "ds1", "created": "2016-01-01", "publishDate": "2018-01-01"},
          {"id": "ds2", "created": "2017-01-01", "publishDate": None},
          {"id": "ds3", "created": "2017-06-01"}]
    counts, totals = growth.count_years(on, [])
    assert counts["OpenNeuro"] == {2018: 1, 2017: 2}
    assert totals["OpenNeuro"] == 3


def test_count_years_drops_embargoed_dandisets():
    da = [{"identifier": "000001", "created": "2021-01-01", "embargo_status": "OPEN"},
          {"identifier": "000002", "created": "2021-01-01", "embargo_status": "EMBARGOED"},
          {"identifier": "000003", "created": "2022-01-01", "embargo_status": None}]
    counts, totals = growth.count_years([], da)
    assert counts["DANDI"] == {2021: 1, 2022: 1}
    assert totals["DANDI"] == 2


# ------------------------------------------------------- queries ---
def test_epmc_query_adds_open_access_and_year():
    assert growth.epmc_query('"X"', 2020) == '"X" AND OPEN_ACCESS:y AND PUB_YEAR:2020'
    assert growth.epmc_query('"X"') == '"X" AND OPEN_ACCESS:y'
    # No term: every open-access paper of the year (the "all" denominator).
    assert growth.epmc_query(None, 2020) == "OPEN_ACCESS:y AND PUB_YEAR:2020"


def test_every_query_is_unique():
    """Counts are cached by query string, so two counts must never share one."""
    qs = [q for _, _, _, q in growth.all_queries()]
    assert len(qs) == len(set(qs))


def test_old_cache_maps_to_the_queries_that_made_it():
    old = {"2020": {"_all": 100, "OpenNeuro": 7, "NeuroVault": 3}}
    new = growth.migrate_epmc_cache(old)["counts"]
    brain = growth.epmc_query(growth.DENOMINATORS["brain"], "2020")
    on = growth.epmc_query(growth.ARCHIVES["OpenNeuro"]["epmc"], "2020")
    assert new[brain]["hitCount"] == 100 and new[on]["hitCount"] == 7
    assert len(new) == 2  # archives no longer in the figure are dropped


TERMS = {**{f"archive:{n}": a["epmc"] for n, a in growth.ARCHIVES.items()},
         **{f"denominator:{n}": t for n, t in growth.DENOMINATORS.items() if t}}


@pytest.mark.parametrize("name", list(TERMS))
def test_queries_are_well_formed(name):
    q = TERMS[name]
    assert q.count('"') % 2 == 0, "unbalanced quotes"
    depth = 0
    for ch in q:
        depth += {"(": 1, ")": -1}.get(ch, 0)
        assert depth >= 0, "closing parenthesis before opening"
    assert depth == 0, "unbalanced parentheses"
    # Every OR/AND is upper case, so Europe PMC reads it as an operator.
    for word in q.replace("(", " ").replace(")", " ").split():
        if word.lower() in ("or", "and", "not") and not word.startswith('"'):
            assert word.isupper(), f"operator {word!r} must be upper case"


def test_archive_colours_are_distinct():
    colours = [a["color"] for a in growth.ARCHIVES.values()]
    assert len(set(colours)) == len(colours)


def fake_counts(year_rows):
    """A query-keyed count cache from {year: {archive or 'den:<name>': n}}."""
    out = {}
    for y, row in year_rows.items():
        for k, n in row.items():
            q = (growth.epmc_query(growth.DENOMINATORS[k[4:]], y) if k.startswith("den:")
                 else growth.epmc_query(growth.ARCHIVES[k]["epmc"], y))
            out[q] = {"hitCount": n, "retrieved": "test"}
    return out


def test_per_10k_uses_the_chosen_denominator_and_handles_zero():
    c = fake_counts({2015: {"OpenNeuro": 0, "den:brain": 0, "den:all": 0},
                     2016: {"OpenNeuro": 4, "den:brain": 20_000, "den:all": 400_000}})
    assert growth.per_10k(c, "OpenNeuro", 2015) == 0.0
    assert growth.per_10k(c, "OpenNeuro", 2016) == pytest.approx(2.0)
    assert growth.per_10k(c, "OpenNeuro", 2016, "all") == pytest.approx(0.1)


# ------------------------------------------------------- figure ---
def test_plot_size_fits_ohbm_limits(tmp_path):
    years = range(growth.FIRST_YEAR, growth.LAST_YEAR + 1)
    ds = {"OpenNeuro": {y: y - 2009 for y in years},
          "DANDI": {y: 5 for y in years if y >= 2020}}
    counts = fake_counts({y: {"den:brain": 1000, **{n: 1 for n in growth.ARCHIVES}}
                          for y in years})
    out = tmp_path / "fig.png"
    growth.plot(ds, counts, out)
    from PIL import Image
    w, h = Image.open(out).size
    assert w <= 1000 and h <= 1000
    assert out.stat().st_size < 2 * 1024 * 1024
