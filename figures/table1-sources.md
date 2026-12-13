# Sources for Fig. 2: the engines table (figures/table1.tex)

First read on 2026-12-10, then every row checked again the same day against the live service and the current code (commit or date given per engine).
"?" in the table means no public source settles the entry; each engine's developers should fill it in or correct the row.

## BIDS-Eye
Code: github.com/paul188/BIDS-Eye, origin/main 4372468 (2026-12-10); BIDS-SQL.
- Datasets 1,916: live `POST https://bidseye.xyz/api/query` ("datasets with fewer than 1 subject or more than 0 subjects") returned `total: 1916` (1,900 with at least one subject, 16 with none).
  OpenNeuro only (`ingest/openneuro-crawler/`, rows stamped `source_type="openneuro"`).
  Datasets with more than 50,000 files are skipped (`CRAWL_MAX_FILES`).
- Indexed: title, OpenNeuro study fields (dxStatus, studyDomain, studyDesign), description, README, LLM-written README profiles (`backend/vocabulary/text_search/text_sources.py` L80-89); title, abstract and keywords of linked papers (`search_tsv_papers`); all `.json`/`.tsv` files, i.e. BIDS sidecars and participants.tsv (`remote/openneuro.py` L9, L97).
  Imaging files are empty stubs: no file headers or data.
- Search method: an LLM writes SQL (`search_pipeline/compile/text_to_sql.py`); the SQL also uses Postgres full-text search (`search_tsv`); an LLM reranks the top candidates (`rerank/rerank.py`; on in production, live query returned `"reranked": 4`).
  Embeddings (BioLORD-2023-C, SapBERT) only map query terms to vocabularies (`vocabulary/lookup/retriever.py`); they do not rank datasets.
- Models (read 2026-12-13, same commit): `backend/llm/llm_config.yaml`.
  Query plan and SQL (profiles `initial_plan`, `sql`): gemini-2.5-flash, then gemini-2.5-pro, gemini-2.5-flash-lite and claude-haiku-4-5 as fallbacks.
  Rerank (profile `rerank`): gemini-3.5-flash-lite, then gemini-2.5-flash-lite as fallback.
  The table names the first model of each profile.
  Production uses the file's values (confirmed by P.J., developer, 2026-12-13).
- Access: web app; its JSON API (`POST /api/query`, `GET /api/query/{id}`, `backend/main.py` L23-24) is undocumented and open to signed-out users only while `GUEST_SEARCH` is on (on in production, rate-limited).
  No MCP, no CLI.
