"""Record what the Neurosift MCP server's DANDI semantic search answers.

The MCP server (github.com/magland/neurosift-mcps, neurosift-tools/src/index.ts)
has no search of its own: for each tool call it sends
POST {API}/{tool name} with the tool's arguments and returns the answer. This
script sends the same requests, without the MCP protocol around them, and
writes every answer as received to data/probes/dandi_mcp.json.

It also reads the index that the semantic search tool loads
(flatironinstitute/neurosift, nextjs/neurosift-chat-agent-tools/src/lib/tools/
dandi_semantic_search.ts, embeddingsJsonUrl) and records how many dandisets it
holds.

    python scripts/probe_dandi_mcp.py
"""

import hashlib
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://neurosift-chat-agent-tools.vercel.app/api"
INDEX = "https://lindi.neurosift.org/tmp/ai_generated_dandiset_summaries/dandiset_embeddings.json"
OUT = Path(__file__).resolve().parent.parent / "data" / "probes" / "dandi_mcp.json"

QUERIES = [
    "hippocampus place cells",
    "calcium imaging in mouse visual cortex",
    "Neuropixels recordings during decision making",
    "human intracranial EEG",
    "patch clamp recordings of interneurons",
]
# The keyword tool of the same server, asked the same way: shows that the
# server is reachable and that the request has the right form.
CONTROL = "dandi_search"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def request(url, body=None):
    """(status, headers, body bytes) of one request; an HTTP error is an answer too."""
    data = None if body is None else json.dumps(body).encode()
    # The index's host answers 403 to urllib's default client name.
    headers = {"Content-Type": "application/json", "User-Agent": "curl/8.5.0"}
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers), err.read()


def call(tool, query):
    arguments = {"query": query, "limit": 5}
    status, headers, body = request(f"{API}/{tool}", arguments)
    return {
        "time": now(), "request": f"POST {API}/{tool}", "arguments": arguments,
        "status": status, "request_id": headers.get("X-Vercel-Id"),
        "body": body.decode(errors="replace")[:2000],
    }


def index():
    status, headers, body = request(INDEX)
    record = {"time": now(), "request": f"GET {INDEX}", "status": status,
              "last_modified": headers.get("Last-Modified"),
              "sha256": hashlib.sha256(body).hexdigest()}
    if status == 200:
        ids = sorted(json.loads(body))
        record.update(dandisets=len(ids), lowest_id=ids[0], highest_id=ids[-1])
    return record


def main():
    status, _, body = request(f"{API}/tools")
    tools = [tool["name"] for tool in json.loads(body)] if status == 200 else []
    record = {
        "tools": {"time": now(), "request": f"GET {API}/tools", "status": status, "names": tools},
        "semantic_search": [call("dandi_semantic_search", query) for query in QUERIES],
        "control": call(CONTROL, QUERIES[0]),
        "index": index(),
    }
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    for answer in record["semantic_search"] + [record["control"]]:
        print(answer["status"], answer["request"].rsplit("/", 1)[-1], "|", answer["arguments"]["query"],
              "|", answer["body"][:80])
    print("index:", {k: v for k, v in record["index"].items() if k != "request"})


if __name__ == "__main__":
    main()
