"""Catalog loading, family resolution, and search."""

from __future__ import annotations


def test_index_counts(store):
    idx = store.index()
    assert idx.family_count == 2
    assert idx.ranking_count == 4
    assert idx.report_count == 1
    assert len(idx.recalls) == 1
    assert len(idx.categories) == 2


def test_resolve_by_id(store):
    fam = store.resolve_family("frying-pan")
    assert fam is not None and fam.title == "프라이팬"


def test_resolve_by_korean_title(store):
    fam = store.resolve_family("프라이팬")
    assert fam is not None and fam.id == "frying-pan"


def test_resolve_by_category_item_name(store):
    # '어린이 매트' is the taxonomy item name mapping to family floor-mat.
    fam = store.resolve_family("어린이 매트")
    assert fam is not None and fam.id == "floor-mat"


def test_resolve_tolerates_spacing(store):
    assert store.resolve_family("프라이 팬") is not None


def test_resolve_unknown(store):
    assert store.resolve_family("존재하지않는것") is None


def test_search_by_product_name(store):
    hits = store.search_families("테팔")
    assert [f.id for f in hits] == ["frying-pan"]


def test_search_empty_returns_all(store):
    assert len(store.search_families("")) == 2


def test_top_pick_and_tested_count(store):
    fam = store.resolve_family("frying-pan")
    assert fam.top_pick.display_name == "테팔 A"
    assert fam.tested_count == 6  # from report.n, not rankings length (2)
