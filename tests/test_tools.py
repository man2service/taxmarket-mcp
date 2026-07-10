"""The 7 tool functions over the synthetic catalog."""

from __future__ import annotations

from taxmarket_mcp import tools


async def test_list_test_categories(store):
    res = await tools.list_test_categories(store)
    assert res["totals"]["familyCount"] == 2
    assert res["totals"]["reportCount"] == 1
    assert res["totals"]["recallCount"] == 1
    names = {c["name"] for c in res["categories"]}
    assert "생활/주방" in names


async def test_search_tested_products(store):
    res = await tools.search_tested_products(store, query="테팔")
    assert res["count"] == 1
    assert res["results"][0]["familyId"] == "frying-pan"
    assert res["results"][0]["topPick"]["name"] == "테팔 A"


async def test_search_filters_by_category(store):
    res = await tools.search_tested_products(store, query="", category="유아")
    assert [r["familyId"] for r in res["results"]] == ["floor-mat"]


async def test_rank_products_in_category(store):
    res = await tools.rank_products_in_category(store, "프라이팬")
    assert res["testedCount"] == 6
    assert [r["rank"] for r in res["results"]] == [1, 2]
    assert res["results"][0]["publicSourceUrl"] == "https://www.kca.go.kr/x1"
    assert res["results"][1]["verificationStatus"] == "candidate"


async def test_rank_unknown_family(store):
    res = await tools.rank_products_in_category(store, "없는품목")
    assert "error" in res


async def test_get_comparison_report(store):
    res = await tools.get_comparison_report(store, "frying-pan")
    assert res["hasReport"] is True
    assert res["items"][0]["label"] == "내구성"
    assert res["products"][0]["grades"] == {"durability": "good"}
    assert res["picks"][0]["modelName"] == "테팔 A"
    assert res["publicSourceUrl"] == "https://www.kca.go.kr/x1"


async def test_get_comparison_report_none(store):
    res = await tools.get_comparison_report(store, "floor-mat")
    assert res["hasReport"] is False


async def test_get_product_test_detail_default_top(store):
    res = await tools.get_product_test_detail(store, "프라이팬")
    assert res["product"]["name"] == "테팔 A"
    assert res["product"]["testHighlights"] == ["코팅 내구 1위"]


async def test_get_product_test_detail_by_name(store):
    res = await tools.get_product_test_detail(store, "어린이 매트", "위험매트")
    assert res["product"]["name"] == "위험매트"
    assert res["product"]["recall"]["caseUrl"] == "https://www.kca.go.kr/recall1"


async def test_get_product_test_detail_not_found(store):
    res = await tools.get_product_test_detail(store, "프라이팬", "없는모델")
    assert "error" in res
    assert "테팔 A" in res["available"]


async def test_get_public_source_records(store):
    res = await tools.get_public_source_records(store, "frying-pan")
    # Both rankings share one source URL → deduped to a single record.
    assert res["recordCount"] == 1
    assert res["records"][0]["sourceUrl"] == "https://www.kca.go.kr/x1"


async def test_find_product_recalls_all(store):
    res = await tools.find_product_recalls(store)
    assert res["count"] == 1
    assert res["results"][0]["productName"] == "위험매트"


async def test_find_product_recalls_filtered_miss(store):
    res = await tools.find_product_recalls(store, query="프라이팬")
    assert res["count"] == 0
