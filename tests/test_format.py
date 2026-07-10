"""Markdown rendering — the shapes the agent/user actually see."""

from __future__ import annotations

from taxmarket_mcp import format, tools


async def test_rank_markdown_has_source_and_status(store):
    md = format.rank(await tools.rank_products_in_category(store, "프라이팬"))
    assert "프라이팬 공공 비교시험 순위" in md
    assert "테팔 A" in md
    assert "kca.go.kr" in md  # official source link
    assert "검증대기" in md  # the candidate row is labelled


async def test_report_markdown(store):
    md = format.report(await tools.get_comparison_report(store, "frying-pan"))
    assert "비교공감 상세 리포트" in md
    assert "내구성" in md
    assert "우수" in md  # grade 'good' rendered in Korean
    assert "핵심 발견" in md


async def test_product_detail_markdown_recall(store):
    md = format.product_detail(
        await tools.get_product_test_detail(store, "어린이 매트", "위험매트")
    )
    assert "위험매트" in md
    assert "리콜" in md
    assert "recall1" in md


async def test_recalls_markdown(store):
    md = format.recalls(await tools.find_product_recalls(store))
    assert "리콜·위해정보" in md
    assert "위험매트" in md


async def test_categories_markdown(store):
    md = format.categories(await tools.list_test_categories(store))
    assert "커버리지" in md
    assert "프라이팬" in md


async def test_search_no_results(store):
    md = format.search(await tools.search_tested_products(store, query="zzz없음"))
    assert "검색 결과가 없습니다" in md
