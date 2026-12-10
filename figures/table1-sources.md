# Sources for Fig. 1: the engines table (figures/table1.tex)

Read on 2026-12-10. "?" in the table means none of these sources settles the
field; each engine's developers should fill it in or correct the row.

## BIDS-Eye
- github.com/paul188/BIDS-Eye: README.md (stack, flow), backend/llm/llm_config.yaml
  (Gemini 2.5 Flash with fallbacks, Claude Haiku), backend/vocabulary/lookup/retriever.py
  (BioLORD-2023-C, SapBERT), ingest/openneuro-crawler/crawler_service.py (hourly cycle,
  re-index on new snapshot or after 30 days)
- Dataset count 1,916: from the earlier table (search_engines_table.png); not rechecked.
- License: Apache-2.0, merged 2026-12-07/08 (BIDS-Eye PR #221, BIDS-SQL PR #5).

## NEMAR search
- https://nemar.org/discover (1,072 datasets shown)
- https://docs.nemar.org
- github.com/nemarOrg/nemar-cli: LICENSE (CC BY-NC-ND 4.0); backend/src/services/dataset-search.ts,
  dataset-summary-text.ts, openneuro-discovery.ts, auto-import.ts (30-min cron);
  backend/src/mcp/tools/search-datasets.ts; backend/src/db/migrations/0031_datasets_fts.sql;
  shared/facets.ts; .context/decisions/0116, 0126
- Models: @cf/baai/bge-small-en-v1.5 (embeddings), @cf/baai/bge-reranker-base (reranker)
- Open question: 1,072 on /discover vs 906–910 public datasets in the decision records (Oct–Nov 2026)

## OSA NEMAR assistant
- github.com/OpenScience-Collective/osa (MIT): src/assistants/nemar/config.yaml, .context/nemar-api.md
- Reads NEMAR through mcp.nemar.org; hosted service runs Claude on Amazon Bedrock
- MCP access of OSA itself: ?

## DANDI semantic search (Neurosift)
- github.com/flatironinstitute/neurosift (Apache-2.0): python/dandi-index/scripts/{_embedding,
  _load_dandi_data,update_data}.py, python/dandi-index/deploy/README.md (base data every 6 h,
  embeddings daily), dandi-index-query-job-runner/src/{httpServer,scriptInterface}.ts,
  src/pages/DandiPage/doDandiSemanticSearch.ts, nextjs/neurosift-chat-agent-tools/...
- Endpoint: https://dandi-index.catalystneuro.com/api/dandi-semantic-search
- Model: OpenAI text-embedding-3-large
- MCP: github.com/magland/neurosift-mcps (no license file); uses the older index of
  LLM-written summaries (github.com/magland/ai_generated_dandiset_summaries)
- Open question: who runs it (code at Flatiron, endpoint on a CatalystNeuro domain)
- Not this engine: catalystneuro.com/blog/dandi-semantic-atlas (a 3D map, no query API)

## Scigantic
- https://scigantic.com, /how-it-works, /developers, /llms.txt, /blog/scigantic-mcp-server
- github.com/Scigantic/scigantic-mcp (MIT-0), scigantic-headers, scigantic-cards
- Counts by archive from https://api.scigantic.com/api/archives?category=Neuroscience
  (our own count by reference URL: OpenNeuro 1,872, DANDI 624+21, SPARC 444,
  epilepsy.science 109, ...)
- Unknown: update schedule, embedding model, LLM, stack, which fields feed ranking
