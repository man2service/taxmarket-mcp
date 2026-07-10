"""Render tool result dicts as compact Markdown (the PlayMCP dev guide recommends
cleaned text over raw JSON). Every product line carries its family id (for follow-up
tools) and the official public-test source link (한국소비자원·소비자24)."""

from __future__ import annotations

from typing import Any

_GRADE = {"good": "우수", "fair": "양호", "poor": "보통"}
_SAFE = {"pass": "안전성 적합", "warn": "안전성 미흡"}
_STATUS = {"추천": "✅추천", "균형": "⚖️균형", "주의": "⚠️주의"}


def _error(res: dict[str, Any]) -> str | None:
    if "error" in res:
        msg = f"⚠️ {res['error']}"
        if res.get("available"):
            msg += "\n\n이 제품군의 제품: " + ", ".join(res["available"])
        return msg
    return None


def _status(s: str) -> str:
    return _STATUS.get(s, s)


def _src_link(res: dict[str, Any]) -> str:
    url = res.get("publicSourceUrl") or ""
    name = res.get("publicSourceName") or "공식 출처"
    return f"[{name}]({url})" if url else name


def _tier(vs: str) -> str:
    return " · _검증대기_" if vs == "candidate" else ""


def categories(res: dict[str, Any]) -> str:
    t = res.get("totals", {})
    head = (
        f"## 세금장터 공공 비교시험 커버리지 — {t.get('categoryCount', 0)}개 분야 · "
        f"{t.get('familyCount', 0)}개 품목 · 리포트 {t.get('reportCount', 0)}개 · "
        f"리콜정보 {t.get('recallCount', 0)}건"
    )
    blocks = []
    for c in res.get("categories", []):
        fams = c.get("families", [])
        if not fams:
            continue
        lines = [
            f"  - {f.get('title', '')} (`{f.get('familyId', '')}`) · "
            f"{f.get('testedCount', 0)}개 비교"
            + (f" · 1위 {f['topPick']}" if f.get("topPick") else "")
            for f in fams
        ]
        blocks.append(f"\n### {c.get('name', '')} ({len(fams)}품목)\n" + "\n".join(lines))
    return head + "".join(blocks)


def search(res: dict[str, Any]) -> str:
    results = res.get("results", [])
    if not results:
        return "검색 결과가 없습니다. list_test_categories로 전체 품목을 확인해 보세요."
    scope = f" · 분야 {res['category']}" if res.get("category") else ""
    head = f"## 세금장터 검색 결과{scope} — 총 {res.get('count', 0)}품목 (상위 {len(results)}개)"
    lines = []
    for f in results:
        tp = f.get("topPick") or {}
        pick = f" · 1위 **{tp.get('name', '')}**({_status(tp.get('status', ''))})" if tp else ""
        lines.append(
            f"- **{f.get('title', '')}** [{f.get('category', '')}] · "
            f"{f.get('testedCount', 0)}개 비교{pick} · "
            f"근거 {f.get('lab', '')} {f.get('evidenceDate', '')} · `{f.get('familyId', '')}`"
        )
    return head + "\n" + "\n".join(lines)


def rank(res: dict[str, Any]) -> str:
    err = _error(res)
    if err:
        return err
    results = res.get("results", [])
    if not results:
        return f"'{res.get('title', '')}' 순위 데이터가 없습니다."
    head = (
        f"## {res.get('title', '')} 공공 비교시험 순위 "
        f"({res.get('testedCount', 0)}개 비교 · {res.get('lab', '')} {res.get('evidenceDate', '')})"
    )
    if res.get("comparisonSummary"):
        head += f"\n_{res['comparisonSummary']}_"
    lines = []
    for r in results:
        metric = f" · {r['sourceMetric']}" if r.get("sourceMetric") else ""
        recall = " · 🚨리콜이력" if r.get("recall") else ""
        lines.append(
            f"{r.get('rank', 0)}. **{r.get('name', '')}** ({_status(r.get('status', ''))}"
            f"{_tier(r.get('verificationStatus', ''))}) · {r.get('reason', '')}{metric}{recall} · "
            f"{_src_link(r)}"
        )
    return head + "\n" + "\n".join(lines)


