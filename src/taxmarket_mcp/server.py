"""FastMCP server wiring. Registers the 7 read-only tools with full annotations and
service-name-bearing descriptions (PlayMCP review requirements), renders results as
Markdown, and warms the catalog at startup. Tool/server names contain no "kakao".
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastmcp import FastMCP
from mcp.types import ToolAnnotations

from . import config, format, tools
from .data import Catalog

store = Catalog()

_INSTRUCTIONS = (
    "세금장터(TESTLAB) exposes Korea's PUBLIC consumer product comparison-test results "
    "(한국소비자원·소비자24 비교공감) as agent tools: which products a government-run test "
    "ranked best in each category, the graded comparison report, and official recall / "
    "hazard notices. Use it to browse tested categories, search a product, rank the "
    "products in a category, read the full test report, get one product's result, cite "
    "the official source, or check recalls. Present results neutrally; this is a "
    "transparency tool, not advertising — it carries no shopping/affiliate links.\n\n"
    "DATA SOURCE (always attribute): public comparison tests published by the Korea "
    "Consumer Agency (한국소비자원 비교공감) and 소비자24. Only publicly-verified data is "
    "included. Curated by 세금장터(TESTLAB). Every tool response cites this source."
)

# Data-source attribution appended to every tool response (PlayMCP review requirement).
_SOURCE = (
    "\n\n— 데이터 출처: 한국소비자원·소비자24 공공 비교시험(비교공감) 자료 · 정리 세금장터(TESTLAB)"
)


def _src(markdown: str) -> str:
    """Append the data-source attribution to a tool response."""
    return markdown + _SOURCE


@asynccontextmanager
async def _lifespan(_server: FastMCP):
    # Warm the catalog in the background so the port binds immediately (KC health-check
    # friendly) while the first queries stay fast (avg≤100ms / p99≤3s).
    task = asyncio.create_task(store.warmup())
    try:
        yield
    finally:
        task.cancel()
        await store.aclose()


mcp: FastMCP = FastMCP(name="세금장터 TESTLAB", instructions=_INSTRUCTIONS, lifespan=_lifespan)


def _ro(title: str) -> ToolAnnotations:
    # openWorldHint=False: each tool reads a fixed, bundled snapshot of public test data
    # (no live external calls at query time).
    return ToolAnnotations(
        title=title,
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )


@mcp.tool(
    name="list_test_categories",
    description=(
        "List every field (분야) and the product categories that have public "
        "comparison-test data in 세금장터(TESTLAB), with how many products each test "
        "compared and the current No.1 pick. Use this to discover what can be queried."
    ),
    annotations=_ro("List tested categories overview"),
)
async def list_test_categories() -> str:
    return _src(format.categories(await tools.list_test_categories(store)))


@mcp.tool(
    name="search_tested_products",
    description=(
        "Search 세금장터(TESTLAB) public comparison-tested product categories by keyword "
        "(matches the category name, description, or any tested product/model name), "
        "optionally within one field. Returns matching categories with the No.1 pick, the "
        "testing lab, evidence date, and a family id for follow-up tools."
    ),
    annotations=_ro("Search tested products"),
)
async def search_tested_products(
    query: str | None = None,
    category: str | None = None,
    limit: int = config.DEFAULT_LIMIT,
) -> str:
    return _src(format.search(await tools.search_tested_products(store, query, category, limit)))


@mcp.tool(
    name="rank_products_in_category",
    description=(
        "Return the public comparison-test ranking of products in one category (품목) from "
        "세금장터(TESTLAB) — e.g. '프라이팬', 'frying-pan', '선크림'. Each product line shows "
        "its status (추천/균형/주의), the reason, any measured metric, recall flag, and the "
        "official 한국소비자원/소비자24 source link."
    ),
    annotations=_ro("Rank products in a category"),
)
async def rank_products_in_category(
    family: str,
    limit: int = config.DEFAULT_LIMIT,
) -> str:
    return _src(format.rank(await tools.rank_products_in_category(store, family, limit)))


@mcp.tool(
    name="get_comparison_report",
    description=(
        "Get the detailed 비교공감 test report for a product category from 세금장터(TESTLAB): "
        "the test criteria, the per-product grade matrix (우수/양호/보통), situational picks, "
        "key findings, footnotes, and the testing lab/date. Pass a category name or family id."
    ),
    annotations=_ro("Get the detailed comparison report"),
)
async def get_comparison_report(family: str) -> str:
    return _src(format.report(await tools.get_comparison_report(store, family)))


@mcp.tool(
    name="get_product_test_detail",
    description=(
        "Get one tested product's full result within a category in 세금장터(TESTLAB): rank, "
        "status, reason, measured highlights, safety note, any recall, and the official "
        "public source. Pass a category (family) plus a product/model name; omit the product "
        "to get the No.1 pick."
    ),
    annotations=_ro("Get one product's test detail"),
)
async def get_product_test_detail(family: str, product: str | None = None) -> str:
    return _src(format.product_detail(await tools.get_product_test_detail(store, family, product)))


@mcp.tool(
    name="get_public_source_records",
    description=(
        "Return the official public-test source(s) — source name, URL, testing lab and "
        "evidence date — backing a category's ranking in 세금장터(TESTLAB), for citation and "
        "verification. Pass a category name or family id."
    ),
    annotations=_ro("Get official public-test sources"),
)
async def get_public_source_records(family: str) -> str:
    return _src(format.sources(await tools.get_public_source_records(store, family)))


@mcp.tool(
    name="find_product_recalls",
    description=(
        "Find official recall / hazard notices (한국소비자원·CISS) among the products tested "
        "in 세금장터(TESTLAB), optionally filtered by a keyword (category or product name). "
        "Each result includes the hazard summary and the source case link."
    ),
    annotations=_ro("Find product recalls and hazards"),
)
async def find_product_recalls(
    query: str | None = None,
    limit: int = config.DEFAULT_LIMIT,
) -> str:
    return _src(format.recalls(await tools.find_product_recalls(store, query, limit)))


def main() -> None:
    asyncio.run(
        mcp.run_http_async(
            transport="http",
            host=config.HOST,
            port=config.PORT,
            path=config.MCP_PATH,
            stateless_http=True,
            show_banner=False,
        )
    )
