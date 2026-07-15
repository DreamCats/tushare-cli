"""统一 CLI 入口."""

from __future__ import annotations

import json as json_lib
import os
import sys
import traceback
from collections.abc import Callable
from typing import Any, TypeVar

import click

from tushare_cli import __version__
from tushare_cli.common.resolver import StockCode

STOCK = StockCode()

F = TypeVar("F", bound=Callable[..., Any])


@click.group()
@click.version_option(version=__version__, prog_name="tushare")
@click.option("--json", "json_output", is_flag=True, help="JSON 格式输出（Agent 友好）")
@click.option("--no-cache", "no_cache", is_flag=True, help="跳过本地缓存，强制刷新")
@click.option("--verbose", is_flag=True, help="详细输出（显示完整错误栈）")
@click.pass_context
def main(
    ctx: click.Context,
    json_output: bool,
    no_cache: bool,
    verbose: bool,
) -> None:
    """Tushare Pro 数据 CLI。

    \b
    配置：
      tushare config set-token YOUR_TUSHARE_TOKEN
      tushare config show

    \b
    高频命令组：
      stock   股票基础（list / info / calendar）
      bar     行情（daily / weekly / monthly / adj / metrics）
      fina    财务（income / bs / cf / indicator / forecast / express ...）
      flow    资金流（stock / market / industry-* / concept-ths / hsgt）
      tops    龙虎榜与涨跌停（daily / inst / limit / step / strongest）
      concept 概念板块（dc-list / dc-members / ths-list / ths-members / hot-*）
      index   指数（basic / daily / weekly / monthly / weight / sw / ci ...）
      fund    基金（list / nav / share / portfolio / manager / div）
      cb      可转债（list / issue / daily / call / rate）
      future  期货（list / daily / holding / wsr / settle / mapping）
      macro   宏观（shibor / lpr / gdp / cpi / ppi / money / sf / pmi / us-* ...）
      cache   本地缓存（stats / clear）

    \b
    示例：
      tushare stock list --exchange SSE --limit 10
      tushare bar daily 600519.SH --start 20240101 --end 20241231
      tushare bar daily --trade-date 20260715
      tushare fina indicator 600519.SH --period 20231231
      tushare flow market --start 20251101 --end 20251130
      tushare --json bar daily 600519.SH --start 20251001
      tushare --no-cache bar daily 600519.SH --start 20251001
    """
    ctx.ensure_object(dict)
    ctx.obj["json_output"] = json_output
    ctx.obj["verbose"] = verbose
    if no_cache:
        os.environ["TUSHARE_CLI_NO_CACHE"] = "1"


# ============================================================
# config
# ============================================================


@main.group()
def config() -> None:
    """配置管理."""


@config.command("show")
@click.pass_context
def config_show(ctx: click.Context) -> None:
    """显示当前配置（token 脱敏）."""
    from tushare_cli.commands.config_cmd import show

    show(ctx.obj.get("json_output", False))


@config.command("set-token")
@click.argument("token")
def config_set_token(token: str) -> None:
    """设置 Tushare token."""
    from tushare_cli.commands.config_cmd import set_token

    set_token(token)


# ============================================================
# cache
# ============================================================


@main.group()
def cache() -> None:
    """本地缓存管理（SQLite，路径 ~/.config/tushare-cli/cache.db）."""


@cache.command("stats")
@click.pass_context
def cache_stats(ctx: click.Context) -> None:
    """查看缓存统计（短期 KV + 长期行存分层展示）."""
    from tushare_cli.common import cache as cache_mod
    from tushare_cli.common import history

    kv = cache_mod.stats()
    hist = history.stats()
    info = {"db_path": kv["db_path"], "short_term": kv, "long_term": hist}
    if ctx.obj.get("json_output"):
        click.echo(json_lib.dumps(info, ensure_ascii=False, indent=2))
        return

    click.echo(f"db: {info['db_path']}")
    click.echo()
    click.echo(
        f"[短期 KV] 总条数: {kv['total_entries']}    总字节: {kv['total_bytes']}"
    )
    if kv["by_api"]:
        click.echo(f"  {'api_name':<26} {'count':>8} {'bytes':>12}")
        for r in kv["by_api"]:
            click.echo(f"  {r['api_name']:<26} {r['count']:>8} {r['bytes']:>12}")
    else:
        click.echo("  （空）")
    click.echo()
    click.echo(f"[长期行存] 总行数: {hist['total_rows']}")
    if hist["by_api"]:
        click.echo(f"  {'api_name':<26} {'rows':>8} {'min_date':>12} {'max_date':>12}")
        for r in hist["by_api"]:
            click.echo(
                f"  {r['api_name']:<26} {r['rows']:>8}"
                f" {r['min_date'] or '-':>12} {r['max_date'] or '-':>12}"
            )
    else:
        click.echo("  （空）")


