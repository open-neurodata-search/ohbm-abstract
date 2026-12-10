"""Live checks of the Europe PMC archive queries against papers we know.

Each case is a paper with a known answer: it is about the archive, uses data
deposited there, or mentions a different "Dandi" or McNemar's test, which must not count.
These call Europe PMC (some calls take a minute), so they run only when asked:

  GROWTH_LIVE=1 python3 -m pytest tests/test_queries_live.py -v
"""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import growth  # noqa: E402

pytestmark = pytest.mark.skipif(os.environ.get("GROWTH_LIVE") != "1",
                                reason="set GROWTH_LIVE=1 to call Europe PMC")

# (archive, PMCID, should the archive's query find it?, why)
CASES = [
    # OpenNeuro
    ("OpenNeuro", "PMC8550750", True, "The OpenNeuro resource for sharing of neuroscience data (eLife 2021)"),
    ("OpenNeuro", "PMC3703526", True, "Toward open sharing of task-based fMRI data: the OpenfMRI project (2013)"),
    # DANDI: papers about the archive, and datasets deposited there
    ("DANDI", "PMC13343578", True, "Neurosift: DANDI exploration and NWB visualization in the browser (2024)"),
    ("DANDI", "PMC12727687", True, "Analysis of open neurophysiology data on the DANDI Archive using LLMs (2025)"),
    ("DANDI", "PMC10796636", True, "Human single-neuron activity during a Sternberg task, data on DANDI (2024)"),
    ("DANDI", "PMC11602185", True, "The BRAIN Initiative data-sharing ecosystem (eLife 2024)"),
    # DANDI: other things called Dandi
    ("DANDI", "PMC11637301", False, "Stingless bee honey in Dandi district, Ethiopia"),
    ("DANDI", "PMC13103014", False, "Soil properties in Dandi District, Ethiopia"),
    ("DANDI", "PMC9232373", False, "Land use around Lake Dandi, Ethiopia"),
    ("DANDI", "PMC10720971", False, "India's Dandi march and low-sodium salt"),
    ("DANDI", "PMC11294152", False, "Medicinal plants in West Shewa, Ethiopia"),
    ("DANDI", "PMC11620065", False, "Cardio-cerebral stasis medicines in rats (Chinese medicine)"),
    # NEMAR
    ("NEMAR", "PMC9650770", True, "NEMAR: an open access data, tools and compute resource (2022)"),
    # NEMAR: McNemar's test, not the archive
    ("NEMAR", "PMC12817414", False, "AI chatbots on periodontology exam questions (McNemar's test)"),
    ("NEMAR", "PMC12288330", False, "Ivermectin for scabies (McNemar's test)"),
] + [
    # A paper about Indian coins mentions none of the archives.
    (name, "PMC10847455", False, "Image dataset of Indian coins") for name in growth.ARCHIVES
]


@pytest.mark.parametrize("archive,pmcid,expected,why", CASES,
                         ids=[f"{a}-{p}-{'hit' if e else 'miss'}" for a, p, e, _ in CASES])
def test_archive_query(archive, pmcid, expected, why):
    q = f"{growth.epmc_query(growth.ARCHIVES[archive]['epmc'])} AND PMCID:{pmcid}"
    found = growth.epmc_count(q) > 0
    assert found == expected, f"{archive} query {'missed' if expected else 'matched'} {pmcid}: {why}"


def test_known_papers_are_in_europe_pmc():
    """Guards the cases above: a PMCID that Europe PMC does not have would make
    every 'miss' case pass for the wrong reason."""
    for pmcid in sorted({p for _, p, _, _ in CASES}):
        assert growth.epmc_count(f"PMCID:{pmcid} AND OPEN_ACCESS:y") == 1, pmcid
