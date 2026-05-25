"""长期层 history.py 单元测试：put/query/区间补全/当日不入库."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from tushare_cli.common import cache, history


@pytest.fixture(autouse=True)
def isolated_db(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(cache, "CACHE_DB", tmp_path / "cache.db")
    monkeypatch.delenv("TUSHARE_CLI_NO_CACHE", raising=False)


# 用一个固定的"今天"避免测试随时间漂移
@pytest.fixture
def frozen_today(monkeypatch: pytest.MonkeyPatch) -> dt.date:
    fake = dt.date(2025, 11, 24)
    monkeypatch.setattr(history, "_today_date", lambda: fake)
    return fake


DAILY = history.SPECS["daily"]
CPI = history.SPECS["cn_cpi"]
GDP = history.SPECS["cn_gdp"]


# ---------- put_rows ----------


def test_put_rows_drops_today_and_future(frozen_today: dt.date) -> None:
    rows = [
        {"ts_code": "600519.SH", "trade_date": "20251120", "close": 1700.0},
        {"ts_code": "600519.SH", "trade_date": "20251124", "close": 1710.0},  # today
        {"ts_code": "600519.SH", "trade_date": "20251125", "close": 1720.0},  # future
    ]
    n = history.put_rows(DAILY, rows)
    assert n == 1
    got = history.query(DAILY, "600519.SH", None, None)
    assert [r["trade_date"] for r in got] == ["20251120"]


def test_put_rows_dedup_via_primary_key(frozen_today: dt.date) -> None:
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240101", "close": 1.0},
        ],
    )
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240101", "close": 2.0},
        ],
    )
    got = history.query(DAILY, "600519.SH", None, None)
    assert len(got) == 1
    assert got[0]["close"] == 2.0


# ---------- coverage / missing_segments ----------


def test_missing_segments_empty_local(frozen_today: dt.date) -> None:
    gaps = history.missing_segments(DAILY, "600519.SH", "20240101", "20240131")
    assert gaps == [("20240101", "20240131")]


def test_missing_segments_extends_left(frozen_today: dt.date) -> None:
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240601", "close": 1.0},
            {"ts_code": "600519.SH", "trade_date": "20240602", "close": 1.0},
        ],
    )
    gaps = history.missing_segments(DAILY, "600519.SH", "20240101", "20240602")
    assert gaps == [("20240101", "20240531")]


def test_missing_segments_extends_right_clamped_to_yesterday(
    frozen_today: dt.date,
) -> None:
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240601", "close": 1.0},
        ],
    )
    # end=None 应被截到「昨天」20251123
    gaps = history.missing_segments(DAILY, "600519.SH", "20240601", None)
    assert gaps == [("20240602", "20251123")]


def test_missing_segments_both_sides(frozen_today: dt.date) -> None:
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240601", "close": 1.0},
            {"ts_code": "600519.SH", "trade_date": "20240602", "close": 1.0},
        ],
    )
    gaps = history.missing_segments(DAILY, "600519.SH", "20240101", "20240801")
    assert gaps == [("20240101", "20240531"), ("20240603", "20240801")]


def test_missing_segments_local_covers_all(frozen_today: dt.date) -> None:
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240601", "close": 1.0},
            {"ts_code": "600519.SH", "trade_date": "20240630", "close": 1.0},
        ],
    )
    gaps = history.missing_segments(DAILY, "600519.SH", "20240601", "20240630")
    assert gaps == []


def test_missing_segments_only_today_means_no_history_gap(
    frozen_today: dt.date,
) -> None:
    # 请求 [today, today] → end_clamped 落在 today 之前 → 无历史段需补
    gaps = history.missing_segments(DAILY, "600519.SH", "20251124", "20251124")
    assert gaps == []


# ---------- query ----------


def test_query_filters_by_ts_code(frozen_today: dt.date) -> None:
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240101", "close": 1.0},
            {"ts_code": "000001.SZ", "trade_date": "20240101", "close": 10.0},
        ],
    )
    got = history.query(DAILY, "600519.SH", None, None)
    assert [r["ts_code"] for r in got] == ["600519.SH"]


def test_query_returns_desc_by_date(frozen_today: dt.date) -> None:
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240101", "close": 1.0},
            {"ts_code": "600519.SH", "trade_date": "20240103", "close": 3.0},
            {"ts_code": "600519.SH", "trade_date": "20240102", "close": 2.0},
        ],
    )
    got = history.query(DAILY, "600519.SH", "20240101", "20240103")
    assert [r["trade_date"] for r in got] == ["20240103", "20240102", "20240101"]


# ---------- date_kind = month / quarter ----------


def test_month_kind_today_key(frozen_today: dt.date) -> None:
    assert history.today_key("month") == "202511"
    assert history.prev_key("month", "202511") == "202510"
    assert history.prev_key("month", "202501") == "202412"
    assert history._next_key("month", "202412") == "202501"


def test_quarter_kind_today_key(frozen_today: dt.date) -> None:
    assert history.today_key("quarter") == "2025Q4"
    assert history.prev_key("quarter", "2025Q1") == "2024Q4"
    assert history._next_key("quarter", "2024Q4") == "2025Q1"


def test_put_rows_month_drops_current_month(frozen_today: dt.date) -> None:
    rows = [
        {"month": "202410", "cpi": 100.5},
        {"month": "202511", "cpi": 102.0},  # 当前月，丢弃
    ]
    n = history.put_rows(CPI, rows)
    assert n == 1


def test_put_rows_quarter_drops_current(frozen_today: dt.date) -> None:
    rows = [
        {"quarter": "2024Q4", "gdp": 100.0},
        {"quarter": "2025Q4", "gdp": 110.0},  # 当前季度
    ]
    n = history.put_rows(GDP, rows)
    assert n == 1


# ---------- ts_code 为 None 的全市场接口 ----------


def test_ts_code_none_spec(frozen_today: dt.date) -> None:
    spec = history.SPECS["shibor"]
    history.put_rows(
        spec,
        [
            {"date": "20240101", "on": 1.5},
            {"date": "20240102", "on": 1.6},
        ],
    )
    got = history.query(spec, None, None, None)
    assert len(got) == 2


# ---------- stats / clear ----------


def test_stats_and_clear(frozen_today: dt.date) -> None:
    history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240101", "close": 1.0},
        ],
    )
    history.put_rows(
        history.SPECS["cn_cpi"],
        [
            {"month": "202401", "cpi": 100.0},
        ],
    )

    s = history.stats()
    assert s["total_rows"] == 2
    by_api = {r["api_name"] for r in s["by_api"]}
    assert by_api == {"daily", "cn_cpi"}

    assert history.clear(api_name="daily") == 1
    assert history.stats()["total_rows"] == 1
    assert history.clear() == 1
    assert history.stats()["total_rows"] == 0


def test_disabled_skips_put(
    frozen_today: dt.date, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TUSHARE_CLI_NO_CACHE", "1")
    n = history.put_rows(
        DAILY,
        [
            {"ts_code": "600519.SH", "trade_date": "20240101", "close": 1.0},
        ],
    )
    assert n == 0
