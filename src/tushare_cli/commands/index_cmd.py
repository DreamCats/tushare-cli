"""指数数据：基本信息、行情、成分权重、申万/中信行业."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit

_INDEX_OHLC_FIELDS = (
    "ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount"
)


def basic(
    ts_code: str | None,
    name: str | None,
    market: str | None,
    publisher: str | None,
    category: str | None,
    json_output: bool,
) -> None:
    """指数基本信息（index_basic）."""
    rows = call(
        "index_basic",
        params={
            "ts_code": ts_code,
            "name": name,
            "market": market,
            "publisher": publisher,
            "category": category,
        },
        fields=(
            "ts_code,name,fullname,market,publisher,index_type,category,"
            "base_date,base_point,list_date,weight_rule,desc"
        ),
    )
    emit(rows, json_output)


def daily(
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """指数日线行情（index_daily）."""
    rows = call(
        "index_daily",
        params={"ts_code": ts_code, "start_date": start_date, "end_date": end_date},
        fields=_INDEX_OHLC_FIELDS,
    )
    emit(rows, json_output)


def weekly(
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """指数周线（index_weekly）."""
    rows = call(
        "index_weekly",
        params={"ts_code": ts_code, "start_date": start_date, "end_date": end_date},
        fields=_INDEX_OHLC_FIELDS,
    )
    emit(rows, json_output)


def monthly(
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """指数月线（index_monthly）."""
    rows = call(
        "index_monthly",
        params={"ts_code": ts_code, "start_date": start_date, "end_date": end_date},
        fields=_INDEX_OHLC_FIELDS,
    )
    emit(rows, json_output)


def weight(
    index_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """指数成分和权重（index_weight）."""
    rows = call(
        "index_weight",
        params={
            "index_code": index_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields="index_code,con_code,trade_date,weight",
    )
    emit(rows, json_output)


def sw_daily(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """申万行业日行情（sw_daily）."""
    rows = call(
        "sw_daily",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,name,open,high,low,close,change,pct_change,"
            "vol,amount,pe,pb"
        ),
    )
    emit(rows, json_output)


def ci_daily(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """中信行业指数日行情（ci_daily）."""
    rows = call(
        "ci_daily",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=_INDEX_OHLC_FIELDS,
    )
    emit(rows, json_output)


def metrics(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """大盘指数每日指标（index_dailybasic），含 PE/PB/总市值/换手等."""
    rows = call(
        "index_dailybasic",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,total_mv,float_mv,total_share,float_share,"
            "free_share,turnover_rate,turnover_rate_f,pe,pe_ttm,pb"
        ),
    )
    emit(rows, json_output)


def global_idx(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """国际主要指数（index_global）."""
    rows = call(
        "index_global",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,open,close,high,low,pre_close,change,pct_chg,swing,vol,amount"
        ),
    )
    emit(rows, json_output)