- Updates: crawler every 24 h in production (`docker-compose-prod.yml` L110; code default 1 h), started by hand (`crawl` profile).
- License: Apache-2.0 (BIDS-Eye PR #221 and BIDS-SQL PR #5, merged 2026-12-07).

## NEMAR search
Code: github.com/nemarOrg/nemar-cli, main (last push 2026-12-10).
- Datasets 1,072: https://nemar.org/discover ("Showing 10 of 1,072 datasets"); `GET https://api.nemar.org/datasets` returns `total_count: 1072`, all active and public.
  By id: 609 `on…` imported from OpenNeuro (`source: openneuro`; 604 of them public on OpenNeuro today) and 463 `nm…` with no source field (446 uploaded by one account, EEG).
  The decision records' 906-910 (Oct-Nov 2026) fit the creation dates: 923 datasets existed at the end of October, 986 at the end of November, 86 were added in December.
- OpenNeuro itself: 1,977 public datasets (`datasets { pageInfo { count } }` on https://openneuro.org/crn/graphql, 2026-12-10); by modality filter EEG 483, MEG 70, iEEG 76.
  This is the "of 1,977" in the BIDS-Eye row.
- Indexed: keyword index (SQLite FTS5) over name, description, authors, tasks, modalities, README (`backend/src/db/migrations/0031_datasets_fts.sql` L27-30, `0071` L301-316).
  Embedding text: name, description, modalities, tasks and up to 12 generated keywords; README only if the description is under 200 characters (`backend/src/services/dataset-summary-text.ts`).
  Facets from BIDS sidecars and participant data: channel count, durations, sampling frequency, subject and session counts, file size and count (`backend/src/services/dataset-facets.ts` L19-24, L123-240).
- Search method: FTS5 match (`search-query.ts` L97); embeddings @cf/baai/bge-small-en-v1.5 (`dataset-search.ts` L34); reciprocal rank fusion, k = 60 (L885); rerank with @cf/baai/bge-reranker-base (`search-rerank.ts` L61), falls back to the fused list if slow; facet filters on /discover.
- Access: web (/discover); REST `GET /datasets/search` (`backend/src/routes/datasets/catalog.ts`); CLI `nemar dataset search` (`src/commands/dataset.ts`); MCP at mcp.nemar.org (`backend/src/mcp/tools/search-datasets.ts`).
  The Python package nemar-py downloads data but cannot search.
- Models (checked again 2026-12-13, main 1f82eaa): embedding `@cf/baai/bge-small-en-v1.5` (`backend/src/services/dataset-search.ts` L34), reranker `@cf/baai/bge-reranker-base` (`backend/src/services/search-rerank.ts` L61), both on Cloudflare Workers AI.
  Both are open-weight: weights and MIT license at huggingface.co/BAAI/bge-small-en-v1.5 and huggingface.co/BAAI/bge-reranker-base (read 2026-12-13).
  The models of BIDS-Eye, DANDI semantic search and OSA are reached through their providers' APIs only (Google, OpenAI, Anthropic).
- Updates: OpenNeuro auto-import every 30 min (`backend/wrangler-sccn.toml` L131, L143; `auto-import.ts` L36), discovered through the OpenNeuro GraphQL API.
- License: CC BY-NC-ND 4.0 (LICENSE, "Copyright (c) 2026 NEMAR Team"); the search backend is in this repository (`backend/`, Cloudflare Worker).

## OSA (Open Science Assistant), NEMAR community
Code: github.com/OpenScience-Collective/osa (last push 2026-12-07).
- Public: https://demo.osc.earth/nemar; also embedded on nemar.org/discover; docs https://docs.osc.earth/osa/.
- Datasets: NEMAR, read live through NEMAR's MCP server (`src/assistants/nemar/config.yaml` L501-512).
  No dataset index of its own.
- Search method: Claude agent (Haiku for search, Sonnet for analysis; on Amazon Bedrock, `docs/adr/0018-claude-on-amazon-bedrock.md`) calls NEMAR search, then describe_dataset, list_recordings, get_events, render_overview, read_window (config L290-321); `execute_code` runs Python in the user's browser and reads signals from NEMAR's Zarr copies (L513-548).
- Access: web; REST `POST /{community}/ask`, `/chat` (`src/api/routers/community.py`); CLI `osa ask -a nemar`.
  No MCP server of its own (MCP client only).
- Models (read 2026-12-13, main 9e389fe): `src/assistants/nemar/config.yaml` L14-22 sets `default_model: haiku`, `quick_model: haiku` (questions and search) and `analysis_model: sonnet` (turns that run code, plot or analyze).
  These are model classes, not versions: OSA moves each class to the newest Claude model of its kind (comment L11-13; "Claude Haiku 5.5 today", L3).
  The table therefore gives no version number.
- License: MIT.

## DANDI semantic search (Neurosift)
Code: github.com/flatironinstitute/neurosift, main (last push 2026-12-05).
- Datasets 693: `python/dandi-index/scripts/_load_dandi_data.py` L6 query (`draft=true&empty=false&embargoed=false`) returns 693 today; no further filtering.
  The endpoint returns the top 20 (`httpServer.ts` L113).
- Indexed: DANDI metadata only: title, keywords, species, anatomy, approaches, measurement techniques, variables measured, contributors, funders, projects, related resources, description (`_embedding.py` L31-91).
  Published versions are not re-fetched (`update_data.py` L107).
- Search method: OpenAI text-embedding-3-large, cosine similarity (`scriptInterface.ts` L218-248, L279); no keyword part, no reranker.
- Access: web (Neurosift "Semantic Search" mode); open POST endpoint https://dandi-index.catalystneuro.com/api/dandi-semantic-search (worked on 2026-12-10); MCP github.com/magland/neurosift-mcps (no license), which uses a separate index of 329 dandisets (LLM-written summaries; their repository was last pushed 2025-06-10).
  Its `dandi_semantic_search` tool returned HTTP 500 on five of five requests on 2026-12-10, while its keyword tool `dandi_search` answered.
  Every answer as received, and the count of the index file, are in `data/probes/dandi_mcp.json`, written by `scripts/probe_dandi_mcp.py`.
  The script sends the requests the MCP server sends for a tool call, without the MCP protocol around them.
  Run again on 2026-12-13 (16:08 UTC) with the same result: HTTP 500 on five of five semantic requests, the keyword tool answered, the index still held 329 dandisets; the open endpoint above answered a query with 20 dandisets.
  The recorded file is the run of 2026-12-10.
- Models: OpenAI text-embedding-3-large, as in the code above; confirmed by Ben Dichter (co-developer) by email, 2026-12-13, who also confirmed the row as correct.
- Updates: base data every 6 h, embeddings daily (deploy README L151).
- Operator: code at Flatiron; endpoint on a CatalystNeuro domain.
  Who runs it: ?
- License: Apache-2.0.

## Scigantic
- Datasets: `https://api.scigantic.com/api/archives?category=Neuroscience` returned count 3,351; all categories 8,053 (also stated in /llms.txt).
  Neuroscience by host: OpenNeuro 1,918, DANDI 670, SPARC 445, epilepsy.science 110, Zenodo 34, Allen brain-map 31, others.
  A separate "Physiology" category (245) is not counted.
- Indexed: /developers: search covers "titles, descriptions and a sample of file names, by keyword and by meaning".
  Schema cards also hold README text and sample file headers (for OpenNeuro, `.datalad/config` files); their use in search is not stated.
  Our targeted searches (`scripts/probe_scigantic.py`, `data/probes/`, 2026-12-10, 25 OpenNeuro datasets): README words returned the dataset in 28 of 30 searches, file-name words in 3 of 14, BIDS-sidecar words in 3 of 18.
  So: README searched, file names in part, sidecars not.
- Search method: /how-it-works: "by keyword and by meaning".
  No public statement of embeddings, model, reranking or LLM in search.
  Models: "?" in the table.
- Access: web (/explore); REST (/developers, no authentication for public data); MCP `https://api.scigantic.com/mcp` (/llms.txt), also `pip install scigantic-mcp`.
- License: search backend not public; github.com/Scigantic/scigantic-mcp MIT-0 (thin HTTP client); scigantic-cards MIT-0, scigantic-headers MIT.
