"""概念与行业板块：同花顺 / 东方财富 / 通达信."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit


def dc_list(
    ts_code: str | None,
    name: str | None,
    src: str | None,
    json_output: bool,
) -> None:
    """东方财富概念板块列表（dc_index）."""
    rows = call(
        "dc_index",
        params={"ts_code": ts_code, "name": name, "src": src},
        fields=(
            "ts_code,name,leading,leading_code,trade_date,pct_change,"
            "leading_pct,total_mv,turnover_rate,up_num,down_num"
        ),
    )
    emit(rows, json_output)


def dc_members(
    ts_code: str,
    con_code: str | None,
    trade_date: str | None,
    json_output: bool,
) -> None:
    """东方财富概念成分（dc_member）."""
    rows = call(
        "dc_member",
        params={"ts_code": ts_code, "con_code": con_code, "trade_date": trade_date},
        fields="trade_date,ts_code,con_code,name",
    )
    emit(rows, json_output)


def ths_list(
    ts_code: str | None,
    exchange: str | None,
    type_: str | None,
    json_output: bool,
) -> None:
    """同花顺概念和行业列表（ths_index）."""
    rows = call(
        "ths_index",
        params={"ts_code": ts_code, "exchange": exchange, "type": type_},
        fields="ts_code,name,count,exchange,list_date,type",
    )
    emit(rows, json_output)


def ths_members(
    ts_code: str,
    code: str | None,
    json_output: bool,
) -> None:
    """同花顺概念成分（ths_member）."""
    rows = call(
        "ths_member",
        params={"ts_code": ts_code, "code": code},
        fields="ts_code,con_code,con_name,weight,in_date,out_date,is_new",
    )
    emit(rows, json_output)


def hot_ths(
    market: str | None,
    hot_type: str | None,
    is_new: str | None,
    trade_date: str | None,
    json_output: bool,
) -> None:
    """同花顺 App 热榜（ths_hot）."""
    rows = call(
        "ths_hot",
        params={
            "market": market,
            "hot_type": hot_type,
            "is_new": is_new,
            "trade_date": trade_date,
        },
        fields=(
            "trade_date,data_type,ts_code,ts_name,rank,pct_change,current_price,"
            "concept,rank_reason,hot,rank_time"
        ),
    )
    emit(rows, json_output)


def hot_dc(
    market: str | None,
    hot_type: str | None,
    trade_date: str | None,
    json_output: bool,
) -> None:
    """东方财富 App 热榜（dc_hot）."""
    rows = call(
        "dc_hot",
        params={"market": market, "hot_type": hot_type, "trade_date": trade_date},
        fields=(
            "trade_date,data_type,ts_code,ts_name,rank,pct_change,current_price,"
            "rank_reason,hot,rank_time"
        ),
    )
    emit(rows, json_output)