@cache.command("clear")
@click.option("--api", "api_name", help="只清某个 api_name，省略则清空指定层全部")
@click.option(
    "--layer",
    type=click.Choice(["short", "history", "all"]),
    default="all",
    show_default=True,
    help="清理哪一层：short=短期 KV，history=长期行存，all=两层",
)
def cache_clear(api_name: str | None, layer: str) -> None:
    """清空缓存."""
    from tushare_cli.common import cache as cache_mod
    from tushare_cli.common import history

    n_short = cache_mod.clear(api_name) if layer in ("short", "all") else 0
    n_hist = history.clear(api_name) if layer in ("history", "all") else 0
    scope = f"api={api_name}" if api_name else "全部"
    click.echo(f"✓ 已清理（{scope}）：短期 {n_short} 条，长期 {n_hist} 行")


# ============================================================
# stock
# ============================================================


@main.group()
def stock() -> None:
    """股票基础数据."""


@stock.command("list")
@click.option(
    "--exchange",
    type=click.Choice(["SSE", "SZSE", "BSE"]),
    help="交易所：SSE 上交所 / SZSE 深交所 / BSE 北交所",
)
@click.option(
    "--list-status",
    default="L",
    type=click.Choice(["L", "D", "P"]),
    help="上市状态：L 上市 / D 退市 / P 暂停（默认 L）",
)
@click.option("--limit", type=int, help="返回数量上限")
@click.pass_context
def stock_list(
    ctx: click.Context,
    exchange: str | None,
    list_status: str,
    limit: int | None,
) -> None:
    """股票列表."""
    from tushare_cli.commands.stock import list_stocks

    list_stocks(exchange, list_status, limit, ctx.obj.get("json_output", False))


@stock.command("info")
@click.argument("ts_code", type=STOCK)
@click.pass_context
def stock_info(ctx: click.Context, ts_code: str) -> None:
    """上市公司基本信息（支持 600519.SH / 600519 / 贵州茅台）."""
    from tushare_cli.commands.stock import info

    info(ts_code, ctx.obj.get("json_output", False))


@stock.command("calendar")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.option(
    "--exchange",
    default="SSE",
    type=click.Choice(["SSE", "SZSE", "BSE"]),
    help="交易所，默认 SSE",
)
@click.pass_context
def stock_calendar(
    ctx: click.Context,
    start_date: str | None,
    end_date: str | None,
    exchange: str,
) -> None:
    """交易日历."""
    from tushare_cli.commands.stock import calendar

    calendar(start_date, end_date, exchange, ctx.obj.get("json_output", False))


# ============================================================
# bar
# ============================================================


@main.group()
def bar() -> None:
    """行情数据：日/周/月线、复权、每日指标."""


