"""龙虎榜与涨跌停数据."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit


def daily(
    trade_date: str | None,
    ts_code: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """龙虎榜每日统计（top_list）."""
    rows = call(
        "top_list",
        params={
            "trade_date": trade_date,
            "ts_code": ts_code,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "trade_date,ts_code,name,close,pct_change,turnover_rate,amount,"
            "l_sell,l_buy,l_amount,net_amount,net_rate,amount_rate,float_values,reason"
        ),
    )
    emit(rows, json_output)


def inst(
    trade_date: str,
    ts_code: str | None,
    json_output: bool,
) -> None:
    """龙虎榜机构交易明细（top_inst）."""
    rows = call(
        "top_inst",
        params={"trade_date": trade_date, "ts_code": ts_code},
        fields=(
            "trade_date,ts_code,exalter,side,buy,buy_rate,sell,sell_rate,net_buy,reason"
        ),
    )
    emit(rows, json_output)


def limit(
    trade_date: str | None,
    ts_code: str | None,
    limit_type: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """涨跌停和炸板（limit_list_d）."""
    rows = call(
        "limit_list_d",
        params={
            "trade_date": trade_date,
            "ts_code": ts_code,
            "limit_type": limit_type,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "trade_date,ts_code,industry,name,close,pct_chg,amount,limit_amount,"
            "float_mv,total_mv,turnover_ratio,fd_amount,first_time,last_time,"
            "open_times,up_stat,limit_times,limit"
        ),
    )
    emit(rows, json_output)


def step(
    trade_date: str | None,
    ts_code: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """涨停股票连板天梯（limit_step）."""
    rows = call(
        "limit_step",
        params={
            "trade_date": trade_date,
            "ts_code": ts_code,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=("trade_date,ts_code,name,nums,statistics"),
    )
    emit(rows, json_output)


def strongest(
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """涨停最强板块统计（limit_strongest）."""
    rows = call(
        "limit_strongest",
        params={
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields="trade_date,ts_code,name,days,up_stat,cons_nums,up_nums,pct_change,rank",
    )
    emit(rows, json_output)
