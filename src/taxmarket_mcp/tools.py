"""Tool logic — pure async functions over a Catalog, returning JSON-serializable dicts.
server.py wraps these and renders markdown; tests exercise these directly. Every result
carries the official public-test source (한국소비자원·소비자24) for verification.
"""

from __future__ import annotations

from typing import Any

from . import config
from .data import Catalog
from .models import Family, Ranking


def _clamp(value: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, value))


def _limit(value: int | None) -> int:
    if value is None:
        return config.DEFAULT_LIMIT
    try:
        return _clamp(int(value), 1, config.MAX_LIMIT)
    except (TypeError, ValueError):
        return config.DEFAULT_LIMIT


def _recall_dict(r: Ranking) -> dict[str, Any] | None:
    if r.recall is None:
        return None
    return {
        "source": r.recall.source,
        "summary": r.recall.summary,
        "date": r.recall.date,
        "caseUrl": r.recall.case_url,
    }


def _rank_dict(r: Ranking) -> dict[str, Any]:
    return {
        "rank": r.rank,
        "name": r.display_name,
        "status": r.status,
        "verificationStatus": r.verification_status,
        "score": r.score,
        "sourceMetric": r.source_metric,
        "reason": r.reason,
        "safetyNote": r.safety_note,
        "testHighlights": list(r.test_highlights),
        "evidenceDate": r.evidence_date,
        "publicSourceName": r.public_source_name,
        "publicSourceUrl": r.public_source_url,
        "recall": _recall_dict(r),
    }


def _family_summary(fam: Family) -> dict[str, Any]:
    tp = fam.top_pick
    lab = fam.report.lab if fam.report else (tp.public_source_name if tp else "")
    date = fam.report.evidence_date if fam.report else (tp.evidence_date if tp else "")
    return {
        "familyId": fam.id,
        "title": fam.title,
        "category": fam.category,
        "comparisonSummary": fam.comparison_summary,
        "testedCount": fam.tested_count,
        "rankCount": len(fam.rankings),
        "hasReport": fam.report is not None,
        "lab": lab,
        "evidenceDate": date,
        "topPick": (
            {
                "name": tp.display_name,
                "status": tp.status,
                "reason": tp.reason,
                "publicSourceUrl": tp.public_source_url,
            }
            if tp
            else None
        ),
    }


def _not_found(family: str) -> dict[str, Any]:
    return {"error": f"'{family}' 제품군을 찾지 못했습니다.", "family": family}


async def list_test_categories(store: Catalog) -> dict[str, Any]:
    """Overview of every field (분야) and the product families that have public-test data."""
    idx = store.index()
    categories = []
    for cat in idx.categories:
        fams = idx.by_category.get(cat.name, [])
        # Also map by category id label mismatch: categories use human labels in families.
        categories.append(
            {
                "id": cat.id,
                "name": cat.name,
                "itemCount": len(cat.items),
                "dataItemCount": sum(1 for it in cat.items if it.has_data),
                "families": [
                    {
                        "familyId": f.id,
                        "title": f.title,
                        "testedCount": f.tested_count,
                        "topPick": f.top_pick.display_name if f.top_pick else None,
                        "evidenceDate": (
                            f.report.evidence_date if f.report else ""
                        ),
                    }
                    for f in sorted(fams, key=lambda x: x.title)
                ],
            }
        )
    return {
        "categories": categories,
        "totals": {
            "categoryCount": len(idx.categories),
            "familyCount": idx.family_count,
            "rankingCount": idx.ranking_count,
            "reportCount": idx.report_count,
            "recallCount": len(idx.recalls),
        },
    }


