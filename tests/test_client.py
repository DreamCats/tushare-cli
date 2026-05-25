"""client.call 的单元测试：mock httpx 响应，验证 fields × items 展平逻辑."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import httpx
import pytest

from tushare_cli.common import cache, client, history
from tushare_cli.common.exceptions import ApiError


def _mock_post(monkeypatch: pytest.MonkeyPatch, body: dict[str, Any]) -> None:
    class _Resp:
        def raise_for_status(self) -> None: ...
        def json(self) -> dict[str, Any]:
            return body

    def _post(url: str, json: dict[str, Any], timeout: int) -> _Resp:
        return _Resp()

    monkeypatch.setattr(httpx, "post", _post)
    monkeypatch.setattr(client, "require_token", lambda: "fake-token")
    monkeypatch.setenv("TUSHARE_CLI_NO_CACHE", "1")


def test_call_flattens_fields_and_items(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock_post(
        monkeypatch,
        {
            "code": 0,
            "msg": None,
            "data": {
                "fields": ["ts_code", "name"],
                "items": [["600519.SH", "贵州茅台"], ["000001.SZ", "平安银行"]],
            },
        },
    )
    rows = client.call("stock_basic")
    assert rows == [
        {"ts_code": "600519.SH", "name": "贵州茅台"},
        {"ts_code": "000001.SZ", "name": "平安银行"},
    ]


def test_call_raises_on_api_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock_post(monkeypatch, {"code": 40001, "msg": "token 无效"})
    with pytest.raises(ApiError, match="token 无效"):
        client.call("stock_basic")


# ---------- 长期层路由 ----------


@pytest.fixture
def frozen_today(monkeypatch: pytest.MonkeyPatch) -> dt.date:
    fake = dt.date(2025, 11, 24)
    monkeypatch.setattr(history, "_today_date", lambda: fake)
    return fake


def test_call_routes_daily_to_history_layer(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, frozen_today: dt.date
) -> None:
    """daily 接口走长期层：第一次 HTTP，第二次本地命中、不再请求."""
    monkeypatch.setattr(cache, "CACHE_DB", tmp_path / "cache.db")
    monkeypatch.delenv("TUSHARE_CLI_NO_CACHE", raising=False)
    monkeypatch.setattr(client, "require_token", lambda: "fake-token")

    calls: list[dict[str, Any]] = []

    class _Resp:
        def __init__(self, body: dict[str, Any]) -> None:
            self._body = body

        def raise_for_status(self) -> None: ...
        def json(self) -> dict[str, Any]:
            return self._body

    def _post(url: str, json: dict[str, Any], timeout: int) -> _Resp:
        calls.append(json["params"])
        return _Resp(
            {
                "code": 0,
                "msg": None,
                "data": {
                    "fields": ["ts_code", "trade_date", "close"],
                    "items": [
                        ["600519.SH", "20240103", 1700.0],
                        ["600519.SH", "20240102", 1690.0],
                        ["600519.SH", "20240101", 1680.0],
                    ],
                },
            }
        )

    monkeypatch.setattr(httpx, "post", _post)

    rows1 = client.call(
        "daily",
        {"ts_code": "600519.SH", "start_date": "20240101", "end_date": "20240103"},
    )
    assert len(rows1) == 3
    assert len(calls) == 1, "第一次应该请求网络"

    rows2 = client.call(
        "daily",
        {"ts_code": "600519.SH", "start_date": "20240101", "end_date": "20240103"},
    )
    assert len(rows2) == 3
    assert len(calls) == 1, "第二次应该完全本地命中，不再请求网络"


def test_call_point_query_falls_back_to_kv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, frozen_today: dt.date
) -> None:
    """带 trade_date 的点查不进长期层，走 KV 短期缓存."""
    monkeypatch.setattr(cache, "CACHE_DB", tmp_path / "cache.db")
    monkeypatch.delenv("TUSHARE_CLI_NO_CACHE", raising=False)
    monkeypatch.setattr(client, "require_token", lambda: "fake-token")

    def _post(url: str, json: dict[str, Any], timeout: int) -> Any:
        class _R:
            def raise_for_status(self) -> None: ...
            def json(self) -> dict[str, Any]:
                return {
                    "code": 0,
                    "msg": None,
                    "data": {
                        "fields": ["ts_code", "trade_date"],
                        "items": [["600519.SH", "20240101"]],
                    },
                }

        return _R()

    monkeypatch.setattr(httpx, "post", _post)

    client.call("daily", {"ts_code": "600519.SH", "trade_date": "20240101"})
    # 长期层不应有数据，因为是点查
    assert history.stats()["total_rows"] == 0
