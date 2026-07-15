"""收盘统计新增命令的参数转发测试。"""

from __future__ import annotations

from typing import Any

from click.testing import CliRunner

from tushare_cli import cli
from tushare_cli.commands import bar, flow


def test_bar_daily_accepts_full_market_trade_date(monkeypatch: Any) -> None:
    received: list[Any] = []
    monkeypatch.setattr(bar, "daily", lambda *args: received.extend(args))

    result = CliRunner().invoke(
        cli.main, ["--json", "bar", "daily", "--trade-date", "20260715"]
    )

    assert result.exit_code == 0
    assert received == [None, "20260715", None, None, True]


def test_bar_daily_requires_stock_or_trade_date() -> None:
    result = CliRunner().invoke(cli.main, ["bar", "daily"])

    assert result.exit_code == 2
    assert "请提供 TS_CODE，或用 --trade-date 查询全市场" in result.output


def test_flow_concept_ths_forwards_period(monkeypatch: Any) -> None:
    received: list[Any] = []
    monkeypatch.setattr(flow, "concept_ths", lambda *args: received.extend(args))

    result = CliRunner().invoke(
        cli.main,
        ["--json", "flow", "concept-ths", "--trade-date", "20260715"],
    )

    assert result.exit_code == 0
    assert received == [None, "20260715", None, None, True]