def report(res: dict[str, Any]) -> str:
    err = _error(res)
    if err:
        return err
    if not res.get("hasReport"):
        return f"## {res.get('title', '')}\n{res.get('note', '상세 리포트가 없습니다.')}"
    head = (
        f"## {res.get('title', '')} 비교공감 상세 리포트\n"
        f"- 시험: {res.get('lab', '')} · {res.get('testedCount', 0)}개 제품 · "
        f"{res.get('period', '') or res.get('evidenceDate', '')}"
    )
    items = res.get("items", [])
    if items:
        head += "\n\n**평가 항목**\n" + "\n".join(
            f"- **{it.get('label', '')}**"
            + (f": {it['note']}" if it.get("note") else "")
            for it in items
        )
    picks = res.get("picks", [])
    if picks:
        head += "\n\n**상황별 추천**\n" + "\n".join(
            f"- {pk.get('tag', '')}: **{pk.get('modelName', '')}** — {pk.get('why', '')}"
            for pk in picks
        )
    products = res.get("products", [])
    if products:
        upl = res.get("unitPriceLabel", "가격")
        head += f"\n\n**제품별 시험 결과** ({upl})\n" + "\n".join(_report_product_line(p) for p in products)
    findings = res.get("findings", [])
    if findings:
        head += "\n\n**핵심 발견**\n" + "\n".join(f"- {x}" for x in findings)
    foot = res.get("footnotes", [])
    if foot:
        head += "\n\n**주석**\n" + "\n".join(f"- {x}" for x in foot)
    head += f"\n\n출처: {_src_link(res)}"
    return head


def _report_product_line(p: dict[str, Any]) -> str:
    grades = p.get("grades", {})
    gtxt = ", ".join(f"{k}:{_GRADE.get(v, v)}" for k, v in grades.items()) if grades else ""
    parts = [f"{p.get('rank', 0)}. **{p.get('modelName', '')}**"]
    status = p.get("status")
    if status:
        parts.append(_status(status))
    if p.get("unitPrice"):
        parts.append(str(p["unitPrice"]))
    if gtxt:
        parts.append(gtxt)
    safe = p.get("safe")
    if safe in _SAFE:
        parts.append(_SAFE[safe])
    line = " · ".join(parts)
    if p.get("summary"):
        line += f"\n   {p['summary']}"
    return line


def product_detail(res: dict[str, Any]) -> str:
    err = _error(res)
    if err:
        return err
    p = res.get("product")
    if not p:
        return f"## {res.get('title', '')}\n{res.get('note', '제품 데이터가 없습니다.')}"
    head = (
        f"## {p.get('name', '')} — {res.get('title', '')} {p.get('rank', 0)}위 "
        f"({_status(p.get('status', ''))}{_tier(p.get('verificationStatus', ''))})\n"
        f"- {p.get('reason', '')}"
    )
    if p.get("sourceMetric"):
        head += f"\n- 실측: {p['sourceMetric']}"
    if p.get("safetyNote"):
        head += f"\n- 안전성: {p['safetyNote']}"
    hl = p.get("testHighlights", [])
    if hl:
        head += "\n\n**시험 하이라이트**\n" + "\n".join(f"- {x}" for x in hl)
    recall = p.get("recall")
    if recall:
        head += (
            f"\n\n**🚨 리콜/위해정보** ({recall.get('source', '')} · {recall.get('date', '')})\n"
            f"- {recall.get('summary', '')}\n- [사건 상세]({recall.get('caseUrl', '')})"
        )
    head += f"\n\n출처: {_src_link(p)} ({p.get('evidenceDate', '')})"
    return head


def sources(res: dict[str, Any]) -> str:
    err = _error(res)
    if err:
        return err
    records = res.get("records", [])
    head = (
        f"## {res.get('title', '')} — 공공 시험 출처 "
        f"({res.get('lab', '')} · {res.get('testedCount', 0)}개 비교, {len(records)}개 출처)"
    )
    if not records:
        return head + "\n등록된 공식 출처 링크가 없습니다."
    lines = [
        f"- [{r.get('sourceName', '출처')}]({r.get('sourceUrl', '')}) · {r.get('evidenceDate', '')}"
        for r in records
    ]
    return head + "\n" + "\n".join(lines)


def recalls(res: dict[str, Any]) -> str:
    results = res.get("results", [])
    scope = f" ('{res['query']}')" if res.get("query") else ""
    if not results:
        return f"해당 조건{scope}에 등록된 리콜/위해정보가 없습니다."
    head = f"## 공공 비교시험 리콜·위해정보{scope} — {res.get('count', 0)}건"
    lines = []
    for row in results:
        rc = row.get("recall", {})
        lines.append(
            f"- **{row.get('productName', '')}** [{row.get('familyTitle', '')}] · "
            f"{rc.get('date', '')} {rc.get('source', '')}\n"
            f"  {rc.get('summary', '')}\n"
            f"  [사건 상세]({rc.get('caseUrl', '')}) · `{row.get('familyId', '')}`"
        )
    return head + "\n" + "\n".join(lines)
