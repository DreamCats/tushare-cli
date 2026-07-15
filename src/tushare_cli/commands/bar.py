"""行情数据：日/周/月线、复权."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit

_DAILY_FIELDS = (
    "ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount"
)


def daily(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """日线行情（daily）."""
    rows = call(
        "daily",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=_DAILY_FIELDS,
    )
    emit(rows, json_output)


def weekly(
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """周线行情（weekly）."""
    rows = call(
        "weekly",
        params={"ts_code": ts_code, "start_date": start_date, "end_date": end_date},
        fields=_DAILY_FIELDS,
    )
    emit(rows, json_output)


def monthly(
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """月线行情（monthly）."""
    rows = call(
        "monthly",
        params={"ts_code": ts_code, "start_date": start_date, "end_date": end_date},
        fields=_DAILY_FIELDS,
    )
    emit(rows, json_output)


def adj_factor(
    ts_code: str | None,
    trade_date: str | None,
    json_output: bool,
) -> None:
    """复权因子（adj_factor）."""
    rows = call(
        "adj_factor",
        params={"ts_code": ts_code, "trade_date": trade_date},
        fields="ts_code,trade_date,adj_factor",
    )
    emit(rows, json_output)


def daily_basic(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """每日指标（daily_basic），含 PE/PB/换手率等."""
    rows = call(
        "daily_basic",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,close,turnover_rate,turnover_rate_f,"
            "volume_ratio,pe,pe_ttm,pb,ps,ps_ttm,dv_ratio,dv_ttm,"
            "total_share,float_share,free_share,total_mv,circ_mv"
        ),
    )
    emit(rows, json_output)
