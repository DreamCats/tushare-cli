"""财务数据：三大报表、财务指标、业绩预告/快报、分红、披露日期."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit


def income(
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """利润表（income）."""
    rows = call(
        "income",
        params={
            "ts_code": ts_code,
            "period": period,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,end_date,ann_date,report_type,total_revenue,revenue,"
            "operate_profit,total_profit,n_income,n_income_attr_p,basic_eps,diluted_eps"
        ),
    )
    emit(rows, json_output)


def balancesheet(
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """资产负债表（balancesheet）."""
    rows = call(
        "balancesheet",
        params={
            "ts_code": ts_code,
            "period": period,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,end_date,ann_date,total_assets,total_liab,total_hldr_eqy_inc_min_int,"
            "total_cur_assets,total_cur_liab,money_cap,accounts_receiv,inventories,"
            "fix_assets,st_borr,lt_borr"
        ),
    )
    emit(rows, json_output)


def cashflow(
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """现金流量表（cashflow）."""
    rows = call(
        "cashflow",
        params={
            "ts_code": ts_code,
            "period": period,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,end_date,ann_date,n_cashflow_act,n_cashflow_inv_act,"
            "n_cash_flows_fnc_act,free_cashflow,c_inf_fr_operate_a,c_paid_goods_s"
        ),
    )
    emit(rows, json_output)


def indicator(
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """财务指标（fina_indicator）."""
    rows = call(
        "fina_indicator",
        params={
            "ts_code": ts_code,
            "period": period,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,end_date,ann_date,eps,dt_eps,total_revenue_ps,revenue_ps,"
            "bps,ocfps,roe,roe_waa,roa,grossprofit_margin,netprofit_margin,"
            "debt_to_assets,current_ratio,quick_ratio"
        ),
    )
    emit(rows, json_output)


def forecast(
    ts_code: str | None,
    ann_date: str | None,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """业绩预告（forecast）."""
    rows = call(
        "forecast",
        params={
            "ts_code": ts_code,
            "ann_date": ann_date,
            "period": period,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,ann_date,end_date,type,p_change_min,p_change_max,"
            "net_profit_min,net_profit_max,last_parent_net,change_reason,summary"
        ),
    )
    emit(rows, json_output)


def express(
    ts_code: str | None,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """业绩快报（express）."""
    rows = call(
        "express",
        params={
            "ts_code": ts_code,
            "period": period,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,ann_date,end_date,revenue,operate_profit,total_profit,"
            "n_income,total_assets,total_hldr_eqy_exc_min_int,diluted_eps,diluted_roe,"
            "yoy_net_profit,yoy_sales"
        ),
    )
    emit(rows, json_output)


def dividend(
    ts_code: str | None,
    ann_date: str | None,
    json_output: bool,
) -> None:
    """分红送股（dividend）."""
    rows = call(
        "dividend",
        params={"ts_code": ts_code, "ann_date": ann_date},
        fields=(
            "ts_code,end_date,ann_date,div_proc,stk_div,stk_bo_rate,stk_co_rate,"
            "cash_div,cash_div_tax,record_date,ex_date,pay_date,div_listdate"
        ),
    )
    emit(rows, json_output)


def disclosure(
    ts_code: str | None,
    end_date: str | None,
    pre_date: str | None,
    actual_date: str | None,
    json_output: bool,
) -> None:
    """财报披露日期（disclosure_date）."""
    rows = call(
        "disclosure_date",
        params={
            "ts_code": ts_code,
            "end_date": end_date,
            "pre_date": pre_date,
            "actual_date": actual_date,
        },
        fields="ts_code,ann_date,end_date,pre_date,actual_date,modify_date",
    )
    emit(rows, json_output)
