"""期货数据：合约、日线、持仓、结算、仓单、主力连续."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit


def list_fut(
    exchange: str | None,
    fut_type: str | None,
    json_output: bool,
) -> None:
    """期货合约信息（fut_basic）."""
    rows = call(
        "fut_basic",
        params={"exchange": exchange, "fut_type": fut_type},
        fields=(
            "ts_code,symbol,exchange,name,fut_code,multiplier,trade_unit,per_unit,"
            "quote_unit,d_mode_desc,list_date,delist_date,d_month,last_ddate,trade_time_desc"
        ),
    )
    emit(rows, json_output)


def daily(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    exchange: str | None,
    json_output: bool,
) -> None:
    """期货日线行情（fut_daily）."""
    rows = call(
        "fut_daily",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
            "exchange": exchange,
        },
        fields=(
            "ts_code,trade_date,pre_close,pre_settle,open,high,low,close,settle,"
            "change1,change2,vol,amount,oi,oi_chg"
        ),
    )
    emit(rows, json_output)


def holding(
    symbol: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """每日持仓排名（fut_holding）."""
    rows = call(
        "fut_holding",
        params={
            "symbol": symbol,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "trade_date,symbol,broker,vol,vol_chg,long_hld,long_chg,short_hld,short_chg,exchange"
        ),
    )
    emit(rows, json_output)


def wsr(
    symbol: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """仓单日报（fut_wsr）."""
    rows = call(
        "fut_wsr",
        params={
            "symbol": symbol,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "trade_date,symbol,fut_name,warehouse,wh_id,pre_vol,vol,vol_chg,exchange"
        ),
    )
    emit(rows, json_output)


def settle(
    ts_code: str | None,
    trade_date: str | None,
    params_type: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """每日结算参数（fut_settle）."""
    rows = call(
        "fut_settle",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "params": params_type,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,settle,trade_margin_long,trade_margin_short,"
            "trade_margin_chg,change_ltd_l,change_ltd_s,exchange"
        ),
    )
    emit(rows, json_output)


def mapping(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """主力与连续合约（fut_mapping）."""
    rows = call(
        "fut_mapping",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields="ts_code,trade_date,mapping_ts_code",
    )
    emit(rows, json_output)
