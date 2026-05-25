"""cache 层单元测试：键稳定性、TTL、disabled 开关、stats / clear."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from tushare_cli.common import cache


@pytest.fixture(autouse=True)
def isolated_db(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """每个用例隔离一个临时 DB，避免污染用户家目录."""
    monkeypatch.setattr(cache, "CACHE_DB", tmp_path / "cache.db")
    monkeypatch.delenv("TUSHARE_CLI_NO_CACHE", raising=False)


def test_put_then_get_returns_same_rows() -> None:
    rows = [{"ts_code": "600519.SH", "name": "贵州茅台"}]
    cache.put("stock_basic", {"exchange": "SSE"}, rows)
    assert cache.get("stock_basic", {"exchange": "SSE"}) == rows


def test_key_independent_of_param_order() -> None:
    rows = [{"a": 1}]
    cache.put("x", {"a": 1, "b": 2}, rows)
    assert cache.get("x", {"b": 2, "a": 1}) == rows


def test_get_returns_none_when_expired(monkeypatch: pytest.MonkeyPatch) -> None:
    cache.put("api", {"k": "v"}, [{"x": 1}])
    # 把当前时间往后推 25 小时
    real_time = time.time()
    monkeypatch.setattr(time, "time", lambda: real_time + 25 * 3600)
    assert cache.get("api", {"k": "v"}, ttl=86400) is None


def test_disabled_via_env(monkeypatch: pytest.MonkeyPatch) -> None:
    cache.put("api", {}, [{"x": 1}])
    monkeypatch.setenv("TUSHARE_CLI_NO_CACHE", "1")
    assert cache.get("api", {}) is None


def test_disabled_blocks_put(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TUSHARE_CLI_NO_CACHE", "1")
    cache.put("api", {}, [{"x": 1}])
    monkeypatch.delenv("TUSHARE_CLI_NO_CACHE")
    assert cache.get("api", {}) is None


def test_ttl_zero_means_no_cache() -> None:
    cache.put("api", {}, [{"x": 1}])
    assert cache.get("api", {}, ttl=0) is None


def test_stats_reports_counts() -> None:
    cache.put("a", {"p": 1}, [{"x": 1}])
    cache.put("a", {"p": 2}, [{"x": 2}])
    cache.put("b", {}, [{"y": 1}])
    s = cache.stats()
    assert s["total_entries"] == 3
    by_api = {row["api_name"]: row["count"] for row in s["by_api"]}
    assert by_api == {"a": 2, "b": 1}


def test_clear_all() -> None:
    cache.put("a", {}, [{"x": 1}])
    cache.put("b", {}, [{"y": 1}])
    assert cache.clear() == 2
    assert cache.stats()["total_entries"] == 0


def test_clear_by_api_name() -> None:
    cache.put("a", {}, [{"x": 1}])
    cache.put("b", {}, [{"y": 1}])
    assert cache.clear(api_name="a") == 1
    assert cache.get("a", {}) is None
    assert cache.get("b", {}) == [{"y": 1}]
