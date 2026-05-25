"""resolver: 股票名字/代码 → ts_code 的解析逻辑."""

from __future__ import annotations

from typing import Any

import pytest

from tushare_cli.common import resolver
from tushare_cli.common.exceptions import ApiError


@pytest.fixture(autouse=True)
def _stub_stock_basic(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """mock `_all_stocks` 避免真实 HTTP；同时清掉 lru_cache 的进程级残留."""
    rows = [
        {"ts_code": "600519.SH", "symbol": "600519", "name": "贵州茅台"},
        {"ts_code": "000001.SZ", "symbol": "000001", "name": "平安银行"},
        {"ts_code": "000333.SZ", "symbol": "000333", "name": "美的集团"},
    ]
    resolver._all_stocks.cache_clear()
    monkeypatch.setattr(resolver, "_all_stocks", lambda: tuple(rows))
    return rows


def test_ts_code_passes_through() -> None:
    assert resolver.resolve_stock("600519.SH") == "600519.SH"


def test_ts_code_uppercased() -> None:
    assert resolver.resolve_stock("600519.sh") == "600519.SH"


def test_resolve_by_chinese_name() -> None:
    assert resolver.resolve_stock("贵州茅台") == "600519.SH"


def test_resolve_by_six_digit_symbol() -> None:
    assert resolver.resolve_stock("600519") == "600519.SH"


def test_not_found_raises() -> None:
    with pytest.raises(ApiError, match="找不到股票"):
        resolver.resolve_stock("不存在的名字")


def test_ambiguous_name_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [
        {"ts_code": "001.SH", "symbol": "001", "name": "重名股"},
        {"ts_code": "002.SZ", "symbol": "002", "name": "重名股"},
    ]
    monkeypatch.setattr(resolver, "_all_stocks", lambda: tuple(rows))
    with pytest.raises(ApiError, match="匹配到多个"):
        resolver.resolve_stock("重名股")


def test_param_type_converts(monkeypatch: pytest.MonkeyPatch) -> None:
    """Click ParamType 接口：把名字转成 ts_code."""
    t = resolver.StockCode()
    assert t.convert("贵州茅台", None, None) == "600519.SH"
    assert t.convert(None, None, None) is None
