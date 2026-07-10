"""Integration invariants over the REAL bundled catalog (the data we actually ship)."""

from __future__ import annotations

import json

from taxmarket_mcp import config, tools


def _raw() -> dict:
    with open(config.DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def test_bundled_catalog_is_substantial(real_store):
    idx = real_store.index()
    assert idx.family_count >= 40
    assert idx.ranking_count >= 200
    assert idx.report_count >= 40


def test_no_affiliate_or_commercial_fields_leaked():
    """The MCP must never expose shopping/affiliate data — extraction strips it."""
    raw = _raw()
    banned = {"coupangUrl", "image", "availability", "externalPurchase", "linkNote", "coupang"}
    for fam in raw["families"]:
        for r in fam.get("rankings", []):
            assert banned.isdisjoint(r.keys()), (fam["id"], set(r.keys()) & banned)


def test_every_ranking_has_a_public_source():
    raw = _raw()
    for fam in raw["families"]:
        for r in fam.get("rankings", []):
            assert r.get("publicSourceUrl"), (fam["id"], r.get("name"))
            assert r.get("publicSourceName")


def test_only_verified_or_candidate_rows_bundled():
    raw = _raw()
    tiers = {
        r.get("verificationStatus")
        for fam in raw["families"]
        for r in fam.get("rankings", [])
    }
    assert tiers <= {"verified", "candidate"}, tiers  # no 'pending' archetypes


async def test_real_query_returns_sources(real_store):
    """A real category resolves and its top row carries an official source URL."""
    cats = await tools.list_test_categories(real_store)
    # pick the first family that has rankings
    fam_id = next(
        f["familyId"]
        for c in cats["categories"]
        for f in c["families"]
    )
    res = await tools.rank_products_in_category(real_store, fam_id)
    assert res["results"], fam_id
    assert res["results"][0]["publicSourceUrl"].startswith("http")
