"""资金流向：个股、板块、行业、概念、大盘、沪深港通."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit


def stock(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """个股资金流向（moneyflow）."""
    rows = call(
        "moneyflow",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,buy_sm_vol,buy_sm_amount,sell_sm_vol,sell_sm_amount,"
            "buy_md_vol,buy_md_amount,sell_md_vol,sell_md_amount,"
            "buy_lg_vol,buy_lg_amount,sell_lg_vol,sell_lg_amount,"
            "buy_elg_vol,buy_elg_amount,sell_elg_vol,sell_elg_amount,"
            "net_mf_vol,net_mf_amount"
        ),
    )
    emit(rows, json_output)


def stock_dc(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """个股资金流向 - 东方财富（moneyflow_dc）."""
    rows = call(
        "moneyflow_dc",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,name,pct_change,close,net_amount,net_amount_rate,"
            "buy_elg_amount,buy_elg_amount_rate,buy_lg_amount,buy_lg_amount_rate,"
            "buy_md_amount,buy_md_amount_rate,buy_sm_amount,buy_sm_amount_rate"
        ),
    )
    emit(rows, json_output)


def stock_ths(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """个股资金流向 - 同花顺（moneyflow_ths）."""
    rows = call(
        "moneyflow_ths",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,name,pct_change,latest,net_amount,net_d5_amount,"
            "buy_lg_amount,buy_lg_amount_rate,buy_md_amount,buy_md_amount_rate,"
            "buy_sm_amount,buy_sm_amount_rate"
        ),
    )
    emit(rows, json_output)


def market(
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """大盘资金流向 - 东方财富（moneyflow_mkt_dc）."""
    rows = call(
        "moneyflow_mkt_dc",
        params={
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "trade_date,close_sh,pct_change_sh,close_sz,pct_change_sz,"
            "net_amount,net_amount_rate,buy_elg_amount,buy_elg_amount_rate,"
            "buy_lg_amount,buy_lg_amount_rate,buy_md_amount,buy_md_amount_rate,"
            "buy_sm_amount,buy_sm_amount_rate"
        ),
    )
    emit(rows, json_output)


def industry_ths(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """行业资金流向 - 同花顺（moneyflow_ind_ths）."""
    rows = call(
        "moneyflow_ind_ths",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,industry,lead_stock,close,pct_change,"
            "company_num,pct_change_stock,close_price,net_buy_amount,net_sell_amount,net_amount"
        ),
    )
    emit(rows, json_output)


def concept_ths(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """概念资金流向 - 同花顺（moneyflow_cnt_ths）."""
    rows = call(
        "moneyflow_cnt_ths",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "trade_date,ts_code,name,lead_stock,close_price,pct_change,"
            "industry_index,company_num,pct_change_stock,net_buy_amount,"
            "net_sell_amount,net_amount"
        ),
    )
    emit(rows, json_output)


def industry_dc(
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """板块资金流向 - 东方财富（moneyflow_ind_dc）."""
    rows = call(
        "moneyflow_ind_dc",
        params={
            "ts_code": ts_code,
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=(
            "ts_code,trade_date,name,pct_change,close,net_amount,net_amount_rate,"
            "buy_elg_amount,buy_elg_amount_rate,buy_lg_amount,buy_lg_amount_rate,"
            "buy_md_amount,buy_md_amount_rate,buy_sm_amount,buy_sm_amount_rate,"
            "buy_sm_amount_stock"
        ),
    )
    emit(rows, json_output)


def hsgt(
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    json_output: bool,
) -> None:
    """沪深港通资金流向（moneyflow_hsgt）."""
    rows = call(
        "moneyflow_hsgt",
        params={
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields=("trade_date,ggt_ss,ggt_sz,hgt,sgt,north_money,south_money"),
    )
    emit(rows, json_output)