async def search_tested_products(
    store: Catalog,
    query: str | None = None,
    category: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """Search public-comparison-tested product families by keyword (matches family name,
    description, or any tested product/model name), optionally within one field."""
    families = store.search_families(query or "")
    cat = (category or "").strip()
    if cat:
        cn = cat.casefold()
        families = [f for f in families if cn in f.category.casefold()]
    # Rank families with a report / more tested products first (richer results up top).
    families.sort(key=lambda f: (f.report is not None, f.tested_count), reverse=True)
    n = _limit(limit)
    return {
        "query": query,
        "category": category,
        "count": len(families),
        "results": [_family_summary(f) for f in families[:n]],
    }


async def rank_products_in_category(
    store: Catalog,
    family: str,
    limit: int | None = None,
) -> dict[str, Any]:
    """The publicly-tested product ranking for one product family (품목)."""
    fam = store.resolve_family(family)
    if fam is None:
        return _not_found(family)
    n = _limit(limit)
    return {
        "familyId": fam.id,
        "title": fam.title,
        "category": fam.category,
        "comparisonSummary": fam.comparison_summary,
        "testedCount": fam.tested_count,
        "lab": fam.report.lab if fam.report else "",
        "evidenceDate": fam.report.evidence_date if fam.report else "",
        "rankCount": len(fam.rankings),
        "results": [_rank_dict(r) for r in fam.rankings[:n]],
    }


async def get_comparison_report(store: Catalog, family: str) -> dict[str, Any]:
    """The detailed 비교공감 test report for a family: criteria, grade matrix, picks,
    findings and footnotes — all from the public test."""
    fam = store.resolve_family(family)
    if fam is None:
        return _not_found(family)
    rep = fam.report
    if rep is None:
        return {
            "familyId": fam.id,
            "title": fam.title,
            "category": fam.category,
            "hasReport": False,
            "note": "이 제품군은 상세 비교시험 리포트가 없습니다. 순위는 rank_products_in_category로 확인하세요.",
        }
    source_url = fam.top_pick.public_source_url if fam.top_pick else ""
    source_name = fam.top_pick.public_source_name if fam.top_pick else rep.lab
    return {
        "familyId": fam.id,
        "title": fam.title,
        "category": fam.category,
        "hasReport": True,
        "lab": rep.lab,
        "period": rep.period,
        "evidenceDate": rep.evidence_date,
        "testedCount": rep.n,
        "hasGradeMatrix": rep.has_grade_matrix,
        "unitPriceLabel": rep.unit_price_label or "가격",
        "items": [{"key": it.key, "label": it.label, "note": it.note} for it in rep.items],
        "products": [
            {
                "rank": p.rank,
                "modelName": p.model_name,
                "status": p.status,
                "grades": p.grades,
                "unitPrice": p.unit_price,
                "safe": p.safe,
                "summary": p.summary,
                "feat": list(p.feat),
            }
            for p in rep.products
        ],
        "picks": [{"tag": pk.tag, "modelName": pk.model_name, "why": pk.why} for pk in rep.picks],
        "findings": list(rep.findings),
        "footnotes": list(rep.footnotes),
        "publicSourceName": source_name,
        "publicSourceUrl": source_url,
    }


async def get_product_test_detail(
    store: Catalog,
    family: str,
    product: str | None = None,
) -> dict[str, Any]:
    """One tested product's full result within a family — matched by model name, or the
    top-ranked product if none given. Includes test highlights, safety and source."""
    fam = store.resolve_family(family)
    if fam is None:
        return _not_found(family)
    if not fam.rankings:
        return {"familyId": fam.id, "title": fam.title, "note": "순위 데이터가 없습니다."}
    target: Ranking | None = None
    if product:
        needle = product.strip().casefold()
        target = next(
            (r for r in fam.rankings if needle in r.display_name.casefold()), None
        )
        if target is None:
            return {
                "error": f"'{product}' 제품을 '{fam.title}'에서 찾지 못했습니다.",
                "familyId": fam.id,
                "available": [r.display_name for r in fam.rankings],
            }
    else:
        target = fam.rankings[0]
    return {
        "familyId": fam.id,
        "title": fam.title,
        "category": fam.category,
        "product": _rank_dict(target),
    }


async def get_public_source_records(store: Catalog, family: str) -> dict[str, Any]:
    """The official public source(s) backing a family's test data (source name, URL,
    testing lab, evidence date) — for citation and verification."""
    fam = store.resolve_family(family)
    if fam is None:
        return _not_found(family)
    seen: set[tuple[str, str]] = set()
    records: list[dict[str, Any]] = []
    for r in fam.rankings:
        key = (r.public_source_name, r.public_source_url)
        if r.public_source_url and key not in seen:
            seen.add(key)
            records.append(
                {
                    "sourceName": r.public_source_name,
                    "sourceUrl": r.public_source_url,
                    "evidenceDate": r.evidence_date,
                }
            )
    return {
        "familyId": fam.id,
        "title": fam.title,
        "lab": fam.report.lab if fam.report else "",
        "period": fam.report.period if fam.report else "",
        "testedCount": fam.tested_count,
        "recordCount": len(records),
        "records": records,
    }


async def find_product_recalls(
    store: Catalog,
    query: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """Recall / hazard notices (한국소비자원·CISS) across the tested products, optionally
    filtered by a keyword (category, family, or product name)."""
    idx = store.index()
    q = (query or "").strip().casefold()
    rows: list[dict[str, Any]] = []
    for fam, r in idx.recalls:
        if q and not (
            q in fam.title.casefold()
            or q in fam.category.casefold()
            or q in r.display_name.casefold()
        ):
            continue
        rec = _recall_dict(r)
        if rec is None:
            continue
        rows.append(
            {
                "familyId": fam.id,
                "familyTitle": fam.title,
                "category": fam.category,
                "productName": r.display_name,
                "recall": rec,
            }
        )
    n = _limit(limit)
    return {
        "query": query,
        "count": len(rows),
        "results": rows[:n],
    }
