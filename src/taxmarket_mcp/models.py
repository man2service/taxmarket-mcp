"""Typed views over the bundled catalog.json (extracted from 세금장터's public
comparison-test data). Parsers tolerate null/missing fields — the source uses graceful
degradation (a grade/price/safety value is present only when a public test verified it).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _as_int_or_none(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _str(value: Any) -> str:
    return "" if value is None else str(value)


@dataclass(slots=True, frozen=True)
class Recall:
    """A structured recall / hazard notice (only when a real CISS/소비자원 case exists)."""

    source: str
    case_url: str
    summary: str
    date: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Recall":
        return cls(
            source=_str(d.get("source")),
            case_url=_str(d.get("caseUrl")),
            summary=_str(d.get("summary")),
            date=_str(d.get("date")),
        )


@dataclass(slots=True, frozen=True)
class Ranking:
    """One publicly-tested product's rank within a product family. Commercial fields
    (coupang link, image, availability) are stripped at extraction — never present."""

    rank: int
    name: str
    model_name: str | None
    status: str  # 추천 / 균형 / 주의
    verification_status: str  # verified / candidate
    score: str
    source_metric: str | None
    reason: str
    public_source_name: str
    public_source_url: str
    evidence_date: str
    safety_note: str
    test_highlights: tuple[str, ...]
    recall: Recall | None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Ranking":
        recall = d.get("recall")
        return cls(
            rank=int(d.get("rank", 0) or 0),
            name=_str(d.get("name")),
            model_name=d.get("modelName") if d.get("modelName") else None,
            status=_str(d.get("status")),
            verification_status=_str(d.get("verificationStatus")),
            score=_str(d.get("score")),
            source_metric=d.get("sourceMetric") if d.get("sourceMetric") else None,
            reason=_str(d.get("reason")),
            public_source_name=_str(d.get("publicSourceName")),
            public_source_url=_str(d.get("publicSourceUrl")),
            evidence_date=_str(d.get("evidenceDate")),
            safety_note=_str(d.get("safetyNote")),
            test_highlights=tuple(_str(x) for x in (d.get("testHighlights") or [])),
            recall=Recall.from_dict(recall) if isinstance(recall, dict) else None,
        )

    @property
    def display_name(self) -> str:
        return self.model_name or self.name


@dataclass(slots=True, frozen=True)
class ReportItem:
    """A test criterion (평가 항목) with an optional explanatory note."""

    key: str
    label: str
    note: str | None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ReportItem":
        return cls(key=_str(d.get("key")), label=_str(d.get("label")), note=d.get("note"))


@dataclass(slots=True, frozen=True)
class ReportProduct:
    """One product row inside the detailed comparison report (grade matrix)."""

    rank: int
    model_name: str
    status: str
    grades: dict[str, str]  # itemKey → 'good'|'fair'|'poor'
    unit_price: str | None
    safe: str | None  # 'pass' | 'warn' | None
    summary: str
    feat: tuple[str, ...]

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ReportProduct":
        return cls(
            rank=int(d.get("rank", 0) or 0),
            model_name=_str(d.get("modelName")),
            status=_str(d.get("status")),
            grades=dict(d.get("grades") or {}),
            unit_price=d.get("unitPrice"),
            safe=d.get("safe"),
            summary=_str(d.get("summary")),
            feat=tuple(_str(x) for x in (d.get("feat") or [])),
        )


@dataclass(slots=True, frozen=True)
class ReportPick:
    """A situational recommendation pick (상황별 추천)."""

    tag: str
    model_name: str
    why: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ReportPick":
        return cls(tag=_str(d.get("tag")), model_name=_str(d.get("modelName")), why=_str(d.get("why")))


@dataclass(slots=True, frozen=True)
class FamilyReport:
    """The detailed 비교공감 test report for a product family."""

    family_id: str
    evidence_date: str
    n: int | None
    lab: str
    period: str
    unit_price_label: str | None
    has_grade_matrix: bool
    items: tuple[ReportItem, ...]
    products: tuple[ReportProduct, ...]
    picks: tuple[ReportPick, ...]
    findings: tuple[str, ...]
    footnotes: tuple[str, ...]

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "FamilyReport":
        return cls(
            family_id=_str(d.get("familyId")),
            evidence_date=_str(d.get("evidenceDate")),
            n=_as_int_or_none(d.get("n")),
            lab=_str(d.get("lab")),
            period=_str(d.get("period")),
            unit_price_label=d.get("unitPriceLabel"),
            has_grade_matrix=bool(d.get("hasGradeMatrix")),
            items=tuple(ReportItem.from_dict(x) for x in (d.get("items") or [])),
            products=tuple(ReportProduct.from_dict(x) for x in (d.get("products") or [])),
            picks=tuple(ReportPick.from_dict(x) for x in (d.get("picks") or [])),
            findings=tuple(_str(x) for x in (d.get("findings") or [])),
            footnotes=tuple(_str(x) for x in (d.get("footnotes") or [])),
        )


@dataclass(slots=True, frozen=True)
class Family:
    """One product family (제품군) — a category of products compared by a public test."""

    id: str
    category: str  # human label, e.g. '가전/디지털'
    title: str
    card_description: str
    comparison_summary: str
    rankings: tuple[Ranking, ...]
    report: FamilyReport | None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Family":
        report = d.get("report")
        return cls(
            id=_str(d.get("id")),
            category=_str(d.get("category")),
            title=_str(d.get("title")),
            card_description=_str(d.get("cardDescription")),
            comparison_summary=_str(d.get("comparisonSummary")),
            rankings=tuple(Ranking.from_dict(x) for x in (d.get("rankings") or [])),
            report=FamilyReport.from_dict(report) if isinstance(report, dict) else None,
        )

    @property
    def top_pick(self) -> Ranking | None:
        return self.rankings[0] if self.rankings else None

    @property
    def tested_count(self) -> int:
        """How many products the public test compared (report.n), else shown rankings."""
        if self.report and self.report.n:
            return self.report.n
        return len(self.rankings)


@dataclass(slots=True, frozen=True)
class CategoryItem:
    name: str
    family_id: str | None
    has_data: bool

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "CategoryItem":
        return cls(
            name=_str(d.get("name")),
            family_id=d.get("familyId"),
            has_data=bool(d.get("hasData")),
        )


@dataclass(slots=True, frozen=True)
class Category:
    """A top-level field (분야) grouping product families."""

    id: str
    name: str
    icon: str
    items: tuple[CategoryItem, ...] = field(default_factory=tuple)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Category":
        return cls(
            id=_str(d.get("id")),
            name=_str(d.get("name")),
            icon=_str(d.get("icon")),
            items=tuple(CategoryItem.from_dict(x) for x in (d.get("items") or [])),
        )
