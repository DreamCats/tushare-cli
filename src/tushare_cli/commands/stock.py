"""股票基础数据：列表、公司信息、交易日历."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit


def list_stocks(
    exchange: str | None,
    list_status: str,
    limit: int | None,
    json_output: bool,
) -> None:
    """股票列表（stock_basic）."""
    rows = call(
        "stock_basic",
        params={"exchange": exchange, "list_status": list_status},
        fields="ts_code,symbol,name,area,industry,market,list_date",
    )
    if limit:
        rows = rows[:limit]
    emit(rows, json_output)


def info(ts_code: str, json_output: bool) -> None:
    """上市公司基本信息（stock_company）."""
    rows = call(
        "stock_company",
        params={"ts_code": ts_code},
        fields=(
            "ts_code,com_name,chairman,manager,reg_capital,province,city,"
            "introduction,website,email,employees,main_business,business_scope"
        ),
    )
    emit(rows, json_output)


def calendar(
    start_date: str | None,
    end_date: str | None,
    exchange: str,
    json_output: bool,
) -> None:
    """交易日历（trade_cal）."""
    rows = call(
        "trade_cal",
        params={
            "exchange": exchange,
            "start_date": start_date,
            "end_date": end_date,
        },
        fields="exchange,cal_date,is_open,pretrade_date",
    )
    emit(rows, json_output)
