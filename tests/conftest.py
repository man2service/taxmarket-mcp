"""Test fixtures. A small SYNTHETIC catalog (no real data) exercises the tools precisely;
a second fixture loads the real bundled catalog for integration invariants."""

from __future__ import annotations

import json

import pytest

from taxmarket_mcp.data import Catalog

SYNTHETIC = {
    "source": "한국소비자원·소비자24 공공 비교시험(비교공감)",
    "service": "세금장터 TESTLAB",
    "categories": [
        {
            "id": "kitchen",
            "name": "생활/주방",
            "icon": "pan",
            "items": [
                {"name": "프라이팬", "familyId": "frying-pan", "hasData": True},
                {"name": "압력솥", "familyId": None, "hasData": False},
            ],
        },
        {
            "id": "leisure",
            "name": "유아/안전",
            "icon": "tent",
            "items": [{"name": "어린이 매트", "familyId": "floor-mat", "hasData": True}],
        },
    ],
    "families": [
        {
            "id": "frying-pan",
            "category": "생활/주방",
            "title": "프라이팬",
            "cardDescription": "코팅 내구·눌음 비교",
            "comparisonSummary": "코팅 내구성 공공 시험",
            "rankings": [
                {
                    "rank": 1,
                    "name": "테팔 A",
                    "modelName": "테팔 A",
                    "status": "추천",
                    "verificationStatus": "verified",
                    "score": "A",
                    "sourceMetric": "내구 20만회",
                    "reason": "코팅 내구 우수",
                    "publicSourceName": "한국소비자원 비교공감",
                    "publicSourceUrl": "https://www.kca.go.kr/x1",
                    "evidenceDate": "2025.09",
                    "safetyNote": "안전성 적합",
                    "testHighlights": ["코팅 내구 1위"],
                    "recall": None,
                },
                {
                    "rank": 2,
                    "name": "쿡셀 B",
                    "modelName": "쿡셀 B",
                    "status": "균형",
                    "verificationStatus": "candidate",
                    "score": "B",
                    "sourceMetric": None,
                    "reason": "가성비",
                    "publicSourceName": "한국소비자원 비교공감",
                    "publicSourceUrl": "https://www.kca.go.kr/x1",
                    "evidenceDate": "2025.09",
                    "safetyNote": "",
                    "testHighlights": [],
                    "recall": None,
                },
            ],
            "report": {
                "familyId": "frying-pan",
                "evidenceDate": "2025.09",
                "n": 6,
                "lab": "한국소비자원",
                "period": "2025.09",
                "unitPriceLabel": "가격",
                "hasGradeMatrix": True,
                "items": [{"key": "durability", "label": "내구성", "note": "코팅 마모 시험"}],
                "products": [
                    {
                        "rank": 1,
                        "modelName": "테팔 A",
                        "status": "추천",
                        "grades": {"durability": "good"},
                        "unitPrice": "3만원",
                        "safe": "pass",
                        "summary": "내구 우수",
                        "feat": ["코팅 내구 1위"],
                    }
                ],
                "picks": [{"tag": "내구 중시", "modelName": "테팔 A", "why": "코팅 오래감"}],
                "findings": ["가격과 내구가 비례하지 않았다"],
                "footnotes": ["2025.09 시험 기준"],
            },
        },
        {
            "id": "floor-mat",
            "category": "유아/안전",
            "title": "어린이 매트",
            "cardDescription": "유해물질 비교",
            "comparisonSummary": "VOC 방출량 시험",
            "rankings": [
                {
                    "rank": 1,
                    "name": "세이프매트",
                    "modelName": "세이프매트",
                    "status": "추천",
                    "verificationStatus": "verified",
                    "score": "A",
                    "sourceMetric": None,
                    "reason": "유해물질 미검출",
                    "publicSourceName": "한국소비자원 비교공감",
                    "publicSourceUrl": "https://www.kca.go.kr/x2",
                    "evidenceDate": "2025.12",
                    "safetyNote": "안전성 적합",
                    "testHighlights": [],
                    "recall": None,
                },
                {
                    "rank": 2,
                    "name": "위험매트",
                    "modelName": "위험매트",
                    "status": "주의",
                    "verificationStatus": "verified",
                    "score": "C",
                    "sourceMetric": "DMF 0.8",
                    "reason": "안전기준 초과",
                    "publicSourceName": "한국소비자원 비교공감",
                    "publicSourceUrl": "https://www.kca.go.kr/x2",
                    "evidenceDate": "2025.12",
                    "safetyNote": "안전성 미흡",
                    "testHighlights": [],
                    "recall": {
                        "source": "한국소비자원",
                        "caseUrl": "https://www.kca.go.kr/recall1",
                        "summary": "DMF 방출량이 안전기준을 초과해 회수 권고",
                        "date": "2025.12",
                    },
                },
            ],
            "report": None,
        },
    ],
}


@pytest.fixture
def store(tmp_path):
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(SYNTHETIC, ensure_ascii=False), encoding="utf-8")
    return Catalog(data_file=str(path))


@pytest.fixture
def real_store():
    """The real bundled catalog (committed in the package)."""
    return Catalog()
