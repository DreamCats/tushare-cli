"""基金数据：列表、净值、规模、持仓、经理、分红."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit


def list_funds(
    market: str | None,
    status: str | None,
    json_output: bool,
) -> None:
    """基金列表（fund_basic）."""
    rows = call(
        "fund_basic",
        params={"market": market, "status": status},
        fields=(
            "ts_code,name,management,custodian,fund_type,found_date,due_date,"
            "list_date,issue_date,delist_date,issue_amount,m_fee,c_fee,"
            "duration_year,p_value,min_amount,exp_return,benchmark,status,invest_type,type,trustee"
        ),
    )
    emit(rows, json_output)


def nav(
    ts_code: str | None,
    end_date: str | None,
    start_date: str | None,
    market: str | None,
    json_output: bool,
) -> None:
    """基金净值（fund_nav）."""
    rows = call(
        "fund_nav",
        params={
            "ts_code": ts_code,
            "end_date": end_date,
            "start_date": start_date,
            "market": market,
        },
        fields=(
            "ts_code,ann_date,nav_date,unit_nav,accum_nav,accum_div,"
            "net_asset,total_netasset,adj_nav"
        ),
    )
    emit(rows, json_output)


def share(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """基金规模（fund_share）."""
    rows = call(
        "fund_share",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields="ts_code,trade_date,fd_share",
    )
    emit(rows, json_output)


def portfolio(
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """基金持仓（fund_portfolio）."""
    rows = call(
        "fund_portfolio",
        params={
            "ts_code": ts_code,
            "period": period,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,ann_date,end_date,symbol,mkv,amount,stk_mkv_ratio,stk_float_ratio"
        ),
    )
    emit(rows, json_output)


def manager(
    ts_code: str | None,
    name: str | None,
    offset: int | None,
    limit_: int | None,
    json_output: bool,
) -> None:
    """基金经理（fund_manager）."""
    rows = call(
        "fund_manager",
        params={"ts_code": ts_code, "name": name, "offset": offset, "limit": limit_},
        fields=(
            "ts_code,ann_date,name,gender,birth_year,edu,nationality,begin_date,end_date,resume"
        ),
    )
    emit(rows, json_output)


def div(
    ts_code: str | None,
    ann_date: str | None,
    json_output: bool,
) -> None:
    """基金分红（fund_div）."""
    rows = call(
        "fund_div",
        params={"ts_code": ts_code, "ann_date": ann_date},
        fields=(
            "ts_code,ann_date,imp_anndate,base_date,div_proc,record_date,"
            "ex_date,pay_date,earpay_date,net_ex_date,div_cash,base_unit,ear_distr"
        ),
    )
    emit(rows, json_output)
