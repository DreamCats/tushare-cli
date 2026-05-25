"""可转债数据：基础、发行、行情、赎回、票面利率."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit


def list_cb(ts_code: str | None, json_output: bool) -> None:
    """可转债基本信息（cb_basic）."""
    rows = call(
        "cb_basic",
        params={"ts_code": ts_code},
        fields=(
            "ts_code,bond_full_name,bond_short_name,stk_code,stk_short_name,"
            "maturity,par,issue_price,issue_size,remain_size,value_date,"
            "maturity_date,rate_type,coupon_rate,list_date,delist_date,"
            "exchange,conv_start_date,conv_end_date"
        ),
    )
    emit(rows, json_output)


def issue(ts_code: str | None, ann_date: str | None, json_output: bool) -> None:
    """可转债发行（cb_issue）."""
    rows = call(
        "cb_issue",
        params={"ts_code": ts_code, "ann_date": ann_date},
        fields=(
            "ts_code,ann_date,res_ann_date,plan_issue_size,issue_size,issue_price,"
            "issue_type,issue_cost,onl_code,onl_name,onl_date,onl_size,onl_winning_rate"
        ),
    )
    emit(rows, json_output)


def daily(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """可转债行情（cb_daily）."""
    rows = call(
        "cb_daily",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,pre_close,open,high,low,close,change,pct_chg,vol,amount"
        ),
    )
    emit(rows, json_output)


def call_info(ts_code: str | None, json_output: bool) -> None:
    """可转债赎回信息（cb_call）."""
    rows = call(
        "cb_call",
        params={"ts_code": ts_code},
        fields=(
            "ts_code,call_type,is_call,ann_date,call_date,call_price,"
            "call_price_tax,call_vol,call_amount,payment_date,call_reg_date"
        ),
    )
    emit(rows, json_output)


def rate(ts_code: str | None, json_output: bool) -> None:
    """可转债票面利率（cb_rate）."""
    rows = call(
        "cb_rate",
        params={"ts_code": ts_code},
        fields="ts_code,rate_type,bond_term,rate,begin_date,end_date",
    )
    emit(rows, json_output)
