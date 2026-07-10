"""Static configuration for the 세금장터 (TESTLAB) MCP server.

No secrets live here or anywhere in this repo. The dataset is a snapshot of PUBLIC
Korean consumer-agency comparison-test data (한국소비자원·소비자24 비교공감), extracted
with all commercial/affiliate fields stripped, and BUNDLED with the package as
`_data/catalog.json` — so the server needs no outbound network at all (unlike a
runtime-fetch design, this also sidesteps the Kakao Cloud egress block). No personal
data is present.
"""

from __future__ import annotations

import os

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Data source (bundled snapshot; overridable for tests/staging) ─────────────
# The catalog ships inside the package. An env override lets tests point at a fixture.
DATA_FILE: str = os.environ.get(
    "TAXMARKET_DATA_FILE", os.path.join(_PKG_DIR, "_data", "catalog.json")
)

# The public web service that curates this data (for attribution). Domain move to
# 세금장터.kr is pending; the Vercel URL is the stable canonical for now.
WEB_URL: str = os.environ.get("TAXMARKET_WEB_URL", "https://ko-gov-item.vercel.app")

# ── Server runtime ───────────────────────────────────────────────────────────
HOST: str = os.environ.get("HOST", "0.0.0.0")
PORT: int = int(os.environ.get("PORT", "8080"))
# FastMCP serves Streamable HTTP at this path; the registered Endpoint URL is
# <kc-endpoint>{MCP_PATH}.
MCP_PATH: str = os.environ.get("TAXMARKET_MCP_PATH", "/mcp/")

# ── Query caps (protect token budget) ────────────────────────────────────────
DEFAULT_LIMIT: int = 10
MAX_LIMIT: int = 50

# Verification tiers surfaced by the tools. 'pending' (honest type archetypes, not real
# model claims) is EXCLUDED at extraction time — only publicly-sourced rows are bundled.
VERIFIED = "verified"
CANDIDATE = "candidate"