@bar.command("daily")
@click.argument("ts_code", required=False, type=STOCK)
@click.option("--trade-date", help="交易日 YYYYMMDD；不传股票时返回全市场")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def bar_daily(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """日线行情；不传股票时用 --trade-date 查询全市场."""
    from tushare_cli.commands.bar import daily

    if ts_code is None and trade_date is None:
        raise click.UsageError("请提供 TS_CODE，或用 --trade-date 查询全市场")

    daily(
        ts_code,
        trade_date,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@bar.command("weekly")
@click.argument("ts_code", type=STOCK)
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def bar_weekly(
    ctx: click.Context,
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """周线行情."""
    from tushare_cli.commands.bar import weekly

    weekly(ts_code, start_date, end_date, ctx.obj.get("json_output", False))


@bar.command("monthly")
@click.argument("ts_code", type=STOCK)
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def bar_monthly(
    ctx: click.Context,
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """月线行情."""
    from tushare_cli.commands.bar import monthly

    monthly(ts_code, start_date, end_date, ctx.obj.get("json_output", False))


@bar.command("adj")
@click.option("--ts-code", type=STOCK, help="股票代码（与 --trade-date 二选一）")
@click.option("--trade-date", help="交易日 YYYYMMDD（与 --ts-code 二选一）")
@click.pass_context
def bar_adj(ctx: click.Context, ts_code: str | None, trade_date: str | None) -> None:
    """复权因子."""
    from tushare_cli.commands.bar import adj_factor

    adj_factor(ts_code, trade_date, ctx.obj.get("json_output", False))


@bar.command("metrics")
@click.argument("ts_code", type=STOCK, required=False)
@click.option("--trade-date", help="交易日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def bar_metrics(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """每日指标（PE/PB/换手率/市值等）."""
    from tushare_cli.commands.bar import daily_basic

    daily_basic(
        ts_code, trade_date, start_date, end_date, ctx.obj.get("json_output", False)
    )


# ============================================================
# fina
# ============================================================


@main.group()
def fina() -> None:
    """财务数据：三大报表、指标、业绩预告/快报、分红、披露日期."""


def _fina_period_options(f: F) -> F:
    f = click.option("--end", "end_date", help="结束公告日期 YYYYMMDD")(f)
    f = click.option("--start", "start_date", help="起始公告日期 YYYYMMDD")(f)
    f = click.option("--period", help="报告期 YYYYMMDD（如 20231231）")(f)
    return f


@fina.command("income")
@click.argument("ts_code", type=STOCK)
@_fina_period_options
@click.pass_context
def fina_income(
    ctx: click.Context,
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """利润表."""
    from tushare_cli.commands.fina import income

    income(ts_code, period, start_date, end_date, ctx.obj.get("json_output", False))


@fina.command("bs")
@click.argument("ts_code", type=STOCK)
@_fina_period_options
@click.pass_context
def fina_bs(
    ctx: click.Context,
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """资产负债表."""
    from tushare_cli.commands.fina import balancesheet

    balancesheet(
        ts_code, period, start_date, end_date, ctx.obj.get("json_output", False)
    )


@fina.command("cf")
@click.argument("ts_code", type=STOCK)
@_fina_period_options
@click.pass_context
def fina_cf(
    ctx: click.Context,
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """现金流量表."""
    from tushare_cli.commands.fina import cashflow

    cashflow(ts_code, period, start_date, end_date, ctx.obj.get("json_output", False))


@fina.command("indicator")
@click.argument("ts_code", type=STOCK)
@_fina_period_options
@click.pass_context
def fina_indicator(
    ctx: click.Context,
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """财务指标（ROE/ROA/毛利率等）."""
    from tushare_cli.commands.fina import indicator

    indicator(ts_code, period, start_date, end_date, ctx.obj.get("json_output", False))


@fina.command("forecast")
@click.option("--ts-code", type=STOCK, help="股票代码")
@click.option("--ann-date", help="公告日 YYYYMMDD")
@_fina_period_options
@click.pass_context
def fina_forecast(
    ctx: click.Context,
    ts_code: str | None,
    ann_date: str | None,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """业绩预告."""
    from tushare_cli.commands.fina import forecast

    forecast(
        ts_code,
        ann_date,
        period,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@fina.command("express")
@click.option("--ts-code", type=STOCK, help="股票代码")
@_fina_period_options
@click.pass_context
def fina_express(
    ctx: click.Context,
    ts_code: str | None,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """业绩快报."""
    from tushare_cli.commands.fina import express

    express(ts_code, period, start_date, end_date, ctx.obj.get("json_output", False))


@fina.command("dividend")
@click.option("--ts-code", type=STOCK, help="股票代码")
@click.option("--ann-date", help="公告日 YYYYMMDD")
@click.pass_context
def fina_dividend(
    ctx: click.Context, ts_code: str | None, ann_date: str | None
) -> None:
    """分红送股."""
    from tushare_cli.commands.fina import dividend

    dividend(ts_code, ann_date, ctx.obj.get("json_output", False))


@fina.command("disclosure")
@click.option("--ts-code", type=STOCK, help="股票代码")
@click.option("--end", "end_date", help="报告期 YYYYMMDD")
@click.option("--pre-date", help="预披露日 YYYYMMDD")
@click.option("--actual-date", help="实际披露日 YYYYMMDD")
@click.pass_context
def fina_disclosure(
    ctx: click.Context,
    ts_code: str | None,
    end_date: str | None,
    pre_date: str | None,
    actual_date: str | None,
) -> None:
    """财报披露日期."""
    from tushare_cli.commands.fina import disclosure

    disclosure(
        ts_code, end_date, pre_date, actual_date, ctx.obj.get("json_output", False)
    )


# ============================================================
# flow
# ============================================================


@main.group()
def flow() -> None:
    """资金流向：个股、板块、行业、概念、大盘、沪深港通."""


def _flow_period_options(f: F) -> F:
    f = click.option("--end", "end_date", help="结束交易日 YYYYMMDD")(f)
    f = click.option("--start", "start_date", help="起始交易日 YYYYMMDD")(f)
    f = click.option("--trade-date", help="单日 YYYYMMDD")(f)
    return f


@flow.command("stock")
@click.option("--ts-code", type=STOCK, help="股票代码")
@_flow_period_options
@click.pass_context
def flow_stock(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """个股资金流（moneyflow，原始版本）."""
    from tushare_cli.commands.flow import stock

    stock(ts_code, trade_date, start_date, end_date, ctx.obj.get("json_output", False))


@flow.command("stock-dc")
@click.option("--ts-code", type=STOCK, help="股票代码")
@_flow_period_options
@click.pass_context
def flow_stock_dc(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """个股资金流（东方财富 moneyflow_dc）."""
    from tushare_cli.commands.flow import stock_dc

    stock_dc(
        ts_code, trade_date, start_date, end_date, ctx.obj.get("json_output", False)
    )


@flow.command("stock-ths")
@click.option("--ts-code", type=STOCK, help="股票代码")
@_flow_period_options
@click.pass_context
def flow_stock_ths(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """个股资金流（同花顺 moneyflow_ths）."""
    from tushare_cli.commands.flow import stock_ths

    stock_ths(
        ts_code, trade_date, start_date, end_date, ctx.obj.get("json_output", False)
    )


@flow.command("market")
@_flow_period_options
@click.pass_context
def flow_market(
    ctx: click.Context,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """大盘资金流向（moneyflow_mkt_dc）."""
    from tushare_cli.commands.flow import market

    market(trade_date, start_date, end_date, ctx.obj.get("json_output", False))


@flow.command("industry-ths")
@click.option("--ts-code", help="板块代码")
@_flow_period_options
@click.pass_context
def flow_industry_ths(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """行业资金流向（同花顺 moneyflow_ind_ths）."""
    from tushare_cli.commands.flow import industry_ths

    industry_ths(
        ts_code, trade_date, start_date, end_date, ctx.obj.get("json_output", False)
    )


@flow.command("concept-ths")
@click.option("--ts-code", help="概念代码")
@_flow_period_options
@click.pass_context
def flow_concept_ths(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """概念资金流向（同花顺 moneyflow_cnt_ths）."""
    from tushare_cli.commands.flow import concept_ths

    concept_ths(
        ts_code, trade_date, start_date, end_date, ctx.obj.get("json_output", False)
    )


@flow.command("industry-dc")
@click.option("--ts-code", help="板块代码")
@_flow_period_options
@click.pass_context
def flow_industry_dc(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """板块资金流向（东方财富 moneyflow_ind_dc）."""
    from tushare_cli.commands.flow import industry_dc

    industry_dc(
        ts_code, trade_date, start_date, end_date, ctx.obj.get("json_output", False)
    )


@flow.command("hsgt")
@_flow_period_options
@click.pass_context
def flow_hsgt(
    ctx: click.Context,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """沪深港通资金流向（moneyflow_hsgt）."""
    from tushare_cli.commands.flow import hsgt

    hsgt(trade_date, start_date, end_date, ctx.obj.get("json_output", False))


# ============================================================
# tops
# ============================================================


@main.group()
def tops() -> None:
    """龙虎榜与涨跌停."""


@tops.command("daily")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--ts-code", type=STOCK, help="股票代码")
@click.option("--start", "start_date", help="起始 YYYYMMDD")
@click.option("--end", "end_date", help="结束 YYYYMMDD")
@click.pass_context
def tops_daily(
    ctx: click.Context,
    trade_date: str | None,
    ts_code: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """龙虎榜每日统计."""
    from tushare_cli.commands.tops import daily

    daily(trade_date, ts_code, start_date, end_date, ctx.obj.get("json_output", False))


@tops.command("inst")
@click.argument("trade_date")
@click.option("--ts-code", type=STOCK, help="股票代码")
@click.pass_context
def tops_inst(ctx: click.Context, trade_date: str, ts_code: str | None) -> None:
    """龙虎榜机构交易明细."""
    from tushare_cli.commands.tops import inst

    inst(trade_date, ts_code, ctx.obj.get("json_output", False))


@tops.command("limit")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--ts-code", type=STOCK, help="股票代码")
@click.option(
    "--type",
    "limit_type",
    type=click.Choice(["U", "D", "Z"]),
    help="U 涨停 / D 跌停 / Z 炸板",
)
@click.option("--start", "start_date", help="起始 YYYYMMDD")
@click.option("--end", "end_date", help="结束 YYYYMMDD")
@click.pass_context
def tops_limit(
    ctx: click.Context,
    trade_date: str | None,
    ts_code: str | None,
    limit_type: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """涨跌停和炸板数据."""
    from tushare_cli.commands.tops import limit

    limit(
        trade_date,
        ts_code,
        limit_type,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@tops.command("step")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--ts-code", type=STOCK, help="股票代码")
@click.option("--start", "start_date", help="起始 YYYYMMDD")
@click.option("--end", "end_date", help="结束 YYYYMMDD")
@click.pass_context
def tops_step(
    ctx: click.Context,
    trade_date: str | None,
    ts_code: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """涨停股票连板天梯."""
    from tushare_cli.commands.tops import step

    step(trade_date, ts_code, start_date, end_date, ctx.obj.get("json_output", False))


@tops.command("strongest")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--start", "start_date", help="起始 YYYYMMDD")
@click.option("--end", "end_date", help="结束 YYYYMMDD")
@click.pass_context
def tops_strongest(
    ctx: click.Context,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """涨停最强板块统计."""
    from tushare_cli.commands.tops import strongest

    strongest(trade_date, start_date, end_date, ctx.obj.get("json_output", False))


# ============================================================
# concept
# ============================================================


@main.group()
def concept() -> None:
    """概念与行业板块（THS / DC / 通达信）."""


@concept.command("dc-list")
@click.option("--ts-code", help="概念代码")
@click.option("--name", help="概念名称（模糊匹配）")
@click.option("--src", help="数据源（如 ths/dc）")
@click.pass_context
def concept_dc_list(
    ctx: click.Context, ts_code: str | None, name: str | None, src: str | None
) -> None:
    """东方财富概念板块列表."""
    from tushare_cli.commands.concept import dc_list

    dc_list(ts_code, name, src, ctx.obj.get("json_output", False))


@concept.command("dc-members")
@click.argument("ts_code")
@click.option("--con-code", help="成分股代码")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.pass_context
def concept_dc_members(
    ctx: click.Context,
    ts_code: str,
    con_code: str | None,
    trade_date: str | None,
) -> None:
    """东方财富概念成分股."""
    from tushare_cli.commands.concept import dc_members

    dc_members(ts_code, con_code, trade_date, ctx.obj.get("json_output", False))


@concept.command("ths-list")
@click.option("--ts-code", help="概念代码")
@click.option("--exchange", help="交易所")
@click.option("--type", "type_", help="N 概念 / I 行业 / R 地域")
@click.pass_context
def concept_ths_list(
    ctx: click.Context,
    ts_code: str | None,
    exchange: str | None,
    type_: str | None,
) -> None:
    """同花顺概念和行业列表."""
    from tushare_cli.commands.concept import ths_list

    ths_list(ts_code, exchange, type_, ctx.obj.get("json_output", False))


@concept.command("ths-members")
@click.argument("ts_code")
@click.option("--code", help="股票代码")
@click.pass_context
def concept_ths_members(ctx: click.Context, ts_code: str, code: str | None) -> None:
    """同花顺概念成分股."""
    from tushare_cli.commands.concept import ths_members

    ths_members(ts_code, code, ctx.obj.get("json_output", False))


@concept.command("hot-ths")
@click.option("--market", help="市场（A股/港股/美股）")
@click.option("--hot-type", help="榜单类型")
@click.option("--is-new", help="是否最新 Y/N")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.pass_context
def concept_hot_ths(
    ctx: click.Context,
    market: str | None,
    hot_type: str | None,
    is_new: str | None,
    trade_date: str | None,
) -> None:
    """同花顺 App 热榜."""
    from tushare_cli.commands.concept import hot_ths

    hot_ths(market, hot_type, is_new, trade_date, ctx.obj.get("json_output", False))


@concept.command("hot-dc")
@click.option("--market", help="市场（A股/港股/美股）")
@click.option("--hot-type", help="榜单类型")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.pass_context
def concept_hot_dc(
    ctx: click.Context,
    market: str | None,
    hot_type: str | None,
    trade_date: str | None,
) -> None:
    """东方财富 App 热榜."""
    from tushare_cli.commands.concept import hot_dc

    hot_dc(market, hot_type, trade_date, ctx.obj.get("json_output", False))


# ============================================================
# index
# ============================================================


@main.group("index")
def index_grp() -> None:
    """指数数据：基本信息、行情、成分、申万/中信行业、国际指数."""


@index_grp.command("basic")
@click.option("--ts-code", help="指数代码（如 000300.SH）")
@click.option("--name", help="指数名称")
@click.option(
    "--market",
    type=click.Choice(["MSCI", "CSI", "SSE", "SZSE", "CICC", "SW", "OTH"]),
    help="交易所/品牌",
)
@click.option("--publisher", help="发布商")
@click.option("--category", help="分类")
@click.pass_context
def index_basic(
    ctx: click.Context,
    ts_code: str | None,
    name: str | None,
    market: str | None,
    publisher: str | None,
    category: str | None,
) -> None:
    """指数基本信息."""
    from tushare_cli.commands.index_cmd import basic

    basic(
        ts_code,
        name,
        market,
        publisher,
        category,
        ctx.obj.get("json_output", False),
    )


@index_grp.command("daily")
@click.argument("ts_code")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def index_daily(
    ctx: click.Context,
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """指数日线行情."""
    from tushare_cli.commands.index_cmd import daily

    daily(ts_code, start_date, end_date, ctx.obj.get("json_output", False))


@index_grp.command("weekly")
@click.argument("ts_code")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def index_weekly(
    ctx: click.Context,
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """指数周线行情."""
    from tushare_cli.commands.index_cmd import weekly

    weekly(ts_code, start_date, end_date, ctx.obj.get("json_output", False))


@index_grp.command("monthly")
@click.argument("ts_code")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def index_monthly(
    ctx: click.Context,
    ts_code: str,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """指数月线行情."""
    from tushare_cli.commands.index_cmd import monthly

    monthly(ts_code, start_date, end_date, ctx.obj.get("json_output", False))


@index_grp.command("weight")
@click.option("--index-code", help="指数代码")
@click.option("--trade-date", help="交易日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def index_weight(
    ctx: click.Context,
    index_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """指数成分和权重."""
    from tushare_cli.commands.index_cmd import weight

    weight(
        index_code,
        trade_date,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@index_grp.command("sw")
@click.option("--ts-code", help="申万指数代码")
@click.option("--trade-date", help="交易日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def index_sw(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """申万行业日行情."""
    from tushare_cli.commands.index_cmd import sw_daily

    sw_daily(
        ts_code,
        trade_date,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@index_grp.command("ci")
@click.option("--ts-code", help="中信行业指数代码")
@click.option("--trade-date", help="交易日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def index_ci(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """中信行业指数日行情."""
    from tushare_cli.commands.index_cmd import ci_daily

    ci_daily(
        ts_code,
        trade_date,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@index_grp.command("metrics")
@click.option("--ts-code", help="指数代码")
@click.option("--trade-date", help="交易日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def index_metrics(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """大盘指数每日指标（PE/PB/总市值/换手等）."""
    from tushare_cli.commands.index_cmd import metrics

    metrics(
        ts_code,
        trade_date,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@index_grp.command("global")
@click.option("--ts-code", help="指数代码（如 XIN9 / HSI / SPX）")
@click.option("--trade-date", help="交易日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def index_global(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """国际主要指数."""
    from tushare_cli.commands.index_cmd import global_idx

    global_idx(
        ts_code,
        trade_date,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


# ============================================================
# fund
# ============================================================


@main.group()
def fund() -> None:
    """基金数据：列表、净值、规模、持仓、经理、分红."""


@fund.command("list")
@click.option("--market", type=click.Choice(["E", "O"]), help="E 场内 / O 场外")
@click.option(
    "--status", type=click.Choice(["D", "I", "L"]), help="D 退市 / I 发行 / L 上市"
)
@click.pass_context
def fund_list(ctx: click.Context, market: str | None, status: str | None) -> None:
    """基金列表."""
    from tushare_cli.commands.fund import list_funds

    list_funds(market, status, ctx.obj.get("json_output", False))


@fund.command("nav")
@click.option("--ts-code", help="基金代码")
@click.option("--end-date", help="净值日期 YYYYMMDD")
@click.option("--start-date", help="起始日期 YYYYMMDD")
@click.option("--market", type=click.Choice(["E", "O"]), help="E 场内 / O 场外")
@click.pass_context
def fund_nav(
    ctx: click.Context,
    ts_code: str | None,
    end_date: str | None,
    start_date: str | None,
    market: str | None,
) -> None:
    """基金净值."""
    from tushare_cli.commands.fund import nav

    nav(ts_code, end_date, start_date, market, ctx.obj.get("json_output", False))


@fund.command("share")
@click.option("--ts-code", help="基金代码")
@click.option("--trade-date", help="交易日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def fund_share(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """基金规模/份额."""
    from tushare_cli.commands.fund import share

    share(
        ts_code,
        trade_date,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@fund.command("portfolio")
@click.argument("ts_code")
@click.option("--period", help="报告期 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def fund_portfolio(
    ctx: click.Context,
    ts_code: str,
    period: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """基金持仓."""
    from tushare_cli.commands.fund import portfolio

    portfolio(ts_code, period, start_date, end_date, ctx.obj.get("json_output", False))


@fund.command("manager")
@click.option("--ts-code", help="基金代码")
@click.option("--name", help="经理姓名")
@click.option("--offset", type=int)
@click.option("--limit", "limit_", type=int)
@click.pass_context
def fund_manager(
    ctx: click.Context,
    ts_code: str | None,
    name: str | None,
    offset: int | None,
    limit_: int | None,
) -> None:
    """基金经理."""
    from tushare_cli.commands.fund import manager

    manager(ts_code, name, offset, limit_, ctx.obj.get("json_output", False))


@fund.command("div")
@click.option("--ts-code", help="基金代码")
@click.option("--ann-date", help="公告日 YYYYMMDD")
@click.pass_context
def fund_div(ctx: click.Context, ts_code: str | None, ann_date: str | None) -> None:
    """基金分红."""
    from tushare_cli.commands.fund import div

    div(ts_code, ann_date, ctx.obj.get("json_output", False))


# ============================================================
# cb（可转债）
# ============================================================


@main.group()
def cb() -> None:
    """可转债数据."""


@cb.command("list")
@click.option("--ts-code", help="可转债代码")
@click.pass_context
def cb_list(ctx: click.Context, ts_code: str | None) -> None:
    """可转债基本信息."""
    from tushare_cli.commands.cb import list_cb

    list_cb(ts_code, ctx.obj.get("json_output", False))


@cb.command("issue")
@click.option("--ts-code", help="可转债代码")
@click.option("--ann-date", help="公告日 YYYYMMDD")
@click.pass_context
def cb_issue(ctx: click.Context, ts_code: str | None, ann_date: str | None) -> None:
    """可转债发行."""
    from tushare_cli.commands.cb import issue

    issue(ts_code, ann_date, ctx.obj.get("json_output", False))


@cb.command("daily")
@click.option("--ts-code", help="可转债代码")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def cb_daily(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """可转债行情."""
    from tushare_cli.commands.cb import daily

    daily(
        ts_code,
        trade_date,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@cb.command("call")
@click.option("--ts-code", help="可转债代码")
@click.pass_context
def cb_call(ctx: click.Context, ts_code: str | None) -> None:
    """可转债赎回信息."""
    from tushare_cli.commands.cb import call_info

    call_info(ts_code, ctx.obj.get("json_output", False))


@cb.command("rate")
@click.option("--ts-code", help="可转债代码")
@click.pass_context
def cb_rate(ctx: click.Context, ts_code: str | None) -> None:
    """可转债票面利率."""
    from tushare_cli.commands.cb import rate

    rate(ts_code, ctx.obj.get("json_output", False))


# ============================================================
# future（期货）
# ============================================================


@main.group()
def future() -> None:
    """期货数据."""


@future.command("list")
@click.option("--exchange", help="交易所代码（CFFEX/DCE/SHFE/CZCE/INE/GFEX）")
@click.option("--fut-type", help="合约类型（1 普通合约 / 2 主力与连续合约）")
@click.pass_context
def future_list(ctx: click.Context, exchange: str | None, fut_type: str | None) -> None:
    """期货合约信息."""
    from tushare_cli.commands.future import list_fut

    list_fut(exchange, fut_type, ctx.obj.get("json_output", False))


@future.command("daily")
@click.option("--ts-code", help="合约代码")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.option("--exchange", help="交易所")
@click.pass_context
def future_daily(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
    exchange: str | None,
) -> None:
    """期货日线行情."""
    from tushare_cli.commands.future import daily

    daily(
        ts_code,
        trade_date,
        start_date,
        end_date,
        exchange,
        ctx.obj.get("json_output", False),
    )


@future.command("holding")
@click.option("--symbol", help="合约/品种代码")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def future_holding(
    ctx: click.Context,
    symbol: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """每日持仓排名."""
    from tushare_cli.commands.future import holding

    holding(symbol, trade_date, start_date, end_date, ctx.obj.get("json_output", False))


@future.command("wsr")
@click.option("--symbol", help="品种代码")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def future_wsr(
    ctx: click.Context,
    symbol: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """仓单日报."""
    from tushare_cli.commands.future import wsr

    wsr(symbol, trade_date, start_date, end_date, ctx.obj.get("json_output", False))


@future.command("settle")
@click.option("--ts-code", help="合约代码")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--params", "params_type", help="参数类型")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def future_settle(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    params_type: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """每日结算参数."""
    from tushare_cli.commands.future import settle

    settle(
        ts_code,
        trade_date,
        params_type,
        start_date,
        end_date,
        ctx.obj.get("json_output", False),
    )


@future.command("mapping")
@click.option("--ts-code", help="合约代码")
@click.option("--trade-date", help="单日 YYYYMMDD")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def future_mapping(
    ctx: click.Context,
    ts_code: str | None,
    trade_date: str | None,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """主力与连续合约映射."""
    from tushare_cli.commands.future import mapping

    mapping(
        ts_code, trade_date, start_date, end_date, ctx.obj.get("json_output", False)
    )


# ============================================================
# macro
# ============================================================


@main.group()
def macro() -> None:
    """宏观经济：利率、GDP/CPI/PPI、货币供应、社融、PMI、美国利率."""


@macro.command("shibor")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def macro_shibor(
    ctx: click.Context, start_date: str | None, end_date: str | None
) -> None:
    """Shibor 利率."""
    from tushare_cli.commands.macro import shibor

    shibor(start_date, end_date, ctx.obj.get("json_output", False))


@macro.command("lpr")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def macro_lpr(ctx: click.Context, start_date: str | None, end_date: str | None) -> None:
    """LPR 贷款基础利率."""
    from tushare_cli.commands.macro import lpr

    lpr(start_date, end_date, ctx.obj.get("json_output", False))


@macro.command("libor")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.option("--curr-type", help="币种（USD/EUR/JPY/GBP/CHF）")
@click.pass_context
def macro_libor(
    ctx: click.Context,
    start_date: str | None,
    end_date: str | None,
    curr_type: str | None,
) -> None:
    """Libor 利率."""
    from tushare_cli.commands.macro import libor

    libor(start_date, end_date, curr_type, ctx.obj.get("json_output", False))


@macro.command("hibor")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def macro_hibor(
    ctx: click.Context, start_date: str | None, end_date: str | None
) -> None:
    """Hibor 利率."""
    from tushare_cli.commands.macro import hibor

    hibor(start_date, end_date, ctx.obj.get("json_output", False))


@macro.command("gdp")
@click.option("--start-q", help="起始季度 YYYYQ（如 2023Q1）")
@click.option("--end-q", help="结束季度 YYYYQ")
@click.pass_context
def macro_gdp(ctx: click.Context, start_q: str | None, end_q: str | None) -> None:
    """国内生产总值（GDP）."""
    from tushare_cli.commands.macro import gdp

    gdp(start_q, end_q, ctx.obj.get("json_output", False))


@macro.command("cpi")
@click.option("--start-m", help="起始月份 YYYYMM")
@click.option("--end-m", help="结束月份 YYYYMM")
@click.pass_context
def macro_cpi(ctx: click.Context, start_m: str | None, end_m: str | None) -> None:
    """居民消费价格指数（CPI）."""
    from tushare_cli.commands.macro import cpi

    cpi(start_m, end_m, ctx.obj.get("json_output", False))


@macro.command("ppi")
@click.option("--start-m", help="起始月份 YYYYMM")
@click.option("--end-m", help="结束月份 YYYYMM")
@click.pass_context
def macro_ppi(ctx: click.Context, start_m: str | None, end_m: str | None) -> None:
    """工业生产者出厂价格指数（PPI）."""
    from tushare_cli.commands.macro import ppi

    ppi(start_m, end_m, ctx.obj.get("json_output", False))


@macro.command("money")
@click.option("--start-m", help="起始月份 YYYYMM")
@click.option("--end-m", help="结束月份 YYYYMM")
@click.pass_context
def macro_money(ctx: click.Context, start_m: str | None, end_m: str | None) -> None:
    """货币供应量（M0/M1/M2）."""
    from tushare_cli.commands.macro import money

    money(start_m, end_m, ctx.obj.get("json_output", False))


@macro.command("sf")
@click.option("--start-m", help="起始月份 YYYYMM")
@click.option("--end-m", help="结束月份 YYYYMM")
@click.pass_context
def macro_sf(ctx: click.Context, start_m: str | None, end_m: str | None) -> None:
    """社会融资增量."""
    from tushare_cli.commands.macro import sf

    sf(start_m, end_m, ctx.obj.get("json_output", False))


@macro.command("pmi")
@click.option("--start-m", help="起始月份 YYYYMM")
@click.option("--end-m", help="结束月份 YYYYMM")
@click.pass_context
def macro_pmi(ctx: click.Context, start_m: str | None, end_m: str | None) -> None:
    """采购经理指数（PMI）."""
    from tushare_cli.commands.macro import pmi

    pmi(start_m, end_m, ctx.obj.get("json_output", False))


@macro.command("us-tycr")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def macro_us_tycr(
    ctx: click.Context, start_date: str | None, end_date: str | None
) -> None:
    """美国国债收益率曲线."""
    from tushare_cli.commands.macro import us_tycr

    us_tycr(start_date, end_date, ctx.obj.get("json_output", False))


@macro.command("us-trycr")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def macro_us_trycr(
    ctx: click.Context, start_date: str | None, end_date: str | None
) -> None:
    """美国国债实际收益率曲线."""
    from tushare_cli.commands.macro import us_trycr

    us_trycr(start_date, end_date, ctx.obj.get("json_output", False))


@macro.command("us-tltr")
@click.option("--start", "start_date", help="起始日期 YYYYMMDD")
@click.option("--end", "end_date", help="结束日期 YYYYMMDD")
@click.pass_context
def macro_us_tltr(
    ctx: click.Context, start_date: str | None, end_date: str | None
) -> None:
    """美国国债长期利率."""
    from tushare_cli.commands.macro import us_tltr

    us_tltr(start_date, end_date, ctx.obj.get("json_output", False))


# ============================================================
# entry
# ============================================================


def cli_main() -> None:
    """入口函数，统一捕获异常."""
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        verbose = "--verbose" in sys.argv
        if verbose:
            traceback.print_exc()
        else:
            click.secho(f"错误: {e}", fg="red", err=True)
            click.secho("提示: 使用 --verbose 查看完整错误栈", fg="yellow", err=True)
        sys.exit(1)
