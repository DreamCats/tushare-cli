"""股票名字/代码 → ts_code 解析。

支持三种形式：
- 完整 ts_code：``600519.SH`` / ``000001.SZ`` / ``430047.BJ``（大小写不敏感）
- 6 位 symbol：``600519``（沪深北各自的 6 位前缀互斥，唯一）
- 中文名：``贵州茅台``（精确匹配，重名时抛错列候选）

走 ``stock_basic`` 短期 KV 缓存（7d TTL），首次会拉一次全市场（L+D+P）。
"""

from __future__ import annotations

import functools
import re
from typing import Any

import click

from tushare_cli.common.exceptions import ApiError

_TS_CODE_RE = re.compile(r"^\d{6}\.(SH|SZ|BJ)$", re.IGNORECASE)
_SYMBOL_RE = re.compile(r"^\d{6}$")


@functools.cache
def _all_stocks() -> tuple[dict[str, Any], ...]:
    """全市场股票（含退市/暂停），单次 CLI 进程内只拉一次。"""
    from tushare_cli.common.client import call

    rows: list[dict[str, Any]] = []
    for status in ("L", "D", "P"):
        rows.extend(
            call(
                "stock_basic",
                params={"list_status": status},
                fields="ts_code,symbol,name",
            )
        )
    return tuple(rows)


def resolve_stock(arg: str) -> str:
    """把用户输入解析成 ts_code，不能唯一确定时抛 ApiError。"""
    if _TS_CODE_RE.match(arg):
        return arg.upper()

    rows = _all_stocks()
    candidates = [r for r in rows if r.get("name") == arg]
    if not candidates and _SYMBOL_RE.match(arg):
        candidates = [r for r in rows if r.get("symbol") == arg]

    if len(candidates) == 1:
        return str(candidates[0]["ts_code"])
    if not candidates:
        raise ApiError(
            f"找不到股票 {arg!r}"
            "（支持 ts_code 如 600519.SH，6 位代码 600519，或中文名）"
        )
    listed = ", ".join(f"{r['ts_code']}({r['name']})" for r in candidates[:5])
    raise ApiError(f"股票 {arg!r} 匹配到多个，请用 ts_code 指定：{listed}")


class StockCode(click.ParamType):  # type: ignore[type-arg]
    """Click 参数类型：接受 ts_code / 6 位 symbol / 中文名，解析成 ts_code。"""

    name = "stock"

    def convert(
        self, value: Any, param: click.Parameter | None, ctx: click.Context | None
    ) -> Any:
        if value is None:
            return None
        try:
            return resolve_stock(value)
        except ApiError as e:
            self.fail(str(e), param, ctx)
