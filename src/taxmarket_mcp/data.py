"""Catalog access. The dataset is a bundled JSON snapshot (see config.DATA_FILE) of the
public 세금장터 comparison-test data; nothing is fetched at runtime, so the server works
fully offline (Kakao Cloud blocks egress) and holds no personal data.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from . import config
from .models import Category, Family, Ranking


@dataclass(slots=True)
class CatalogIndex:
    """Everything derivable from catalog.json, built once at load."""

    categories: list[Category]
    families: list[Family]
    by_id: dict[str, Family]
    by_category: dict[str, list[Family]]
    # Normalised name/alias → family id (Korean item name, family title, english id).
    alias_to_id: dict[str, str]
    # Flattened recalls: (family, ranking) pairs whose ranking carries a recall notice.
    recalls: list[tuple[Family, Ranking]]
    family_count: int
    ranking_count: int
    report_count: int


def _norm(s: str) -> str:
    """Fold for matching: lowercase, drop spaces/·/-/() so '프라이팬' == '프라이 팬'."""
    return "".join(ch for ch in s.casefold() if ch not in " \t·-()（）/")


def _build(raw: dict) -> CatalogIndex:
    categories = [Category.from_dict(c) for c in (raw.get("categories") or [])]
    families = [Family.from_dict(f) for f in (raw.get("families") or [])]

    by_id: dict[str, Family] = {}
    by_category: dict[str, list[Family]] = {}
    alias_to_id: dict[str, str] = {}
    recalls: list[tuple[Family, Ranking]] = []
    ranking_count = 0
    report_count = 0

    for fam in families:
        by_id[fam.id] = fam
        alias_to_id[_norm(fam.id)] = fam.id
        alias_to_id[_norm(fam.title)] = fam.id
        ranking_count += len(fam.rankings)
        if fam.report is not None:
            report_count += 1
        for r in fam.rankings:
            if r.recall is not None:
                recalls.append((fam, r))

    # Group families under each field using the taxonomy's own familyId membership
    # (authoritative — avoids string-matching a family's coarse category label), and map
    # Korean item names → family id (e.g. '무선청소기' → 'cordless-vacuum') for lookups.
    for cat in categories:
        bucket = by_category.setdefault(cat.name, [])
        for it in cat.items:
            if it.family_id:
                alias_to_id.setdefault(_norm(it.name), it.family_id)
                fam = by_id.get(it.family_id)
                if fam is not None:
                    bucket.append(fam)

    return CatalogIndex(
        categories=categories,
        families=families,
        by_id=by_id,
        by_category=by_category,
        alias_to_id=alias_to_id,
        recalls=recalls,
        family_count=len(families),
        ranking_count=ranking_count,
        report_count=report_count,
    )


class Catalog:
    """Lazily-loaded, in-memory view of the bundled comparison-test catalog."""

    def __init__(self, data_file: str | None = None) -> None:
        self._path = data_file or config.DATA_FILE
        self._index: CatalogIndex | None = None

    def index(self) -> CatalogIndex:
        if self._index is None:
            with open(self._path, encoding="utf-8") as f:
                raw = json.load(f)
            self._index = _build(raw)
        return self._index

    # ── Lookups ──────────────────────────────────────────────────────────────
    def resolve_family(self, key: str) -> Family | None:
        """Resolve a family by its id ('frying-pan'), Korean item name ('프라이팬'),
        or title — tolerant of spacing/punctuation."""
        if not key:
            return None
        idx = self.index()
        k = key.strip()
        fam = idx.by_id.get(k)
        if fam is not None:
            return fam
        fid = idx.alias_to_id.get(_norm(k))
        return idx.by_id.get(fid) if fid else None

    def search_families(self, query: str) -> list[Family]:
        """Families whose title, description, or any tested product name matches `query`."""
        idx = self.index()
        q = _norm(query)
        if not q:
            return list(idx.families)
        hits: list[Family] = []
        for fam in idx.families:
            hay = _norm(fam.title) + _norm(fam.card_description) + _norm(fam.comparison_summary)
            hay += "".join(_norm(r.display_name) for r in fam.rankings)
            if q in hay:
                hits.append(fam)
        return hits

    # ── Lifecycle (mirrors the async store interface used by server/tests) ────
    async def warmup(self) -> None:
        self.index()

    async def aclose(self) -> None:
        return None
